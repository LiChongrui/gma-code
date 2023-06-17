# -*- coding: utf-8 -*-

from ..algos.arrmt import kernel as _kn
from ..algos.arrmt import filter as _fl

def Aggregate(Data, KernelSize = 3, NoData = None, Axis = None, Method = 'Max'):
    '''
    Aggregate array.

    Parameters
    ----------
    Data: array.
        Data to be calculated.

    **Optional
    ----------
    KernelSize = int. Default 3. 
        Zoom factor. The output array is scaled by a factor of KernelSize.
    
    NoData = float. Default None. 
        Invalid value in input array. This value will not participate in the aggregation 
        calculation and is automatically set by default (None).
    
    Axis = int or list. Default None. 
        Calculation axis. Automatically expand to all axis by default (None).
    
    Method = str. Default 'Max'. 
        Aggregation method. Indicate how the value of each output cell is determined. 
        Supported methods include:
    
        'Mean', 'Max', 'Min', 'Sum', 'Median'.
        
    Returns
    ----------
    Type: array.
           
    '''
    
    return _kn.KOperation(Data, KernelSize, NoData, Axis).Aggregate(Method)


def GeneralFilter(Data, KernelSize = 3, NoData = None, Axis = None, EdgeEXPMode = 'Edge', Method = 'Mean'):
    '''
    Apply a general filter to an array.

    Parameters
    ----------
    Data: array.
        Data to be calculated.

    **Optional
    ----------
    KernelSize = int. Default 3. 
        Filter kernel size.
    
    NoData = float. Default None. 
        Invalid value in input array. This value will not participate in the aggregation 
        calculation and is automatically set by default (None).
    
    Axis = int or list. Default None. 
        Calculation axis. Automatically expand to all axis by default (None).
    
    EdgeEXPMode = str or float. Default 'Edge'. 
    
        Edge data scaling method. Supported methods include:
    
        'Edge', 'Linear_Ramp', 'Maximum', 'Mean', 'Median', 'Minimum',            
        'Reflect', 'Symmetric', 'Wrap', 'Empty'.
        
        *If the configuration is a constant, it will be extended with this constant.
        
    Method = str. Default 'Mean'. 
        Indicate how the value of each output cell is determined. Supported methods include:
    
        'Mean', 'Max', 'Min', 'Sum', 'Median'.
        
    Returns
    ----------
    Type: array.
           
    '''
    
    return _fl.FOperation(Data, KernelSize, NoData, Axis, EdgeEXPMode).GeneralFilter(Method)

def GaussFilter(Data, KernelSize = 3, NoData = None, Axis = None, EdgeEXPMode = 'Edge', Sigma = 1, NSRange = 1):
    '''
    Apply a gaussian filter to an array.

    **Optional
    ----------
    KernelSize = int. Default 3. 
        Filter kernel size.
    
    NoData = float. Default None. 
        Invalid value in input array. This value will not participate in the aggregation 
        calculation and is automatically set by default (None).
    
    Axis = int or list. Default None. 
        Calculation axis. Automatically expand to all axis by default (None).
    
    EdgeEXPMode = str or float. Default 'Edge'. 
    
        Edge data scaling method. Edge value expansion ('Edge') is used by default. 
        Supported methods include:
    
        'Edge', 'Linear_Ramp', 'Maximum', 'Mean', 'Median', 'Minimum',            
        'Reflect', 'Symmetric', 'Wrap', 'Empty'.
        
        *If the configuration is a constant, it will be extended with this constant.
    
    Sigma = float. Default 1. 
        Generates the standard deviation of the Gaussian filter kernel.
    
    NSRange = float. Default 1. 
        The range to generate the Gaussian filter kernel. Defaults to within ± 1 standard 
        deviation of a Gaussian distribution.
        
    Returns
    ----------
    Type: array.
           
    '''
    
    return _fl.FOperation(Data, KernelSize, NoData, Axis, EdgeEXPMode).GaussFilter(Sigma, NSRange)
