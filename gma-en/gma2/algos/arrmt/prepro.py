# -*- coding: utf-8 -*-
"""
一些数学运算的相关算法。
"""

from ..core.iplib import np, pd
from ..core.arrpro import ToNumericArray, UAxisInit
       
def FillNoData(Data, FillValue = None, Method = 'linear', Axis = None, **kwargs):
    '''对缺失值或异常值值进行【插补】。'''
    
    # 格式化填充值
    if FillValue is None:
        FillValue = [np.inf]
    elif isinstance(FillValue, list) is False:
        FillValue = [FillValue, np.inf]
    else:
        FillValue = FillValue + [np.inf]
    
    
    FillValue = np.unique(ToNumericArray(FillValue))
    FillValue = FillValue[np.isnan(FillValue) == False]
     
    CON = ' | '.join([f'(Data == {i})'for i in FillValue]).replace('inf', 'np.inf')

    def _FormatData(Data):   
        Data = ToNumericArray(Data).astype(float)

        Data[eval(CON)] = np.nan
        return Data
    
    Data = _FormatData(Data)
    
    # 格式化数据
    if isinstance(Data, pd.DataFrame):
        Data = pd.DataFrame(Data, columns = Data.columns)
        TP = 1
    elif isinstance(Data, pd.Series):
        Data = pd.Series(Data, name = Data.name)
        TP = 2
    else: 
        Data, Axis = UAxisInit(Data, Axis)
        Shape = Data.shape
        if Data.ndim >= 2:
            Data = np.swapaxes(Data, 0, Axis)
            S = Data.shape
            Data = Data.reshape((S[0],np.prod(S[1:])))
        elif Data.ndim == 0:
            Data = np.array([Data])
        Data = pd.DataFrame(Data)
        TP = 3
    
    # 格式化边缘值填充方法
    if Method == 'pad':
        LD = 'forward'
    else:
        LD = 'both'
        
    def _FillData(FData):

        if FData.isna().all(axis = None):
            return FData
        
        if Method not in ['index', 'pad', 'values', 'linear', 'krogh', 'zero', 'nearest']:
            if ((FData.isna() == False).sum() <= 4).any():
                raise ValueError('One or more data sets have less than 4 valid values in the interpolation dimension.') 
                
        # 对 polynomial 和 spline 插值方法初始化阶数
        if Method in ['polynomial', 'spline']:
            if 'order' not in kwargs:          
                kwargs.update({'order': 3})     
            try:
                FData = FData.interpolate(method = Method, limit_direction = LD, **kwargs)
            except:
                raise ValueError('The order setting is abnormal! Please adjust the set order value!') from None           
        else:
            FData = FData.interpolate(method = Method, limit_direction = LD)
                       
        # 格式化边缘数据
        if FData.isna().values.any() == True:
            FData = FData.ffill()
            FData = FData.backfill()

        return FData

    if TP == 3:
        Data = _FillData(Data).to_numpy()
        if len(Shape) >= 2:
            Data = np.swapaxes(Data.reshape(S), 0, Axis)
        Data = Data.reshape(Shape)
    elif TP == 1:
        if Axis is None or Axis == 0:
            Data = _FillData(Data)
        elif Axis == 1:
            Data = _FillData(Data.T).T   
        else:
            raise ValueError('DataFrame interpolation axis supports only 0, 1. Set value: {Axis}!') 
    
    else:
        if Axis is None or Axis == 0:
            Data = _FillData(Data)
        else:
            raise ValueError('Series interpolation axis only supports 0. Set value: {Axis}!') 
        
    return Data
