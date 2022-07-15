# -*- coding: utf-8 -*-

import numpy as np
from gma.algorithm.core.arraypro import *
np.seterr(all = 'ignore')

def OperationFUN(Method = 'Mean'):
    '''确定运算函数'''
    
    NUMPYM = ['Mean', 'Max', 'Min', 'Sum', 'Median', 'Prod']
    
    if Method in NUMPYM:
        FUN = eval(f'np.nan{Method.lower()}')
    else:
        raise TypeError(f'不支持的运算方法 {Method}！请从 {"，".join(NUMPYM)} 中选择！')
                   
    return FUN

def GaussKernel(KernelSize = 3, Sigma = 1, STimes = 3):
    '''生成高斯核'''
    
    SSigma = STimes * Sigma
    X = np.linspace(-SSigma, SSigma, KernelSize)
    Y = np.linspace(-SSigma, SSigma, KernelSize)
    x, y = np.meshgrid(X, Y)

    Gauss = 1 / (2 * np.pi * Sigma ** 2) * np.exp(- (x ** 2 + y ** 2) / (2 * Sigma ** 2))
    
    return Gauss / Gauss.sum()


class KernelOperation:
    
    def __init__(self, Data, KernelSize = 3, NoData = None):
        '''初始化数据核'''
        self.Data = ToNumericArray(Data)

        if isinstance(KernelSize, int):
            if KernelSize <= 0:
                raise ValueError('核大小必须为正整数！')
        else:
            raise ValueError('核大小必须为正整数！')  
        self.KernelSize = KernelSize
            
        self.DT = self.Data.dtype
            
        KernelOperation._ADNoData(self, NoData)
   
        self.SHP = self.Data.shape
        self.NDim = self.Data.ndim
    
    def _ADNoData(self, NoData):
        '''适应 NoData '''
        if isinstance(NoData, (int, float)):
            self.NoData = NoData
        elif NoData is None:
            if self.DT in [np.float32, np.float16, np.float64]:
                self.NoData = np.nan
            elif self.DT in [np.int8, np.int16, np.int64, np.uint8,np.uint16, np.uint64]:
                self.NoData = np.iinfo(self.DT).min
            else:
                self.NoData = 0
        else:
            raise ValueError('NoData 必须为数值！')  
        
    def _ChangeArrayTo3D(self):
        '''计算核变换'''
        if self.NDim > 2:
            # 变换轴
            S0, S1, S2 = np.prod(self.SHP[:-2], dtype = int), self.SHP[-2], self.SHP[-1]
            Data = self.Data.reshape((S0, S1, S2)).transpose((1, 2, 0))
        elif self.NDim < 2:
            Data = np.expand_dims(self.Data, axis = list(range(self.Data.ndim, 3)))
        else:
            Data = self.Data.copy()
            
        # 扩展轴
        def _EXP(x, y):
            if x >= y:
                r = x % y
                return 0 if r == 0 else y - r
            else:
                return y - x
            
        PD = [(0,0)] * Data.ndim
        PD[0] = (0, _EXP(Data.shape[0], self.KernelSize))
        PD[1] = (0, _EXP(Data.shape[1], self.KernelSize))
        Data = np.pad(Data, PD, constant_values = self.NoData)

        # 重置轴
        Data = Data.reshape(Data.shape[0] // self.KernelSize, self.KernelSize, *Data.shape[1:])
        # 更新轴
        NewShape = Data.shape
        Data = Data.reshape(NewShape[0], self.KernelSize ** 2, NewShape[2] // self.KernelSize, *NewShape[3:], order = 'F')

        return Data

    def _RestoreReshape(self, Data):
        '''对 _ChangeArrayTo3D 修改的维度和数据进行还原'''      
        # 还原为原始维度
        Data = Data.reshape(np.prod(Data.shape[:2]), *Data.shape[2:])
        # 还原到初始状态
        if self.NDim > 2:
            Data = Data.transpose((2, 0, 1))
            NewShape = list(self.SHP[:-2]) + list(Data.shape[1:])
            Data = Data.reshape(NewShape)
        elif self.NDim < 2:
            Data = Data.flatten()
            
        return Data
    