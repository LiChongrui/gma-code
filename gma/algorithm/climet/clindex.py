# -*- coding: utf-8 -*-
"""
"""
import numpy as np
from gma.algorithm.core.arraypro import INITArray
from gma.algorithm.climet.utils import *
from gma.algorithm.climet import static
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

#################################### SPEI
def _CALSPEI(WBID):
    '''计算SPEI'''
    C0, C1, C2, d1, d2, d3 = static._SPEIC
    # 1.计算参数
    PF = ParameterFitting(WBID, 0)
    Alpha, Beta, Gamma1 = PF.LogLogistic()
    
    # 2 计算累积概率
    P = 1 - 1 / (1 + (Alpha / (WBID - Gamma1)) ** Beta)
    LOCMAX = P > 0.5
    P = np.where(P > 0.5, 1 - P, P)
    
    # 3 计算 SPEI
    W = np.sqrt(-2 * np.log(P))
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
    WBInScale = DP.SumScale(Scale)
    if Scale > WBInScale.shape[Axis]:
        return np.full(WBInScale.shape, np.nan)
    WBInScaleNan, WBInScaleData = np.split(WBInScale, (Scale - 1,), axis = Axis)
    if WBInScaleData.shape[Axis] < 3:
        return np.full(WBInScale.shape, np.nan)

    SPEIInScale = _SliceCAL(WBInScaleData, Axis, '_CALSPEI')

    return np.concatenate((WBInScaleNan, SPEIInScale), axis = Axis, dtype = PRE.dtype)

####################################







