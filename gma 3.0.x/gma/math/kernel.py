# -*- coding: utf-8 -*-
'''
Neighbourhood operation: aggregation, plain filtering and Gaussian filtering.
'''

from .._algos.arrmt import filter as _ft


def aggregate(data, size = 3, nodata = None, axis = None, method = 'Max'):
    '''
    Aggregate an array by non-overlapping windows.

    Parameters
    ----------
    data: array.
        Data to be calculated.

    Optional
    --------
    size = int. Default 3.
        Window size. Each axis of the output is shortened by this factor.

    nodata = float. Default None.
        Invalid value in input array. This value does not participate in the
        calculation. Default (None) sets no nodata marker, so only nan is treated as
        missing and the dtype maximum is kept as data.

    axis = int or list. Default None.
        Calculation axis. Automatically expand to all axis by default (None).

    method = str. Default 'Max'.
        Aggregation method, deciding the value of each output cell. Supported methods
        include:

        'Mean', 'Max', 'Min', 'Sum', 'Median'.

    Returns
    --------
    array. Integer input is promoted to float when the method may produce fractional
    values ('Mean', 'Sum', 'Median').

    Note
    --------
    Windows do not overlap, so each axis of the output is shortened to the number of
    whole windows. When an axis length is not a multiple of size, the last window is
    padded by repeating the edge value, so its result comes from a partially repeated
    block. With size = 1 the input is returned unchanged.

    Examples
    --------
    >>> from gma import sample_data
    >>> from gma.math import kernel

    >>> d = sample_data.get('monthly')
    >>> pr = d.data['pr']
    >>> agg = kernel.aggregate(pr, size = 2, method = 'Mean')
    >>> print(agg.round(2)[:6])
    [ 7.69 17.24 50.68 18.84 27.71  9.22]
    '''

    return _ft.FilterOperation(data, size, nodata, axis).aggregate(method)

