# -*- coding: utf-8 -*-
"""
一些数学运算的相关算法。
"""

import numpy as np
from scipy import signal, stats
from ..relation import initialize
from collections import namedtuple
import pandas as pd
np.seterr(all = 'ignore')

def ToNumericArray(Data):
    '''【转换为数字型数组】。强制将输入数据转为数字型数组，无法转换的值将会被修改为 nan。'''
    
    if isinstance(Data, pd.DataFrame) is False:
        DA = initialize.INITDataArray(Data).squeeze()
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

def _ChangeAxis(Data, Axis):
    '''数据和维度转换'''
    Data = ToNumericArray(Data)
    if Axis is None:  
        if Data.ndim == 2:
            Axis = -2
        elif Data.ndim > 2:
            Axis = -3
        else:
            Axis = -1
    elif isinstance(Axis, int):
        if Axis not in list(range(Data.ndim)) + list(range(-Data.ndim,0)):
            if Data.ndim in [0, 1]:
                InfoM = '0 or 1'
            else:
                InfoM = f'range 0 ~ {Data.ndim - 1} or {-Data.ndim} ~ -1'
            raise ValueError(f'Axis setting error. Support setting {InfoM}. Set value: {Axis}!')
    else:
        raise ValueError(f'Axis type error. Set value: {Axis}!') 
        
    return Data, Axis
       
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
    
    Method = initialize.INITFillingMethod(Method)

    def _FormatData(Data):   
        Data = ToNumericArray(Data).astype(float)
        Data[eval(CON)] = np.nan
        return Data

    # 格式化数据
    if isinstance(Data, pd.DataFrame):
        Data = pd.DataFrame(_FormatData(Data), columns = Data.columns)
        TP = 1
    elif isinstance(Data, pd.Series):
        Data = pd.Series(_FormatData(Data), name = Data.name)
        TP = 2
    else: 
        Data, Axis = _ChangeAxis(_FormatData(Data), Axis)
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

class Smooth:
    
    '''数据平滑（滤波）。'''

    def __init__(self, Data, WindowSize, Times = 1, Axis = None):

        self.Data = ToNumericArray(Data)
            
        if self.Data.ndim == 0:
            self.Data = np.array([self.Data])
            
        if np.isnan(self.Data).any():
            raise ValueError('The input smoothing data contains invalid values. Please check the data!')
            
        Smooth.__Axis__(self, Axis)
          
        if isinstance(WindowSize, int):
            if WindowSize % 2 != 1 or WindowSize <= 0:
                raise ValueError(f'The smoothing window must be an odd number. Set value: {WindowSize}!')
        else:
            raise ValueError(f'The smoothing window must be an odd number. Set value: {WindowSize}!')
  
        if WindowSize > self.Data.shape[self.Axis]:
            raise ValueError('The smoothing window must be smaller than the number of smoothed axis data.'+
                             f'Set value: {WindowSize}, maximum value: {self.Data.shape[self.Axis]}!')   
        
        self.WindowSize = WindowSize
        
        if isinstance(Times, int) is False:
            raise ValueError(f'The smoothing count must be a positive integer. Set value: {Times}!')    
        elif Times <= 0:
            raise ValueError(f'The smoothing count must be a positive integer. Set value: {Times}!')     
        
        self.Times = Times
        
    def __Axis__(self, Axis):
        
        if Axis is None:  
            if self.Data.ndim == 2:
                self.Axis = -2
            elif self.Data.ndim > 2:
                self.Axis = -3
            else:
                self.Axis = -1
        elif isinstance(Axis, int):

            if Axis not in list(range(-self.Data.ndim, self.Data.ndim)):
                InfoM = f'range {-self.Data.ndim} ~ {self.Data.ndim - 1}'  
                raise ValueError(f'Axis setting error. Support setting {InfoM} . Set value: {Axis}!')
                
            else:
                self.Axis = Axis
        else:
            raise ValueError(f'The smooth axis type is incorrect Set value: {Axis}!')
        
    def _SmoothBase(self, Polyorder = 2, Delta = 1, Mode = 'interp'):
        '''基础平滑'''
        if Mode not in ['mirror', 'nearest', 'wrap', 'interp']:
            raise ValueError(f'The edge data processing method is incorrect. Set the value: {Mode}! Accepted values: mirror, nearest, interp or wrap.' )
        
        if np.isnan(self.Data).sum() == self.Data.size:
            return np.full(self.Data.shape, np.nan)
        
        SGData = self.Data
        for i in range(self.Times):
            SGData = signal.savgol_filter(SGData, self.WindowSize, Polyorder,
                                          delta = Delta, mode = Mode, axis = self.Axis)
        return SGData

    def SavitzkyGolay(self, Polyorder = 2, Delta = 1, Mode = 'interp'):
        '''【Savitzky-Golay】。利用 SavitzkyGolay 方法对数据进行平滑。'''
 
        if isinstance(Polyorder, int):
            if Polyorder >= self.WindowSize:
                raise ValueError(f'The fitted polynomial order {Polyorder} must be smaller than the smoothing window size {self.WindowSize}!')
        else:
            raise ValueError(f'The fitted polynomial order must be an integer. Set value: {Polyorder}!' )
            
        if isinstance(Delta, (int, float)) is False:
            raise ValueError(f'The sample spacing for applying the filter must be a numeric value. Set value: {Delta}!' )
            
        return Smooth._SmoothBase(self, Polyorder = Polyorder, Delta = Delta, Mode = Mode)

    def MovingAverage(self, Mode = 'nearest'):
        '''【滑动平均】平滑。'''
        if self.Data.size == 1:
            MAData = self.Data
        else:
            if self.WindowSize <= 1:
                raise ValueError(f'The smoothing window size must be greater than 1. Set value: {self.WindowSize}!')

            MAData = Smooth._SmoothBase(self, Polyorder = 1, Delta = 1, Mode = Mode)
        return MAData
    
class Evaluation:
    '''数据评估。'''
    def __init__(self, Measure, Simulation, Axis = None):

        self.M, self.S = ToNumericArray([Measure, Simulation])
        if self.M.ndim == 0:
            self.M, self.S = np.array([self.M]), np.array([self.S])
        Evaluation.__Axis__(self, Axis)
        self.Shape = self.M.shape
        
    def __Axis__(self, Axis):
        
        if Axis is None:  
            self.M = self.M.flatten()
            self.S = self.S.flatten()
            self.Axis = 0
                
        elif isinstance(Axis, int):

            if Axis not in list(range(-self.M.ndim, self.M.ndim)):
                
                InfoM = f'range {-self.M.ndim} ~ {self.M.ndim - 1}'
                    
                raise ValueError(f'Axis setting error. Support setting {InfoM}. Set value: {Axis}!')
            else:
                self.Axis = Axis
        else:
            raise ValueError(f'The smooth axis type is incorrect Set value: {Axis}!')
        
    def RMSE(self):
        '''均方根误差'''
        return np.sqrt(((self.M - self.S)**2).sum(axis = self.Axis) / self.M.shape[self.Axis])

    def NRMSE(self):
        '''归一化均方根误差'''
        return Evaluation.RMSE(self) / self.M.mean(axis = self.Axis)

    def D(self):
        '''D指标'''
        DUp = ((self.S - self.M)**2).sum(axis = self.Axis)
        MAVG = np.expand_dims(self.M.mean(axis = self.Axis), self.Axis).repeat(self.M.shape[self.Axis], axis = self.Axis)
        DDown = ((np.absolute(self.S - MAVG) + np.absolute(self.M - MAVG))**2).sum(axis = self.Axis)
        return 1 - DUp / DDown

    def CORR(self, Method = 'pearson'):
        '''相关系数和显著性水平。'''
        if Method == 'pearson':
            Method ='pearsonr'
        elif Method == 'kendall':
            Method ='kendalltau'
        elif Method == 'spearman':
            Method ='spearmanr'
        else:
            raise ValueError(f'Method {Method} does not exist! Please choose from pearson, kendall, spearman!') 
     
        Shape = list(self.Shape)
        Shape[self.Axis] = 1
        OutCORR = np.zeros(Shape)
        OurP = np.zeros(Shape)
        
        for Index in np.ndindex(*Shape):

            if self.M.size < 2:
                OutCORR[Index], OurP[Index] = np.nan, np.nan
            else:
                SliceLOC = list(Index)
                SliceLOC[self.Axis] = slice(self.Shape[self.Axis])
                DataM = self.M[tuple(SliceLOC)]
                DataS = self.S[tuple(SliceLOC)]
                if len(np.unique(DataM)) == 1 or len(np.unique(DataS)) == 1:
                    OutCORR[Index], OurP[Index] = np.nan, np.nan
                elif np.isnan(DataM).any() or np.isnan(DataS).any():
                    OutCORR[Index], OurP[Index] = np.nan, np.nan
                else:
                    OutCORR[Index], OurP[Index] = getattr(stats, Method)(DataM, DataS)

        return OutCORR.squeeze(), OurP.squeeze()
            
    def R2(self):
        '''决定系数'''
        return Evaluation.CORR(self)[0] ** 2

    def MaxAE(self):
        '''最大绝对误差'''
        return np.absolute((self.M - self.S).ptp(axis = self.Axis))

    def Select(self, Method = 'ALL'):
        '''按选择的方法返回结果。'''
        # 格式化 Method
        if isinstance(Method, str):
            if Method == 'ALL':
                SECMethod = Evaluation.Methods()
            elif Method in Evaluation.Methods():
                SECMethod = [Method]
            else:
                raise ValueError(f'Evaluation method {Method} is not defined!')

        elif isinstance(Method, (list, tuple, set)):

            SECMethod = [M for M in Method if M in Evaluation.Methods()]
            
            if len(Method) != len(SECMethod):
                NotDefine = ', '.join(list(set(Method) - set(SECMethod)))
                raise ValueError(f'Evaluation method {NotDefine} is not defined!')
                
        else:
            raise ValueError(f'The parameter {Method} must be a string or list of strings evaluating the method name!')

        # 计算所有结果
        re = {}
        for Me in SECMethod:
            if Me != 'CORR':
                re[Me] = getattr(Evaluation, Me)(self)
            else:
                re['r'], re['P'] = getattr(Evaluation, Me)(self)

        return re

    def Methods():
        '''【记录方法】。记录 Evaluation 类中所有的评估方法。'''
        return [Method for Method in dir(Evaluation) if
                '__' not in Method and Method not in ['Methods', 'Select']]
