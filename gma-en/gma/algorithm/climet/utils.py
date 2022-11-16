# -*- coding: utf-8 -*-

from scipy import special
from ..mathematics import *
from .static import *

class DataPreparation:
    
    def __init__(self, Data, Axis = None):

        self.Data, self.Axis = UAxisInit(Data, Axis)
        if self.Data.dtype not in [np.float32, np.float16, np.float64]:
            self.Data = self.Data.astype(np.float32)
            
        # 由于 ToNumericArray 函数调整，这里已经不需要了
        # if self.Data.size == 1:
        #     self.Data = np.array([self.Data])

    #     DataPreparation.__Axis__(self, Axis)
    
    # def __Axis__(self, Axis):
    #     '''检查轴设置。若为 None 则将所有数据展开到 1 维！'''
    #     if Axis is None:  
    #         self.Data = self.Data.flatten()
    #         self.Axis = 0           
    #     elif isinstance(Axis, int):
    #         DNdim = self.Data.ndim

    #         if Axis not in list(range(-DNdim, DNdim)):
    #             InfoM = f'Range {-DNdim} ~ {DNdim - 1}'  
    #             raise ValueError(f'Axis setting error. Support setting {InfoM} . Set value: {Axis}!')
    #         else:
    #             self.Axis = Axis
    #     else:
    #         raise ValueError(f'The axis type is set incorrectly. Set value: {Axis}!')
        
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
        
    def LMoment(self):
        '''Log-Logistic 分布：L-矩估计法拟合 Alpha, Beta, Gamma 参数！'''
        W0, W1, W2 = ParameterFitting._PWD(self)
        
        Beta = (2 * W1 - W0) / (6 * W1 - W0 - 6 * W2)
        Alpha = (W0 - 2 * W1) * Beta / (special.gamma(1 + (1 / Beta)) * special.gamma(1 - (1 / Beta)))
        Gamma1 = W0 - Alpha * (special.gamma(1 + ( 1 / Beta)) * special.gamma(1 - (1 / Beta)))
        
        return Alpha, Beta, Gamma1
    
    def MLE(self):
        '''Gamma 分布：最大似然法拟合 Alphas, Betas 参数！'''
        Mean = np.nanmean(self.Data, axis = self.Axis, keepdims = True)
        LogMean = np.log(Mean)
        
        Logs = np.log(self.Data)
        MeanLogs = np.nanmean(Logs, axis = self.Axis, keepdims = True)
        a = LogMean - MeanLogs
        Alphas = (1 + np.sqrt(1 + 4 * a / 3)) / (4 * a)
        Betas = Mean / Alphas
        return Alphas, Betas
    
    def _LM2(self):
        '''L-矩估计法（2）的前三组样本！'''
        Values = np.sort(self.Data, axis = self.Axis)
        
        L = Values.shape[self.Axis]
        Range = np.array(np.arange(L), ndmin = Values.ndim).swapaxes(-1, self.Axis)
        
        S0 = np.nanmean(Values, axis = self.Axis, keepdims = True)
        S1 = np.nansum(Range * Values, axis = self.Axis, keepdims = True)
        S2 = np.nansum((Range-1) * Range * Values, axis = self.Axis, keepdims = True)

        IL = np.count_nonzero(~np.isnan(Values), axis = self.Axis, keepdims = True)

        S1 = S1 / ((IL - 1) * IL)
        S2 = S2 / (((IL - 1) * IL) * (IL - 2))
        
        S2 = S0 + 6 * (S2 - S1)
        S1 = -S0 + 2 * S1

        return np.array([S0, S1, S2 / S1])

    def LMoment2(self):
        '''Pearson3 分布：L-矩估计法拟合 Loc, Scale, Skew 参数！'''
        LM2 = self._LM2()
    
        Loc = LM2[0]
        
        Scale = np.full(LM2[1].shape, np.nan)
        Skew = Scale.copy()
        
        T3 = np.abs(LM2[2])
        
        # 第一组
        L1 = T3 < 1e-6
        Scale[L1] = LM2[1][L1] * np.sqrt(np.pi)
        Skew[L1] = 0
        
        # 第二组
        Alpha = Scale.copy()
        L2 = (T3 >= 1e-6) & (T3 < 0.333333333)
        TL2 = np.pi * 3 * T3[L2] ** 2
        Alpha[L2] = (1.0 + (c1 * TL2)) / (TL2 * (1.0 + (TL2 * (c2 + (TL2 * c3)))))
        
        L3 = T3 >= 0.333333333
        TL3 = 1 - T3[L3]
        Alpha[L3] = TL3 * (d1 + (TL3 * (d2 + (TL3 * d3)))) / (1.0 + (TL3 * (d4 + (TL3 * (d5 + (TL3 * d6))))))
        
        L = T3 >= 1e-6
        AlphaRoot = np.sqrt(Alpha[L])
        Beta = np.sqrt(np.pi) * LM2[1][L] * np.exp(special.loggamma(Alpha[L]) - special.loggamma(Alpha[L] + 0.5))
        Scale[L] = Beta * AlphaRoot
        Skew[L] = 2.0 / AlphaRoot
        Skew[LM2[2] < 0] = -Skew[LM2[2] < 0]
        
        return Loc, Scale, Skew

def IsLeap(Year):
    """判断是否为如年！"""
    if isinstance(Year, int) is False:
        raise ValueError('The year should be an integer!')
    return Year % 4 == 0 and (Year % 100 != 0 or Year % 400 == 0)
    
def GetDistribution(Distribution):
    '''获取分布'''
    if Distribution in Distributions:
        pass
    else:
        raise ValueError(f'Please select the distribution from {", ".join(Distributions)}!')
    return Distribution
