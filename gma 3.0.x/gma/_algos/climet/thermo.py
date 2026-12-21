# -*- coding: utf-8 -*-
'''Thermodynamic diagnostics: vapor pressure, dew point, relative humidity, wet bulb
temperature, potential temperature and the lifting condensation level.

Private. The public shell ``gma.climet.thermo`` was withdrawn and this module is no
longer reachable through ``gma.climet``; it is kept for internal reuse only.
'''

from . import np, to_numeric_array

## 水汽压常数，FAO-56 的 Tetens 式，单位 kPa、℃
VAPOR_A = 0.6108
VAPOR_B = 17.27
VAPOR_C = 237.3

## 干空气的泊松指数，R / cp，取 0.2854
POISSON = 0.2854


def _all_scalar_(*values):
    '''判断是否全部输入为标量。'''
    res = all(np.ndim(v) == 0 for v in values)
    return res


def _broadcast_(*values):
    '''把全部输入按 numpy 规则广播到同一形状，形状不兼容时报错。'''
    arrays = [to_numeric_array(v) for v in values]
    res = np.broadcast_arrays(*arrays)
    return res


def _saturation_vapor_pressure_(tem):
    '''饱和水汽压（kPa），FAO-56 的 Tetens 式。'''
    is_scalar = _all_scalar_(tem)
    tem = to_numeric_array(tem)

    res = VAPOR_A * np.exp(VAPOR_B * tem / (tem + VAPOR_C))

    if is_scalar:
        res = np.asarray(res).item()

    return res


def _vapor_pressure_(tem, rhu):
    '''实际水汽压（kPa）。'''
    is_scalar = _all_scalar_(tem, rhu)
    tem, rhu = _broadcast_(tem, rhu)

    es = _saturation_vapor_pressure_(tem)
    res = rhu / 100.0 * es

    if is_scalar:
        res = np.asarray(res).item()

    return res


def _dew_point_(tem, rhu):
    '''露点温度（℃），由 Tetens 式反解。'''
    is_scalar = _all_scalar_(tem, rhu)

    ea = _vapor_pressure_(tem, rhu)

    # ea 为 0 时对数发散，静默记 nan 交由调用方判断
    with np.errstate(divide = 'ignore', invalid = 'ignore'):
        ln = np.log(np.asarray(ea) / VAPOR_A)

    res = VAPOR_C * ln / (VAPOR_B - ln)

    if is_scalar:
        res = np.asarray(res).item()

    return res


def _relative_humidity_(tem, dpt):
    '''相对湿度（%），与露点互为逆运算。'''
    is_scalar = _all_scalar_(tem, dpt)
    tem, dpt = _broadcast_(tem, dpt)

    es = _saturation_vapor_pressure_(tem)
    ea = _saturation_vapor_pressure_(dpt)
    res = 100.0 * ea / es

    if is_scalar:
        res = np.asarray(res).item()

    return res


def _wet_bulb_temperature_(tem, rhu, prs = None):
    '''湿球温度（℃），Stull 2011 作初值，再迭代求解 es(Tw) - ea = γ (T - Tw)。'''
    if prs is None:
        prs = 1013.25

    is_scalar = _all_scalar_(tem, rhu)
    tem, rhu, prs = _broadcast_(tem, rhu, prs)

    ea = _vapor_pressure_(tem, rhu) * 10.0

    # Stull 2011 的近似解作初值，误差不超过约 1℃，迭代两三步即收敛
    tw = (tem * np.arctan(0.151977 * np.sqrt(rhu + 8.313659))
          + np.arctan(tem + rhu) - np.arctan(rhu - 1.676331)
          + 0.00391838 * rhu ** 1.5 * np.arctan(0.023101 * rhu) - 4.686035)

    # 牛顿迭代，干湿表常数随湿球温度微调
    for _ in range(6):
        es_h = _saturation_vapor_pressure_(tw + 1.0e-4) * 10.0
        es_l = _saturation_vapor_pressure_(tw - 1.0e-4) * 10.0
        slope = (es_h - es_l) / 2.0e-4

        gamma = 0.00066 * prs * (1.0 + 0.00115 * tw)
        f_val = _saturation_vapor_pressure_(tw) * 10.0 - ea - gamma * (tem - tw)
        f_dev = slope + gamma - 0.00066 * prs * 0.00115 * (tem - tw)

        tw = tw - f_val / f_dev

    if is_scalar:
        tw = np.asarray(tw).item()

    return tw


def _potential_temperature_(tem, prs):
    '''位温（K），Poisson 方程，气压单位 hPa。'''
    is_scalar = _all_scalar_(tem, prs)
    tem, prs = _broadcast_(tem, prs)

    res = (tem + 273.15) * (1000.0 / prs) ** POISSON

    if is_scalar:
        res = np.asarray(res).item()

    return res


def _lifting_condensation_level_(tem, dpt, prs = None):
    '''抬升凝结温度（K）与气压（hPa），Bolton 1980。'''
    if prs is None:
        prs = 1013.25

    is_scalar = _all_scalar_(tem, dpt)
    tem, dpt, prs = _broadcast_(tem, dpt, prs)

    tk, dk = tem + 273.15, dpt + 273.15

    # Bolton 1980 的冷凝温度，入参为绝对温度
    tl = 1.0 / (1.0 / (dk - 56.0) + np.log(tk / dk) / 800.0) + 56.0
    pl = prs * (tl / tk) ** (1.0 / POISSON)

    if is_scalar:
        tl, pl = np.asarray(tl).item(), np.asarray(pl).item()

    res = tl, pl
    return res
