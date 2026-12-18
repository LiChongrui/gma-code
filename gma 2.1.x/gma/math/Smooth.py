# -*- coding: utf-8 -*-

from ..algos.arrmt import signal as _sig

def SavitzkyGolay(Data, WindowSize = 5, Times = 1, EdgeMode = 'interp', Polyorder = 2, Delta = 1, Axis = 0):
    '''
    Data smoothing based on Savitzky-Golay method.

    Parameters
    ----------
    Data: array.
        Data that needs smoothing.
        
    **Optional
    ----------
    WindowSize = int. Default 5. 
        Smoothing window size. Must be a positive odd number.

    Times = int. Default 1. 
        Smoothing times.

    EdgeMode = str. Default 'interp'.
        Edge data processing methods. Supported methods include: 

        'nearest', 'mirror', 'interp', 'wrap'.

    Polyorder = int. Default 2. 
        Smoothing polynomial order. 

    Delta = float. Default 1. 
        The sample spacing at which the filter will be applied.            

    Axis = int. Default 0. 
        The axis to use for data smoothing.
        
    Returns
    ----------
    Type: array.
    
    '''

    SmoothM = _sig.Smooth(Data, WindowSize, Times, EdgeMode, Axis)
    Result = SmoothM.SavitzkyGolay(Polyorder, Delta)
    
    return Result

def MovingAverage(Data, WindowSize = 5, Times = 1, EdgeMode = 'interp', Axis = 0):
    '''
    Data smoothing based on moving average method.

    Parameters
    ----------
    Data: array.
        Data that needs smoothing.
        
    **Optional
    ----------
    WindowSize = int. Default 5. 
        Smoothing window size. Must be a positive odd number.

    Times = int. Default 1. 
        Smoothing times.

    EdgeMode = str. Default 'interp'.
        Edge data processing methods. Supported methods include: 

        'nearest', 'mirror', 'interp', 'wrap'.

    Axis = int. Default 0. 
        The axis to use for data smoothing. 
        
    Returns
    ----------
    Type: array.
    
    '''
    SmoothM = _sig.Smooth(Data, WindowSize, Times, EdgeMode, Axis)
    Result = SmoothM.MovingAverage()
   
    return Result

