# -*- coding: utf-8 -*-
"""
数据拉伸：把有效值的某个区间线性映射到指定输出区间。
"""

from .._algos.arrmt import enhance as _en


def percentage(data, min_label = None, max_label = None, ignore_value = None, min_per = 5, max_per = 95):
    '''
    Truncates the array based on the percentage interval entered.
    Then stretch it to the specified range.

    Parameters
    ----------
    data: array.
        The data to be stretched.

    **Optional
    ----------
    min_label = float or None. Default None.
        Minimum value after stretching. Default(None) is the minimum value of the input data.

    max_label = float or None. Default None.
        Maximum value after stretching. Default(None) is the maximum value of the input data.

    ignore_value = float or None. Default None.
        The value that is not involved in the calculation.

    min_per = float. Default 5.
        Specify the percentage of the low values to exclude from the stretch, which must be between 0 and 100
        and must not be greater than max_per.

    max_per = float. Default 95.
        Specify the percentage of the high values to exclude from the stretch, which must be between 0 and 100
        and must not be less than min_per.

    Returns
    ----------
    Type: array. Values outside the selected interval are clipped to max_label and
        min_label, and ignore_value cells keep their original value.

    '''

    return _en.Stretch(data, min_label, max_label, ignore_value).percentage(min_per, max_per)

def std(data, min_label = None, max_label = None, ignore_value = None, num_of_std = 2):
    '''
    Standard deviation stretch. This method is used to emphasize how much feature values vary from the mean value;
    it is best when used on normally distributed data.

    Parameters
    ----------
    data: array.
        The data to be stretched.

    **Optional
    ----------
    min_label = float or None. Default None.
        Minimum value after stretching. Default(None) is the minimum value of the input data.

    max_label = float or None. Default None.
        Maximum value after stretching. Default(None) is the maximum value of the input data.

    ignore_value = float or None. Default None.
        The value that is not involved in the calculation.

    num_of_std = float. Default 2.
        Number of standard deviations. Must be non-negative.

    Returns
    ----------
    Type: array. Values outside [mean - n*std, mean + n*std] are clipped to
        max_label and min_label, and ignore_value cells keep their original value.

    '''

    return _en.Stretch(data, min_label, max_label, ignore_value).std(num_of_std)

def max_min(data, min_label = None, max_label = None, ignore_value = None, vmin = None, vmax = None):
    '''
    Use linear stretching with the minimum and maximum output pixel values as the endpoints of the histogram.

    Parameters
    ----------
    data: array.
        The data to be stretched.

    **Optional
    ----------
    min_label = float or None. Default None.
        Minimum value after stretching. Default(None) is the minimum value of the input data.

    max_label = float or None. Default None.
        Maximum value after stretching. Default(None) is the maximum value of the input data.

    ignore_value = float or None. Default None.
        The value that is not involved in the calculation.

    vmin = float or None. Default None.
        Minimum value. Default(None) is the minimum value of the input data.

    vmax = float or None. Default None.
        Maximum value. Default(None) is the maximum value of the input data.

    Returns
    ----------
    Type: array. Values outside [vmin, vmax] are clipped to max_label and
        min_label, and ignore_value cells keep their original value.

    '''

    return _en.Stretch(data, min_label, max_label, ignore_value).max_min(vmin, vmax)

def hist_equalize(data, min_label = None, max_label = None, ignore_value = None, bins = 256):
    '''
    Apply non-linear contrast stretching, where the values are distributed within the bit depth range.

    Parameters
    ----------
    data: array.
        The data to be stretched.

    **Optional
    ----------
    min_label = float or None. Default None.
        Minimum value after stretching. Default(None) is the minimum value of the input data.

    max_label = float or None. Default None.
        Maximum value after stretching. Default(None) is the maximum value of the input data.

    ignore_value = float or None. Default None.
        The value that is not involved in the calculation.

    bins = int. Default 256.
        Number of histogram bins. Must be a positive integer.

    Returns
    ----------
    Type: array. The mapping follows the cumulative histogram, and ignore_value
        cells keep their original value.

    '''

    return _en.Stretch(data, min_label, max_label, ignore_value).hist_equalize(bins)
