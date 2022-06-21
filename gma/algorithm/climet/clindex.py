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
    if np.nanmin(Data) < 0:
        Data = Data - np.nanmin(Data)
        # Data = Data + 1000
    # 计算 0 值概率并填充 0 值 为 NaN
    Zeros = np.expand_dims((Data == 0).sum(axis = Axis), axis = Axis)
    ProbabilitiesOfZero = Zeros / Data.shape[Axis]
    Data[Data == 0] = np.nan

    Alphas, Betas = ParameterFitting(Data, Axis = Axis).Gamma()
    # 使用gamma CDF 查找 gamma 概率值
    GammaProbabilities = stats.gamma.cdf(Data, a = Alphas, scale = Betas)
    
    Probabilities = ProbabilitiesOfZero + (1 - ProbabilitiesOfZero) * GammaProbabilities
    
    return Probabilities 

def LogLogisticCP(Data, Axis):
    '''Log-Logistic 分布累积概率；三参数由 概率加权距 拟合。'''
    PF = ParameterFitting(Data, Axis)
    Alpha, Beta, Gamma1 = PF.LogLogistic()
     
    # Probabilities = 1 / (1 + (Alpha / (PF.Data - Gamma1)) ** Beta)
    Probabilities = stats.fisk.cdf(PF.Data, Beta, loc = Gamma1, scale = Alpha)

    return Probabilities


def _ReshapeAndExtend(Data, Axis, Periodicity):
    '''更改输入数据维度为 （Axis / Periodicity, Periodicity, X, Y ...），并补充末尾缺失数据'''
    # 交换设置轴到 0 
    if Data.ndim > 1:
        Data = np.swapaxes(Data, 0, Axis)
        S = Data.shape
        S0, S1 = S[0], np.prod(S[1:], dtype = int)
        Data = Data.reshape((S0, S1))
    else:
        Data = np.expand_dims(Data, -1)
    
    # 填充不足 Data.shape[0] / Periodicity
    B = Data.shape[0] % Periodicity
    PW = 0 if B == 0 else Periodicity - B
    
    Data = np.pad(Data, ((0, PW), (0,0)), mode = "constant", constant_values = np.nan)
    
    # 更改为目标维度（3维）
    PeriodicityTimes = Data.shape[0] // Periodicity 
    
    return Data.reshape(PeriodicityTimes, Periodicity, Data.shape[1])

def _RestoreReshapeAndExtend(Data, Axis, Shape):
    '''对 _ReshapeAndExtend 修改的维度和数据进行还原'''
    # 还原为原始维度（2维）
    Data = Data.reshape(np.prod(Data.shape[:2]), *Data.shape[2:])

    # 去除尾部填充值
    Data = Data[:Shape[Axis]]

    # 还原到初始状态
    SHP = list(Shape)
    SHP.pop(Axis)
    SHP = [Shape[Axis]] + SHP

    Data = Data.reshape(SHP)
    Data = np.swapaxes(Data, Axis, 0)
    
    return Data
    
#################################### SPEI
# def _CALSPEI(Data, Probabilities):
#     '''计算SPEI(废弃)'''
#     C0, C1, C2, d1, d2, d3 = static._SPEIC
#     # 1.计算累积概率
#     LOCMAX = Probabilities > 0.5
#     Probabilities = np.where(Probabilities > 0.5, 1 - Probabilities, Probabilities)
    
#     # 2.计算 SPEI
#     W = np.sqrt(-2 * np.log(Probabilities))
#     SPEIR = W - (C0 + C1 * W + C2 * W ** 2) / (1 + d1 * W + d2 * W ** 2 + d3 * W ** 3)
#     SPEIR = np.where(LOCMAX, -SPEIR, SPEIR)
#     return SPEIR


def _Compute(Data, Axis, Scale, Periodicity, Distribution):
    '''自动计算'''
    # 0.数据准备
    DP = DataPreparation(Data, Axis) 
    SHP = DP.Data.shape
    Axis = DP.Axis
    # 1.计算尺度
    WBInScale = DP.SumScale(Scale)

    if Scale > WBInScale.shape[Axis] or Scale > Periodicity:
        return np.full(WBInScale.shape, np.nan)
    
    # 2.更改输入数据维度为 （Axis / Periodicity, Periodicity, X, Y ...）
    WBInScale = _ReshapeAndExtend(WBInScale, Axis, Periodicity)
    
    # 3.计算累积概率
    Probabilities = eval(f'{Distribution}CP')(WBInScale, 0)
    if SHP[Axis] <= Periodicity:
        Probabilities = np.expand_dims(Probabilities, 0)
    elif Periodicity == 1:
        Probabilities = np.expand_dims(Probabilities, 1)
        
    # 4.生成结果
    OutInScale = stats.norm.ppf(Probabilities) 

    # 5.还原数据
    OutInScale = _RestoreReshapeAndExtend(OutInScale, Axis, SHP)    
    
    return OutInScale
    

def SPEI(PRE, PET, Axis = None, Scale = 1, Periodicity = 12):
    '''计算SPEI'''
    PRE, PET = INITArray(PRE, PET)
    WB = np.subtract(PRE, PET, dtype = PRE.dtype)
    
    SPEIInScale = _Compute(WB, Axis, Scale, Periodicity, 'LogLogistic')
    
    return SPEIInScale

#################################### SPI

def SPI(PRE, Axis = None, Scale = 1, Periodicity = 12):
    '''计算 SPI'''
    # 0.数据准备
    # DP = DataPreparation(PRE, Axis) 
    # Axis = DP.Axis
    # # 1.计算尺度
    # WBInScale = DP.SumScale(Scale)
    # if Scale > WBInScale.shape[Axis] or Scale > Periodicity:
    #     return np.full(WBInScale.shape, np.nan)
    
    # # 2.更改输入数据维度为 （Axis / Periodicity, Periodicity, X, Y ...）
    # WBInScale = _ReshapeAndExtend(WBInScale, Axis, Periodicity)
    
    # # WBInScaleNan, WBInScaleData = np.split(WBInScale, (Scale - 1,), axis = Axis)
    # # if WBInScaleData.shape[Axis] < 3:
    # #     return np.full(WBInScale.shape, np.nan)
    
    # # 3.计算累积概率
    # Probabilities = GammaCP(WBInScale, 0)
    # if DP.Data.shape[Axis] <= Periodicity:
    #     Probabilities = np.expand_dims(Probabilities, 0)

    # SPIInScale = stats.norm.ppf(Probabilities) 
    
    # # 5.还原数据
    # SPIInScale = _RestoreReshapeAndExtend(SPIInScale, Axis, DP.Data.shape)
    
    SPIInScale = _Compute(PRE, Axis, Scale, Periodicity, 'Gamma')
    
    return SPIInScale


