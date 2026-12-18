# -*- coding: utf-8 -*-

from .._algos.arrmt import enhance as _eh

def Gamma(Data, Constant = 1, IgnoreValue = None, GammaV = 1):
    '''
    Gamma transform.
    Reference equation: Out = Constant * ((Data - Min) / RangeV) ** GammaV) * RangeV.

    Parameters
    ----------
    Data: array.
        The data to be corrected.

    **Optional
    ----------
    Constant = float. Default 1. 
        The constant term of the correction factor.

    IgnoreValue = float or None. Default None.
        The value that is not involved in the calculation.
        
    GammaV = float. Default 1.
        Gamma value.

    **Note
    ----------
    If the input data type is uint8, the data will be transformed between 0 ~ 255.
    Otherwise, it will transform between the maximum and minimum values of the input array.

    Returns
    ----------
    Type: array.
    

    '''
    return _eh.Correction(Data, Constant, IgnoreValue).gamma(GammaV)

def Log(Data, Constant = 1, IgnoreValue = None, Inverse = False):
    '''
    Logarithmic transformation.
    Reference equation: Out = log2(1 + (Data - Min) / RangeV) * RangeV * Constant.

    Parameters
    ----------
    Data: array.
        The data to be corrected.

    **Optional
    ----------
    Constant = float. Default 1. 
        The constant term of the correction factor.

    IgnoreValue = float or None. Default None.
        The value that is not involved in the calculation.
        
    Inverse = bool. Default False.
        Whether to perform the inverse change.

    Returns
    ----------
    Type: array.
    

    '''
    return _eh.Correction(Data, Constant, IgnoreValue).log(Inverse)

def Sigmoid(Data, Constant = 1, IgnoreValue = None, Inverse = False, Cutoff = 0.5):
    '''
    S-shaped curve function transformation.
    Reference equation: Out = 1 / (1 + exp(Constant * (Cutoff - (Data - Min) / RangeV))) * RangeV.

    Parameters
    ----------
    Data: array.
        The data to be corrected.

    **Optional
    ----------
    Constant = float. Default 1. 
        The constant term of the correction factor.

    IgnoreValue = float or None. Default None.
        The value that is not involved in the calculation.
        
    Inverse = bool. Default False.
        Whether to perform the inverse change.

    Cutoff = bool. Default 0.5.
        The intercept point of the S-curve. The default is the midpoint (0.5).

    Returns
    ----------
    Type: array.
    

    '''
    return _eh.Correction(Data, Constant, IgnoreValue).sigmoid(Inverse, Cutoff)
