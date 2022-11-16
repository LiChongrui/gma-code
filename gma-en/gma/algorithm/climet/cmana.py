# -*- coding: utf-8 -*-
"""
"""

from ..core.arraypro import *
from collections import namedtuple
  
class Homogeneity:
    
    def __init__(self, Data, Axis = None):
  
        self.Data, self.Axis = UAxisInit(Data, Axis)
    
    def Pettitt(self):
        """This function checks homogeneity test using A. N. Pettitt's (1979) method."""
        LEN = self.Data.shape[self.Axis]
        
        RD = stats.rankdata(self.Data, axis = self.Axis)
        
        NUMI = ARange(0, LEN - 1, NDim = self.Data.ndim, Axis = self.Axis)
        
        S = np.split(RD.cumsum(axis = self.Axis), [LEN - 1], axis = self.Axis)[0]
        
        U0 = np.abs(2 * S - (NUMI + 1) * (LEN + 1))
        
        STAT = U0.max(axis = self.Axis)
        LOC = U0.argmax(axis = self.Axis) + 1
        
        N = np.count_nonzero(~np.isnan(self.Data), axis = self.Axis)

        P = np.clip(2 * np.exp((-6 * STAT **2) / (N ** 3 + N ** 2)), 0, 1)
        
        RES = namedtuple('Pettitt', ['STAT', 'LOC', 'p'])
        
        return RES(STAT, LOC, P)
    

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

