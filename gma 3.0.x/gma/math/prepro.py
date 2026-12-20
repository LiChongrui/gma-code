# -*- coding: utf-8 -*-
"""
数据预处理：数值化与缺失值插补。
"""

from .._algos.arrmt import arrays as _ar
from .._algos.arrmt import prepro as _pp


def to_numeric_array(data):
    '''
    Forces the input data to be converted to a numeric array, values that cannot
    be converted will be modified to nan.

    Parameters
    ----------
    data: All data types.
        Data that needs to be transformed.

    Returns
    ----------
    Type: array.

    '''

    return _ar.to_numeric_array(data)

def fill_nodata(data, nodatas = None, method = 'linear', axis = None, **kwargs):
    '''
    Interpolate missing or abnormal values.

    Parameters
    ----------
    data: list, tuple, Series, DataFrame or array.
        Data to be filled.

    **Optional
    ----------
    nodatas = float or list. Default None.
        Flags missing values that need to be filled. Can be a number (float) or a list of numbers (list).
        Default(None) is equivalent to +inf.

        Note: 1. When nodatas is a list, all values in the list will be interpolated.
        2. The original NAN, INF, strings that cannot be converted into numbers and other abnormal values
        in the data will also be interpolated.

    method = str. Default 'linear'.
        Interpolation method. Supported methods include:

        'index', 'values', 'pad', 'nearest', 'zero', 'slinear', 'quadratic', 'cubic', 'spline',
        'barycentric', 'polynomial', 'from_derivatives', 'krogh', 'piecewise_polynomial','pchip', 'akima',
        'cubicspline', 'linear'.

    axis = int or list. Default None.
        Axis used for data interpolation. None expands to all axes, which are then
        interpolated one after another.

    **kwargs. Additional arguments to pass to the interpolation function.
        For example: method is 'polynomial' or 'spline', you need to set order (order), the default order is 3.

    Returns
    ----------
    Type: array. Cells still missing at the edges are filled by the nearest valid
        value, so the output holds no nan unless a whole column is empty.

    '''

    return _pp.FillValues(data, nodatas, method, axis, **kwargs).fill()
