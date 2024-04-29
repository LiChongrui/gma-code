# -*- coding: utf-8 -*-

from ..core.iplib import np
from ..core.check import ValueType
from ..core.arrpro import ToNumericArray

class Stretch:
    '''数据拉伸'''
    def __init__(self, Data, MinLabel = None, MaxLabel = None, IgnoreValue = None):

        Data = ToNumericArray(Data)
        self.DT = Data.dtype.type
        
        # 生成掩膜
        if IgnoreValue is None:
            self.Data = np.ma.masked_array(Data)
            self.IgnoreValue = None
        else:
            # IgnoreValue = ValueType(IgnoreValue, 'unfinite')
            
            if np.isfinite(IgnoreValue) is False:
                self.Data = np.ma.masked_invalid(Data)
            else:
                self.Data = np.ma.masked_values(Data, IgnoreValue)
                
            self.IgnoreValue = IgnoreValue
            
        if MaxLabel is None:
            self.MaxLabel = np.nanmax(self.Data)
        else:
            self.MaxLabel = ValueType(MaxLabel, 'real') 
            
        if MinLabel is None:
            self.MinLabel = np.nanmin(self.Data.min())
        else:
            self.MinLabel = ValueType(MinLabel, 'real') 

    def _Linear(self, MinV, MaxV):
        '''线性拉伸'''

        Out = (self.Data - MinV) / (MaxV - MinV) * (self.MaxLabel - self.MinLabel) + self.MinLabel   
        
        Out = np.clip(Out, self.MinLabel, self.MaxLabel)

        if self.IgnoreValue is not None:
            Out[self.Data.mask] = self.IgnoreValue
            
        return Out.data.astype(self.DT)
        
    def Percentage(self, MinPER = 5, MaxPER = 95):
        '''百分比截断。'''

        MinPER = ValueType(MinPER, 'ureal')
        MaxPER = ValueType(MaxPER, 'ureal')

        InData = self.Data.data[~self.Data.mask]

        MinIn = np.percentile(InData, MinPER)
        MaxIn = np.percentile(InData, MaxPER)
        
        return Stretch._Linear(self, MinIn, MaxIn)
    
    def STD(self, NUMofSTD = 2):
        '''标准差拉伸'''
        
        NUMofSTD = ToNumericArray(str(NUMofSTD))

        MeanV = np.nanmean(self.Data)
        STDV = np.nanstd(self.Data)
        
        return Stretch._Linear(self, MeanV - STDV * NUMofSTD, MeanV + STDV * NUMofSTD)
    
    def MaxMin(self, MinV = None, MaxV = None):
        '''最大值最小值。'''
        if MinV is None:
            MinV = np.nanmin(self.Data)
                                  
        if MaxV is None:
            MaxV = np.nanmax(self.Data)
  
        return Stretch._Linear(self, MinV, MaxV)
    
    def HistEqualize(self, Bins = 256):
        '''直方图均衡化。'''
        
        Bins = ValueType(Bins, 'pint')
    
        InData = self.Data.data[~self.Data.mask]
        
        Hist, BinEdges = np.histogram(InData, Bins)
        # 计算归一化累积直方图
        DataCDF = Hist.cumsum()
        DataCDF = DataCDF / DataCDF[-1]
        
        # 计算直方图中心
        BinCenters = BinEdges[:-1] + (BinEdges[1] - BinEdges[0]) * 0.5
        OutTemp = np.interp(InData.flat, BinCenters, DataCDF)
        
        # 缩放数据到指定范围
        OutTemp = OutTemp * (self.MaxLabel - self.MinLabel) + self.MinLabel        
        
        if self.IgnoreValue is not None:
            Out = self.Data.data.copy()
            Out[~self.Data.mask] = OutTemp
        else:
            
            Out = OutTemp.reshape(self.Data.shape)
       
        return Out.astype(self.DT)
    
class Correction: 
    '''数据矫正。'''
    
    def __init__(self, Data, Constant = 1, IgnoreValue = None):    
        
        Data = ToNumericArray(Data)
        self.DT = Data.dtype.type
        
        self.Constant = ValueType(Constant, 'real') 
        
        #  生成掩膜
        if IgnoreValue is None:
            self.Data = np.ma.masked_array(Data)
            self.IgnoreValue = None
        else:
            # IgnoreValue = ValueType(IgnoreValue, 'unfinite')
            
            if np.isfinite(IgnoreValue) is False:
                self.Data = np.ma.masked_invalid(Data)
            else:
                self.Data = np.ma.masked_values(Data, IgnoreValue)
            
            self.IgnoreValue = IgnoreValue
            
        self.Max = np.nanmax(self.Data)
        self.Min = np.nanmin(self.Data)
        
        self.RangeV = self.Max - self.Min
                     
    def Gamma(self, GammaV = 1):
        '''伽马变换。'''
        
        GammaV = ValueType(GammaV, 'preal') 
              
        if self.DT is np.uint8:
            LUT = (255 * self.Constant * (np.linspace(0, 1, 256) ** GammaV))
            LUT = np.minimum(LUT, 255).astype('uint8')
            Out = LUT[self.Data]
        else:
            Out = (self.Constant * np.power((self.Data - self.Min) / self.RangeV, GammaV) * self.RangeV + self.Min)
            
        if self.IgnoreValue is not None:
            Out[self.Data.mask] = self.IgnoreValue
            
        Out = np.ma.masked_array(Out)

        return Out.data.astype(self.DT)
    
    def Log(self, Inverse = False):
        '''对数变换。'''
        if Inverse != False:
            Inverse = True 
        
        if Inverse:
            Out = (2 ** ((self.Data - self.Min) / self.RangeV) - 1) * self.RangeV * self.Constant + self.Min
        else:
            Out = np.log2(1 + (self.Data - self.Min) / self.RangeV) * self.RangeV * self.Constant + self.Min
            
        if self.IgnoreValue is not None:
            Out[self.Data.mask] = self.IgnoreValue
        
        
        return Out.data.astype(self.DT) 
    
    def Sigmoid(self, Inverse = False, Cutoff = 0.5):  
        '''S型曲线函数变换。'''        
        if Inverse != False:
            Inverse = True 
            
        Cutoff = ValueType(Cutoff, 'preal')              
            
        if Inverse:
            Out = (1 - 1 / (1 + np.exp(self.Constant * (Cutoff - (self.Data - self.Min) / self.RangeV)))) * self.RangeV + self.Min
        else:
            Out = (1 / (1 + np.exp(self.Constant * (Cutoff - (self.Data - self.Min)/ self.RangeV)))) * self.RangeV + self.Min
            
        if self.IgnoreValue is not None:
            Out[self.Data.mask] = self.IgnoreValue
        
        return Out.data.astype(self.DT)               

    
