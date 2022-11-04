# -*- coding: utf-8 -*-

import numpy as np
from ..core.arraypro import *
from functools import partial
np.seterr(all = 'ignore')

def OperationFUN(Method = 'Mean'):
    '''确定运算函数'''
    
    NUMPYM = ['Mean', 'Max', 'Min', 'Sum', 'Median']
    
    if Method in NUMPYM:
        FUN = eval(f'np.nan{Method.lower()}')
    else:
        raise TypeError(f'Unsupported arithmetic method {Method}! Please select from {", ".join(NUMPYM)}!')
                   
    return FUN

def GaussKernel(KernelSize = 3, KNDim = 2, Sigma = 1, NSRange = 3):
    '''生成指定维度的高斯核'''
    
    # 确定高斯分布范围
    SSigma = NSRange * Sigma 
    
    # 生产高斯核坐标
    X = [np.linspace(-SSigma, SSigma, KernelSize)] * KNDim
    Xs = np.meshgrid(*X, sparse = True)
    S = (np.array(Xs) ** 2).sum(axis = 0)
    # 生产高斯核
    Gauss = 1 / (2 * np.pi * Sigma ** 2) * np.exp(-S / (2 * Sigma ** 2))
    
    return Gauss

class KernelOperation:
    
    def __init__(self, Data, KernelSize = 3, NoData = None, Axis = None):
        '''初始化数据核'''
        self.Data = ToNumericArray(Data)   
        
        # 标记数据类型、形状、维度
        self.DT = self.Data.dtype  
        self.SHP = self.Data.shape
        self.NDim = self.Data.ndim
        
        # 初始化参数
        KernelOperation._ADKernelSize(self, KernelSize)
        KernelOperation._ADNoData(self, NoData)
        KernelOperation._ADAxis(self, Axis)
         
    def _ADAxis(self, Axis):
        '''初始化轴''' 
        if Axis is None:
            self.Axis = np.arange(self.NDim)            
        else:
            AXRange = [-self.NDim, self.NDim - 1]
            self.Axis = ToNumericArray(Axis)
            if np.isnan(self.Axis).any():
                raise ValueError('The calculation axis must be a numeric list!')    
            self.Axis = self.Axis.astype(np.int32)
            if (np.max(Axis) <= AXRange[1] and AXRange[0] <= np.min(Axis)) == False:
                raise ValueError(f'The calculation axis must be within {AXRange}!')
            else:
                self.Axis = np.unique(self.Axis)
                
        # 修改轴序号为正序
        self.Axis = np.where(self.Axis < 0, self.Axis + self.NDim, self.Axis)
                
    def _ADKernelSize(self, KernelSize):
        '''检查计算核'''
        if isinstance(KernelSize, int):
            if KernelSize <= 0:
                raise ValueError('The kernel size must be a positive integer!')
        else:
            raise ValueError('The kernel size must be a positive integer!')        
        
        self.KernelSize = KernelSize
    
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
            raise ValueError('NoData must be a real number!')
            
    def PadData(self, Position = 'Both', PadUse = 'Aggregate', Mode = 'Edge'):
        '''填充数据'''
        if PadUse == 'Aggregate':
            L = self.KernelSize - 1
        else:
            L = self.KernelSize // 2
            
        # 填充位置
        if Position == 'Both':
            PWL = L
        elif Position == 'Front':
            PWL = [L, 0]
        elif Position == 'Back':
            PWL = [0, L]
        else:
            raise ValueError('Only three types of data filling are supported: Both, Front and Back!')

        # 填充方法
        if Mode in ['Edge', 'Linear_Ramp', 'Maximum', 'Mean', 'Median', 'Minimum', 'Reflect', 'Symmetric', 'Wrap','Empty']:
            Mode = {'mode': Mode.lower()}
        elif isinstance(Mode, (int, float)):
            Mode = {'mode':'constant', 'constant_values': Mode}
        else:
            raise ValueError(f'Unsupported fill methods or values {Mode}!')
            
        # 确定填充数量
        PW = np.array([(0,0)] * self.NDim)
        PW[self.Axis] = PWL
 
        return np.pad(self.Data, PW, **Mode)

    def _FBCal(self, FUN, CD, **kwargs):
        '''分块运算'''
        ## 计算块数
        if 'GK' in kwargs:
            GK = kwargs['GK']
        else:
            GK = 1

        if np.isnan(self.NoData):
            MA = partial(np.ma.masked_invalid)
        else:
            MA = partial(np.ma.masked_values, value = self.NoData)

        L = np.ceil(1e8 / np.prod(CD.shape[1:])).astype(np.int32)
        Out = np.zeros(CD.shape[:self.NDim], dtype = self.DT)
        
        for i in np.arange(0, CD.shape[0], L):
            MaskArray = MA(CD[i:i+L] * GK, copy = False)
            AX = tuple(np.arange(-len(self.Axis), 0))
            RA = FUN(MaskArray, axis = AX)
            if MaskArray.mask.ndim != False:
                Slice = np.array([':'] * self.NDim, dtype = np.object0)
                Slice = np.append(Slice, [f'{self.KernelSize // 2}'] * self.Axis.size)
                LOC = eval(f'MaskArray.mask[{",".join(Slice)}]')
                Out[i:i+L] = np.where(LOC, self.NoData, RA)
            else:
                Out[i:i+L] = RA
            
        return Out
    