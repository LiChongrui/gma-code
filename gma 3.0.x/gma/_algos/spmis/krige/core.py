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
    """获取半变异函数参数"""
    if model not in DEFAULT_PARAMETERS:
        raise error.SpmisError(errors = model, all_sels = DEFAULT_PARAMETERS)
    
    if parameters is None:
        pars = None
    elif isinstance(parameters, dict):
        par_names = DEFAULT_PARAMETERS[model]

        set_names = parameters.keys()
        errors = [p_n for p_n in par_names if p_n not in set_names]
        if errors:
            raise error.ParameterError(errors = errors, all_sels = par_names)
        
        pars = [parameters[p] for p in par_names]
    else:
        raise error.GMAError("Variogram parameters must be None or a dictionary!")  

    fun = getattr(variogram, model) 

    return model, fun, pars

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
