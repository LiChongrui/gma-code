# -*- coding: utf-8 -*-
"""
一些数学运算的相关算法。
"""

from gma.algorithm.arrmt.utils import *
from functools import partial

class FOperation(KernelOperation):
    
    def __init__(self, Data, Kernel = 3, NoData = None):
        '''初始化数据核'''

        self.Kernel = Kernel
        self.Data = ToNumericArray(Data)
        FOperation._Kernel(self)
        self.NoData = NoData
        FOperation._ADNoData(self)
        KernelOperation.__init__(self, self.Data, self.KernelSize, self.NoData)
        self.ND = self.Data.ndim
        if self.ND < 2:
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
        
        # 检查核大小
        MK = np.max(self.Data.shape[-2:])
        if MK < self.KernelSize:
            raise ValueError(f'滤波核大小超过了计算维度的最大值 {MK}。配置值：{self.KernelSize}！')
            
    def _ADNoData(self):
        '''适应数据'''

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
            
            Out = self.FUN(KOD)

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
        self.FUN = partial(OperationFUN(Method), axis = 1, keepdims = True)
        
        if self.KernelSize == 1:
            return self.Data
        
        BOut = FOperation._CAL(self)
        
        # 切除增加的数组
        BOut = eval(f'BOut[{":," * (self.ND - 2)}:-self.PadNUM, :-self.PadNUM]')      
        BOut[self.LOC] = self.NoData
        return BOut
    
    def _GaussM(self, D, GK):
        '''高斯滤波运算'''
        self.Kernel = GK.reshape(self.KernelSize ** 2, 1, order = 'F')
        
        GMD = D * self.Kernel
        
        FUN = partial(OperationFUN(Method = 'Sum'), axis = 1, keepdims = True)
        
        return FUN(GMD)  
    
    def GaussBlur(self):
        '''高斯滤波。'''

        if self.KernelSize == 1:
            return self.Data
        
        # 生成高斯核
        GK = GaussKernel(KernelSize = self.KernelSize, Sigma = 1, STimes = 3)

        self.FUN = partial(FOperation._GaussM, self, GK = GK)

        BOut = FOperation._CAL(self)
        
        # 切除增加的数组
        BOut = eval(f'BOut[{":," * (self.ND - 2)}:-self.PadNUM, :-self.PadNUM]')      
        BOut[self.LOC] = self.NoData
        
        return BOut        
    