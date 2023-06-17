# -*- coding: utf-8 -*-
"""
数组数据相关。
"""

from ..mathematics import *
from ...relation.key import *


def INITArray(*args):    
    '''初始化数据'''
    Data = [INITDataArray(a) if isinstance(a, np.ndarray) is False else a for a in args]
    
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

def NumpyToGMADT(DT):
    '''返回 gma 数据类型'''
    DT = str(DT)
    if DT == 'int8':
        return 'Byte'
    elif DT == 'uint16':
        return 'UInt16'
    elif DT == 'int16':
        return 'Int16'
    elif DT == 'uint32':
        return 'UInt32'
    elif DT == 'int32':
        return 'Int32'
    elif DT == 'float32':
        return 'Float32'
    elif DT == 'float64':
        return 'Float64'
    elif 'complex' in DT:
        return 'CFloat32'
    elif 'uint' in DT:
        return 'UInt32'
    elif 'int' in DT:
        return 'Int32'
    else:
        return 'Float32'
        # raise TypeError(f'Unsupported data type: {DataType}!')

def GMADTToGDALCode(DT):
    '''gma 数据类型到 gdal 数据类型代码！'''
    DT = str(DT)
    if DT in ['Byte', 1]:
        return 1
    elif DT in ['UInt16', 2]:
        return 2
    elif DT in ['Int16', 3]:
        return 3
    elif DT in ['UInt32', 4]:
        return 4
    elif DT in ['Int32', 5]:
        return 5
    elif DT in ['Float32', 6]:
        return 6
    elif DT in ['Float64', 7]:
        return 7
    elif DT in ['CInt16', 8]:
        return 8
    elif DT in ['CInt32', 9]:
        return 9
    elif DT in ['CFloat32', 10]:
        return 10
    elif DT in ['CFloat64', 11]:
        return 11
    else:
        return 0  

def GetDefaultNoDataValue(DT):
    '''返回数据默认对应的无效值'''
    
    if DT in DefaultNDVLookup:
        return DefaultNDVLookup[DT]
    else:
        raise ValueError(f'Undefined data type: {DT}! Please select one from {", ".join(DefaultNDVLookup)}.')

        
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
    
    
def ARange(Start, End, Step = 1, NDim = 1, Axis = -1):
    '''在 Axis 轴，生成一个 NDim 的序列！'''
    Start = ValueType(Start, 'rnumber')
    End = ValueType(End, 'rnumber')
    Step = ValueType(Step, 'rnumber')
    NDim = ValueType(NDim, 'pint')
    Axis = ValueType(Axis, 'int')
    if Axis not in list(range(-NDim, NDim)):
        raise ValueError(f'Axis setting error. Set value: {Axis}!')

    RAN = np.arange(Start, End, Step)
    
    EXA = list(range(NDim))
    EXA.pop(Axis)
    
    E = np.expand_dims(RAN, EXA)
    
    return E
    
