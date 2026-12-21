# -*- coding: utf-8 -*-
'''
Data stretching: map an interval of valid values onto a given output range.
'''

from .._algos.arrmt import enhance as _en


def percentage(data, min_label = None, max_label = None,
               ignore_value = None, min_per = 5, max_per = 95):
    '''
    Clip to a percentage interval, then stretch it to a range.

    Parameters
    ----------
    data: array.
        The data to be stretched.

    Optional
    --------
    min_label = float or None. Default None.
        Minimum value after stretching. Default(None) is the minimum value of the input
        data.

    max_label = float or None. Default None.
        Maximum value after stretching. Default(None) is the maximum value of the input
        data.

    ignore_value = float or None. Default None.
        The value that is not involved in the calculation.

    min_per = float. Default 5.
        Specify the percentage of the low values to exclude from the stretch, which must
        be between 0 and 100 and must not be greater than max_per.

    max_per = float. Default 95.
        Specify the percentage of the high values to exclude from the stretch, which
        must be between 0 and 100 and must not be less than min_per.

    Returns
    --------
    array. Values outside the selected interval are clipped to max_label and min_label,
    and ignore_value cells keep their original value.

    Examples
    --------
    >>> from gma import sample_data
    >>> from gma.math import stretch

    >>> d = sample_data.get('monthly')
    >>> pr = d.data['pr']
    >>> out = stretch.percentage(pr, min_per = 2, max_per = 98)
    >>> print(out.round(2)[:6])
    [12.42  6.2  41.1   5.11 87.96 52.31]
    '''

    stretcher = _en.Stretch(data, min_label, max_label, ignore_value)
    return stretcher.percentage(min_per, max_per)

def std(data, min_label = None, max_label = None, ignore_value = None, num_of_std = 2):
    '''
    Standard deviation stretch.

    The stretch emphasizes how far values sit from the mean, which suits normally
    distributed data.

    Parameters
    ----------
    data: array.
        The data to be stretched.

    Optional
    --------
    min_label = float or None. Default None.
        Minimum value after stretching. Default(None) is the minimum value of the input
        data.

    max_label = float or None. Default None.
        Maximum value after stretching. Default(None) is the maximum value of the input
        data.

    ignore_value = float or None. Default None.
        The value that is not involved in the calculation.

    num_of_std = float. Default 2.
        Number of standard deviations. Must be non-negative.

    Returns
    --------
    array. Values outside [mean - n*std, mean + n*std] are clipped to max_label and
    min_label, and ignore_value cells keep their original value.

    Examples
    --------
    >>> from gma import sample_data
    >>> from gma.math import stretch

    >>> d = sample_data.get('monthly')
    >>> pr = d.data['pr']
    >>> out = stretch.std(pr, num_of_std = 1.5)
    >>> print(out.round(2)[:6])
    [21.37 13.15 59.26 11.72 87.96 74.07]
    '''

    stretcher = _en.Stretch(data, min_label, max_label, ignore_value)
    return stretcher.std(num_of_std)

def max_min(data, min_label = None, max_label = None, ignore_value = None,
            vmin = None, vmax = None):
    '''
    Linear stretch between two endpoints.

    The endpoints are the minimum and the maximum of the data, unless vmin and vmax are
    given.

    Parameters
    ----------
    data: array.
        The data to be stretched.

    Optional
    --------
    min_label = float or None. Default None.
        Minimum value after stretching. Default(None) is the minimum value of the input
        data.

    max_label = float or None. Default None.
        Maximum value after stretching. Default(None) is the maximum value of the input
        data.

    ignore_value = float or None. Default None.
        The value that is not involved in the calculation.

    vmin = float or None. Default None.
        Minimum value. Default(None) is the minimum value of the input data.

    vmax = float or None. Default None.
        Maximum value. Default(None) is the maximum value of the input data.

    Returns
    --------
    array. Values outside [vmin, vmax] are clipped to max_label and min_label, and
    ignore_value cells keep their original value.

    Examples
    --------
    >>> from gma import sample_data
    >>> from gma.math import stretch

    >>> d = sample_data.get('monthly')
    >>> pr = d.data['pr']
    >>> out = stretch.max_min(pr)
    >>> print(out.round(2)[:6])
    [ 9.84  5.54 29.7   4.79 63.89 37.46]
    '''

    stretcher = _en.Stretch(data, min_label, max_label, ignore_value)
    return stretcher.max_min(vmin, vmax)

def hist_equalize(data, min_label = None, max_label = None,
                  ignore_value = None, bins = 256):
    '''
    Non-linear contrast stretch over the bit depth range.

    The output values are spread by their histogram.

    Parameters
    ----------
    data: array.
        The data to be stretched.

    Optional
    --------
    min_label = float or None. Default None.
        Minimum value after stretching. Default(None) is the minimum value of the input
        data.

    max_label = float or None. Default None.
        Maximum value after stretching. Default(None) is the maximum value of the input
        data.

    ignore_value = float or None. Default None.
        The value that is not involved in the calculation.

    bins = int. Default 256.
        Number of histogram bins. Must be a positive integer.

    Returns
    --------
    array. The mapping follows the cumulative histogram, and ignore_value cells keep
    their original value.

    Examples
    --------
    >>> from gma import sample_data
    >>> from gma.math import stretch

    >>> d = sample_data.get('monthly')
    >>> pr = d.data['pr']
    >>> out = stretch.hist_equalize(pr)
    >>> print(out.round(2)[:6])
    [19.69  9.25 65.47  7.09 86.5  75.64]
    '''

    stretcher = _en.Stretch(data, min_label, max_label, ignore_value)
    return stretcher.hist_equalize(bins)
