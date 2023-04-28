# -*- coding: utf-8 -*-

from ..core.iplib import np
from .utils import KernelOperation, OperationFUN

class KOperation(KernelOperation):
    
    def __init__(self, Data, KernelSize = 3, NoData = None, Axis = None):
        '''初始化数据核'''
        KernelOperation.__init__(self, Data, KernelSize, NoData, Axis)
        
        
    def _RData(self):
        '''修改数据维度'''
        # 填充数据
        CD = KOperation.PadData(self, Position = 'Back', Mode = 'Edge')

        # 转换数据
        CD = np.lib.stride_tricks.sliding_window_view(CD, window_shape = [self.KernelSize] * self.Axis.size,
                                                      axis = self.Axis)
        
        # 按维度裁切数据
        Slice = np.array([':'] * self.NDim, dtype = np.object0)
        Slice[self.Axis] = f'::{self.KernelSize}'
        CD = eval(f'CD[{",".join(Slice)}]')
         
        return CD
        
    def Aggregate(self, Method = 'Max'):
        '''聚合。'''
        FUN = OperationFUN(Method)
  
        if self.SHP == () or self.KernelSize == 1:
            return self.Data
        
        CD = KOperation._RData(self)

        # 掩膜并计算结果
        Out = KOperation._FBCal(self, FUN, CD)

        return Out

    
    
    