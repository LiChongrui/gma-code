# -*- coding: utf-8 -*-
"""
一些数学运算的相关算法。
"""

from ..core.iplib import np
from .utils import KernelOperation, OperationFUN, GaussKernel

class FOperation(KernelOperation):
    
    def __init__(self, Data, KernelSize = 3, NoData = None, Axis = None, EdgeEXPMode = 'Edge'):
        '''初始化数据核'''
        KernelOperation.__init__(self, Data, KernelSize, NoData, Axis)
        
        self.EdgeEXPMode = EdgeEXPMode
        
        # 根据核的奇偶性定义填充方向
        if self.KernelSize % 2 == 0:
            self.Position = 'Front'
        else:
            self.Position = 'Both'
        
    def _RData(self):
        '''修改数据维度'''
        # 填充数据  
        CD = FOperation.PadData(self, Position = self.Position, 
                                PadUse = 'Filter',
                                Mode = self.EdgeEXPMode)

        # 转换数据
        CD = np.lib.stride_tricks.sliding_window_view(CD, window_shape = [self.KernelSize] * self.Axis.size,
                                                      axis = self.Axis)

        return CD
        
    def GeneralFilter(self, Method = 'Mean'):
        '''普通滤波。'''
        FUN = OperationFUN(Method)
        
        if self.SHP == () or self.KernelSize == 1:
            return self.Data
        
        CD = FOperation._RData(self)

        # 掩膜并计算结果
        Out = FOperation._FBCal(self, FUN, CD)

        return Out
    
    def GaussFilter(self, Sigma = 1, NSRange = 1):
        '''高斯滤波。'''
        if self.SHP == () or self.KernelSize == 1:
            return self.Data  
        
        FUN = OperationFUN('Sum')
        
        # 生成高斯核
        GK = GaussKernel(KernelSize = self.KernelSize, 
                         KNDim = self.Axis.size, Sigma = Sigma, NSRange = NSRange)
        
        ## 归一化高斯核并扩展高斯核维度
        GK = np.expand_dims(GK / GK.sum(), tuple(np.arange(self.NDim)))

        CD = FOperation._RData(self)
        
        # 爱因斯坦约定求和计算
        # GK = GK / GK.sum()
        # Letter = 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ'
        # LL = Letter[:self.Axis.size]
        # AEIL = f'...{LL},{LL}->...'
        # Out = np.einsum(AEIL, CD, GK)
        
        Out = FOperation._FBCal(self, FUN, CD, GK = GK)
        
        return Out
     