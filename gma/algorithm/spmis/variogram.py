# coding: utf-8
'''半变异函数模型'''

import numpy as np

def Linear(X, Slope, Nugget):
    """线性模型, Slope: 斜率, Nugget：块金值"""
    return Slope * X + Nugget

def Power(X, Scale, Exponent, Nugget):
    """幂模型, Scale: 尺度, Exponent: 幂, Nugget：块金值"""
    return Scale * X ** Exponent + Nugget

def Gaussian(X, PSill, Range, Nugget):
    """高斯模型, PSill: 偏基台值（partial sill）, Range: 变程, Nugget：块金值"""
    return PSill * (1.0 - np.exp(-(X**2.0) / (Range * 4.0 / 7.0) ** 2.0)) + Nugget

def Exponential(X, PSill, Range, Nugget):
    """指数模型, PSill: 偏基台值（partial sill）, Range: 变程, Nugget：块金值"""
    return PSill * (1.0 - np.exp(-X / (Range / 3.0))) + Nugget

def Spherical(X, PSill, Range, Nugget):
    """球面模型, PSill: 偏基台值（partial sill）, Range: 变程, Nugget：块金值"""
    return np.piecewise(X,  [X <= Range, X > Range],  [lambda x: p * ((3.0 * x) / (2.0 * Range) - (x**3.0) / (2.0 * Range **3.0)) + Nugget, PSill + Nugget])

def HoleEffect(X, PSill, Range, Nugget):
    """空穴效应模型, PSill: 偏基台值（partial sill）, Range: 变程, Nugget：块金值"""
    return PSill * (1.0 - (1.0 - X / (Range / 3.0)) * np.exp(-X / (Range / 3.0))) + Nugget
