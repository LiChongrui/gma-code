# -*- coding: utf-8 -*-

import numpy as np
from scipy import special, signal
from gma.algorithm.mathematics import ToNumericArray

class DataPreparation:
    
    def __init__(self, Data, Axis = None):

        self.Data = ToNumericArray(Data)
        if self.Data.dtype not in [np.float32, np.float16, np.float64]:
            self.Data = self.Data.astype(np.float32)
        
        if self.Data.size == 1:
            self.Data = np.array([self.Data])

        DataPreparation.__Axis__(self, Axis)
        
    def __Axis__(self, Axis):
        '''检查轴设置。若为 None 则将所有数据展开到 1 维！'''
        if Axis is None:  
            self.Data = self.Data.flatten()
            self.Axis = 0           
        elif isinstance(Axis, int):
            DNdim = self.Data.ndim

            if Axis not in list(range(-DNdim, DNdim)):
                InfoM = f'Range {-DNdim} ~ {DNdim - 1}'  
                raise ValueError(f'Axis setting error. Support setting {InfoM} . Set value: {Axis}!')
            else:
                self.Axis = Axis
        else:
            raise ValueError(f'The axis type is set incorrectly. Set value: {Axis}!')
        
    def SumScale(self, Scale = 1):
        '''对水分平衡进行尺度累积'''
        if isinstance(Scale, int):
            if Scale <= 0:
                raise ValueError('Time scale value must be a positive integer!')
        else:
            raise ValueError('Time scale value must be a positive integer!')   
                  
        if Scale == 1:
            return self.Data

        Shape = list(self.Data.shape)
        if Shape[self.Axis] < Scale:
            return np.full(Shape, np.nan)
        else:
            Shape = self.Data.ndim * [1] 
            Shape[self.Axis] = Scale

        # 离散卷积求和
        SlidingSums = signal.convolve(self.Data, np.ones(Shape), mode = "valid")
        # 舍弃的 nan 数组
        # Shape[self.Axis] = Scale - 1
        # Full = np.full(Shape, np.nan)
        # return np.concatenate((Full, SlidingSums), axis = self.Axis, dtype = self.Data.dtype)
        PWidth = self.Data.ndim * [(0,0)] 
        PWidth[self.Axis] = (Scale - 1, 0)
        
        return np.pad(SlidingSums, PWidth, mode = "constant", constant_values = np.nan)
    
class ParameterFitting(DataPreparation):
    
    def __init__(self, Data, Axis = None):
        DataPreparation.__init__(self, Data, Axis)
        
    def _PWD(self):
        '''概率加权距'''
        PWD = np.sort(self.Data, axis = self.Axis)
        N = PWD.shape[self.Axis]
        i = np.linspace(1, N, N)
        Ndim = self.Data.ndim
        def _LD(p): 
            LD = (1 - (i - 0.35) / N) ** p
            LDNew = np.expand_dims(LD, list(np.arange(1, Ndim, dtype = int))).swapaxes(0, self.Axis)
            return np.nanmean(LDNew * PWD, axis = self.Axis, dtype = self.Data.dtype, keepdims = True)
        
        return [_LD(p) for p in range(3)]
        
    def LogLogistic(self):
        '''Log-Logistic 分布三参数拟合！'''
        W0, W1, W2 = ParameterFitting._PWD(self)
        
        Beta = (2 * W1 - W0) / (6 * W1 - W0 - 6 * W2)
        Alpha = (W0 - 2 * W1) * Beta / (special.gamma(1 + (1 / Beta)) * special.gamma(1 - (1 / Beta)))
        Gamma1 = W0 - Alpha * (special.gamma(1 + ( 1 / Beta)) * special.gamma(1 - (1 / Beta)))
        
        return Alpha, Beta, Gamma1
    
    def Gamma(self):
        '''gamma 分布的参数'''
        Mean = np.nanmean(self.Data, axis = self.Axis, keepdims = True)
        LogMean = np.log(Mean)
        
        Logs = np.log(self.Data)
        MeanLogs = np.nanmean(Logs, axis = self.Axis, keepdims = True)
        a = LogMean - MeanLogs
        Alphas = (1 + np.sqrt(1 + 4 * a / 3)) / (4 * a)
        Betas = Mean / Alphas
        return Alphas, Betas
    
def IsLeap(Year):
    """判断是否为如年！"""
    if isinstance(Year, int) is False:
        raise ValueError('The year should be an integer!')
    return Year % 4 == 0 and (Year % 100 != 0 or Year % 400 == 0)
    