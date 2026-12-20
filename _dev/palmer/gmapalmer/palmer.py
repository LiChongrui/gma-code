# -*- coding: utf-8 -*-
"""
Palmer 干旱指数。

PDSI 用降水与气候常态之差衡量干旱，并按当地的蓄水能力与大气需求加权。它不是
标准化指数：没有分布、没有概率变换、没有逐相位拟合。它有的是逐月递推的土壤
含水量、在标定期拟合的逐月系数，以及一个状态依赖全部历史的旱涝期递推。

正因为某个月的取值不只取决于该月，这些指数不能套用 SPI、SPEI 的标准化流程。

提供两族：PDSI、PHDI、PMDI 与 Z，用 Palmer 的固定全国持续因子和 pdi.f 递推；
scPDSI，用站点自校准的持续因子和 Wells (2004) 递推。

降水、潜在蒸散与可利用水量均以毫米计；算法以英寸定义，换算只在准备阶段做一次。
"""

import numpy as np

from . import balance, calibration, coefficients
from .recursion import (
    _Factors, palmer_factors, pdi_recursion, pdi_recursion_block, wells_recursion, wells_recursion_block,
)
from .static import (
    AWC_SURFACE, BLOCK_MIN_CELLS, K_DEMAND, K_OFFSET, K_SHIFT, MM_PER_INCH,
    RESCALE_DRY, RESCALE_PASSES, RESCALE_WET, SUMMED_FLUXES, WELLS_BLOCK_MIN_CELLS,
)


class PalmerBase:
    '''Palmer 两族的共同准备

    校验并对齐输入、毫米换英寸、折叠成整年、跑水量平衡、在标定期拟合 CAFEC
    系数与气候特征量、构造 Z 序列。
    '''

    def __init__(self, pre, pet, awc, axis = None, calibration = None):
        pre = np.asarray(pre, dtype = float)
        pet = np.asarray(pet, dtype = float)

        if pre.shape != pet.shape:
            raise ValueError(
                "Precipitation and potential evapotranspiration must have the same shape. "
                "Input shape: %s and %s." % (pre.shape, pet.shape)
            )

        if np.any(np.isinf(pre)) or np.any(np.isinf(pet)):
            raise ValueError("Precipitation and potential evapotranspiration must not contain infinite values.")

        self._axis = 0 if axis is None else axis

        if self._axis < 0:
            self._axis += pre.ndim

        if not 0 <= self._axis < max(pre.ndim, 1):
            raise ValueError("Axis index is out of range! Set value: %s." % axis)

        if pre.ndim == 0:
            pre = pre.reshape(1)
            pet = pet.reshape(1)

        self._shape = pre.shape

        ## 此后时间轴在第一维，其余各维都是站点
        pre = np.swapaxes(pre, self._axis, 0)
        pet = np.swapaxes(pet, self._axis, 0)

        self._n_months = pre.shape[0]
        self._cell_shape = pre.shape[1:]

        ## 单站没有站点维，内部按一个站点承载，代码只有一条路径
        self._flat_cells = int(np.prod(self._cell_shape)) if self._cell_shape else 1

        awc = np.asarray(awc, dtype = float)

        try:
            awc = np.broadcast_to(awc, (self._flat_cells,)).astype(float)
        except ValueError:
            raise ValueError(
                "Available water capacity must be a scalar or match the non-time axes "
                "of the input. Input shape: %s." % (awc.shape,)
            ) from None

        if np.any(~np.isfinite(awc)) or np.any(awc <= 0.0):
            raise ValueError("Available water capacity must be finite and positive, in millimetres.")

        ## 算法以英寸定义，全程只在此处换算一次
        self._awc = awc / MM_PER_INCH

        self._n_years = -(-self._n_months // 12)
        self._pad = self._n_years * 12 - self._n_months

        pad_width = [(0, self._pad)] + [(0, 0)] * len(self._cell_shape)
        self._pre = np.pad(pre, pad_width, mode = "constant", constant_values = np.nan) / MM_PER_INCH
        self._pet = np.pad(pet, pad_width, mode = "constant", constant_values = np.nan) / MM_PER_INCH

        self._pre = self._pre.reshape(self._n_years, 12, self._flat_cells)
        self._pet = self._pet.reshape(self._n_years, 12, self._flat_cells)

        ## 容量不足一个表层时，底层为空
        self._awc_bot = balance.bottom_capacity(self._awc)

        self._cal_start, self._cal_end = self._resolve_calibration(calibration)

        ## 标定期在折叠后月份轴上的闭区间，逐站处理时反复使用
        self._cal_first = self._cal_start * 12
        self._cal_last = min((self._cal_end + 1) * 12, self._n_months)

        if self._cal_start > self._cal_end:
            raise ValueError("The calibration period must not be empty.")

        self._water_balance_()

    def _resolve_calibration(self, calibration):
        '''把标定期请求折叠到年轴上

        序列被折成整年，标定期就是这条年轴上的闭区间，与标准化指数已有的约定
        一致。标定期必须结束在 12 月：系数是年均值，被截断的末年会让每一个系数
        都悄悄偏移。
        '''
        full_years = self._n_months // 12
        if calibration is None:
            if full_years == 0:
                raise ValueError(
                    "The Palmer indices need at least one complete year of monthly data, "
                    "but only %d months were given." % self._n_months
                )
            return 0, full_years - 1
        if isinstance(calibration, slice):
            start = 0 if calibration.start is None else calibration.start
            stop = full_years if calibration.stop is None else calibration.stop
            return start, min(stop, full_years) - 1
        try:
            start, stop = calibration
        except (TypeError, ValueError):
            raise ValueError(
                "The calibration period must be a pair of year indices, both inclusive, "
                "or a slice over the folded year axis."
            ) from None
        start = int(start)
        stop = full_years - 1 if stop is None else int(stop)
        if start < 0 or stop >= self._n_years:
            raise ValueError(
                "The calibration period %d..%d exceeds the record's %d whole years."
                % (start, stop, self._n_years)
            )
        if (stop + 1) * 12 > self._n_months:
            raise ValueError(
                "The calibration period ends inside an incomplete year: the record ends at "
                "month index %d, and calibrating needs complete years. End the calibration "
                "period at year %d or earlier." % (self._n_months - 1, full_years - 1)
            )
        return start, stop

    def _water_balance_(self):
        '''逐月跑两层桶

        月份严格串行（土壤含水量向后传递），所以这是模块里唯一的循环。站点维在
        循环内保持向量化；单站改走标量，并把结果收在 Python 容器里，省掉逐月上百
        次 numpy 写入的固定开销。
        '''
        single = self._flat_cells == 1
        cells = self._flat_cells
        months = self._n_years * 12

        if single:
            pre_series = self._pre.reshape(-1).tolist()
            pet_series = self._pet.reshape(-1).tolist()
            bot = float(self._awc_bot[0])
            step = balance.recharge_one
            step_args = (bot,)
            flux = []
            sums = [[0.0] * 12 for _ in range(9)]

            def stash(index, row):
                flux.append(row)

            def accumulate(month, values):
                for offset, value in enumerate(values):
                    sums[offset][month] += value
        else:
            pre_series = self._pre.reshape(months, cells)
            pet_series = self._pet.reshape(months, cells)
            bot = self._awc_bot
            step = balance.recharge
            step_args = (self._awc, bot)
            flux = np.zeros((7, months, cells))
            sums = np.zeros((9, 12, cells))

            def stash(index, row):
                flux[:, index] = row

            def accumulate(month, values):
                sums[:, month] += values

        ss = AWC_SURFACE if single else np.full(cells, AWC_SURFACE)
        su = bot if single else np.array(bot, dtype = float)

        ## 七个通量沿前一维堆叠，每月只有一次写入；九个雨季量按日历月累加
        for index in range(months):
            year, month = divmod(index, 12)

            p = pre_series[index]
            pet = pet_series[index]

            sp = ss + su
            pr = bot + AWC_SURFACE - sp
            pl, et, tl, r, ro, sss, ssu = step(p, pet, ss, su, *step_args)

            stash(index, (sp, pl, pr, r, tl, et, ro))

            if self._cal_start <= year <= self._cal_end:
                accumulate(month, (p, sp, pet, pl, pr, r, tl, et, ro))

            ss = sss
            su = ssu

        if single:
            flux = np.array(flux).T

        self._sp, self._pl, self._pr, self._r, self._tl, self._et, self._ro = [
            part.reshape(self._n_years, 12, cells) for part in flux
        ]

        self._fit_coefficients_({
            name: np.asarray(sums[index]).reshape(12, cells) for index, name in enumerate(SUMMED_FLUXES)
        })

    def _fit_coefficients_(self, sums):
        '''由各通量的日历月合计拟合 CAFEC 系数与水热比'''
        self._cal_years = self._cal_end - self._cal_start + 1
        self._alpha, self._beta, self._gamma, self._delta = coefficients.cafec_coefficients(
            sums["et"], sums["pet"], sums["r"], sums["pr"], sums["ro"], sums["sp"], sums["tl"], sums["pl"]
        )
        self._trat = coefficients.moisture_demand_ratio(
            sums["pet"], sums["r"], sums["ro"], sums["pre"], sums["tl"]
        )

    def _z_series_(self, normalize):
        '''构造 Z 序列

        normalize 为真时把气候特征量归一成 K（标准族所用）；scPDSI 用未归一化的
        K'，因为它的持续因子正是在这个尺度上拟合的。
        '''
        ## 系数只有日历月一维，前置一个长度 1 的轴即可一次性广播到所有年份
        cafec = coefficients.cafec_precipitation(
            self._alpha[None, ...], self._beta[None, ...], self._gamma[None, ...],
            self._delta[None, ...], self._pet, self._pr, self._sp, self._pl,
        )
        self._cafec = cafec

        departure = np.abs(self._pre - cafec)

        ## 只有真实月份进入标定统计：末年补齐的日历位是缺测，不是旱月
        real = np.zeros((self._n_years, 12), dtype = bool)
        real.reshape(-1)[:self._n_months] = True

        in_calibration = np.zeros(self._n_years, dtype = bool)
        in_calibration[self._cal_start:self._cal_end + 1] = True

        dep_flat = departure.reshape(self._n_years * 12, self._flat_cells)
        selected = real.reshape(-1) & in_calibration[np.repeat(np.arange(self._n_years), 12)]
        month_of = np.tile(np.arange(12), self._n_years)

        dbar = np.full((12, self._flat_cells), np.nan)

        for month in range(12):
            rows = selected & (month_of == month)

            if rows.any():
                block = dep_flat[rows]
                valid = np.isfinite(block)
                count = valid.sum(axis = 0)
                total = np.where(valid, block, 0.0).sum(axis = 0)

                with np.errstate(invalid = "ignore", divide = "ignore"):
                    dbar[month] = np.where(count > 0, total / count, np.nan)

        with np.errstate(divide = "ignore", invalid = "ignore"):
            kprime = K_DEMAND * np.log10((self._trat + K_OFFSET) / dbar) + K_SHIFT

        k = coefficients.k_factors(dbar, kprime) if normalize else kprime
        self._k = k

        return k[None, ...] * (self._pre - cafec)

    def _truncate_(self, values):
        '''把每个站点的序列截断在第一个缺测月

        水量平衡无法跨缺测继续，其后的值算不出来；这些月份报缺失，而不是从排干的
        土壤悄悄续算。
        '''
        values = values.reshape(self._n_years * 12, self._flat_cells).copy()
        unusable = ~np.isfinite(values)
        first_bad = np.where(unusable.any(axis = 0), unusable.argmax(axis = 0), values.shape[0])

        ## 记录完整的站点 first_bad 取序列长度，这一比较对它恒为假
        values[np.arange(values.shape[0])[:, None] >= first_bad] = np.nan

        return values

    def _calibration_complete_(self, z_flat):
        '''每个站点在标定期的 Z 序列是否完整'''
        return np.all(np.isfinite(z_flat[self._cal_first:self._cal_last]), axis = 0)

    def _restore_(self, values):
        '''还原年份折叠，并恢复调用方的轴顺序'''
        values = values[:self._n_months]
        values = values.reshape((values.shape[0],) + self._cell_shape) if self._cell_shape else values.reshape(-1)
        values = np.swapaxes(values, 0, self._axis)

        return values

    def _prepare_z_(self, normalize, purpose):
        '''构造 Z 序列，并检查各站在标定期是否完整

        缺测之后无法续算，只有标定期完整的站点才谈得出系数。
        '''
        z_flat = self._truncate_(self._z_series_(normalize))
        complete = self._calibration_complete_(z_flat)

        if not complete.any():
            raise ValueError(
                "No location has a complete record across the calibration period, so the "
                "%s cannot be fitted. Use a longer series or a different calibration period."
                % purpose
            )

        return z_flat, complete

    def _calc_(self):
        '''折叠后的数据 -> 指数结果，由各family实现！'''
        raise NotImplementedError

    def calculate(self):
        '''模板：准备 -> 计算 -> 还原维度'''
        result = self._calc_()

        if isinstance(result, dict):
            return {name: self._restore_(values) for name, values in result.items()}

        return self._restore_(result)


class PalmersBase(PalmerBase):
    '''标准族：PDSI、PHDI、PMDI 与 Z

    Palmer 的固定全国持续因子使这三个指数只差在递推报出哪一条状态线，因此一次
    递推同时得到三者。
    '''

    def __init__(self, pre, pet, awc, axis = None, calibration = None, p = None, q = None):
        self._p = p
        self._q = q

        super().__init__(pre, pet, awc, axis, calibration)

    def _calc_(self):
        z_flat, complete = self._prepare_z_(True, "climatic characteristic")
        factors = palmer_factors(self._p, self._q)
        out = np.full((3,) + z_flat.shape, np.nan)

        if z_flat.shape[1] >= BLOCK_MIN_CELLS:
            ## 站点一多就整块推进，取数结果与逐站相同；标定不完整的站照样留空
            for slot, values in enumerate(pdi_recursion_block(z_flat, factors)):
                out[slot] = np.where(complete[np.newaxis, :], values, np.nan)

            return {"PDSI": out[0], "PHDI": out[1], "PMDI": out[2], "Z": z_flat}

        for index in range(z_flat.shape[1]):
            if complete[index]:
                out[:, :, index] = pdi_recursion(z_flat[:, index], factors)

        return {"PDSI": out[0], "PHDI": out[1], "PMDI": out[2], "Z": z_flat}


class ScpdsiBase(PalmerBase):
    '''自校准族：scPDSI

    持续因子由站点自身标定期的 Z 序列拟合，再以所得指数的低、高分位为锚点把 Z
    归一三趟。三趟是固定的，不迭代到不动点。
    '''

    def _calc_(self):
        z_flat, complete = self._prepare_z_(False, "duration factors")
        out = np.full(z_flat.shape, np.nan)

        if z_flat.shape[1] >= WELLS_BLOCK_MIN_CELLS:
            return self._calc_block_(z_flat, complete)

        for index in range(z_flat.shape[1]):
            if not complete[index]:
                continue

            series = z_flat[:, index].copy()
            calibration_z = series[self._cal_first:self._cal_last]

            ## 十个窗口的滚动和湿干两侧共用，只算一次
            sums = calibration.rolling_sums_by_window(calibration_z)

            wetm, wetb = calibration.duration_factors(calibration_z, calibration.WET_SIGN, sums)
            drym, dryb = calibration.duration_factors(calibration_z, calibration.DRY_SIGN, sums)

            factors = _Factors(wetm, wetb, drym, dryb, wells = True)

            pdsi, _, _ = wells_recursion(series, factors, trace = False)

            ## 每趟按所得指数的低、高分位重新锚定；持续因子不随之重算
            for _ in range(RESCALE_PASSES):
                dry_anchor = calibration.nan_safe_percentile(pdsi[self._cal_first:self._cal_last], RESCALE_DRY)
                wet_anchor = calibration.nan_safe_percentile(pdsi[self._cal_first:self._cal_last], RESCALE_WET)

                series = calibration.rescale(series, dry_anchor, wet_anchor)
                pdsi, _, _ = wells_recursion(series, factors, trace = False)

            out[:, index] = pdsi

        return out

    def _calc_block_(self, z_flat, complete):
        '''站点整块自校准：逐站拟合持续因子，递推与三趟重标整块推进'''
        active = np.flatnonzero(complete)
        calibration_z = z_flat[self._cal_first:self._cal_last]
        factors = []

        ## 持续因子逐站拟合：十个窗口的极值与回归都在单个站上做，无法向量化
        for index in active:
            series = calibration_z[:, index]
            sums = calibration.rolling_sums_by_window(series)

            wetm, wetb = calibration.duration_factors(series, calibration.WET_SIGN, sums)
            drym, dryb = calibration.duration_factors(series, calibration.DRY_SIGN, sums)

            factors.append(_Factors(wetm, wetb, drym, dryb, wells = True))

        series = z_flat[:, active].copy()
        pdsi, _, _ = wells_recursion_block(series, factors, trace = False)

        ## 每趟按各站所得指数的低、高分位重新锚定；持续因子不随之重算
        for _ in range(RESCALE_PASSES):
            window = pdsi[self._cal_first:self._cal_last]
            dry_anchor = calibration.nan_safe_percentile(window, RESCALE_DRY, axis = 0)
            wet_anchor = calibration.nan_safe_percentile(window, RESCALE_WET, axis = 0)

            series = calibration.rescale(series, dry_anchor, wet_anchor)
            pdsi, _, _ = wells_recursion_block(series, factors, trace = False)

        out = np.full(z_flat.shape, np.nan)
        out[:, active] = pdsi

        return out
