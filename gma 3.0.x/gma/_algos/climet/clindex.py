# -*- coding: utf-8 -*-
'''
气候指数。
'''

from . import np, stats, error, axis_init, to_num_arrays_with_same_shape

from .utils import DataPreparation, DistributionBase

class IndicesBase(DataPreparation):

    def __init__(self, data, axis = None, scale = 1, periodicity = 12):
        ''''''
        ## 0. 普通参数
        self._scale = scale
        self._periodicity = periodicity

        self._pars = None

        ## 1. 准备数据
        super().__init__(data, axis)

        self._data = self.sum_scale(self._scale)
        self._data_shape = list(self._data.shape)

    def _reshape_and_extend_(self):
        '''更改输入数据维度为 （axis / periodicity, periodicity, n），并补充末尾缺失数据'''
        # 交换设置轴到 0
        if self._data.ndim > 1:
            data = np.swapaxes(self._data, 0, self._axis)
        else:
            data = np.expand_dims(self._data, -1)

        # 填充不足 data.shape[0] / periodicity
        b = data.shape[0] % self._periodicity
        self._add_rows = 0 if b == 0 else self._periodicity - b

        pad = [(0, self._add_rows)] + [(0, 0)] * (data.ndim - 1)
        data = np.pad(data, pad, mode = "constant", constant_values = np.nan)

        # 更改为目标维度（3维）
        periodicity_times = data.shape[0] // self._periodicity

        data = data.reshape(periodicity_times, self._periodicity, *data.shape[1:])

        return data

    def _restore_reshape_and_extend_(self, scale_data, data_shape = None,
        add_rows = None):
        '''对 _reshape_and_extend_ 修改的维度和数据进行还原'''
        data_shape = self._data_shape if data_shape is None else data_shape
        add_rows = self._add_rows if add_rows is None else add_rows

        # 还原为原始维度（2维）
        scale_data = scale_data.reshape(np.prod(scale_data.shape[:2]),
            *scale_data.shape[2:])

        # 去除尾部填充值
        if add_rows:
            scale_data = scale_data[:len(scale_data) - add_rows]

        scale_data = np.swapaxes(scale_data, self._axis, 0).reshape(data_shape)

        return scale_data

    def _calc_(self, re_data):
        '''折叠后的数据 -> 指数结果，由子类实现！'''
        raise NotImplementedError

    def calculate(self):
        '''模板：周期折叠 -> 计算 -> 还原维度'''
        return self._restore_reshape_and_extend_(
            self._calc_(self._reshape_and_extend_()))

class Percentage(IndicesBase):
    '''降水距平百分率（PAP）'''

    def _calc_(self, re_data):
        vmean = np.nanmean(re_data, axis = 0, keepdims = True)

        return (re_data - vmean) / vmean

class Concentration(IndicesBase):
    '''降水集中度（PCI）'''

    def _calc_(self, re_data):
        sq_sum = np.sum(re_data ** 2, axis = 1, keepdims = True)
        sum_sq = np.sum(re_data, axis = 1, keepdims = True) ** 2

        return 100 * sq_sum / sum_sq

    def calculate(self):
        ## 结果在计算轴上折叠为周期数，需按新长度还原
        re_data = self._calc_(self._reshape_and_extend_())

        data_shape = list(self._data_shape)
        data_shape[self._axis] = re_data.shape[0]

        return self._restore_reshape_and_extend_(re_data, data_shape, 0)

class Standardized(IndicesBase):
    '''分布拟合后转为标准正态的指数（SPI/SPEI/SWAP）'''

    def __init__(self, data, axis = None, scale = 1, periodicity = 12,
                 distribution = 'Gamma', fit_method = 'MLE', calibration = None,
                 fit_solver = 'auto'):
        self._distribution = distribution
        self._fit_method = fit_method
        self._calibration = calibration

        ## 分布、准则与求解器的组合在此拦截，非法输入尽早报错
        self._fit_solver = DistributionBase.get(distribution).resolve_solver(fit_method,
            fit_solver)

        super().__init__(data, axis, scale, periodicity)

    def _calc_(self, re_data):
        ## 折叠后某相位不足 2 个有效样本时分布无法拟合，
        ## 结果会整列静默变成 NaN，这里直接拦下
        count = np.count_nonzero(np.isfinite(re_data), axis = 0)
        if count.min() < 2:
            raise error.FieldError('Distribution fitting requires at least 2 valid '
                'samples for each periodicity, ' 'but the current data provide '
                'only %d. Use a longer series, '
                                    'or a smaller periodicity / scale.' % count.min())

        pro = Probabilities(re_data, 0, self._fit_method, self._calibration,
                            self._distribution, self._fit_solver).fit_pro()

        if self._periodicity == 1:
            pro = np.expand_dims(pro, 1)

        return stats.norm.ppf(pro)

class Weighted(Standardized):
    '''按时间衰减权重重建序列后再标准化（SWAP）'''

    def __init__(self, data, a = 0.9, n = 44, **kwargs):
        super().__init__(data, **kwargs)

        ## 加权重建数据(WAP)
        omega = (1 - a) * a ** np.arange(n + 1)/(1 - a ** (n + 1))

        self._data = self.convolve(omega, 'direct', 0)

class WeightedAccumulated(Standardized):
    '''权重累积降水（WAP）的标准化（SPIW）
    WAP = Σ a^n · P_n，n = 0 为当天，权重随回溯天数指数衰减。
    前 n 天凑不满窗口，按缺失处理，不参与分布拟合。
    '''

    def __init__(self, pre, a = 0.95, n = 60, **kwargs):
        super().__init__(pre, **kwargs)

        ## 权重 a^n，序号 0 对应当天；末端补缺失而不是补 0，避免把空窗口当成无降水
        omega = a ** np.arange(n + 1)

        self._data = self.convolve(omega, 'direct', np.nan)

class WaterBalance(Standardized):
    '''水收支（降水减潜在蒸散）的标准化（SPEI）'''

    def __init__(self, pre, pet, axis = None, scale = 1, periodicity = 12,
                 distribution = 'Fisk', fit_method = 'LMOM', calibration = None,
                 fit_solver = 'auto'):

        pre, pet = to_num_arrays_with_same_shape(pre, pet)

        super().__init__(np.subtract(pre, pet, dtype = pre.dtype), axis, scale,
            periodicity, distribution, fit_method, calibration, fit_solver)

class Probabilities:
    '''计算累积分布概率'''

    def __init__(self, data, axis, fit_method = 'MLE', calibration = None,
        distribution = 'Gamma', fit_solver = 'auto'):

        self._data, self._axis = axis_init(data, axis)

        ## 分布类与名称走同一个入口，解析规则只保留一处
        self._distribution = DistributionBase.get(distribution)
        self._fit_method = fit_method
        self._fit_solver = self._distribution.resolve_solver(fit_method, fit_solver)
        self._slice = self._get_calibration_slice_(calibration)

    def fit_pro(self):
        '''拟合参数并计算累积概率'''

        ## 无参数分布直接由数据给出经验概率，不涉及标定区间
        if self._distribution.criteria is None:
            return self._distribution(self._data, self._axis).cdf(self._data)

        pro_of_zero = self._pro_of_zero_()

        ## 参数只用标定区间内的样本估计，概率在全序列上计算
        dist = self._distribution(self._data[self._slice], self._axis)

        pars = dist.fit(self._fit_method, self._fit_solver)

        return dist.cdf(self._data, pars, pro_of_zero)

    def _get_calibration_slice_(self, calibration):
        '''标定区间：list 按闭区间解释，slice 原样使用'''
        if calibration is None:
            return slice(None)

        if isinstance(calibration, slice):
            return calibration

        try:
            calibration = list(calibration)

            if len(calibration) == 2:
                start, stop = calibration
                ## 闭区间：stop 为 -1 时直接取到末尾
                stop = None if stop == -1 else stop + 1
                return slice(start, stop)

            if len(calibration) == 3:
                start, stop, step = calibration
                stop = None if stop == -1 else stop + 1
                return slice(start, stop, step)

        except Exception:
            pass

        raise error.ParameterError(f'Incorrect calibration interval: {calibration}!')

    def _pro_of_zero_(self):
        '''零值比例'''
        zeros = (self._data == 0).sum(axis = self._axis, keepdims = True)

        ## 分母只数有效样本，缺测不是零值，不该把比例摊薄
        counts = np.isfinite(self._data).sum(axis = self._axis, keepdims = True)

        return np.divide(zeros, counts, out = np.full(counts.shape, np.nan),
            where = counts > 0)


class RelativeMoisture:
    '''相对水分指数 (P - PET) / PET'''

    def __init__(self, pre, pet, axis = None, scale = 1):

        pre, pet = to_num_arrays_with_same_shape(pre, pet)

        if scale != 1:
            # 沿计算轴累积，不展平，避免 axis=None 时跨站点累积且输出形状改变
            ax = 0 if axis is None else axis
            pre = DataPreparation(pre, ax).sum_scale(scale)
            pet = DataPreparation(pet, ax).sum_scale(scale)

        self._pre = pre
        self._pet = pet

    def calculate(self):

        pre, pet = self._pre, self._pet

        return np.where(pet > 0, (pre - pet) / np.where(pet > 0, pet, 1), np.nan)

def _window_ratio_(num, den, axis, scale):
    '''窗口内各自累积后相除，分母非正处记缺失'''

    num, den = to_num_arrays_with_same_shape(num, den)

    ## 先累积再相除：窗口比率不能由逐点比值的累积代替
    if scale != 1:
        ax = 0 if axis is None else axis
        num = DataPreparation(num, ax).sum_scale(scale)
        den = DataPreparation(den, ax).sum_scale(scale)

    out = np.full(np.shape(num), np.nan, dtype = np.float64)

    with np.errstate(divide = 'ignore', invalid = 'ignore'):
        np.divide(num, den, out = out, where = den > 0)

    return out

class EvaporativeDemand(Standardized):
    '''蒸发需求干旱指数（EDDI）：蒸发需求的累积标准化'''

    def __init__(self, pet, axis = None, scale = 30, periodicity = 365,
                 distribution = 'Empirical', fit_method = 'MLE', calibration = None,
                 fit_solver = 'auto'):

        super().__init__(pet, axis, scale, periodicity,
                         distribution, fit_method, calibration, fit_solver)

class ReconnaissanceDrought(Standardized):
    '''勘测干旱指数（RDI）：降水与蒸散需求之比 α 的标准化'''

    def __init__(self, pre, pet, axis = None, scale = 1, periodicity = 12,
                 distribution = 'Gamma', fit_method = 'MLE', calibration = None,
                 fit_solver = 'auto'):

        ## α 可以为 0（窗口内无降水），零值点质量由标准化内核处理
        super().__init__(_window_ratio_(pre, pet, axis, scale),
                         axis, 1, periodicity,
                         distribution, fit_method, calibration, fit_solver)

class EvapotranspirationStress(Standardized):
    '''标准化蒸散胁迫比（SESR）：实际蒸散与潜在蒸散之比的标准化'''

    def __init__(self, et, pet, axis = None, scale = 1, periodicity = 12,
                 distribution = 'Empirical', fit_method = 'MLE', calibration = None,
                 fit_solver = 'auto'):

        ## 比值落在 0～1 之间，经验分布比参数分布更稳，Beta 暂不支持
        super().__init__(_window_ratio_(et, pet, axis, scale),
                         axis, 1, periodicity,
                         distribution, fit_method, calibration, fit_solver)
