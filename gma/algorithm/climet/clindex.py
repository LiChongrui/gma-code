# -*- coding: utf-8 -*-
"""
"""
import numpy as np
from gma.algorithm.core.arraypro import INITArray
from gma.algorithm.climet.utils import *
from gma.algorithm.climet import static
from scipy import stats
np.seterr(all = 'ignore')


def _SliceCAL(Data, Axis, CALMethod):
    '''切片运算'''
    ### 为节约内存并提高效率
    # 展开数组
    Shape = Data.shape
    DL = Shape[Axis]
    
    WBInScaleData = np.swapaxes(Data, 0, Axis)
    S = WBInScaleData.shape
    S0, S1 = S[0], np.prod(S[1:], dtype = int)
    WBInScaleData = WBInScaleData.reshape((S0, S1))
    
    # 每次切片的长度
    SPLen = 2000 ** 2 // DL + 1
    ####
    
    CALResult = np.zeros((S0, S1))
    for i in range(0, S1, SPLen):
        CALResult[:, i: i + SPLen] = eval(CALMethod)(WBInScaleData[:, i: i + SPLen])
    
    ### 还原切片和形状
    CALResult.resize(S)
    CALResult = np.swapaxes(CALResult, Axis, 0)
    
    return CALResult

#################################### 累积概率计算
def GammaCP(Data, Axis):
    '''gamma 分布累积概率'''
    PF = ParameterFitting(Data, Axis = Axis)
    Data = PF.Data
    Axis = PF.Axis
    
    # 计算 0 值概率并填充 0 值 为 NaN
    Zeros = np.expand_dims((Data == 0).sum(axis = Axis), axis = Axis)
    ProbabilitiesOfZero = Zeros / Data.shape[Axis]
    Data[Data == 0] = np.NaN

    Alphas, Betas = ParameterFitting(Data, Axis = Axis).Gamma()
    # 使用gamma CDF 查找 gamma 概率值
    GammaProbabilities = stats.gamma.cdf(Data, a = Alphas, scale = Betas)
    
    Probabilities = ProbabilitiesOfZero + (1 - ProbabilitiesOfZero) * GammaProbabilities
    
    return Probabilities

    # 给出数据点在 gamma 分布是概率为 Probabilities 对应的 X 
    return stats.norm.ppf(Probabilities)  

def LogLogisticCP(Data, Axis):
    '''Log-Logistic 分布累积概率'''
    PF = ParameterFitting(Data, Axis)
    Alpha, Beta, Gamma1 = PF.LogLogistic()
    
    Probabilities = 1 - 1 / (1 + (Alpha / (Data - Gamma1)) ** Beta)

    return Probabilities
    
#################################### SPEI
def _CALSPEI(WBID):
    '''计算SPEI'''
    C0, C1, C2, d1, d2, d3 = static._SPEIC
    # 1.计算累积概率
    Probabilities = LogLogisticCP(WBID, 0)
    LOCMAX = Probabilities > 0.5
    Probabilities = np.where(Probabilities > 0.5, 1 - Probabilities, Probabilities)
    
    # 2.计算 SPEI
    W = np.sqrt(-2 * np.log(Probabilities))
    SPEIR = W - (C0 + C1 * W + C2 * W ** 2) / (1 + d1 * W + d2 * W ** 2 + d3 * W ** 3)
    SPEIR = np.where(LOCMAX, -SPEIR, SPEIR)
    return SPEIR

    
def SPEI(PRE, PET, Axis = None, Scale = 1):
    '''计算SPEI'''
    PRE, PET = INITArray(PRE, PET)
    WB = np.subtract(PRE, PET, dtype = PRE.dtype)
    # 0.数据准备
    DP = DataPreparation(WB, Axis) 
    Axis = DP.Axis
    # 1.计算尺度
    WBInScale = DP.SumScale(Scale)
    if Scale > WBInScale.shape[Axis]:
        return np.full(WBInScale.shape, np.nan)
    WBInScaleNan, WBInScaleData = np.split(WBInScale, (Scale - 1,), axis = Axis)
    if WBInScaleData.shape[Axis] < 3:
        return np.full(WBInScale.shape, np.nan)

    SPEIInScale = _SliceCAL(WBInScaleData, Axis, '_CALSPEI')

    return np.concatenate((WBInScaleNan, SPEIInScale), axis = Axis, dtype = PRE.dtype)

#################################### SPI

def _CALSPI(WBID):
    '''计算SPEI'''
    # 1.计算累积概率
    Probabilities = GammaCP(WBID, 0)
    SPIR  = stats.norm.ppf(Probabilities)  
    return SPIR

def SPI(PRE, Axis = None, Scale = 1, Periodicity = 12):
    '''计算 SPI'''
    # 0.数据准备
    DP = DataPreparation(PRE, Axis) 
    Axis = DP.Axis
    # 1.计算尺度
    WBInScale = DP.SumScale(Scale)
    if Scale > WBInScale.shape[Axis]:
        return np.full(WBInScale.shape, np.nan)
    WBInScaleNan, WBInScaleData = np.split(WBInScale, (Scale - 1,), axis = Axis)
    if WBInScaleData.shape[Axis] < 3:
        return np.full(WBInScale.shape, np.nan)
    
    # 2.计算累计概率
    SPIInScale = _SliceCAL(WBInScaleData, Axis, '_CALSPI')
    
    return np.concatenate((WBInScaleNan, SPIInScale), axis = Axis, dtype = PRE.dtype)


