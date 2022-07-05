# -*- coding: utf-8 -*-
"""
一些数学运算的相关算法。
"""

import numpy as np
from gma.algorithm.core.arraypro import ToNumericArray
np.seterr(all = 'ignore')

def OperationFUN(Method = 'Mean'):
    '''确定运算函数'''
    
    NUMPYM = ['Mean', 'Max', 'Min', 'Sum', 'Median']
    
    if Method in NUMPYM:
        FUN = eval(f'np.nan{Method.lower()}')
    else:
        raise TypeError(f'不支持的运算方法 {Method}！请从 {"，".join(NUMPYM)} 中选择')
                   
    return FUN

def _NoData(NoData):
    '''处理无效值'''
    if NoData is None:
        return np.inf
    elif isinstance(NoData, (int, float)):
        return NoData
    else:
        raise ValueError('无效值必须为数值！')   

class KernelOperation:
    
    def __init__(self, Data, KernelSize = 3):
        '''初始化数据和核'''
        self.Data = ToNumericArray(Data)

        if isinstance(KernelSize, int):
            if KernelSize <= 0:
                raise ValueError('核大小必须为正整数！')
        else:
            raise ValueError('核大小必须为正整数！')   
        self.KernelSize = KernelSize
    
    def Aggregate(self, Method = 'Max', NoData = None):
        '''聚合'''
        FUN = OperationFUN(Method)

        SHP = self.Data.shape
        NoData = _NoData(NoData)
        
        # 生成数据核边界
        CNB = [np.arange(0, i, self.KernelSize, dtype = int) for i in SHP]
        # 创建输出数组
        Out = np.full([C.size for C in CNB], NoData, dtype = self.Data.dtype)
        # 运算
        for s in np.ndindex(Out.shape):
            Slice = [f'{CNB[i][s[i]]}:{CNB[i][s[i]] + self.KernelSize}' for i in range(len(s))]
            D = eval(f'self.Data[{",".join(Slice)}]')
            D = np.ma.masked_values(D, NoData)
            if D.mask.all():
                pass
            else:
                Out[s] = FUN(D)
        
        return Out
      
    

