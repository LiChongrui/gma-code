# -*- coding: utf-8 -*-
"""
一些数学运算的相关算法。
"""

import numpy as np
from scipy import signal, stats
from gma.relation import initialize
import pandas as pd

def ToNumericArray(Data):
    '''
    简介
    ----------
    【转换为数字型数组】。强制将输入数据转为数字型数组，无法转换的值将会被修改为 nan。

    参数
    ----------
    Data: 所有数据类型。需要转换的数据。
    
    返回
    ----------
    类型: array。    

    '''
    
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
    
    return Data


def FillNoData(Data, FillValue = None, Method = 'linear', **kwargs):
    '''
    简介
    ----------
    对缺失值或异常值值进行【插补】。

    参数
    ----------
    Data: list, tuple, Series, DataFrame 或 array。需要插补的数据。

    **可选参数
    ----------
    FillValue = float 或 list。标记需要进行插补的缺失值。可为数字（float）或数字列表（list）。默认不标记缺失值（None）。

        注：1.当 FillValue 为列表时，列表内所有值都将被插补。2.数据内原有的NAN、INF以及不能被转化为数字的字符串等异常值也将被插补。

    Method = str。插补方法。默认线性插值（'linear'）。其他的插补方法还包括：

        'time'（时间）, 'index'（索引）, 'values'（序列值）, 'pad'（前向填充）, 'nearest'（最邻近）, 
        'zero'（零值）, 'slinear'（滑动线性）, 'quadratic'（2次插值）, 'cubic'（3次插值）, 'spline'（样条函数）,
        'barycentric'（重心）, 'polynomial'（分段多项式）, 'from_derivatives'（衍生）, 'krogh'（克罗格）, 
        'piecewise_polynomial'（分段多项式）,'pchip'（分段三次Hermite多项式插值）, 'akima'（akima光滑插值）, 
        'cubicspline'（3次样条）。

    **kwargs。传递给插值函数的其他参数。例如： Method 为 'polynomial' 或 'spline' 需要设置 order(阶数)，默认阶数为 3。

    返回
    ----------
    类型: Series，DataFrame 返回输入类型；list, tuple, array 返回 array。

    '''
    Method = initialize.INITFillingMethod(Method)
    
    TypeArray = 0

    # 格式化数据
    if isinstance(Data, pd.DataFrame):
        Data = pd.DataFrame(ToNumericArray(Data), columns = Data.columns)
    elif isinstance(Data, pd.Series):
        Data = pd.to_numeric(Data, errors = 'coerce')
    else:
        Data = pd.DataFrame(ToNumericArray(Data))
        TypeArray = 1

    # 格式化填充值
    if FillValue is None:
        FillValue = [np.nan, np.inf]
    elif isinstance(FillValue, list) is False:
        FillValue = [FillValue, np.inf]
    else:
        FillValue = FillValue + np.inf

    # 格式化边缘值填充方法
    if Method == 'pad':
        LD = 'forward'
    else:
        LD = 'both'
    
    Data = Data.replace(FillValue, np.nan)
        
    # 对 polynomial 和 spline 插值方法初始化阶数
    if Method in ['polynomial', 'spline']:
        if 'order' not in kwargs:          
            kwargs.update({'order': 3})     
        try:
            Data = Data.interpolate(method = Method, limit_direction = LD, **kwargs)
        except:
            raise ValueError('阶数设置异常！请调整设置的阶数值！') from None           
    else:
        Data = Data.interpolate(method = Method, limit_direction = LD)
                       
    # 格式化边缘数据
    if Data.isna().values.any() == True:
        Data = Data.ffill()
        Data = Data.backfill()
    
    # 数组数据返回原始类型
    if TypeArray == 1:
        Data = Data.values.squeeze()

    return Data

class Smooth:
    '''
    类简介
    ----------
    数据平滑（滤波）。

    初始化
    ----------
    Data: 1D data。需要平滑的 1 维数据。

    WindowSize: int。平滑窗口大小。必须为正奇数。

    Times = int。平滑次数。默认平滑 1 次。

    '''

    def __init__(self, Data, WindowSize, Times = 1):

        self.Data = np.array(Data).squeeze()
        
        if self.Data.ndim != 1:
            raise ValueError('平滑数据必须为 1 维数据。输入维度：%s' % self.Data.ndim)
        
        if WindowSize % 2 != 1 or WindowSize <= 0:
            raise ValueError('WindowSize（平滑窗口）必须为奇数。设置值：%s' % WindowSize)
        
        self.WindowSize = WindowSize
        
        if isinstance(Times, int) is False:
            raise ValueError('Times（平滑次数）必须为正整数。设置值：%s' % Times)    
        elif Times <= 0:
            raise ValueError('Times（平滑次数）必须为正整数。设置值：%s' % Times)    
        
        self.Times = Times

    def SavitzkyGolay(self, Polyorder = 2, Delta = 1, Mode = 'interp'):
        '''
        简介
        ----------
        【Savitzky-Golay】。利用 SavitzkyGolay 方法对数据进行平滑。

        **可选参数
        ----------
        Polyorder = int。平滑多项式阶数。默认为 2 。

        Delta = float。将应用过滤器的样本间距。默认为 1。

        Mode = str。边缘数据处理方法。默认为 插补（'interp'）。

            其他方法：'mirror', 'nearest', 'wrap'。

        返回
        ----------
        类型: array。

        '''
        if Polyorder >= self.WindowSize:
            raise ValueError('拟合多项式阶数（设置值：%s）必须小于平滑窗口大小（设置值：%s）!' % (Polyorder, self.WindowSize))   
        
        
        SGData = self.Data
        for i in range(self.Times):
            SGData = signal.savgol_filter(SGData, self.WindowSize, Polyorder,
                                          delta = Delta, mode = Mode)

        return SGData

    def MovingAverage(self, Mode = 'nearest'):
        '''
        简介
        ----------
        【滑动平均】平滑。

         **可选参数
        ----------
        Mode = str。边缘数据处理方法。默认为 采用最近数据填充（'nearest'）。

            其他方法：'mirror', 'interp', 'wrap'。

        返回
        ----------
        类型: array。

        '''

        return Smooth.SavitzkyGolay(self, Polyorder = 1, Delta = 1, Mode = Mode)

class Evaluation:
    '''
    类简介
    ----------
    数据评估。

    初始化
    ----------
    Measure: list。实测数据。

    Simulation: list。模拟数据。

    '''
    def __init__(self, Measure, Simulation):

        self.M = np.array(Measure)
        self.S = np.array(Simulation)

    def RMSE(self):
        '''均方根误差'''
        return np.sqrt(np.sum((self.M - self.S)**2) / len(self.M))

    def NRMSE(self):
        '''归一化均方根误差'''
        return Evaluation.RMSE(self) / np.mean(self.M)

    def D(self):
        '''D指标'''
        DUp = np.sum((self.S - self.M)**2)
        MAVG = np.mean(self.M)
        DDown = np.sum((abs(self.S-MAVG) + abs(self.M - MAVG))**2)
        return 1 - DUp / DDown

    def CORR(self, Method = 'pearson'):
        '''
        【相关系数和显著性水平】
        -------

        **可选参数
        -------
        Method = str。默认计算皮尔逊相关（pearson）。其他支持的方法为：
        
            kendall（肯德尔秩相关），spearman（斯皮尔曼相关）。
            
        返回
        -------
        类型：tuple
        
        '''
        
        if Method == 'kendall':
            return tuple(stats.kendalltau(self.M, self.S))
        elif Method == 'spearman':
            return tuple(stats.spearmanr(self.M, self.S))
        elif Method == 'pearson':
            return stats.pearsonr(self.M, self.S)
        else:
            raise ValueError(f'相关系数的计算方法 {Method} 不存在！请从 pearson, kendall，spearman 中选择！') 

    def R2(self):
        '''决定系数'''
        return Evaluation.CORR(self)[0] ** 2

    def MaxAE(self):
        '''最大绝对误差'''
        return max(abs(self.M - self.S))

    def Select(self, Method = 'ALL'):
        '''
        【选择方法】。按选择的方法返回结果。
        -------

        **可选参数
        -------
        Method = str, list, tuple 或 set。默认为输出所有方法的结果（'ALL'）。也可为：

            1、list, tuple 或 set: 列表内所有方法（ Evaluation 已经定义过算法）的结果。

            2、str: 单个评价方法（Evaluation 已经定义过算法，例如'RMSE'）的结果。
        
            注意：选择的方法只支持默认的可选参数。例如 CORR，其计算相关系数的方法只能为 pearson，不能传入其他方法。
            
        返回
        -------
        类型：dict。{方法：结果，...}。

        '''
        # 格式化 Method
        if isinstance(Method, str):
            if Method == 'ALL':
                SECMethod = Evaluation.Methods()
            elif Method in Evaluation.Methods():
                SECMethod = [Method]
            else:
                raise ValueError(f'评估方法 {Method} 未被定义！')

        elif isinstance(Method, (list, tuple, set)):

            SECMethod = [M for M in Method if M in Evaluation.Methods()]
            
            if len(Method) != len(SECMethod):
                NotDefine = ', '.join(list(set(Method) - set(SECMethod)))
                raise ValueError(f'评估方法 {NotDefine} 未被定义！')
                
        else:
            raise ValueError(f'参数 {Method} 必须为评估方法名称的字符串或字符串列表（元组或集合）！')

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



