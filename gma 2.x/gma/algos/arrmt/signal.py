# -*- coding: utf-8 -*-
"""
一些数学运算的相关算法。
"""

from ..core.iplib import np, signal
from ..core.arrpro import UAxisInit
from ..core.check import ValueType

class SmoothUtils:
    
    def __init__(self, Data, WindowSize, Times = 1, EdgeMode = 'interp', Axis = None):
        '''初始化 平滑参数'''
        self.Data, self.Axis = UAxisInit(Data, Axis)
  
        WindowSize = ValueType(WindowSize, 'pint')
        MaxWindowS = self.Data.shape[self.Axis]
        self.WindowSize = np.clip(WindowSize, 1, MaxWindowS)

        self.Times = ValueType(Times, 'pint')       
        
        Modes = ['mirror', 'nearest', 'wrap', 'interp']
        if EdgeMode not in Modes:
            raise ValueError(f'The Mode {EdgeMode} is incorrect. Please select one from {Modes}!' )
            
        self.EdgeMode = EdgeMode   
             
class Smooth(SmoothUtils):
    '''数据平滑（滤波）。'''
    def __init__(self, Data, WindowSize, Times = 1, EdgeMode = 'interp', Axis = None):
        super().__init__(Data, WindowSize, Times, EdgeMode, Axis)
        
    def _SmoothBase(self, Polyorder = 2, Delta = 1):
        '''基础平滑'''
        if np.isnan(self.Data).sum() == self.Data.size:
            return np.full(self.Data.shape, np.nan)

        SGData = self.Data
        for i in range(self.Times):
            SGData = signal.savgol_filter(SGData, self.WindowSize, Polyorder,
                                          delta = Delta,
                                          mode = self.EdgeMode, axis = self.Axis)
        return SGData

    def SavitzkyGolay(self, Polyorder = 2, Delta = 1):
        '''【Savitzky-Golay】。利用 SavitzkyGolay 方法对数据进行平滑。'''
        Polyorder = ValueType(Polyorder, 'uint')
        if Polyorder >= self.WindowSize:
            Polyorder = self.WindowSize - 1
        Delta = ValueType(Delta, 'preal') 
        
        SGData = self._SmoothBase(Polyorder = Polyorder, Delta = Delta)
        
        return SGData

    def MovingAverage(self):
        '''【滑动平均】平滑。'''
        MAData = self._SmoothBase(Polyorder = 1, Delta = 1)
        
        return MAData
