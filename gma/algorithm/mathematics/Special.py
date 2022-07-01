# -*- coding: utf-8 -*-
"""
一些数学运算的相关算法。
"""

import numpy as np
from gma.algorithm.core.arraypro import ToNumericArray
np.seterr(all = 'ignore')

def OperationFUN(Method = 'Mean'):
    '''确定运算函数'''
    if Method == 'Mean':
        FUN = np.nanmean
    elif Method == 'Max':
        FUN = np.nanmax
    elif Method == 'Min':
        FUN = np.nanmin
    elif Method == 'Sum':
        FUN = np.nansum
    elif Method == 'Median':
        FUN = np.nanmedian 
    else:
        raise TypeError(f'不支持的运算方法{Method}！')
        
    return FUN

def Aggregate(Data, KernelSize = 3, Method = 'Mean'):
    '''聚合'''
    Data = ToNumericArray(Data)
    
    if isinstance(KernelSize, int):
        if KernelSize <= 0:
            raise ValueError('核大小必须为正整数')
    else:
        raise ValueError('核大小必须为正整数')

    FUN = OperationFUN(Method)
    
    SHP = Data.shape
    if SHP == ():
        return Data
    
    # 生成数据核边界
    CNB = [np.arange(0, i, KernelSize, dtype = int) for i in SHP]
    # 创建输出数组
    Out = np.zeros([C.size for C in CNB])
    # 运算
    for s in np.ndindex(Out.shape):
        Slice = [f'{CNB[i][s[i]]}:{CNB[i][s[i]] + KernelSize}' for i in range(len(s))]
        Out[s] = FUN(eval(f'Data[{",".join(Slice)}]'))
        
    return Out
    

