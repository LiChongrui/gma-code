# -*- coding: utf-8 -*-
'''
Signal smoothing: moving average and Savitzky-Golay filter.
'''

from .._algos.arrmt import signal as _sg


def savitzky_golay(data, window_size = 5, times = 1, edge_mode = 'interp',
                   polyorder = 2, delta = 1, axis = 0):
    '''
    Smoothing by the Savitzky-Golay filter.

    Parameters
    ----------
    data: array.
        Data that needs smoothing.

    Optional
    --------
    window_size = int. Default 5.
        Smoothing window size. Must be a positive odd number not less than 3. If it
        exceeds the length of the smoothing axis, the largest odd number not exceeding
        that length is used.

    times = int. Default 1.
        Smoothing times. Must be a positive integer.

    edge_mode = str. Default 'interp'.
        Edge data processing methods. Supported methods include:

        'nearest', 'mirror', 'interp', 'wrap'.

        *When the data contains missing values, 'interp' falls back to 'nearest' and the
        missing values spread along the window.

    polyorder = int. Default 2.
        Smoothing polynomial order. Must be a non-negative integer less than
        window_size.

    delta = float. Default 1.
        The sample spacing at which the filter will be applied.

    axis = int or list. Default 0.
        The axis to use for data smoothing. None expands to all axes, which are then
        smoothed one after another.

    Returns
    --------
    array
        The result.

    Examples
    --------
    >>> from gma import sample_data
    >>> from gma.math import smooth

    >>> d = sample_data.get('monthly')
    >>> pr = d.data['pr']
    >>> sm = smooth.savitzky_golay(pr, window_size = 9)
    >>> print(sm.round(2)[:6])
    [ 3.92 15.05 23.56 29.43 32.67 33.18]
    '''

    smoother = _sg.Smooth(data, window_size, times, edge_mode, axis)
    return smoother.savitzky_golay(polyorder, delta)

def moving_average(data, window_size = 5, times = 1, edge_mode = 'interp', axis = 0):
    '''
    Smoothing by moving average.

    Parameters
    ----------
    data: array.
        Data that needs smoothing.

    Optional
    --------
    window_size = int. Default 5.
        Smoothing window size. Must be a positive odd number not less than 3. If it
        exceeds the length of the smoothing axis, the largest odd number not exceeding
        that length is used.

    times = int. Default 1.
        Smoothing times. Must be a positive integer.

    edge_mode = str. Default 'interp'.
        Edge data processing methods. Supported methods include:

        'nearest', 'mirror', 'interp', 'wrap'.

        *When the data contains missing values, 'interp' falls back to 'nearest' and the
        missing values spread along the window.

    axis = int or list. Default 0.
        The axis to use for data smoothing. None expands to all axes, which are then
        smoothed one after another.

    Returns
    --------
    array. Computed as Savitzky-Golay with polyorder = 1, which equals the window mean
    for a symmetric window.

    Examples
    --------
    >>> from gma import sample_data
    >>> from gma.math import smooth

    >>> d = sample_data.get('monthly')
    >>> pr = d.data['pr']
    >>> ma = smooth.moving_average(pr, window_size = 9)
    >>> print(ma.round(2)[:6])
    [16.2  18.12 20.05 21.98 23.9  26.05]
    '''

    smoother = _sg.Smooth(data, window_size, times, edge_mode, axis)
    return smoother.moving_average()
