# coding: utf-8
'''半变异函数模型'''

from ...core.iplib import np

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
    return np.piecewise(X,  [X <= r, X > r],  [lambda x: p * ((3.0 * x) / (2.0 * r) - (x**3.0) / (2.0 * r**3.0)) + n, p + n])

def HoleEffect(X, p, r, n):
    """空穴效应模型, p: 偏基台值（partial sill）, r: 变程（range）, n: 块金值（nugget）"""
    return p * (1.0 - (1.0 - X / (r / 3.0)) * np.exp(-X / (r / 3.0))) + n
