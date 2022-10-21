# -*- coding: utf-8 -*-
"""
"""
import numpy as np
from gma.algorithm.core.arraypro import UAxisInit
from gma.algorithm.climet.utils import *
from collections import namedtuple
np.seterr(all = 'ignore')

def MKMutationTest(Data, Axis = None):
    '''Mann-Kendall突变检验'''
    
    Data, Axis = UAxisInit(Data, Axis)
    # 交换维度
    Data = np.swapaxes(Data, 0, Axis)

    SHP = list(Data.shape)          
    if SHP[0] <= 2:
        return np.full(SHP, 0)

    EXA = list(range(1, Data.ndim))
    NUMI = np.arange(1, SHP[0])
    E = np.expand_dims((NUMI + 1) * NUMI / 4, EXA)
    VAR = np.expand_dims((NUMI + 1)  * NUMI * (2 * (NUMI + 1) + 5) / 72, EXA)
    
    # 填充数组
    SHP[0] = 1
    Full = np.full(SHP, 0)

    # 正向    
    Sk = np.cumsum([(Data[i] > Data[:i]).sum(axis = 0) for i in NUMI], axis = 0)
    UFk = np.concatenate([Full, (Sk - E) / np.sqrt(VAR)])
    UFk = np.swapaxes(UFk, 0, Axis)
    
    # 逆向
    Bk = np.cumsum([(Data[i] > Data[i:]).sum(axis = 0) for i in -(NUMI+1)], axis = 0)
    UBk = np.concatenate([Full, -(Bk - E) / np.sqrt(VAR)])[::-1]
    UBk = np.swapaxes(UBk, 0, Axis)

    # 生成具名元组
    NT = namedtuple('MKMutationTest', ['UFk', 'UBk'])
    
    return NT(UFk, UBk)

