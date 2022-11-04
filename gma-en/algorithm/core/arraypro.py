# -*- coding: utf-8 -*-
"""
遥感、气象的指数运算的相关算法。
"""

import numpy as np
from ..mathematics import ToNumericArray
from ...relation import initialize
np.seterr(all = 'ignore')

def INITArray(*args):    
    '''初始化数据'''
    Data = [initialize.INITDataArray(a) if isinstance(a, np.ndarray) is False else a for a in args]
    
    NUM = len(args)
    if NUM > 1:
        Data = [ToNumericArray(Data[i]) for i in range(NUM)]
        DShape = [Data[i].shape for i in range(len(args))]
        if len(set(DShape)) != 1:
            raise TypeError(f'The data involved in the calculation must have the same shape! Input shape: {DShape}!')
    else:
        Data = [ToNumericArray(Data)]
    
    return Data

def GMAToNumpyDT(DT):
    '''返回 numpy 数据类型'''
    if DT in ['Byte', 1]:
        return np.uint8
    elif DT in ['UInt16', 2]:
        return np.uint16
    elif DT in ['Int16', 3]:
        return np.int16
    elif DT in ['UInt32', 4]:
        return np.uint32
    elif DT in ['Int32', 5]:
        return np.int32
    elif DT in ['Float32', 6]:
        return np.float32
    elif DT in ['Float64', 7, 'Unknown', 0]:
        return np.float64
    else:
        return np.complex64    

        
def UAxisInit(Data, Axis):
    '''通用轴初始化'''
    Data = ToNumericArray(Data)
    
    if Axis is None:
        Axis = 0
        Data = Data.flatten()
    elif isinstance(Axis, int):
        if Axis not in list(range(-Data.ndim, Data.ndim)):
            InfoM = f'Range {-Data.ndim} ~ {Data.ndim - 1}'  
            raise ValueError(f'Axis setting error. Support setting {InfoM} . Set value: {Axis}!')
        else:
            Axis = Axis
    else:
        raise ValueError(f'The axis type is set incorrectly. Set value: {Axis}!')
    
    return Data, Axis  
    
    
    
    
