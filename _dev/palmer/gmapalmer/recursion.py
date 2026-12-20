# -*- coding: utf-8 -*-
"""
Palmer 干旱指数的距平递推。

两套递推各留一份：pdi.f 路线的持续权重写作 c = b / (m + b)，Wells 路线写作
c = 1 - m / (m + b)，二者在精确算术下等价、逐位不等，状态机又都在与零的精确
比较处分支，故不合并。二者的差别不止算术：pdi.f 在严重程度达到 1 时确立旱涝
期、在结束概率达到 100 时结束，Wells 在 0.5 处确立，并另带一条账目轨迹回溯。
"""

import math

import numpy as np

from .static import EFFECTIVE_MOISTURE, PALMER_P, PALMER_Q, SPELL_THRESHOLD

class _Factors:
    '''一套持续因子

    两条路线的权重写法不同：pdi.f 用 c = b / (m + b)，Wells 用 c = 1 - m / (m + b)，
    精确算术下等价、逐位不等，故由 wells 开关选其一。Wells 的干季权重还交叉用湿季
    截距，这种不对称是公开流程的定义，不是笔误。
    '''

    __slots__ = ("wetm", "wetb", "drym", "dryb", "wet_denominator", "dry_denominator", "wetc", "dryc", "dry_spell_c")

    def __init__(self, wetm, wetb, drym, dryb, wells = False):
        self.wetm = float(wetm)
        self.wetb = float(wetb)
        self.drym = float(drym)
        self.dryb = float(dryb)

        self.wet_denominator = self.wetm + self.wetb
        self.dry_denominator = self.drym + self.dryb
        cross = self.drym + self.wetb

        for name, value in (
            ("wet", self.wet_denominator),
            ("dry", self.dry_denominator),
        ):
            if not math.isfinite(value) or value <= 0.0:
                raise ValueError(
                    "Invalid %s duration factors: slope and intercept must sum to a positive value." % name
                )

        if wells:
            if not math.isfinite(cross) or cross == 0.0:
                raise ValueError("Invalid duration factors: the dry coefficient denominator must not vanish.")

            self.wetc = 1.0 - self.wetm / self.wet_denominator
            self.dryc = 1.0 - self.drym / cross
            self.dry_spell_c = 1.0 - self.drym / self.dry_denominator

            for name, value in (("wetc", self.wetc), ("dryc", self.dryc), ("dry_spell_c", self.dry_spell_c)):
                if not math.isfinite(value) or abs(value) >= 1.0:
                    raise ValueError("Invalid duration factors: the %s coefficient is not a contraction." % name)
        else:
            self.wetc = self.wetb / self.wet_denominator
            self.dryc = self.dryb / self.dry_denominator
            self.dry_spell_c = self.dryc

            if abs(self.wetc) >= 1.0 or abs(self.dryc) >= 1.0:
                raise ValueError(
                    "Invalid duration factors: the weighting fraction must be smaller than one in magnitude."
                )

def palmer_factors(p = None, q = None):
    '''Palmer（1965）的固定全国持续因子'''
    ## 缺省 p = 0.897、q = 1/3；湿、干两季共用同一组斜率与截距
    p = PALMER_P if p is None else p
    q = PALMER_Q if q is None else q

    m = (1.0 - p) / q
    b = p / q

    return _Factors(m, b, m, b)

def _phdi_of(pdsi, px3):
    '''湿季结束时的严重程度；没有已确立的旱涝期时与 PDSI 同值'''
    x3 = np.asarray(px3, dtype = float)

    return np.where(x3 == 0.0, np.asarray(pdsi, dtype = float), x3)

def _pmdi_of(pdsi, px1, px2, px3, ppr):
    '''即时指数：未确立时取萌生候选量的较大者，确立后按结束进度向反号候选量混合'''
    x1 = np.asarray(px1, dtype = float)
    x2 = np.asarray(px2, dtype = float)
    x3 = np.asarray(px3, dtype = float)
    prob = np.asarray(ppr, dtype = float)

    near_normal = np.where(np.abs(x2) > np.abs(x1), x2, x1)
    fraction = prob / 100.0
    blended = np.where(
        x3 <= 0.0,
        (1.0 - fraction) * x3 + fraction * x1,
        (1.0 - fraction) * x3 + fraction * x2,
    )
    settled = np.where((prob <= 0.0) | (prob >= 100.0), x3, blended)

    return np.where(x3 == 0.0, near_normal, settled)

def pdi_recursion_block(z, factors, n_months = None):
    '''pdi.f 的旱涝期递推，按站点维一次推进'''
    ## z 为（月份，站点）的二维块，逐月对所有站点同时走一遍状态机；分支改由掩码
    ## 合成，账目窗口按（月份，站点）铺开。与 pdi_recursion 逐位一致，站点数上百
    ## 时省下逐站的解释开销，站点少时反而慢，故由调用方按列数选择。
    z = np.asarray(z, dtype = float)

    if z.ndim != 2:
        raise ValueError("The Z block must be two-dimensional.")

    if np.any(np.isinf(z)):
        raise ValueError("The Z series must not contain infinite values.")

    n, cells = z.shape
    real = n if n_months is None else int(n_months)

    if not 0 <= real <= n:
        raise ValueError("n_months must lie between 0 and %d." % n)

    pdsi = np.full((n, cells), np.nan)
    px1 = np.zeros((n, cells))
    px2 = np.zeros((n, cells))
    px3 = np.zeros((n, cells))
    ppr = np.zeros((n, cells))

    indexk = np.zeros((n, cells), dtype = np.int64)
    sx = np.zeros((n, cells))
    sx1 = np.zeros((n, cells))
    sx2 = np.zeros((n, cells))
    sx3 = np.zeros((n, cells))

    cols = np.arange(cells)

    st_x1 = np.zeros(cells)
    st_x2 = np.zeros(cells)
    st_x3 = np.zeros(cells)
    st_v = np.zeros(cells)
    st_pro = np.zeros(cells)
    st_iass = np.zeros(cells, dtype = np.int64)
    st_k8 = np.zeros(cells, dtype = np.int64)

    wetb = factors.wetb
    dryb = factors.dryb
    wet_den = factors.wet_denominator
    dry_den = factors.dry_denominator
    wetc = factors.wetc
    dryc = factors.dryc

    for k in range(real):
        zk = z[k]

        indexk[st_k8, cols] = k

        ## 分派：两端精确的结束概率走月首判定，其余按已有严重程度的符号分湿干两侧
        closed = (st_pro == 100.0) | (st_pro == 0.0)
        near = np.abs(st_x3) <= SPELL_THRESHOLD
        wet_side = st_x3 > SPELL_THRESHOLD
        dry_side = st_x3 < -SPELL_THRESHOLD
        upward = (st_x3 > 0.0) | (st_x3 != st_x3)

        m210 = closed & ((wet_side & (zk >= EFFECTIVE_MOISTURE)) | (dry_side & (zk <= -EFFECTIVE_MOISTURE)))
        m170 = (closed & wet_side & (zk < EFFECTIVE_MOISTURE)) | (~closed & upward)
        m180 = (closed & dry_side & (zk > -EFFECTIVE_MOISTURE)) | (~closed & ~upward)
        m200 = closed & near

        ## 缺失的严重程度落不进左右两侧，公开实现的分派会落到湿季结束分支
        m170 = m170 | (closed & ~near & ~wet_side & ~dry_side)

        pv_170 = zk - EFFECTIVE_MOISTURE + np.minimum(st_v, 0.0)
        pv_180 = zk + EFFECTIVE_MOISTURE + np.maximum(st_v, 0.0)

        ## 170 / 180 的有效水分不为负（正）时，本月直接重萌生旱涝期
        m210 = m210 | (m170 & (pv_170 >= 0.0)) | (m180 & (pv_180 <= 0.0))
        keep_190 = (m170 & (pv_170 < 0.0)) | (m180 & (pv_180 > 0.0))

        ## 200 这一支把有效水分与结束概率一并清零
        pv_now = np.where(m210, 0.0, np.where(m170, pv_170, np.where(m180, pv_180, 0.0)))

        ze = np.where(m170, -wetb * st_x3 + 0.5 * wet_den, -dryb * st_x3 - 0.5 * dry_den)
        q = np.where(st_pro == 100.0, ze, ze + st_v)

        with np.errstate(divide = "ignore", invalid = "ignore"):
            prob_190 = (pv_now / q) * 100.0

        moved_x3 = np.where(st_x3 >= 0.0, wetc * st_x3 + zk / wet_den, dryc * st_x3 + zk / dry_den)
        done_190 = keep_190 & (prob_190 >= 100.0)

        t_prob = np.where(m200 | m210, 0.0, np.where(keep_190, np.where(done_190, 100.0, prob_190), st_pro))
        t_x3 = np.where(
            m200, 0.0,
            np.where(m210, moved_x3, np.where(keep_190, np.where(done_190, 0.0, moved_x3), st_x3)),
        )

        px1_now = np.where(wetc * st_x1 + zk / wet_den > 0.0, wetc * st_x1 + zk / wet_den, 0.0)
        px2_now = np.where(dryc * st_x2 + zk / dry_den < 0.0, dryc * st_x2 + zk / dry_den, 0.0)

        ## 200：两个萌生候选量各自被夹在本符号一侧，达到一即确立，湿侧优先
        active = ~m210
        wet_ok = active & (px1_now >= 1.0) & (t_x3 == 0.0)
        dry_ok = active & (px2_now <= -1.0) & np.where(wet_ok, False, t_x3 == 0.0)

        t_x3 = np.where(wet_ok, px1_now, t_x3)
        t_x3 = np.where(dry_ok, px2_now, t_x3)

        settled = wet_ok | dry_ok
        empty = (t_x3 == 0.0) & active & ~settled
        tie_dry = empty & (px1_now == 0.0)
        tie_wet = empty & (px1_now != 0.0) & (px2_now == 0.0)

        xv = np.where(m210, moved_x3, 0.0)
        xv = np.where(wet_ok | tie_wet, px1_now, xv)
        xv = np.where(dry_ok | tie_dry, px2_now, xv)

        iass = np.where(m210, 3, st_iass)
        iass = np.where(wet_ok | tie_wet, 1, iass)
        iass = np.where(dry_ok | tie_dry, 2, iass)

        resolved = m210 | wet_ok | dry_ok | tie_dry | tie_wet

        ## 湿季确立的月份不再算第二个候选量，其状态留零
        px1[k] = np.where(m210 | wet_ok, 0.0, px1_now)
        px2[k] = np.where(m210 | wet_ok | dry_ok, 0.0, px2_now)
        px3[k] = t_x3
        ppr[k] = t_prob

        pending = ~resolved

        if pending.any():
            pcols = cols[pending]
            pslot = st_k8[pending]

            sx1[pslot, pcols] = px1_now[pending]
            sx2[pslot, pcols] = px2_now[pending]
            sx3[pslot, pcols] = t_x3[pending]

        ## 已确立则落账，并按各站的窗口深度回头补记待定的月份
        if resolved.any():
            rcols = cols[resolved]
            rslot = st_k8[resolved]

            sx[rslot, rcols] = xv[resolved]

            direct = rslot == 0

            if direct.any():
                pdsi[k, rcols[direct]] = xv[resolved][direct]

            deeper = rslot > 0

            if deeper.any():
                dcols = rcols[deeper]
                lvl = rslot[deeper]
                group = iass[resolved][deeper] == 3
                isave = iass[resolved][deeper].copy()

                top = int(lvl.max())

                for i in range(top):
                    act = group & (lvl > i)

                    if act.any():
                        acols = dcols[act]
                        sx[i, acols] = sx3[i, acols]

                for i in range(top - 1, -1, -1):
                    act = (~group) & (lvl > i)

                    if not act.any():
                        continue

                    acols = dcols[act]
                    cur = isave[act]
                    v1 = sx1[i, acols]
                    v2 = sx2[i, acols]

                    to_one = cur == 2
                    isave[act] = np.where(
                        to_one & (v2 == 0.0), 1,
                        np.where((~to_one) & (v1 == 0.0), 2, cur),
                    )
                    sx[i, acols] = np.where(
                        to_one & (v2 != 0.0), v2,
                        np.where((~to_one) & (v1 != 0.0), v1, np.where(to_one, v1, v2)),
                    )

                for i in range(top + 1):
                    act = lvl >= i

                    if act.any():
                        acols = dcols[act]
                        pdsi[indexk[i, acols], acols] = sx[i, acols]

        ## 220：本月取值成为下一月的初始状态
        st_k8 = np.where(resolved, 0, st_k8 + 1)
        st_x1 = px1[k]
        st_x2 = px2[k]
        st_x3 = t_x3
        st_pro = t_prob
        st_v = pv_now
        st_iass = iass

    ## 记录结束仍处在待定状态的月份，从各自的严重程度补记
    left = int(st_k8.max()) if cells else 0

    for slot in range(left):
        act = st_k8 > slot

        if act.any():
            acols = cols[act]
            pdsi[indexk[slot, acols], acols] = sx3[slot, acols]

    return pdsi, _phdi_of(pdsi, px3), _pmdi_of(pdsi, px1, px2, px3, ppr)

def pdi_recursion(z, factors, n_months = None):
    '''pdi.f 的旱涝期递推（单站）'''
    ## z 按时间排列，factors 为 _Factors，n_months 为真实月数，
    ## 其后的补足月不参与递推；返回 (pdsi, phdi, pmdi)。
    ## 状态机逐句对应 NCEI 的公开实现陈述，语句编号保留在注释里，便于逐句核对。
    z = np.asarray(z, dtype = float).reshape(-1)

    if np.any(np.isinf(z)):
        raise ValueError("The Z series must not contain infinite values.")

    total = z.size
    real = total if n_months is None else int(n_months)

    if not 0 <= real <= total:
        raise ValueError("n_months must lie between 0 and %d." % total)

    n = total

    ## 状态与账目都用 Python 标量与 list：逐月对 numpy 数组取标量的代价约为纯
    ## Python 的三倍，而这里每月要读写十几次。pdsi 等在出口再转回数组。
    pdsi = [np.nan] * n

    ppr = [0.0] * n
    px1 = [0.0] * n
    px2 = [0.0] * n
    px3 = [0.0] * n

    zl = z.tolist()

    ## 待定旱涝期占用的账目窗口，预分配到全长，省去逐月扩容
    indexk = [0] * n
    sx = [0.0] * n
    sx1 = [0.0] * n
    sx2 = [0.0] * n
    sx3 = [0.0] * n

    wetb = factors.wetb
    dryb = factors.dryb
    wet_den = factors.wet_denominator
    dry_den = factors.dry_denominator
    wetc = factors.wetc
    dryc = factors.dryc

    stage_x1 = 0.0
    stage_x2 = 0.0
    stage_x3 = 0.0
    stage_v = 0.0
    stage_pro = 0.0
    stage_pv = 0.0
    stage_iass = 0
    stage_k8 = 0
    xv = 0.0

    def backtrack(isave):
        for i in range(stage_k8 - 1, -1, -1):
            if isave == 2:
                if sx2[i] == 0:
                    isave = 1
                    sx[i] = sx1[i]
                else:
                    sx[i] = sx2[i]
            else:
                if sx1[i] == 0:
                    isave = 2
                    sx[i] = sx2[i]
                else:
                    sx[i] = sx1[i]

    def flush():
        if stage_iass == 3:
            for i in range(stage_k8):
                sx[i] = sx3[i]
        else:
            backtrack(stage_iass)

        for i in range(stage_k8 + 1):
            pdsi[indexk[i]] = sx[i]

    for k in range(real):
        slot = stage_k8
        indexk[slot] = k

        zk = zl[k]

        ## 两端都是精确值：概率被夹到 100 或被重置为 0 表示旱涝期已确立，中间值为结束过程
        if stage_pro == 100.0 or stage_pro == 0.0:
            x3 = stage_x3

            if -SPELL_THRESHOLD <= x3 <= SPELL_THRESHOLD:
                stage_pv = 0.0
                ppr[k] = 0.0
                px3[k] = 0.0
                branch = 200
            elif x3 > SPELL_THRESHOLD:
                branch = 210 if zk >= EFFECTIVE_MOISTURE else 170
            elif x3 < -SPELL_THRESHOLD:
                branch = 210 if zk <= -EFFECTIVE_MOISTURE else 180
            else:
                ## 缺失的严重程度落不进上面任一分支，公开实现的分派会落到湿季结束分支
                branch = 170
        elif stage_x3 > 0.0 or stage_x3 != stage_x3:
            branch = 170
        else:
            branch = 180

        ## 170 / 180：结束过程，算本月的有效水分与结束项
        if branch == 170:
            stage_pv = zk - EFFECTIVE_MOISTURE + min(stage_v, 0.0)

            if stage_pv >= 0.0:
                branch = 210
            else:
                ze = -wetb * stage_x3 + 0.5 * wet_den
                branch = 190
        elif branch == 180:
            stage_pv = zk + EFFECTIVE_MOISTURE + max(stage_v, 0.0)

            if stage_pv <= 0.0:
                branch = 210
            else:
                ze = -dryb * stage_x3 - 0.5 * dry_den
                branch = 190

        if branch == 210:
            ## 210：本月无有效水分，重新萌生旱涝期
            stage_pv = 0.0
            px1[k] = 0.0
            px2[k] = 0.0
            ppr[k] = 0.0

            this_x3 = wetc * stage_x3 + zk / wet_den if stage_x3 >= 0 else dryc * stage_x3 + zk / dry_den
            px3[k] = this_x3
            xv = this_x3

            stage_iass = 3
            resolved = True
        else:
            if branch == 190:
                ## 190：结束概率达到 100 时把严重程度清零，旱涝期到此为止
                q = ze if stage_pro == 100.0 else ze + stage_v
                ppr_new = (stage_pv / q) * 100.0

                if ppr_new >= 100.0:
                    ppr[k] = 100.0
                    px3[k] = 0.0
                else:
                    ppr[k] = ppr_new
                    px3[k] = wetc * stage_x3 + zk / wet_den if stage_x3 >= 0 else dryc * stage_x3 + zk / dry_den

            ## 200：两个萌生候选量各自被夹在本符号一侧，达到一即确立旱涝期
            px1_c = wetc * stage_x1 + zk / wet_den
            px1[k] = px1_c if px1_c > 0.0 else 0.0
            resolved = False

            if px1[k] >= 1.0 and px3[k] == 0.0:
                px3[k] = px1[k]
                xv = px1[k]
                px1[k] = 0.0
                stage_iass = 1
                resolved = True
            else:
                px2_c = dryc * stage_x2 + zk / dry_den
                px2[k] = px2_c if px2_c < 0.0 else 0.0

                if px2[k] <= -1.0 and px3[k] == 0.0:
                    px3[k] = px2[k]
                    xv = px2[k]
                    px2[k] = 0.0
                    stage_iass = 2
                    resolved = True

            if not resolved and px3[k] == 0.0:
                if px1[k] == 0.0:
                    xv = px2[k]
                    stage_iass = 2
                    resolved = True
                elif px2[k] == 0.0:
                    xv = px1[k]
                    stage_iass = 1
                    resolved = True

        ## 已确立则落账并回头补记待定的月份，否则把本月挂进账目窗口
        if resolved:
            sx[slot] = xv

            if slot:
                flush()
            else:
                pdsi[k] = xv

            stage_k8 = 0
        else:
            sx1[slot] = px1[k]
            sx2[slot] = px2[k]
            sx3[slot] = px3[k]
            stage_k8 = slot + 1

        ## 220：本月取值成为下一月的初始状态
        stage_v = stage_pv
        stage_pro = ppr[k]
        stage_x1 = px1[k]
        stage_x2 = px2[k]
        stage_x3 = px3[k]

    ## 记录结束仍处在待定状态的月份，从各自的严重程度补记，使其 PMDI 反映当月而非最后一月
    for slot in range(stage_k8):
        pdsi[indexk[slot]] = sx3[slot]

    return np.array(pdsi), _phdi_of(pdsi, px3), _pmdi_of(pdsi, px1, px2, px3, ppr)

def _spread(factors, cells):
    '''把一套或逐站的一套持续因子铺成按站的数组'''
    if isinstance(factors, _Factors):
        factors = [factors] * cells

    if len(factors) != cells:
        raise ValueError("The duration factors must cover every location.")

    names = {
        "wetc": "wetc", "wetm": "wetm", "wetb": "wetb", "wet_den": "wet_denominator",
        "dryc": "dryc", "drym": "drym", "dryb": "dryb", "dry_den": "dry_denominator",
        "dry_spell_c": "dry_spell_c",
    }

    return {key: np.array([getattr(item, source) for item in factors], dtype = float) for key, source in names.items()}

def wells_recursion_block(z, factors, trace = True):
    '''Wells, Goddard 与 Hayes（2004）的旱涝期递推，按站点维一次推进

    factors 可以是一套 _Factors（各站共用），也可以是逐站的一串，自校准的每站
    持续因子不同，正是靠这一点整块推进。
    '''
    ## z 为（月份，站点）的二维块，逐月对所有站点同时走一遍状态机，分支改由掩码
    ## 合成，待定月份的账目按（月份，站点）铺开。与 wells_recursion 逐位一致。
    z = np.asarray(z, dtype = float)

    if z.ndim != 2:
        raise ValueError("The Z block must be two-dimensional.")

    if np.any(np.isinf(z)):
        raise ValueError("The Z series must not contain infinite values.")

    n, cells = z.shape
    p = _spread(factors, cells)

    wetc = p["wetc"]
    wet_den = p["wet_den"]
    wetb = p["wetb"]
    wetm = p["wetm"]
    dryc = p["dryc"]
    dry_den = p["dry_den"]
    dryb = p["dryb"]
    drym = p["drym"]
    dry_spell_c = p["dry_spell_c"]

    pdsi = np.full((n, cells), np.nan)

    if trace:
        x1_values = np.full((n, cells), np.nan)
        x2_values = np.full((n, cells), np.nan)
        x3_values = np.full((n, cells), np.nan)
        prob_values = np.full((n, cells), np.nan)

    px1 = np.zeros((n, cells))
    px2 = np.zeros((n, cells))
    px3 = np.zeros((n, cells))
    indexk = np.zeros((n, cells), dtype = np.int64)

    cols = np.arange(cells)

    x1 = np.zeros(cells)
    x2 = np.zeros(cells)
    x3 = np.zeros(cells)
    v = np.zeros(cells)
    prob = np.zeros(cells)
    lvl = np.zeros(cells, dtype = np.int64)

    for k in range(n):
        zk = z[k]
        valid = zk == zk

        ## 缺测月不进场：该站的状态与账目都停在原处
        indexk[lvl[valid], cols[valid]] = k

        ## 两个候选量各自被夹在本符号一侧，因此一个月只能喂养其中一个
        wet_candidate = wetc * x1 + zk / wet_den
        new_x1 = np.where(wet_candidate > 0.0, wet_candidate, 0.0)
        dry_candidate = dryc * x2 + zk / dry_den
        new_x2 = np.where(dry_candidate < 0.0, dry_candidate, 0.0)

        t_x1 = new_x1
        t_x2 = new_x2
        t_x3 = np.zeros(cells)
        t_v = np.zeros(cells)
        t_prob = np.zeros(cells)
        selection = np.zeros(cells, dtype = np.int64)

        ## 延续或结束一个已确立的旱涝期
        spell = x3 != 0.0
        wet_spell = x3 >= 0.0

        coefficient = np.where(wet_spell, wetc, dry_spell_c)
        denominator = np.where(wet_spell, wet_den, dry_den)
        slope = np.where(wet_spell, wetm, drym)
        direction = np.where(wet_spell, 1.0, -1.0)
        abatement_z = slope * SPELL_THRESHOLD
        own_intercept = np.where(wet_spell, wetb, dryb)

        abating = (prob != 0.0) & (prob != 100.0)
        continued = coefficient * x3 + zk / denominator

        ## 湿季只带负的账目、干季只带正的账目
        carry = np.where(wet_spell, np.minimum(v, 0.0), np.maximum(v, 0.0))
        new_v = zk - direction * abatement_z + carry

        renew = spell & ((~abating & (direction * zk >= abatement_z)) | (direction * new_v >= 0.0))
        abate = spell & ~renew

        ze = direction * SPELL_THRESHOLD * (slope + own_intercept) - own_intercept * x3
        q = np.where(prob >= 100.0, ze, ze + v)

        if np.any(abate & ((q == 0.0) | ~np.isfinite(q))):
            raise ValueError("The Wells recursion could not compute an abatement probability.")

        with np.errstate(divide = "ignore", invalid = "ignore"):
            new_prob = (new_v / q) * 100.0

        done = abate & (new_prob >= 100.0)

        t_x1 = np.where(renew, 0.0, t_x1)
        t_x2 = np.where(renew, 0.0, t_x2)
        t_x3 = np.where(renew, continued, np.where(abate & ~done, continued, 0.0))
        t_v = np.where(abate, new_v, 0.0)
        t_prob = np.where(abate, np.where(done, 100.0, new_prob), 0.0)
        selection = np.where(renew, 3, 0)

        ## 确立新的旱涝期，或在两个候选量之间打破平局
        open_new = t_x3 == 0.0
        wet_new = open_new & (t_x1 >= SPELL_THRESHOLD)
        dry_new = open_new & ~wet_new & (t_x2 <= -SPELL_THRESHOLD)
        tie_dry = open_new & ~wet_new & ~dry_new & (t_x1 == 0.0)
        tie_wet = open_new & ~wet_new & ~dry_new & ~tie_dry & (t_x2 == 0.0)

        t_x3 = np.where(wet_new, t_x1, t_x3)
        t_x1 = np.where(wet_new, 0.0, t_x1)
        t_x3 = np.where(dry_new, t_x2, t_x3)
        t_x2 = np.where(dry_new, 0.0, t_x2)

        selection = np.where(
            wet_new, 1,
            np.where(dry_new, 2, np.where(tie_dry, 2, np.where(tie_wet, 1, selection))),
        )

        ## 刚确立的期不带账目，结束中的期保留账目
        settle = (wet_new | dry_new) & ~done
        t_v = np.where(settle, 0.0, t_v)
        t_prob = np.where(settle, 0.0, t_prob)

        ## 赋值或推迟本月的取值
        hold = valid & (selection == 0)

        if hold.any():
            hslot = lvl[hold]
            hcols = cols[hold]

            px1[hslot, hcols] = t_x1[hold]
            px2[hslot, hcols] = t_x2[hold]
            px3[hslot, hcols] = t_x3[hold]

        release = valid & ~hold

        if release.any():
            rcols = cols[release]
            rlvl = lvl[release]
            rsel = selection[release]

            ## 结束项确立时，待定的月份一律取各自的严重程度
            group = rsel == 3

            if group.any():
                gcols = rcols[group]
                glvl = rlvl[group]

                for i in range(int(glvl.max())):
                    act = glvl > i

                    if act.any():
                        ac = gcols[act]
                        pdsi[indexk[i, ac], ac] = px3[i, ac]

            ## 由近及远回溯，平局在回溯中于两个候选量之间交替
            back = (rsel == 1) | (rsel == 2)

            if back.any():
                bcols = rcols[back]
                blvl = rlvl[back]
                cur = rsel[back].copy()

                for i in range(int(blvl.max()) - 1, -1, -1):
                    act = blvl > i

                    if not act.any():
                        continue

                    ac = bcols[act]
                    state = cur[act]
                    v1 = px1[i, ac]
                    v2 = px2[i, ac]

                    to_one = state == 2
                    pdsi[indexk[i, ac], ac] = np.where(
                        to_one, np.where(v2 == 0.0, v1, v2), np.where(v1 == 0.0, v2, v1),
                    )
                    cur[act] = np.where(
                        to_one & (v2 == 0.0), 1, np.where((~to_one) & (v1 == 0.0), 2, state),
                    )

                selection[bcols] = cur

        ## 当月的取值：确立在候选量上时为该量，否则为严重程度
        month = np.where(
            selection == 1, np.where(t_x3 != 0.0, t_x3, t_x1),
            np.where(selection == 2, np.where(t_x3 != 0.0, t_x3, t_x2), t_x3),
        )

        pdsi[k] = np.where(valid, month, np.nan)

        if trace:
            x1_values[k] = np.where(valid, t_x1, np.nan)
            x2_values[k] = np.where(valid, t_x2, np.nan)
            x3_values[k] = np.where(valid, t_x3, np.nan)
            prob_values[k] = np.where(valid, t_prob, np.nan)

        x1 = np.where(valid, t_x1, x1)
        x2 = np.where(valid, t_x2, x2)
        x3 = np.where(valid, t_x3, x3)
        v = np.where(valid, t_v, v)
        prob = np.where(valid, t_prob, prob)
        lvl = np.where(release, 0, np.where(hold, lvl + 1, lvl))

    if not trace:
        return pdsi, None, None

    return pdsi, _phdi_of(pdsi, x3_values), _pmdi_of(pdsi, x1_values, x2_values, x3_values, prob_values)

def wells_recursion(z, factors, trace = True):
    '''Wells, Goddard 与 Hayes（2004）的旱涝期递推（单站）

    trace 为假时只出 PDSI，不记逐月的候选量与结束概率；自校准的重标只用 PDSI，
    省下每月四次写入。
    '''
    ## z 按时间排列，factors 为 _Factors（wells 开关）；返回 (pdsi, phdi, pmdi)。
    z = np.asarray(z, dtype = float).reshape(-1)

    if np.any(np.isinf(z)):
        raise ValueError("The Z series must not contain infinite values.")

    size = z.size

    ## 逐月读写的量都用 Python 标量与 list，出口再转回数组
    zl = z.tolist()

    pdsi = [np.nan] * size

    if trace:
        x1_values = [np.nan] * size
        x2_values = [np.nan] * size
        x3_values = [np.nan] * size
        prob_values = [np.nan] * size

    wetc = factors.wetc
    wetm = factors.wetm
    wetb = factors.wetb
    wet_den = factors.wet_denominator
    dryc = factors.dryc
    drym = factors.drym
    dryb = factors.dryb
    dry_den = factors.dry_denominator
    dry_spell_c = factors.dry_spell_c

    x1 = 0.0
    x2 = 0.0
    x3 = 0.0
    v = 0.0
    prob = 0.0

    pending = []

    for k in range(size):
        z_value = zl[k]

        if z_value != z_value:
            continue

        ## 两个候选量各自被夹在本符号一侧，因此一个月只能喂养其中一个
        wet_candidate = wetc * x1 + z_value / wet_den
        new_x1 = wet_candidate if wet_candidate > 0.0 else 0.0
        dry_candidate = dryc * x2 + z_value / dry_den
        new_x2 = dry_candidate if dry_candidate < 0.0 else 0.0

        t_x1 = new_x1
        t_x2 = new_x2
        t_x3 = 0.0
        t_v = 0.0
        t_prob = 0.0
        selection = 0
        terminated = False

        ## 延续或结束一个已确立的旱涝期
        if x3 != 0.0:
            wet_spell = x3 >= 0.0

            if wet_spell:
                coefficient = wetc
                denominator = wet_den
                slope = wetm
                direction = 1.0
                abatement_z = wetm * SPELL_THRESHOLD
            else:
                coefficient = dry_spell_c
                denominator = dry_den
                slope = drym
                direction = -1.0
                abatement_z = drym * SPELL_THRESHOLD

            abating = prob != 0.0 and prob != 100.0
            continued = coefficient * x3 + z_value / denominator

            if not abating and direction * z_value >= abatement_z:
                t_x1 = 0.0
                t_x2 = 0.0
                t_x3 = continued
                selection = 3
            else:
                ## 湿季只带负的账目、干季只带正的账目
                carry = (v if v < 0.0 else 0.0) if wet_spell else (v if v > 0.0 else 0.0)
                new_v = z_value - direction * abatement_z + carry

                if direction * new_v >= 0.0:
                    t_x1 = 0.0
                    t_x2 = 0.0
                    t_x3 = continued
                    selection = 3
                else:
                    own_intercept = wetb if wet_spell else dryb
                    ze = direction * SPELL_THRESHOLD * (slope + own_intercept) - own_intercept * x3
                    q = ze if prob >= 100.0 else ze + v

                    if q == 0.0 or not math.isfinite(q):
                        raise ValueError("The Wells recursion could not compute an abatement probability.")

                    new_prob = (new_v / q) * 100.0
                    t_v = new_v

                    if new_prob >= 100.0:
                        t_prob = 100.0
                        terminated = True
                    else:
                        t_x3 = continued
                        t_prob = new_prob

        ## 确立新的旱涝期，或在两个候选量之间打破平局
        if t_x3 == 0.0:
            if t_x1 >= SPELL_THRESHOLD:
                t_x3 = t_x1
                t_x1 = 0.0
                selection = 1

                if not terminated:
                    t_v = 0.0
                    t_prob = 0.0
            elif t_x2 <= -SPELL_THRESHOLD:
                t_x3 = t_x2
                t_x2 = 0.0
                selection = 2

                if not terminated:
                    t_v = 0.0
                    t_prob = 0.0
            elif t_x1 == 0.0:
                selection = 2
            elif t_x2 == 0.0:
                selection = 1

        ## 赋值或推迟本月的取值
        if not selection:
            pdsi[k] = t_x3
            pending.append((k, t_x1, t_x2, t_x3))
        else:
            if selection == 3:
                for index, _, _, value_x3 in pending:
                    pdsi[index] = value_x3
            else:
                ## 由近及远回溯待定的月份，平局在回溯中于两个候选量之间交替
                for index, value_x1, value_x2, value_x3 in reversed(pending):
                    if selection == 2:
                        if value_x2 == 0.0:
                            selection = 1
                            pdsi[index] = value_x1
                        else:
                            pdsi[index] = value_x2
                    else:
                        if value_x1 == 0.0:
                            selection = 2
                            pdsi[index] = value_x2
                        else:
                            pdsi[index] = value_x1

            del pending[:]

            if selection == 1:
                pdsi[k] = t_x3 if t_x3 != 0.0 else t_x1
            elif selection == 2:
                pdsi[k] = t_x3 if t_x3 != 0.0 else t_x2
            else:
                pdsi[k] = t_x3

        x1 = t_x1
        x2 = t_x2
        x3 = t_x3
        v = t_v
        prob = t_prob

        if trace:
            x1_values[k] = t_x1
            x2_values[k] = t_x2
            x3_values[k] = t_x3
            prob_values[k] = t_prob

    ## 收尾按整列算：即时指数在不同状态下取不同公式，用掩码表达同一组分支
    pdsi_array = np.array(pdsi)

    if not trace:
        return pdsi_array, None, None

    return pdsi_array, _phdi_of(pdsi_array, x3_values), _pmdi_of(pdsi_array, x1_values, x2_values, x3_values, prob_values)

