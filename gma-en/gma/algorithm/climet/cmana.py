# -*- coding: utf-8 -*-
"""
"""

from ..core.arraypro import *
from collections import namedtuple
  
class Homogeneity:
    
    def __init__(self, Data, Axis = None):
  
        Data, Axis = UAxisInit(Data, Axis)
    
        # 将计算轴移动到第 1 个维度 从而方便计算
        Data = np.moveaxis(Data, Axis, 0)
        
        self.Data = np.ma.masked_invalid(Data)
        self.N = np.count_nonzero(~self.Data.mask, axis = 0)
        
    def Pettitt(self):
        """This function checks homogeneity test using A. N. Pettitt's (1979) method."""
        
        RD = np.ma.masked_array(stats.rankdata(self.Data, axis = 0), self.Data.mask)

        S = RD.cumsum(axis = 0)[:-1]
        
        NUMI = np.cumsum(~S.mask, axis = 0)
       
        U0 = np.abs(2 * S - NUMI * (np.expand_dims(self.N, 0) + 1))

        MAXU = U0.max(axis = 0)
        LOC = U0.argmax(axis = 0) + 1

        if np.ma.isMaskedArray(MAXU):
            MAXU = MAXU.data

        P = np.clip(2 * np.exp((-6 * MAXU ** 2) / (self.N ** 3 + self.N ** 2)), 0, 1)
        
        RES = namedtuple('Pettitt', ['MAXU', 'LOC', 'p'])
        
        return RES(MAXU, LOC, P)
    
    def SNHT(self):
        '''This function checks homogeneity test using H. Alexandersson (1986) method.'''
        
        S = self.Data.cumsum(axis = 0)[:-1]
        RS = self.Data[::-1].cumsum(axis = 0)[:-1]
        
        NUMI = np.cumsum(~S.mask, axis = 0)
        NUMIR = np.cumsum(~RS.mask, axis = 0)[::-1]
        
        Mean = self.Data.mean(axis = 0)
        STD = self.Data.std(ddof = 1, axis = 0) 
        
        Z1 = (S - NUMI * Mean) / STD / NUMI

        Z2 = (RS[::-1] - NUMIR * Mean) / STD / (self.N - NUMI)
        
        T = NUMI * Z1 ** 2 + (self.N - NUMI) * Z2 ** 2 
        
        MAXT = T.max(axis = 0)
        LOC = T.argmax(axis = 0) + 1 
        
        if np.ma.isMaskedArray(MAXT):
            MAXT = MAXT.data

        RES = namedtuple('SNHT', ['MAXT', 'LOC'])
        
        return RES(MAXT, LOC)
    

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

