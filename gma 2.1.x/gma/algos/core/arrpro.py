# -*- coding: utf-8 -*-
"""
数组数据相关。
"""

from .iplib import np, pd

def ToNumericArray(Data):
    '''【转换为数字型数组】。强制将输入数据转为数字型数组，无法转换的值将会被修改为 nan。'''
    if isinstance(Data, (pd.DataFrame, pd.Series)):
        Data = Data.values
    elif isinstance(Data, np.ndarray) is False:  
        Data = np.array(Data)
        
    def IsNumPyNum(Data):
        # 检查是否为数组
        if isinstance(Data, np.ndarray) is False:
            return False
        DType = Data.dtype
        if np.issubdtype(DType, np.integer) or np.issubdtype(DType, np.floating):
            return True
        else:
            return False
    
    if IsNumPyNum(Data) is False:
        Shape = Data.shape
        Data = pd.to_numeric(Data.ravel(), errors = 'coerce').reshape(Shape)
    
    if Data.ndim < 1:
        Data = np.atleast_1d(Data)
    
    return Data

def ToNumArraysWithSameShape(*args):    
    '''初始化数组数据，并检查结果是否有相同的形状！'''
    Datas = ToArrays(args)
    Shapes = [D.shape for D in Datas]
    if len(set(Shapes)) != 1:
        raise TypeError(f'The data involved in the calculation must have the same shape!'
                        f'Input shape: {Shapes}!')
    return Datas

def ToArrays(*args):
    '''初始化数组数据。'''
    Datas = [ToNumericArray(D) for i, D in enumerate(args)]
    if len(args) == 1:
        return Datas[0]
    else:
        return Datas

def UAxisInit(Data, Axis):
    '''通用轴初始化'''
    Data = ToNumericArray(Data)
    
    if Axis is None:
        Axis = 0
        Data = Data.flatten()
    elif isinstance(Axis, int):
        
        if (-Data.ndim <= Axis < Data.ndim) is False:
            raise ValueError(f'Axis index is out of range! Set value: {Axis}!')
        else:
            Axis = Axis
    else:
        raise TypeError('Axis type is incorrect!')
    
    return Data, Axis


    
