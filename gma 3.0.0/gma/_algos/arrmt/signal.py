# -*- coding: utf-8 -*-
"""
一些数学运算的相关算法。
"""

from . import np, signal, error, axis_init

class SmoothUtils:
    
    def __init__(self, data, window_size, times = 1, edge_mode = 'interp', axis = None):
        '''初始化 平滑参数'''
        self._data, self._axis = axis_init(data, axis)

        max_window_size = self._data.shape[self._axis]
        self._window_size = np.clip(window_size, 1, max_window_size)

        self._times = times
        
        modes = ['mirror', 'nearest', 'wrap', 'interp']
        if edge_mode not in modes:
            raise error.ArrmtError(errors = edge_mode, all_sels = modes)
            
        self._edge_mode = edge_mode
             
class Smooth(SmoothUtils):
    '''数据平滑（滤波）。'''
    def __init__(self, data, window_size, times = 1, edge_mode = 'interp', axis = None):
        super().__init__(data, window_size, times, edge_mode, axis)
        
    def _smooth_base_(self, polyorder = 2, delta = 1):
        '''基础平滑'''
        if np.isnan(self._data).sum() == self._data.size:
            return np.full(self._data.shape, np.nan)

        sm_data = self._data
        for i in range(self._times):
            sm_data = signal.savgol_filter(sm_data, self._window_size, polyorder,
                                           delta = delta,
                                           mode = self._edge_mode, axis = self._axis)
        return sm_data

    def savitzky_golay(self, polyorder = 2, delta = 1):
        '''【Savitzky-Golay】。利用 SavitzkyGolay 方法对数据进行平滑。'''
        sg_data = self._smooth_base_(polyorder, delta)
        
        return sg_data

    def moving_average(self):
        '''【滑动平均】平滑。'''
        ma_data = self._smooth_base_(1, 1)
        
        return ma_data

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
        Smoothing window size. Must be a positive odd number.

    times = int. Default 1. 
        Smoothing times.

    edge_mode = str. Default 'interp'.
        Edge data processing methods. Supported methods include: 

        'nearest', 'mirror', 'interp', 'wrap'.

    polyorder = int. Default 2. 
        Smoothing polynomial order. 

    delta = float. Default 1. 
        The sample spacing at which the filter will be applied.            

    axis = int. Default 0. 
        The axis to use for data smoothing.
        
    Returns
    ----------
    Type: array.
    
    '''

    return Smooth(data, window_size, times, edge_mode, axis).savitzky_golay(polyorder, delta)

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
        Smoothing window size. Must be a positive odd number.

    times = int. Default 1. 
        Smoothing times.

    edge_mode = str. Default 'interp'.
        Edge data processing methods. Supported methods include: 

        'nearest', 'mirror', 'interp', 'wrap'.

    axis = int. Default 0. 
        The axis to use for data smoothing. 
        
    Returns
    ----------
    Type: array.
    
    '''

    return Smooth(data, window_size, times, edge_mode, axis).moving_average()