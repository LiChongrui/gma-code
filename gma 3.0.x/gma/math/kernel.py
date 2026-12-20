# -*- coding: utf-8 -*-
"""
邻域运算：聚合、普通滤波与高斯滤波。
"""

from .._algos.arrmt import filter as _ft


def aggregate(data, size = 3, nodata = None, axis = None, method = 'Max'):
    '''
    Aggregate array.

    Parameters
    ----------
    data: array.
        Data to be calculated.

    **Optional
    ----------
    size = int. Default 3.
        Zoom factor. The output array is scaled by a factor of size.

    nodata = float. Default None.
        Invalid value in input array. This value does not participate in the
        calculation. Default (None) sets no nodata marker, so only nan is
        treated as missing and the dtype maximum is kept as data.

    axis = int or list. Default None.
        Calculation axis. Automatically expand to all axis by default (None).

    method = str. Default 'Max'.
        Aggregation method. Indicate how the value of each output cell is determined.
        Supported methods include:

        'Mean', 'Max', 'Min', 'Sum', 'Median'.

    Returns
    ----------
    Type: array. Integer input is promoted to float when the method may produce
        fractional values ('Mean', 'Sum', 'Median').

    Notes
    ----------
    Windows do not overlap, so each axis of the output is shortened to the number
    of whole windows. When an axis length is not a multiple of size, the last
    window is padded by repeating the edge value, so its result comes from a
    partially repeated block. With size = 1 the input is returned unchanged.

    '''

    return _ft.FilterOperation(data, size, nodata, axis).aggregate(method)

