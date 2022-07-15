# -*- coding: utf-8 -*-
"""
一些数学运算的相关算法。
"""

from gma.algorithm.arrmt.utils import *

class FOperation(KernelOperation):
    
    def __init__(self, Data, Kernel = 3, NoData = None):
        '''初始化数据核'''
        
        self.Kernel = Kernel
        self.Data = Data
        FOperation._Kernel(self)
        self.NoData = NoData
        FOperation._ADNoData(self)
        KernelOperation.__init__(self, self.Data, self.KernelSize, self.NoData)
        if self.Data.ndim < 2:
            raise TypeError(f'滤波数组至少为 2 维！输入维度 {self.Data.ndim} !')  
        
    def _Kernel(self):
        '''滤波核初始化'''
        RE = '滤波核必须为正奇数或正奇数形状的数组！'
        if isinstance(self.Kernel, int):
            if self.Kernel <= 0 or self.Kernel % 2 != 1:
                raise ValueError(RE)
            self.KernelSize = self.Kernel
            self.Kernel = np.ones([self.KernelSize, self.KernelSize])
        else:
            self.Kernel = ToNumericArray(self.Kernel)
            if self.Kernel.ndim == 2:
                KShape = self.Kernel.shape
                if KShape[0] != KShape[1] or (KShape[0] <= 0 or KShape[0] % 2 != 1):
                    raise ValueError(RE)  
            else:
                raise ValueError(RE)
            self.KernelSize = KShape[0] 
        
            
    def _ADNoData(self):
        '''适应数据'''
        self.Data = ToNumericArray(self.Data)
        
        if self.KernelSize > 33:
            raise ValueError(f'为不影响性能，gma 限制滤波核大小最大为 33！配置值 {self.KernelSize}！')

        # 标记异常数据
        if np.isnan(self.NoData):
            self.LOC = np.where(np.isnan(self.Data))
        elif np.isinf(self.NoData):
            self.LOC = np.where(np.isinf(self.Data))
        else:
            self.LOC = np.where(self.Data == self.NoData)
        DT = self.Data.dtype

        if isinstance(self.NoData, (int, float)):
            pass
        elif self.NoData is None:
            if DT in [np.float32, np.float16, np.float64]:
                self.NoData = np.nan
            elif DT in [np.int8, np.int16, np.int64, np.uint8,np.uint16, np.uint64]:
                self.NoData = np.iinfo(DT).min
            else:
                self.NoData = 0
        else:
            raise ValueError('NoData 必须为数值！')     
         
        # 扩展数据
        self.PadNUM = self.KernelSize // 2

        NDIM = self.Data.ndim
        if NDIM <= 2:
            PD = [(self.PadNUM,0)] * NDIM
        else:
            PD = [(0,0)] * NDIM
            PD[-2:] = [(self.PadNUM,0)] * 2
            
        self.Data = np.pad(self.Data, PD, constant_values = self.NoData)
             
    def _CAL(self):
        # 生成输出数组
        BOut = np.full(self.SHP, self.NoData, self.DT)

        ## 计算
        for s in np.ndindex(*self.Data.shape[:-2], self.KernelSize, self.KernelSize):
            # 按照后两维方式计算
            if self.ND > 2:
                DSlice = f'{s[:-2]}, {s[-2]}:, {s[-1]}:'
                PutV = f'{s[:-2]}, {s[-2]}::{self.KernelSize}, {s[-1]}::{self.KernelSize}'
            else:
                DSlice = f'{s[-2]}:, {s[-1]}:'
                PutV = f'{s[-2]}::{self.KernelSize}, {s[-1]}::{self.KernelSize}'
  
            D = eval(f'self.Data[{DSlice}]')
            D = np.ma.masked_values(D, self.NoData)

            KO = KernelOperation(D, self.KernelSize, self.NoData)
            KOD = KO._ChangeArrayTo3D()
            
            Out = self.FUN(KOD, axis = 1, keepdims = True)

            ## 还原
            Out = KO._RestoreReshape(Out)

            if np.ma.is_masked(Out):
                Out = Out.filled(self.NoData)
            if Out.ndim == 1:
                Out = Out.reshape(eval(f'BOut[{PutV}].shape'))
            exec(f'BOut[{PutV}] = Out')
        
        return BOut
             
    def Blur(self, Method = 'Mean'):
        '''普通滤波。按照后两维方式计算。'''
        self.FUN = OperationFUN(Method)
        
        self.ND = self.Data.ndim
        if self.KernelSize == 1:
            return self.Data
        
        BOut = FOperation._CAL(self)
        
        # 切除增加的数组
        BOut = eval(f'BOut[{":," * (self.ND - 2)}:-self.PadNUM, :-self.PadNUM]')      
        BOut[self.LOC] = self.NoData
        return BOut
    
    
    # def GaussBlur(self):
    #     '''高斯滤波。'''
    #     if self.KernelSize == 1:
    #         return self.Data
        
    #     # 生成卷积核
    #     GK = GaussKernel(KernelSize = 3, Sigma = 1, STimes = 3)
    #     # 扩展卷积核到维度
    #     self.ND = self.Data.ndim
    #     if self.ND > 2:
    #         GK = GK.reshape(*[1] * (self.ND - 2), *GK.shape)

    #     FOperation._CONADDData(self)

    #     return signal.convolve(self.Data, GK, mode = "valid") 
    
    
    # def _CONADDData(self):
    #     '''对于卷积运算来说，_ADNoData 添加的数据不足，这里继续添加。'''

    #     CONPadNUM = self.KernelSize - self.KernelSize // 2 - 1

    #     NDIM = self.Data.ndim
    #     if NDIM <= 2:
    #         PD = [(CONPadNUM, 0)] * NDIM
    #     else:
    #         PD = [(0,0)] * NDIM
    #         PD[-2:] = [(CONPadNUM,0)] * 2
            
    #     self.Data = np.pad(self.Data, PD, constant_values = self.NoData)          
    