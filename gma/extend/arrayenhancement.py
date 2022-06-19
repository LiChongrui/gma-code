# -*- coding: utf-8 -*-

import numpy as np
from gma.algorithm.mathematics import ToNumericArray
np.seterr(all = 'ignore')

class Stretch:
    
    '''
    数据拉伸。
    
    初始化
    ----------    
    Data: array。需要拉伸的数据。
    
    MinLabel = float。拉伸后最小值。默认为输入数组的最小值（None）。
    
    MaxLabel = float。拉伸后最大值。默认为输入数组的最大值（None）。
    
    '''

    def __init__(self, Data, MaxLabel = None, MinLabel = None):

        self.Data = ToNumericArray(Data)
        
        if self.Data.ndim != 2:
            raise ValueError(f'仅支持 2 维数组拉伸。输入维度：{self.Data.ndim}！')
            
        if np.isnan(self.Data).all() == 1:
            raise ValueError('输入数组不含任何有效数据！')
            
        if MaxLabel is None:
            self.MaxLabel = np.nanmax(self.Data)
        else:
            self.MaxLabel = ToNumericArray(str(MaxLabel))
            
            
        if MinLabel is None:
            self.MinLabel = np.nanmin(self.Data)
        else:
            self.MinLabel = ToNumericArray(str(MinLabel))
            
        if np.isnan([self.MinLabel, self.MaxLabel]).any():
            raise ValueError('MinLabel, MaxLabel 必须均为数字！')
    
    def _Linear(self, MinV, MaxV):
        '''线性拉伸'''
        MinV, MaxV = ToNumericArray([str(MinV), str(MaxV)])
        OUT = (self.Data - MinV) / (MaxV - MinV) * (self.MaxLabel - self.MinLabel) + self.MinLabel   
        OUT[OUT < self.MinLabel] = self.MinLabel      
        OUT[OUT > self.MaxLabel] = self.MaxLabel
        return OUT
        
    def Percentage(self, MinPER = 0.01, MaxPER = 0.01):
        '''
        百分比截断。
        
        **可选参数
        ----------
        MinPER = float。截断最小值百分比（0~100）。默认 0.01。
        
        MaxPER = float。截断最大值百分比（0~100）。默认 0.01。
        
        返回
        ----------
        类型：array。
        
        '''
        
        MinPER, MaxPER = ToNumericArray([str(MinPER), str(MaxPER)])
        if (0 <= MinPER <= 100) & (0 <= MaxPER <= 100) == False:
            raise ValueError('截断百分比必须均在 0 ~ 100 之内！')
            
        MinIn = np.nanpercentile(self.Data, MinPER)
        MaxIn = np.nanpercentile(self.Data, 100 - MaxPER)
        
        return Stretch._Linear(self, MinIn, MaxIn)
    
    def STD(self, NUMofSTD = 2):
        '''
        标准差拉伸。
        
        **可选参数
        ----------
        NUMofSTD = float。默认为 2 。
        
            *注：标准差数量。在 均值 ± 标准差 * 标准差数量 之内的数据将被拉伸，之外的数据将被赋值为 均值 ± 标准差 * 标准差数量。
        
        返回
        ----------
        类型：array。
        
        '''
        
        NUMofSTD = ToNumericArray(str(NUMofSTD))

        MeanV = np.nanmean(self.Data)
        STDV = np.nanstd(self.Data)
        
        return Stretch._Linear(self, MeanV - STDV * NUMofSTD, MeanV + STDV * NUMofSTD)
    
    def MaxMin(self, MinV = None, MaxV = None):
        '''
        最大值最小值。
        
        **可选参数
        ----------
        MinPER = float。拉伸最小值。默认为输入数组的最小值（None）。
        
        MaxPER = float。拉伸最大值。默认为输入数组的最大值（None）。
        
        返回
        ----------
        类型：array。
        
        '''
        if MinV is None:
            MinV = np.nanmin(self.Data)
                                  
        if MaxV is None:
            MaxV = np.nanmax(self.Data)
  
        return Stretch._Linear(self, MinV, MaxV)
    
    def HistEqualize(self, Bins = 256):
        '''
        直方图均衡化。
        
        **可选参数
        ----------
        Bins = int。直方图数量。默认 256 个。
        
        返回
        ----------
        类型：array。
        
        '''
        
        Bins = ToNumericArray(str(Bins))
        if (Bins > 0 and Bins.dtype.type == np.int64) == 0:
            raise ValueError('直方图数量必须为大于 0 的整数！')
    
        DT = self.Data.dtype.type
        
        Hist, BinEdges = np.histogram(self.Data[np.isnan(self.Data) == 0], Bins)
        # 结算归一化累积直方图
        DataCDF = Hist.cumsum()
        DataCDF = DataCDF / float(DataCDF[-1])
        
        # 计算直方图中心
        BinCenters = BinEdges[:-1] + (BinEdges[1] - BinEdges[0]) * 0.5
        
        Out = np.interp(self.Data.flat, BinCenters, DataCDF)
        Out = Out.reshape(self.Data.shape)
        
        # 还原数据
        Out = Out * (self.MaxLabel - self.MinLabel) + self.MinLabel
            
        return Out.astype(DT)
    
class Correction: 
    '''
    数据变换。
    
    初始化
    ----------    
    Data: array。需要矫正的数据。
    
    Constant = float。变换常量。默认为 1。
    
    '''
    
    def __init__(self, Data, Constant = 1):    
        
        self.Data = ToNumericArray(Data)
        
        if self.Data.ndim != 2:
            raise ValueError(f'仅支持 2 维数组拉伸。输入维度：{self.Data.ndim}！')
            
        if np.isnan(self.Data).all() == 1:
            raise ValueError('输入数组不含任何有效数据！')
            
        self.Constant = ToNumericArray(str(Constant))
            
        if np.isnan(self.Constant):
            raise ValueError('Constant 必须均为数字！')   
            
        self.DT = self.Data.dtype.type
        
        self.Max = float(np.nanmax(self.Data))
        self.Min = float(np.nanmin(self.Data))
        self.RangeV = self.Max - self.Min
                     
    def Gamma(self, GammaV = 1):
        '''
        伽马变换。
        
        **可选参数
        ----------
        GammaV = float。伽马值。默认为 1。
        
          ** 如果输入数据类型为 uint8，则将数据将在 0 ~ 255 之间进行变换。否则，将在输入数组的最大值、最小值之间变换。
        
        返回
        ----------
        类型：array。
        
        '''
        
        GammaV = ToNumericArray(str(GammaV))
            
        if np.isnan(GammaV):
            raise ValueError('伽马值必须均为数字！')    
    
        if self.DT is np.uint8:
            LUT = (255 * self.Constant * (np.linspace(0, 1, 256) ** GammaV))
            LUT = np.minimum(LUT, 255).astype('uint8')
            GOUT = LUT[self.Data]
        else:
            GOUT = (self.Constant * np.power((self.Data - self.Min) / self.RangeV, GammaV) * self.RangeV + self.Min)
    
        return GOUT.astype(self.DT)
    
    def Log(self, Inverse = False):
        '''
        对数变换。
        
        **可选参数
        ----------
        Inverse = bool。是否进行逆变化。默认不进行逆变化（False）。
        
        返回
        ----------
        类型：array。
        
        参考公式：Out = Constant*(2**Data - 1)
        
        '''
        if isinstance(Inverse, bool) is False:
            raise ValueError('Inverse 必须均为布尔型！')   
        
        if Inverse:
            Out = (2 ** ((self.Data - self.Min) / self.RangeV) - 1) * self.RangeV * self.Constant + self.Min
        else:
            Out = np.log2(1 + (self.Data - self.Min) / self.RangeV) * self.RangeV * self.Constant + self.Min
        
        return Out.astype(self.DT) 
    
    def Sigmoid(self, Inverse = False, Cutoff = 0.5):  
        '''
        S型曲线函数变换。
        
        **可选参数
        ----------
        Inverse = bool。是否进行逆变化。默认不进行逆变化（False）。
        
        Cutoff = float。S型曲线的截点。默认为中点（0.5）。
        
        返回
        ----------
        类型：array。
        
        参考公式：Out = 1 / (1 + exp*(Constant*(Cutoff - Data)))
        
        '''        
        if isinstance(Inverse, bool) is False:
            raise ValueError('Inverse 必须均为布尔型！')   
            
        Cutoff = ToNumericArray(str(Cutoff))   
        if np.isnan(Cutoff):
            raise ValueError('伽马值必须均为数字！')               
            
        if Inverse:
            Out = (1 - 1 / (1 + np.exp(self.Constant * (Cutoff - (self.Data - self.Min) / self.RangeV)))) * self.RangeV + self.Min
        else:
            Out = (1 / (1 + np.exp(self.Constant * (Cutoff - (self.Data - self.Min)/ self.RangeV)))) * self.RangeV + self.Min
        
        return Out.astype(self.DT)            

    