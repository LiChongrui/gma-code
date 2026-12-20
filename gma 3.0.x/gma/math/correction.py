# -*- coding: utf-8 -*-
"""
数据矫正：伽马、对数与 S 型曲线变换。
"""

from .._algos.arrmt import enhance as _en


def gamma(data, constant = 1, ignore_value = None, gamma_v = 1):
    '''
    Gamma transform.
    Reference equation: Out = constant * ((data - vmin) / vptp) ** gamma_v * vptp + vmin.

    Parameters
    ----------
    data: array.
        The data to be corrected.

    **Optional
    ----------
    constant = float. Default 1.
        The constant term of the correction factor.

    ignore_value = float or None. Default None.
        The value that is not involved in the calculation.

    gamma_v = float. Default 1.
        Gamma value.

    **Note
    ----------
    If the input data type is uint8, the data will be transformed between 0 ~ 255
    through a lookup table and values above 255 are clipped.
    Otherwise, it will transform between the minimum and maximum values of the input array.

    Returns
    ----------
    Type: array.

    '''

    return _en.Correction(data, constant, ignore_value).gamma(gamma_v)

def log(data, constant = 1, ignore_value = None, inverse = False):
    '''
    Logarithmic transformation.
    Reference equation: Out = log2(1 + (data - vmin) / vptp) * vptp * constant + vmin.

    Parameters
    ----------
    data: array.
        The data to be corrected.

    **Optional
    ----------
    constant = float. Default 1.
        The constant term of the correction factor.

    ignore_value = float or None. Default None.
        The value that is not involved in the calculation.

    inverse = bool. Default False.
        Whether to perform the inverse change.

    Returns
    ----------
    Type: array.

    '''

    return _en.Correction(data, constant, ignore_value).log(inverse)

def sigmoid(data, constant = 1, ignore_value = None, inverse = False, cutoff = 0.5):
    '''
    S-shaped curve function transformation.
    Reference equation: Out = 1 / (1 + exp(constant * (cutoff - (data - vmin) / vptp))) * vptp + vmin.

    Parameters
    ----------
    data: array.
        The data to be corrected.

    **Optional
    ----------
    constant = float. Default 1.
        The constant term of the correction factor.

    ignore_value = float or None. Default None.
        The value that is not involved in the calculation.

    inverse = bool. Default False.
        Whether to perform the inverse change. The inverse is the analytic inverse
        of the forward transformation, not a complement.

    cutoff = float. Default 0.5.
        The intercept point of the S-curve. The default is the midpoint (0.5).

    **Note
    ----------
    The forward transformation compresses the data into the middle of the value range,
    which follows the reference equation.

    Returns
    ----------
    Type: array.

    '''

    return _en.Correction(data, constant, ignore_value).sigmoid(inverse, cutoff)
