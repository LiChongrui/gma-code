# -*- coding: utf-8 -*-
"""
"""
import numpy as np
from gma.algorithm.calindex import INITArray
from gma.algorithm.climate.utils import *
from gma.algorithm.climate import static

def SPEI(PRE, PET, Axis = None, Scale = 1):
    '''计算SPEI'''
    C0, C1, C2, d1, d2, d3 = static._SPEIC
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

    ### 以下为节约内存并提高效率
    # 展开数组
    Shape = WBInScaleData.shape
    DL = Shape[Axis]
    
    WBInScaleData = np.swapaxes(WBInScaleData, 0, Axis)
    S = WBInScaleData.shape
    S0, S1 = S[0], np.prod(S[1:])
    WBInScaleData.resize((S0, S1))
    
    # 每次切片的长度
    SPLen = 4000 ** 2 // DL + 1
    
    ####
    
    def _CALSPEI(WBID):
        '''计算SPEI'''
        # 1.计算参数
        PF = ParameterFitting(WBID, 0)
        Alpha, Beta, Gamma1 = PF.LogLogistic()

        # 2.计算SPEI
        ## 2.1 计算累积概率
        P = 1 - 1 / (1 + (Alpha / (WBID - Gamma1)) ** Beta)
        LOCMAX = P > 0.5
        P = np.where(P > 0.5, 1 - P, P)
        ## 2.2 计算 SPEI
        W = np.sqrt(-2 * np.log(P))
        SPEIR = W - (C0 + C1 * W + C2 * W ** 2) / (1 + d1 * W + d2 * W ** 2 + d3 * W ** 3)
        SPEIR = np.where(LOCMAX, -SPEIR, SPEIR)
        return SPEIR
    
    SPEIInScale = np.zeros((S0, S1))
    for i in range(0, S1, SPLen):
        SPEIInScale[:, i: i + SPLen] = _CALSPEI(WBInScaleData[:, i: i + SPLen])
    
    ### 还原切片和形状
    SPEIInScale.resize(S)
    SPEIInScale = np.swapaxes(SPEIInScale, Axis, 0)

    return np.concatenate((WBInScaleNan, SPEIInScale), axis = Axis, dtype = PRE.dtype)