# -*- coding: utf-8 -*-
"""
空间插值！
"""
from . import (np, error, env, spatial, variogram)

DEFAULT_PARAMETERS = {'Linear': ['Slope', 'Nugget'],
                     'Power': ['Scale', 'Exponent', 'Nugget'],
                     'Gaussian': ['PSill', 'Range', 'Nugget'],
                     'Spherical': ['PSill', 'Range', 'Nugget'],
                     'Exponential': ['PSill', 'Range', 'Nugget'],
                     'HoleEffect': ['PSill', 'Range', 'Nugget']}

def adjust_anisotropy(points, center, scale, angle):
    """调整数据坐标以考虑各向异性。"""
    angle = np.radians(angle)

    stretch = np.array([[1.0, 0.0], 
                        [0.0, scale]])
    rot_tot = np.array([[np.cos(-angle), -np.sin(-angle)],
                        [np.sin(-angle), np.cos(-angle)]])

    return np.dot(stretch, np.dot(rot_tot, (points - center).T)).T + center

def init_variogram_parameters(model, parameters):
    """校验半变异函数模型及其参数。

    parameters 为 None 时按最小二乘自动拟合；否则必须是与模型键集合完全一致的 dict。
    返回 (模型名, 模型函数, 按模型顺序排列的参数元组)。
    """

    par_names = DEFAULT_PARAMETERS.get(model)
    if par_names is None:
        raise error.SpmisError(f"Variogram model '{model}' is undefined. "
                               f"Please select one from {list(DEFAULT_PARAMETERS)}.")

    if parameters is None:
        return model, getattr(variogram, model), None

    if not isinstance(parameters, dict) or set(parameters) != set(par_names):
        raise error.ParameterError(f"Variogram model '{model}' takes exactly a dict "
                                   f"of {par_names}, got {parameters!r}.")

    return model, getattr(variogram, model), tuple(parameters[n] for n in par_names)

def _bin_pairs_(d, g, n_lags):
    """按距离等宽分箱，返回各箱的 lag 与半变异值。

    分块限制下标数组的峰值内存，不影响结果。
    """
    d_max = np.max(d)
    d_min = np.min(d)
    bins = d_min + (d_max - d_min) / n_lags * np.arange(n_lags)
    bins = np.append(bins, d_max + 0.001)

    counts = np.zeros(n_lags + 1)
    sum_d = np.zeros(n_lags + 1)
    sum_g = np.zeros(n_lags + 1)
    chunk = env.Interp.get('krige.bin_chunk', 1 << 20)
    for s in range(0, d.size, chunk):
        idx = np.searchsorted(bins, d[s:s + chunk], side = 'right') - 1
        counts += np.bincount(idx, minlength = n_lags + 1)
        sum_d += np.bincount(idx, weights = d[s:s + chunk], minlength = n_lags + 1)
        sum_g += np.bincount(idx, weights = g[s:s + chunk], minlength = n_lags + 1)

    with np.errstate(invalid = 'ignore', divide = 'ignore'):
        lags = sum_d[:n_lags] / counts[:n_lags]
        semivariance = sum_g[:n_lags] / counts[:n_lags]

    ok = ~np.isnan(semivariance)

    return lags[ok], semivariance[ok]

def init_variogram_model(d, values, n_lags):
    """统计实验变差函数。

    d 为空间度量下的点对距离，由调用方给定。
    """
    g = 0.5 * spatial.distance.pdist(values[:, None], metric = "sqeuclidean")

    return _bin_pairs_(d, g, n_lags)
