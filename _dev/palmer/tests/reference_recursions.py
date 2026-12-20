# -*- coding: utf-8 -*-
"""
递推的参考实现。

与 gmapalmer.recursion 中的工作实现逐位等价，仅记录状态的方式不同（字典与
嵌套函数），保留下来用于交叉验证。
"""

import numpy as np

from gmapalmer.static import EFFECTIVE_MOISTURE, SPELL_THRESHOLD


def _case(prob, x1, x2, x3):
    """The PMDI value for one month, kept here with the reference recursion."""
    if x3 == 0.0:
        return x2 if abs(x2) > abs(x1) else x1

    if prob <= 0.0 or prob >= 100.0:
        return x3

    fraction = prob / 100.0

    if x3 <= 0.0:
        return (1.0 - fraction) * x3 + fraction * x1

    return (1.0 - fraction) * x3 + fraction * x2


def pdi_recursion_reference(z, factors, n_months=None):
    """
    The ``pdi.f`` spell recursion for one location.

    The state machine lifts its masks from the published NCEI implementation
    statement by statement. It is written for a single location because the
    months are strictly serial; locations are independent and are looped over by
    the caller.

    Parameters
    ----------
    z: array.
        Z series of one location, in chronological order.
    factors: _PdiFactors.
        Validated duration factors.
    n_months: int.
        Number of real months, counted from the first. Padded months past it are
        never entered. Default all.

    Returns
    -------
    tuple of array.
        (pdsi, phdi, pmdi), each of the same length as z.
    """
    z = np.asarray(z, dtype=float).reshape(-1)
    if np.any(np.isinf(z)):
        raise ValueError("The Z series must not contain infinite values.")
    total = z.size
    real = total if n_months is None else int(n_months)
    if not 0 <= real <= total:
        raise ValueError("n_months must lie between 0 and %d." % total)

    n = total
    pdsi = np.full(n, np.nan)
    phdi = np.full(n, np.nan)
    wplm = np.full(n, np.nan)

    ppr = np.zeros(n)
    px1 = np.zeros(n)
    px2 = np.zeros(n)
    px3 = np.zeros(n)
    x = np.zeros(n)

    ## The bookkeeping window a pending spell occupies, grown on demand.
    indexj = []
    indexm = []
    sx = []
    sx1 = []
    sx2 = []
    sx3 = []

    state = {
        "x1": 0.0, "x2": 0.0, "x3": 0.0,
        "v": 0.0, "pro": 0.0, "pv": 0.0, "ze": 0.0, "ud": 0.0, "uw": 0.0,
        "iass": 0, "k8": 0,
    }

    def grow(slot):
        while len(indexj) <= slot:
            indexj.append(0)
            indexm.append(0)
            sx.append(0.0)
            sx1.append(0.0)
            sx2.append(0.0)
            sx3.append(0.0)

    def record(i, j, value):
        k = i * 12 + j
        pdsi[k] = value
        phdi[k] = value if px3[k] == 0 else px3[k]
        wplm[k] = _case(ppr[k], px1[k], px2[k], px3[k])

    def backtrack():
        isave = state["iass"]
        for i in range(state["k8"] - 1, -1, -1):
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
        if state["iass"] == 3:
            for i in range(state["k8"]):
                sx[i] = sx3[i]
        else:
            backtrack()
        for i in range(state["k8"] + 1):
            record(indexj[i], indexm[i], sx[i])

    def assign(k):
        slot = state["k8"]
        grow(slot)
        sx[slot] = x[k]
        if slot == 0:
            record(k // 12, k % 12, x[k])
        else:
            flush()
        state["k8"] = 0

    def select():
        if state["x3"] >= 0:
            return factors.wetm, factors.wetb
        return factors.drym, factors.dryb

    def advance_x(k, factor_m, factor_b, fraction, denominator):
        return fraction * state["x3"] + z[k] / denominator

    def statement_220(k):
        state["v"] = state["pv"]
        state["pro"] = ppr[k]
        state["x1"] = px1[k]
        state["x2"] = px2[k]
        state["x3"] = px3[k]

    def statement_210(k):
        state["pv"] = 0.0
        px1[k] = 0.0
        px2[k] = 0.0
        ppr[k] = 0.0
        m, b = select()
        px3[k] = advance_x(k, m, b, b / (m + b), m + b)
        x[k] = px3[k]
        state["iass"] = 3
        assign(k)
        statement_220(k)

    def statement_190(k):
        q = state["ze"] if state["pro"] == 100.0 else state["ze"] + state["v"]
        ppr_new = (state["pv"] / q) * 100.0
        m, b = select()
        candidate = advance_x(k, m, b, b / (m + b), m + b)
        if ppr_new >= 100.0:
            ppr[k] = 100.0
            px3[k] = 0.0
        else:
            ppr[k] = ppr_new
            px3[k] = candidate
        statement_200(k)

    def statement_180(k):
        state["uw"] = z[k] + EFFECTIVE_MOISTURE
        state["pv"] = state["uw"] + max(state["v"], 0.0)
        if state["pv"] <= 0.0:
            statement_210(k)
            return
        state["ze"] = -factors.dryb * state["x3"] - 0.5 * factors.dry_denominator
        statement_190(k)

    def statement_170(k):
        state["ud"] = z[k] - EFFECTIVE_MOISTURE
        state["pv"] = state["ud"] + min(state["v"], 0.0)
        if state["pv"] >= 0.0:
            statement_210(k)
            return
        state["ze"] = -factors.wetb * state["x3"] + 0.5 * factors.wet_denominator
        statement_190(k)

    def statement_200(k):
        px1_c = factors.wetc * state["x1"] + z[k] / factors.wet_denominator
        px1[k] = px1_c if px1_c > 0.0 else 0.0
        resolved = False
        if px1[k] >= 1.0 and px3[k] == 0.0:
            px3[k] = px1[k]
            x[k] = px1[k]
            px1[k] = 0.0
            state["iass"] = 1
            resolved = True
        else:
            px2_c = factors.dryc * state["x2"] + z[k] / factors.dry_denominator
            px2[k] = px2_c if px2_c < 0.0 else 0.0
            if px2[k] <= -1.0 and px3[k] == 0.0:
                px3[k] = px2[k]
                x[k] = px2[k]
                px2[k] = 0.0
                state["iass"] = 2
                resolved = True
        if not resolved and px3[k] == 0.0:
            if px1[k] == 0.0:
                x[k] = px2[k]
                state["iass"] = 2
                resolved = True
            elif px2[k] == 0.0:
                x[k] = px1[k]
                state["iass"] = 1
                resolved = True
        if resolved:
            assign(k)
        else:
            slot = state["k8"]
            grow(slot)
            sx1[slot] = px1[k]
            sx2[slot] = px2[k]
            sx3[slot] = px3[k]
            x[k] = px3[k]
            state["k8"] = slot + 1
        statement_220(k)

    def advance(k):
        slot = state["k8"]
        grow(slot)
        indexj[slot] = k // 12
        indexm[slot] = k % 12
        state["ze"] = 0.0
        state["ud"] = 0.0
        state["uw"] = 0.0

        ## Both endpoints are exact: a probability clamped to 100 or reset to 0
        ## means a spell is established, and anything between them is abatement.
        established = state["pro"] == 100.0 or state["pro"] == 0.0
        if established:
            x3 = state["x3"]
            if -SPELL_THRESHOLD <= x3 <= SPELL_THRESHOLD:
                state["pv"] = 0.0
                ppr[k] = 0.0
                px3[k] = 0.0
                statement_200(k)
            elif x3 > SPELL_THRESHOLD:
                if z[k] >= EFFECTIVE_MOISTURE:
                    statement_210(k)
                else:
                    statement_170(k)
            elif x3 < -SPELL_THRESHOLD:
                if z[k] <= -EFFECTIVE_MOISTURE:
                    statement_210(k)
                else:
                    statement_180(k)
            else:
                ## A missing severity reaches neither branch above; the
                ## published dispatch falls through to the wet abatement arm.
                statement_170(k)
        else:
            if state["x3"] > 0.0 or np.isnan(state["x3"]):
                statement_170(k)
            else:
                statement_180(k)

    for k in range(real):
        advance(k)

    ## Months still pending when the record ends are flushed from their own
    ## severity, so their PMDI reflects that month rather than the last one.
    for slot in range(state["k8"]):
        record(indexj[slot], indexm[slot], x[indexj[slot] * 12 + indexm[slot]])

    return pdsi, phdi, wplm

def wells_recursion_reference(z, factors):
    """
    The Wells, Goddard and Hayes (2004) spell recursion for one location.

    Parameters
    ----------
    z: array.
        Z series of one location, in chronological order.
    factors: _WellsFactors.
        Validated duration factors.

    Returns
    -------
    tuple of array.
        (pdsi, phdi, pmdi), each of the same length as z.
    """
    z = np.asarray(z, dtype=float).reshape(-1)
    if np.any(np.isinf(z)):
        raise ValueError("The Z series must not contain infinite values.")
    size = z.size
    pdsi = np.full(size, np.nan)
    phdi = np.full(size, np.nan)
    pmdi = np.full(size, np.nan)
    x1_values = np.full(size, np.nan)
    x2_values = np.full(size, np.nan)
    x3_values = np.full(size, np.nan)
    prob_values = np.full(size, np.nan)

    xs = {"x1": 0.0, "x2": 0.0, "x3": 0.0, "v": 0.0, "prob": 0.0}
    tentative = []

    for k, z_value in enumerate(z):
        if np.isnan(z_value):
            continue
        z_value = float(z_value)

        ## The two candidates are clamped to their own sign, so a month can only
        ## ever feed one of them.
        new_x1 = max(0.0, factors.wetc * xs["x1"] + z_value / factors.wet_denominator)
        new_x2 = min(0.0, factors.dryc * xs["x2"] + z_value / factors.dry_denominator)
        t = {"x1": new_x1, "x2": new_x2, "x3": 0.0, "v": 0.0, "prob": 0.0, "selection": 0, "terminated": False}

        ## Continue or abate an established spell.
        if xs["x3"] != 0.0:
            wet_spell = xs["x3"] >= 0.0
            coefficient = factors.wetc if wet_spell else factors.dry_spell_c
            denominator = factors.wet_denominator if wet_spell else factors.dry_denominator
            slope = factors.wetm if wet_spell else factors.drym
            direction = 1.0 if wet_spell else -1.0
            abatement_z = slope * SPELL_THRESHOLD
            abating = xs["prob"] not in (0.0, 100.0)

            if not abating and direction * z_value >= abatement_z:
                t = {
                    "x1": 0.0, "x2": 0.0,
                    "x3": coefficient * xs["x3"] + z_value / denominator,
                    "v": 0.0, "prob": 0.0, "selection": 3, "terminated": False,
                }
            else:
                carry = min(xs["v"], 0.0) if wet_spell else max(xs["v"], 0.0)
                new_v = z_value - direction * abatement_z + carry
                if direction * new_v >= 0.0:
                    t = {
                        "x1": 0.0, "x2": 0.0,
                        "x3": coefficient * xs["x3"] + z_value / denominator,
                        "v": 0.0, "prob": 0.0, "selection": 3, "terminated": False,
                    }
                else:
                    own_intercept = factors.wetb if wet_spell else factors.dryb
                    ze = direction * SPELL_THRESHOLD * (slope + own_intercept) - own_intercept * xs["x3"]
                    q = ze if xs["prob"] >= 100.0 else ze + xs["v"]
                    if q == 0.0 or not np.isfinite(q):
                        raise ValueError("The Wells recursion could not compute an abatement probability.")
                    new_prob = (new_v / q) * 100.0
                    if new_prob >= 100.0:
                        t = {
                            "x1": t["x1"], "x2": t["x2"], "x3": 0.0,
                            "v": new_v, "prob": 100.0, "selection": 0, "terminated": True,
                        }
                    else:
                        t = {
                            "x1": t["x1"], "x2": t["x2"],
                            "x3": coefficient * xs["x3"] + z_value / denominator,
                            "v": new_v, "prob": new_prob, "selection": 0, "terminated": False,
                        }

        ## Establish a new spell, or break the tie between the two candidates.
        if t["x3"] == 0.0:
            if t["x1"] >= SPELL_THRESHOLD:
                t = {
                    "x1": 0.0, "x2": t["x2"], "x3": t["x1"],
                    "v": t["v"] if t["terminated"] else 0.0,
                    "prob": t["prob"] if t["terminated"] else 0.0,
                    "selection": 1, "terminated": t["terminated"],
                }
            elif t["x2"] <= -SPELL_THRESHOLD:
                t = {
                    "x1": t["x1"], "x2": 0.0, "x3": t["x2"],
                    "v": t["v"] if t["terminated"] else 0.0,
                    "prob": t["prob"] if t["terminated"] else 0.0,
                    "selection": 2, "terminated": t["terminated"],
                }
            elif t["x1"] == 0.0:
                t = {"x1": t["x1"], "x2": t["x2"], "x3": 0.0, "v": t["v"], "prob": t["prob"], "selection": 2, "terminated": t["terminated"]}
            elif t["x2"] == 0.0:
                t = {"x1": t["x1"], "x2": t["x2"], "x3": 0.0, "v": t["v"], "prob": t["prob"], "selection": 1, "terminated": t["terminated"]}

        ## Assign or defer this month's value.
        if not t["selection"]:
            pdsi[k] = t["x3"]
            tentative.append((k, t["x1"], t["x2"], t["x3"]))
        else:
            selection = t["selection"]
            if selection == 3:
                for index, value_x1, value_x2, value_x3 in tentative:
                    pdsi[index] = value_x3
                tentative.clear()
            else:
                for index, value_x1, value_x2, value_x3 in reversed(tentative):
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
                tentative.clear()
            if selection == 1:
                pdsi[k] = t["x3"] if t["x3"] != 0.0 else t["x1"]
            elif selection == 2:
                pdsi[k] = t["x3"] if t["x3"] != 0.0 else t["x2"]
            else:
                pdsi[k] = t["x3"]

        xs = {"x1": t["x1"], "x2": t["x2"], "x3": t["x3"], "v": t["v"], "prob": t["prob"]}
        x1_values[k] = t["x1"]
        x2_values[k] = t["x2"]
        x3_values[k] = t["x3"]
        prob_values[k] = t["prob"]

    for k in range(size):
        if np.isnan(pdsi[k]):
            continue
        phdi[k] = pdsi[k] if x3_values[k] == 0.0 else x3_values[k]
        pmdi[k] = _case(prob_values[k], x1_values[k], x2_values[k], x3_values[k])

    return pdsi, phdi, pmdi
