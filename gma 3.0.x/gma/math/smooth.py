# -*- coding: utf-8 -*-
"""
信号平滑：滑动平均与 Savitzky-Golay 滤波。
"""

from .._algos.arrmt import signal as _sg


def savitzky_golay(data, window_size = 5, times = 1, edge_mode = 'interp', polyorder = 2, delta = 1, axis = 0):
    '''
    Data smoothing based on Savitzky-Golay method.

    Parameters
    ----------
    data: array.
        Data that needs smoothing.

    **Optional
    ----------
    window_size = int. Default 5.
        Smoothing window size. Must be a positive odd number not less than 3. If it exceeds
        the length of the smoothing axis, the largest odd number not exceeding that length is used.

    times = int. Default 1.
        Smoothing times. Must be a positive integer.

    edge_mode = str. Default 'interp'.
        Edge data processing methods. Supported methods include:

        'nearest', 'mirror', 'interp', 'wrap'.

        *When the data contains missing values, 'interp' falls back to 'nearest' and
        the missing values spread along the window.

    polyorder = int. Default 2.
        Smoothing polynomial order. Must be a non-negative integer less than window_size.

    delta = float. Default 1.
        The sample spacing at which the filter will be applied.

    axis = int or list. Default 0.
        The axis to use for data smoothing. None expands to all axes, which are
        then smoothed one after another.

    Returns
    ----------
    Type: array.

    '''

    return _sg.Smooth(data, window_size, times, edge_mode, axis).savitzky_golay(polyorder, delta)

def moving_average(data, window_size = 5, times = 1, edge_mode = 'interp', axis = 0):
    '''
    Data smoothing based on moving average method.

    Parameters
    ----------
    data: array.
        Data that needs smoothing.

    **Optional
    ----------
    window_size = int. Default 5.
        Smoothing window size. Must be a positive odd number not less than 3. If it exceeds
        the length of the smoothing axis, the largest odd number not exceeding that length is used.

    times = int. Default 1.
        Smoothing times. Must be a positive integer.

    edge_mode = str. Default 'interp'.
        Edge data processing methods. Supported methods include:

        'nearest', 'mirror', 'interp', 'wrap'.

        *When the data contains missing values, 'interp' falls back to 'nearest' and
        the missing values spread along the window.

    axis = int or list. Default 0.
        The axis to use for data smoothing. None expands to all axes, which are
        then smoothed one after another.

    Returns
    ----------
    Type: array. Computed as Savitzky-Golay with polyorder = 1, which equals the
        window mean for a symmetric window.

    '''

    return _sg.Smooth(data, window_size, times, edge_mode, axis).moving_average()
