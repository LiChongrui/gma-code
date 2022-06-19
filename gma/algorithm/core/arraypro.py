# -*- coding: utf-8 -*-
"""
遥感、气象的指数运算的相关算法。
"""

import numpy as np
from gma.algorithm.mathematics import ToNumericArray
from gma.relation import initialize
np.seterr(all = 'ignore')

def CALIndex(*args):
    '''初始化指数。【波长由短到长】'''
    if len(args) in [2,3,6]:
        return eval(f'CAL{len(args)}I')(*args)
    else:
        raise TypeError(f'暂不支持 {len(args)} 个数要素的指数！')

def INITArray(*args):    
    '''初始化数据'''
    Data = [initialize.INITDataArray(a) if isinstance(a, np.ndarray) is False else a for a in args]
    
    NUM = len(args)
    if NUM > 1:
        Data = [ToNumericArray(Data[i]) for i in range(NUM)]
        DShape = [Data[i].shape for i in range(len(args))]
        if len(set(DShape)) != 1:
            raise TypeError(f'参与计算的数据必须具有相同的形状！输入形状 {DShape} ！')
    else:
        Data = [ToNumericArray(Data)]
    
    return Data

    

        
    
    
    
    
    
