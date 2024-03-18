# -*- coding: utf-8 -*-
"""
数组数据相关。
"""

from .iplib import np, pd
from .check import ValueType

def ToNumericArray(Data):
    '''【转换为数字型数组】。强制将输入数据转为数字型数组，无法转换的值将会被修改为 nan。'''
    
    if isinstance(Data, pd.DataFrame) is False:
        DA = ToArrays(Data)
        Shape = DA.shape
        if DA.ndim == 0:
            if DA.dtype.name.lower() == 'object':
                return np.array(np.nan)
            DA = [DA]
        elif DA.ndim >= 3:
            DA = DA.ravel()   
        Data = pd.DataFrame(DA)
    else:
        Shape = Data.shape
  
    StrData = Data.select_dtypes(include = ['object'])
    if StrData.empty is False:
        Data[StrData.columns] = pd.to_numeric(StrData.values.ravel(), errors = 'coerce').reshape(StrData.shape)
        
    Data = Data.values.reshape(Shape)
    
    return np.atleast_1d(Data)

def ToNumArraysWithSameShape(*args):    
    '''初始化数组数据，并检查结果是否有相同的形状！'''
    Data = ToArrays(args)
    
    NUM = len(Data)
    if NUM > 1:
        Data = [ToNumericArray(Data[i]) for i in range(NUM)]
        DShape = [Data[i].shape for i in range(len(args))]
        if len(set(DShape)) != 1:
            raise TypeError(f'The data involved in the calculation must have the same shape! Input shape: {DShape}!')
    else:
        Data = [ToNumericArray(Data)]
    
    return Data

def ToArrays(*args):
    '''初始化数组数据。'''
    NUMArray = len(args)
    args = list(args)

    for i in np.arange(NUMArray):

        try:
            if isinstance(args[i], np.ndarray):
                DataArray = args[i]
            else:
                DataArray = np.array(args[i])
        except MemoryError:
            raise MemoryError('Low memory!' ) from None
        except:
           raise ValueError('Inconsistent number or shape of input data elements!' ) from None
        if NUMArray == 1:
            return DataArray
        else:
            args[i] = DataArray

    return args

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
        raise ValueError(f'Axis must be in the NDim range! Set: {Axis}!')

    RAN = np.arange(Start, End, Step)
    
    EXA = list(range(NDim))
    EXA.pop(Axis)
    
    E = np.expand_dims(RAN, EXA)
    
    return E
    
