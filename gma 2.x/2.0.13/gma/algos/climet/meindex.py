# -*- coding: utf-8 -*-
"""
气象指数。
"""

from .base import np, ToNumericArray, ToNumArraysWithSameShape, ValueType

class PreET0Idx:
    ''' 降水-蒸散 指数 '''
    def __init__(self, PRE, ET0, Axis = None):

        ## 初始化计算数据
        self.PRE, self.ET0 = ToNumArraysWithSameShape(PRE, ET0)
        if Axis is None:
            self.PRE = self.PRE.flatten()
            self.ET0 = self.ET0.flatten()
            self.BaseAxis = 0
        else:
            self.BaseAxis = Axis
            self.PRE = self.PRE.swapaxes(0, self.BaseAxis)
            self.ET0 = self.ET0.swapaxes(0, self.BaseAxis)

        self.shape = self.PRE.shape

    def CWDI(self, Weights = [0.3, 0.25, 0.2, 0.15, 0.1], DurationPerWeight = 10):

        Weights = ToNumericArray(Weights).flatten()
        DurationPerWeight = ValueType(DurationPerWeight, 'pint')

        ## 确定每个计算单元所需的数据长度（0轴上）
        XLen = len(Weights) * DurationPerWeight

        ## 输出数组
        CWDIResult = np.full(self.shape, np.nan)

        ## 循环 XLen 次，计算每个位置的结果
        for i in range(XLen):

            ## 每 XLen 个数据为一组，末尾不足 XLen 的数据本轮计算时被丢弃
            DNum = (self.shape[0] - i) % XLen
            DEnd = self.shape[0] - DNum
            CPRE, CET0 = self.PRE[i:DEnd], self.ET0[i:DEnd]
            
            ## 每 DurationPerWeight 个数据为一组，计算累加值，以及iCWDI
            NewShape = (CPRE.shape[0] // DurationPerWeight, DurationPerWeight, 
                        *CPRE.shape[1:])
            CPRE = CPRE.reshape(NewShape).sum(axis = 1)
            CET0 = CET0.reshape(NewShape).sum(axis = 1)
            iCWDI = (1 - CPRE / CET0) * 100
            iCWDI[iCWDI < 0] = 0

            ## 每 len(Weights) 个数据为一组，计算 CWDI
            iCWDI = iCWDI.reshape(iCWDI.shape[0] // len(Weights), len(Weights), *iCWDI.shape[1:])
            DWeights = Weights[None, :, *([None] * (iCWDI.ndim - 2))]
            CWDI = (iCWDI * DWeights).sum(axis = 1)

            CWDIResult[(i + XLen - 1)::XLen] = CWDI

        return CWDIResult.swapaxes(0, self.BaseAxis)
    
class PreIdx:
    ''' 降水 指数 '''
    def __init__(self, PRE, Axis = None):

        ## 初始化计算数据
        self.PRE = ToNumArraysWithSameShape(PRE)
        if Axis is None:
            self.PRE = self.PRE.flatten()
            self.BaseAxis = 0
        else:
            self.BaseAxis = Axis
            self.PRE = self.PRE.swapaxes(0, self.BaseAxis)
        self.shape = self.PRE.shape
        
    
    def SWAP(self, ):
        ''''''
        
        
    
    
    