# -*- coding: utf-8 -*-
'''Palmer 干旱指数的旱涝期状态递推，pdi.f 与 Wells 两条路线各自保留。'''

import math

from .. import np, error

from .static import EFFECTIVE_MOISTURE, PALMER_P, PALMER_Q, SPELL_THRESHOLD

class _Factors:
    '''一套持续因子，权重写法由 wells 开关在 pdi.f 与 Wells 两种等价形式间选择。'''

    __slots__ = ("wetm", "wetb", "drym", "dryb", "wet_denominator", "dry_denominator",
        "wetc", "dryc", "dry_spell_c")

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
                raise error.ParameterError("Invalid %s duration factors: slope and "
                    "intercept must sum to a positive value." % name)

        if wells:
            if not math.isfinite(cross) or cross == 0.0:
                raise error.ParameterError(
                    "Invalid duration factors: the dry coefficient "
                    "denominator must not vanish.")

            self.wetc = 1.0 - self.wetm / self.wet_denominator
            self.dryc = 1.0 - self.drym / cross
            self.dry_spell_c = 1.0 - self.drym / self.dry_denominator

            for name, value in (("wetc", self.wetc), ("dryc", self.dryc),
                ("dry_spell_c", self.dry_spell_c)):
                if not math.isfinite(value) or abs(value) >= 1.0:
                    raise error.ParameterError("Invalid duration factors: the %s "
                        "coefficient is not a contraction." % name)
        else:
            self.wetc = self.wetb / self.wet_denominator
            self.dryc = self.dryb / self.dry_denominator
            self.dry_spell_c = self.dryc

            if abs(self.wetc) >= 1.0 or abs(self.dryc) >= 1.0:
                raise error.ParameterError("Invalid duration factors: the weighting "
                    "fraction must be smaller than " "one in magnitude.")

def palmer_factors(p = None, q = None):
    '''Palmer（1965）的固定全国持续因子'''
    ## 缺省 p = 0.897、q = 1/3；湿、干两季共用同一组斜率与截距
    p = PALMER_P if p is None else p
    q = PALMER_Q if q is None else q

    m = (1.0 - p) / q
    b = p / q

    return _Factors(m, b, m, b)

def _phdi_of_(pdsi, px3):
    '''湿季结束时的严重程度；没有已确立的旱涝期时与 PDSI 同值'''
    x3 = np.asarray(px3, dtype = float)

    return np.where(x3 == 0.0, np.asarray(pdsi, dtype = float), x3)

def _pmdi_of_(pdsi, px1, px2, px3, ppr):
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

def pdi_recursion_block(z, factors):
    '''pdi.f 的旱涝期递推，按站点维一次推进'''
    ## z 为（月份，站点）的二维块，逐月对所有站点同时走一遍状态机；分支改由掩码
    ## 合成，账目窗口按（月份，站点）铺开。调用方须保证序列完整：递推把状态逐月
    ## 传下去，缺测会让状态永久停在无效处，无法事后补救。
    z = np.asarray(z, dtype = float)

    if z.ndim != 2:
        raise error.ParameterError("The Z block must be two-dimensional.")

    if np.any(np.isinf(z)):
        raise error.FieldError("The Z series must not contain infinite values.")

    if np.any(~np.isfinite(z)):
        raise error.FieldError("The Z series must not contain missing values.")

    n, cells = z.shape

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

    for k in range(n):
        zk = z[k]

        indexk[st_k8, cols] = k

        ## 分派：两端精确的结束概率走月首判定，其余按已有严重程度的符号分湿干两侧
        closed = (st_pro == 100.0) | (st_pro == 0.0)
        near = np.abs(st_x3) <= SPELL_THRESHOLD
        wet_side = st_x3 > SPELL_THRESHOLD
        dry_side = st_x3 < -SPELL_THRESHOLD
        upward = (st_x3 > 0.0) | (st_x3 != st_x3)

        m210 = closed & ((wet_side & (zk >= EFFECTIVE_MOISTURE)) |
            (dry_side & (zk <= -EFFECTIVE_MOISTURE)))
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
        pv_now = np.where(m210, 0.0,
            np.where(m170, pv_170, np.where(m180, pv_180, 0.0)))

        ze = np.where(m170, -wetb * st_x3 + 0.5 * wet_den,
            -dryb * st_x3 - 0.5 * dry_den)
        q = np.where(st_pro == 100.0, ze, ze + st_v)

        with np.errstate(divide = "ignore", invalid = "ignore"):
            prob_190 = (pv_now / q) * 100.0

        moved_x3 = np.where(st_x3 >= 0.0, wetc * st_x3 + zk / wet_den,
            dryc * st_x3 + zk / dry_den)
        done_190 = keep_190 & (prob_190 >= 100.0)

        t_prob = np.where(m200 | m210, 0.0,
            np.where(keep_190, np.where(done_190, 100.0, prob_190), st_pro))
        t_x3 = np.where(
            m200, 0.0,
            np.where(m210, moved_x3,
                     np.where(keep_190, np.where(done_190, 0.0, moved_x3), st_x3)),
        )

        px1_now = np.where(wetc * st_x1 + zk / wet_den > 0.0,
            wetc * st_x1 + zk / wet_den, 0.0)
        px2_now = np.where(dryc * st_x2 + zk / dry_den < 0.0,
            dryc * st_x2 + zk / dry_den, 0.0)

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

    return pdsi, _phdi_of_(pdsi, px3), _pmdi_of_(pdsi, px1, px2, px3, ppr)


def _spread_(factors, cells):
    '''把一套或逐站的一套持续因子铺成按站的数组'''
    if isinstance(factors, _Factors):
        factors = [factors] * cells

    if len(factors) != cells:
        raise error.ParameterError("The duration factors must cover every location.")

    names = {
        "wetc": "wetc", "wetm": "wetm", "wetb": "wetb", "wet_den": "wet_denominator",
        "dryc": "dryc", "drym": "drym", "dryb": "dryb", "dry_den": "dry_denominator",
        "dry_spell_c": "dry_spell_c",
    }

    return {
        key: np.array([getattr(item, source) for item in factors],
        dtype = float) for key, source in names.items()}

def wells_recursion_block(z, factors, trace = True):
    '''Wells, Goddard 与 Hayes（2004）的旱涝期递推，按站点维一次推进
    factors 可以是一套 _Factors（各站共用），也可以是逐站的一串，自校准的每站
    持续因子不同，正是靠这一点整块推进。
    '''
    ## z 为（月份，站点）的二维块，逐月对所有站点同时走一遍状态机，分支改由掩码
    ## 合成，待定月份的账目按（月份，站点）铺开。调用方须保证序列完整。
    z = np.asarray(z, dtype = float)

    if z.ndim != 2:
        raise error.ParameterError("The Z block must be two-dimensional.")

    if np.any(np.isinf(z)):
        raise error.FieldError("The Z series must not contain infinite values.")

    if np.any(~np.isfinite(z)):
        raise error.FieldError("The Z series must not contain missing values.")

    n, cells = z.shape
    p = _spread_(factors, cells)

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

        renew = spell & ((~abating & (direction * zk >= abatement_z)) |
            (direction * new_v >= 0.0))
        abate = spell & ~renew

        ze = direction * SPELL_THRESHOLD * (slope + own_intercept) - own_intercept * x3
        q = np.where(prob >= 100.0, ze, ze + v)

        if np.any(abate & ((q == 0.0) | ~np.isfinite(q))):
            raise error.FieldError("The Wells recursion could not compute an "
                "abatement probability.")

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
                        to_one, np.where(v2 == 0.0, v1, v2), np.where(v1 == 0.0, v2,
                                                                      v1),
                    )
                    cur[act] = np.where(
                        to_one & (v2 == 0.0), 1, np.where((~to_one) & (v1 == 0.0), 2,
                                                          state),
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

    return pdsi, _phdi_of_(pdsi, x3_values), _pmdi_of_(pdsi, x1_values, x2_values,
        x3_values, prob_values)

