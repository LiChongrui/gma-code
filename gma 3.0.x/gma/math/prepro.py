# -*- coding: utf-8 -*-
'''
Data preprocessing: numeric coercion and missing value filling.
'''

from .._algos.arrmt import arrays as _ar
from .._algos.arrmt import prepro as _pp


def to_numeric_array(data):
    '''
    Force the input into a numeric array, unconvertible values become nan.

    Parameters
    ----------
    data: All data types.
        Data that needs to be transformed.

    Returns
    --------
    array
        The result.

    Examples
    --------
    >>> from gma.math import prepro

    >>> data = ['12.5', '8', '20.75']
    >>> arr = prepro.to_numeric_array(data)
    >>> print(arr)
    [12.5   8.   20.75]
    '''

    return _ar.to_numeric_array(data)

def fill_nodata(data, nodatas = None, method = 'linear', axis = None, **kwargs):
    '''
    Interpolate missing or abnormal values.

    Parameters
    ----------
    data: list, tuple, Series, DataFrame or array.
        Data to be filled.

    Optional
    --------
    nodatas = float or list. Default None.
        Flags missing values that need to be filled. Can be a number (float) or a list
        of numbers (list). Default(None) is equivalent to +inf. When a list is given,
        every value in it is interpolated; NaN, INF, unconvertible strings and other
        abnormal values are interpolated as well.

    method = str. Default 'linear'.
        Interpolation method. Supported methods include:

        'index', 'values', 'pad', 'nearest', 'zero', 'slinear', 'quadratic', 'cubic',
        'spline', 'barycentric', 'polynomial', 'from_derivatives', 'krogh',
        'piecewise_polynomial','pchip', 'akima', 'cubicspline', 'linear'.

    axis = int or list. Default None.
        Axis used for data interpolation. None expands to all axes, which are then
        interpolated one after another.

    **kwargs
        Additional arguments to pass to the interpolation function. For example: method
        is 'polynomial' or 'spline', you need to set order (order), the default order is
        3.

    Returns
    --------
    array. Cells still missing at the edges are filled by the nearest valid value, so
    the output holds no nan unless a whole column is empty.

    Examples
    --------
    >>> from gma.math import prepro

    >>> data = [12.0, -9999, 18.5, 20.0, -9999, 25.5]
    >>> filled = prepro.fill_nodata(data, nodatas = -9999)
    >>> print(filled.round(2))
    [12.   15.25 18.5  20.   22.75 25.5 ]
    '''

    return _pp.FillValues(data, nodatas, method, axis, **kwargs).fill()
