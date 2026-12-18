# -*- coding: utf-8 -*-

from .._algos.arrmt import enhance as _eh

def Percentage(Data, MinLabel = None, MaxLabel = None, IgnoreValue = None, MinPER = 5, MaxPER = 95):
    '''
    Truncates the array based on the percentage interval entered.
    Then stretch it to the specified range.

    Parameters
    ----------
    Data: array.
        The data to be stretched.

    **Optional
    ----------
    MinLabel = float or None. Default None. 
        Minimum value after stretching. Default(None) is the minimum value of the input data(ignore IgnoreValue).
    
    MaxLabel = float or None. Default None. 
        Maximum value after stretching. Default(None) is the maximum value of the input data(ignore IgnoreValue).

    IgnoreValue = float or None. Default None.
        The value that is not involved in the calculation.

    MinPER = float. Default 5.
        Specify the percentage of the low values to exclude from the stretch, which must be between 0 and 100.

    MaxPER = float. Default 5.
        Specify the percentage of the high values to exclude from the stretch, which must be between 0 and 100.

    Returns
    ----------
    Type: array.
        
    '''

    return _eh.Stretch(Data, MinLabel, MaxLabel, IgnoreValue).percentage(MinPER, MaxPER)


def STD(Data, MinLabel = None, MaxLabel = None, IgnoreValue = None, NUMofSTD = 2):
    '''
    Standard deviation stretch. This method is used to emphasize how much feature values vary from the mean value;
    it is best when used on normally distributed data.

    Parameters
    ----------
    Data: array.
        The data to be stretched.

    **Optional
    ----------
    MinLabel = float or None. Default None. 
        Minimum value after stretching. Default(None) is the minimum value of the input data(ignore IgnoreValue).
    
    MaxLabel = float or None. Default None. 
        Maximum value after stretching. Default(None) is the maximum value of the input data(ignore IgnoreValue).

    IgnoreValue = float or None. Default None.
        The value that is not involved in the calculation.

    NUMofSTD = float. Default 2.
        Number of standard deviation.

    Returns
    ----------
    Type: array.
        
    '''

    return _eh.Stretch(Data, MinLabel, MaxLabel, IgnoreValue).std(NUMofSTD)

def MaxMin(Data, MinLabel = None, MaxLabel = None, IgnoreValue = None, MinV = None, MaxV = None):
    '''
    Use linear stretching with the minimum and maximum output pixel values as the endpoints of the histogram.

    Parameters
    ----------
    Data: array.
        The data to be stretched.

    **Optional
    ----------
    MinLabel = float or None. Default None. 
        Minimum value after stretching. Default(None) is the minimum value of the input data(ignore IgnoreValue).
    
    MaxLabel = float or None. Default None. 
        Maximum value after stretching. Default(None) is the maximum value of the input data(ignore IgnoreValue).

    IgnoreValue = float or None. Default None.
        The value that is not involved in the calculation.

    MinV = float or None. Default None.
        Minimum value. Default(None) is the minimum value of the input data(ignore IgnoreValue).

    MaxV = float or None. Default None.
        Maximum value. Default(None) is the minimum value of the input data(ignore IgnoreValue).

    Returns
    ----------
    Type: array.
        
    '''

    return _eh.Stretch(Data, MinLabel, MaxLabel, IgnoreValue).max_min(MinV, MaxV)


def HistEqualize(Data, MinLabel = None, MaxLabel = None, IgnoreValue = None, Bins = 256):
    '''
    Apply non-linear contrast stretching, where the values are distributed within the bit depth range.

    Parameters
    ----------
    Data: array.
        The data to be stretched.

    **Optional
    ----------
    MinLabel = float or None. Default None. 
        Minimum value after stretching. Default(None) is the minimum value of the input data(ignore IgnoreValue).
    
    MaxLabel = float or None. Default None. 
        Maximum value after stretching. Default(None) is the maximum value of the input data(ignore IgnoreValue).

    IgnoreValue = float or None. Default None.
        The value that is not involved in the calculation.

    Bins = int. Default 256.
        Number of histogram bins.

    Returns
    ----------
    Type: array.
        
    '''

    return _eh.Stretch(Data, MinLabel, MaxLabel, IgnoreValue).hist_equalize(Bins)
