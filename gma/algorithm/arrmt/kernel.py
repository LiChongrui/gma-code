# -*- coding: utf-8 -*-
"""
一些数学运算的相关算法。
"""

from gma.algorithm.arrmt.utils import *

class KOperation(KernelOperation):
    
    def __init__(self, Data, KernelSize = 3, NoData = None):
        '''初始化数据核'''
        KernelOperation.__init__(self, Data, KernelSize, NoData)

    def Aggregate(self, Method = 'Max', MultiDIM = False):
        '''聚合。多维数据则按照最后两个维度聚合。'''
        FUN = OperationFUN(Method)
        
        if self.SHP == ():
            return self.Data
        
        if MultiDIM == False:
            # 按照后两维方式计算
            Data = KernelOperation._ChangeArrayTo3D(self)
            Data = np.ma.masked_values(Data, self.NoData)
            Out = FUN(Data, axis = 1, keepdims = True)
            Out = KernelOperation._RestoreReshape(self, Out)
            if np.ma.isMaskedArray(Out):
                Out = Out.filled(self.NoData)   
   
        else:
            # 按照多维方式运算
            # 生成数据核边界
            Data = np.ma.masked_values(self.Data, self.NoData)
            CNB = [np.arange(0, i, self.KernelSize, dtype = int) for i in self.SHP]
            # 创建输出数组
            Out = np.full([C.size for C in CNB], self.NoData, dtype = self.Data.dtype)
            # 运算
            for s in np.ndindex(Out.shape):
                Slice = [f'{CNB[i][s[i]]}:{CNB[i][s[i]] + self.KernelSize}' for i in range(len(s))]
                D = eval(f'Data[{",".join(Slice)}]')
                if D.mask.all():
                    pass
                else:
                    Out[s] = FUN(D)
                    
        return Out
    
      

