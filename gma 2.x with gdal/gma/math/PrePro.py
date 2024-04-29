# -*- coding: utf-8 -*-

from ..algos.arrmt import prepro as _pp

def ToNumericArray(Data):
    '''
    Forces the input data to be converted to a numeric array, values that cannot 
    be converted will be modified to nan.

    Parameters
    ----------
    Data: All data types.
        Data that needs to be transformed.
    
    Returns
    ----------
    Type: array.
    
    '''

    return _pp.ToNumericArray(Data)

def FillNoData(Data, FillValue = None, Method = 'linear', Axis = None, **kwargs):
    '''
    Interpolate missing or abnormal values.

    Parameters
    ----------
    Data: list, tuple, Series, DataFrame or array. 
        Data to be filled.

    **Optional
    ----------
    FillValue = float or list. Default None.
        Flags missing values that need to be filled. Can be a number (float) or a list of numbers (list). 

        Note: 1. When FillValue is a list, all values in the list will be interpolated. 
        2. The original NAN, INF, strings that cannot be converted into numbers and other abnormal values 
        in the data will also be interpolated.

    Method = str. Default 'linear'.
        Interpolation method. Supported methods include: 

        'index', 'values', 'pad', 'nearest', 'zero', 'slinear', 'quadratic', 'cubic', 'spline',
        'barycentric', 'polynomial', 'from_derivatives', 'krogh', 'piecewise_polynomial','pchip', 'akima', 
        'cubicspline', 'linear'.

    Axis = int. Default None. 
        Axis used for data interpolation. By default (None), if the data is less than 3 dimensions, the first
        dimension is the axis; if the data is higher than 3 dimensions, the penultimate dimension is the axis.

    **kwargs. Additional arguments to pass to the interpolation function.
        For example: Method is 'polynomial' or 'spline', you need to set order (order), the default order is 3.

    Returns
    ----------
    Type: Series, DataFrame returns the input type; list, tuple, array returns an array.

    '''
    return _pp.FillNoData(Data, FillValue = FillValue, Method = Method, Axis = Axis, **kwargs)

