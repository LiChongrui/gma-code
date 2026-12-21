# -*- coding: utf-8 -*-
'''
Data correction: gamma, logarithmic and S-shaped curve transforms.
'''

from .._algos.arrmt import enhance as _en


def gamma(data, constant = 1, ignore_value = None, gamma_v = 1):
    '''
    Gamma transform.

    The output is constant * ((data - vmin) / vptp) ** gamma_v * vptp + vmin.

    Parameters
    ----------
    data: array.
        The data to be corrected.

    Optional
    --------
    constant = float. Default 1.
        The constant term of the correction factor.

    ignore_value = float or None. Default None.
        The value that is not involved in the calculation.

    gamma_v = float. Default 1.
        Gamma value.

    Returns
    --------
    array
        The result.

    Note
    --------
    If the input data type is uint8, the data will be transformed between 0 ~ 255
    through a lookup table and values above 255 are clipped. Otherwise, it will
    transform between the minimum and maximum values of the input array.

    Examples
    --------
    >>> from gma import sample_data
    >>> from gma.math import correction

    >>> d = sample_data.get('monthly')
    >>> pr = d.data['pr']
    >>> out = correction.gamma(pr, gamma_v = 0.5)
    >>> print(out.round(2)[:6])
    [29.43 22.07 51.11 20.52 74.96 57.4 ]
    '''

    return _en.Correction(data, constant, ignore_value).gamma(gamma_v)

def log(data, constant = 1, ignore_value = None, inverse = False):
    '''
    Logarithmic transformation.

    The output is log2(1 + (data - vmin) / vptp) * vptp * constant + vmin.

    Parameters
    ----------
    data: array.
        The data to be corrected.

    Optional
    --------
    constant = float. Default 1.
        The constant term of the correction factor.

    ignore_value = float or None. Default None.
        The value that is not involved in the calculation.

    inverse = bool. Default False.
        Whether to perform the inverse change.

    Returns
    --------
    array
        The result.

    Examples
    --------
    >>> from gma import sample_data
    >>> from gma.math import correction

    >>> d = sample_data.get('monthly')
    >>> pr = d.data['pr']
    >>> out = correction.log(pr)
    >>> print(out.round(2)[:6])
    [13.46  7.75 36.92  6.72 69.29 45.02]
    '''

    return _en.Correction(data, constant, ignore_value).log(inverse)

def sigmoid(data, constant = 1, ignore_value = None, inverse = False, cutoff = 0.5):
    '''
    S-shaped curve transform.

    The output is 1 / (1 + exp(constant * (cutoff - (data - vmin) / vptp))) * vptp +
    vmin.

    Parameters
    ----------
    data: array.
        The data to be corrected.

    Optional
    --------
    constant = float. Default 1.
        The constant term of the correction factor.

    ignore_value = float or None. Default None.
        The value that is not involved in the calculation.

    inverse = bool. Default False.
        Whether to perform the inverse change. The inverse is the analytic inverse of
        the forward transformation, not a complement.

    cutoff = float. Default 0.5.
        The intercept point of the S-curve. The default is the midpoint (0.5).

    Returns
    --------
    array
        The result.

    Note
    --------
    The forward transformation compresses the data into the middle of the value range,
    which follows the reference equation.

    Examples
    --------
    >>> from gma import sample_data
    >>> from gma.math import correction

    >>> d = sample_data.get('monthly')
    >>> pr = d.data['pr']
    >>> out = correction.sigmoid(pr, constant = 5)
    >>> print(out.round(2)[:6])
    [11.05  8.89 27.05  8.56 66.51 35.92]
    '''

    return _en.Correction(data, constant, ignore_value).sigmoid(inverse, cutoff)
