# -*- coding: utf-8 -*-
"""半变异函数模型、参数校验与实验变差函数统计。"""

from . import np, error, env, spatial


# --------------------------------------------------------------------------- #
# 半变异模型
# --------------------------------------------------------------------------- #
def Linear(X, s, n):
    """线性模型, s: 斜率（slope）, n：块金值（nugget ）"""
    return s * X + n


def Power(X, s, e, n):
    """乘方模型, s: 尺度（scale）, e: 幂（exponent）, n: 块金值（nugget）"""
    return s * X ** e + n


def Gaussian(X, p, r, n):
    """高斯模型, p: 偏基台值（partial sill）, r: 变程（range）, n: 块金值（nugget）"""
    return p * (1.0 - np.exp(-(X**2.0) / (r * 4.0 / 7.0) ** 2.0)) + n


def Exponential(X, p, r, n):
    """指数模型, p: 偏基台值（partial sill）, r: 变程（range）, n: 块金值（nugget）"""
    return p * (1.0 - np.exp(-X / (r / 3.0))) + n


def Spherical(X, p, r, n):
    """球面模型, p: 偏基台值（partial sill）, r: 变程（range）, n: 块金值（nugget）"""
    # np.piecewise 按 X 的 dtype 建结果数组，整数 X 会被截断，故先转浮点
    X = np.asarray(X, dtype = float)
    return np.where(X <= r, p * ((3.0 * X) / (2.0 * r) - (X**3.0) / (2.0 * r**3.0)) + n, p + n)


def HoleEffect(X, p, r, n):
    """空穴效应模型, p: 偏基台值（partial sill）, r: 变程（range）, n: 块金值（nugget）"""
    return p * (1.0 - (1.0 - X / (r / 3.0)) * np.exp(-X / (r / 3.0))) + n


# --------------------------------------------------------------------------- #
# 模型登记
# --------------------------------------------------------------------------- #
## 模型登记：名称 --> (模型函数, 参数名顺序)，模型集合与参数表只写这一处
MODELS = {'Linear': (Linear, ('Slope', 'Nugget')),
          'Power': (Power, ('Scale', 'Exponent', 'Nugget')),
          'Gaussian': (Gaussian, ('PSill', 'Range', 'Nugget')),
          'Spherical': (Spherical, ('PSill', 'Range', 'Nugget')),
          'Exponential': (Exponential, ('PSill', 'Range', 'Nugget')),
          'HoleEffect': (HoleEffect, ('PSill', 'Range', 'Nugget'))}


# --------------------------------------------------------------------------- #
# 参数与实验变差函数
# --------------------------------------------------------------------------- #
def init_variogram_parameters(model, parameters):
    """校验半变异函数模型及其参数，返回 (模型名, 模型函数, 按模型顺序排列的参数元组)"""

    item = MODELS.get(model)
    if item is None:
        raise error.SpmisError(f"Variogram model '{model}' is undefined. "
                               f"Please select one from {list(MODELS)}.")

    fun, par_names = item

    if parameters is None:
        return model, fun, None

    if not isinstance(parameters, dict) or set(parameters) != set(par_names):
        raise error.SpmisError(f"Variogram model '{model}' requires a dict of exactly "
                               f"{list(par_names)}! Got {parameters!r}.")

    return model, fun, tuple(parameters[n] for n in par_names)


def _bin_pairs_(d, g, n_lags):
    """按距离等宽分箱，返回各箱的 lag 与均值。

    d 为点对距离，g 为对应的点对统计量（半变异、协方差等），不限于半变异。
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
