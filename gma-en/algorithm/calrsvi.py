# -*- coding: utf-8 -*-
"""
遥感、气象的指数运算的相关算法。
"""

import numpy as np
from .mathematics import ToNumericArray
from .core.arraypro import *
np.seterr(all = 'ignore')

class CAL2I:
    '''2 要素指数'''
    def __init__(self, *args):  
        if len(args) != 2:
            raise ValueError(f'Require 2 elements of data! Number of inputs: {len(args)}!')
        self.Data = INITArray(*args)
        
    def NDVI(self):
        '''【NDWI】。计算归一化水指数。(Nir - Red) / (Nir + Red)'''
        Red, Nir = self.Data
        NDVI = (Nir - Red) / (Nir + Red)
        return NDVI
    
    def NDBI(self):
        '''【NDBI】。计算归一化建筑指数。(Swir - Nir) / (Swir + Nir)'''
        Nir, Swir = self.Data
        NDBI = (Swir - Nir) / (Swir + Nir)
        return NDBI
    
    def NDWI(self):
        '''【NDWI】。计算归一化水指数。(Green - Nir) / (Green + Nir)'''
        Green, Nir = self.Data
        NDWI = (Green - Nir) / (Green + Nir)
        return NDWI
    
    def TVDI(self, ValidVIRange = [0.2, 0.8], ValidLSTRange = [200, 350], Delta = 0.01,
             VINoData = None, LSTNoData = None, OutNoData = -1):

        '''【TVDI】。计算温度植被干旱指数。'''
        VI, LST = self.Data
        
        # 初始化参数
        ValidVIRange = ToNumericArray(ValidVIRange)
        if ValidVIRange.size != 2:
            raise ValueError(f'Valid vegetation index values must be [left border, right border]. Configuration value: {ValidVIRange}!')    
        ValidLSTRange = ToNumericArray(ValidLSTRange)
        if ValidLSTRange.size != 2:
            raise ValueError(f'Valid land surface temperature values must be [left border, right border]. Configuration value: {ValidLSTRange}!') 
        Delta = ToNumericArray(Delta)
        if Delta.size != 1:
            raise ValueError(f'The Delta can only be one value. Configuration value: {Delta}!')
        OutNoData = ToNumericArray(OutNoData)
        if OutNoData.size != 1:
            raise ValueError(f'The output invalid value must be a value. Configuration value: {OutNoData}')
        
        if VINoData != None:
            VINoData = ToNumericArray(VINoData)
            if VINoData.size != 1:
                raise ValueError(f'The fitted vegetation index is misconfigured. Configuration value: {VINoData}!')
        if LSTNoData != None:
            LSTNoData = ToNumericArray(LSTNoData)   
            if LSTNoData.size != 1:
                raise ValueError(f'The fitted land surface temperature is misconfigured. Configuration value: {LSTNoData}!')
        
        # 格式化有效VI和LST
        ValidMinVI, ValidMaxVI = ValidVIRange
        ValidMinLST, ValidMaxLST = ValidLSTRange

        ValidValueLocation = (VI >= ValidMinVI) & (VI <= ValidMaxVI) & (LST >= ValidMinLST) & (LST <= ValidMaxLST)

        if ValidValueLocation is False:
            raise ValueError('The valid range interval of the input data does not contain any valid data!')
            
        ValidVI = VI[ValidValueLocation]
        ValidLST = LST[ValidValueLocation]

        # 计算切片分组中心值
        XVI = np.arange(ValidMinVI + Delta * 0.5, ValidMaxVI - Delta * 0.5, Delta)
        # 获取干湿边数据
        DryLST = np.array([])
        WetLST = np.array([])
        NoVI = []
        for i in np.arange(0, len(XVI), 1):

            Left = ValidMinVI + i * Delta
            Right = ValidMinVI + (i + 1) * Delta

            SectionLST = ValidLST[(ValidVI >= Left) & (ValidVI <= Right)]
            if SectionLST.size == 0:
                NoVI.append(i)
            else:
                DryLST = np.append(DryLST, max(SectionLST))
                WetLST = np.append(WetLST, min(SectionLST))

        XVI = np.delete(XVI, NoVI)
        if len(XVI) < 2:
            raise ValueError('There is not enough valid data, please check the original data or the valid value configuration!')
        
        # 干湿边方程拟合
        WetA, WetB = np.polyfit(XVI, WetLST, deg = 1)
        DryA, DryB = np.polyfit(XVI, DryLST, deg = 1)

        # 计算TVDI
        CAUValueLocation = (VI != VINoData) & (LST != LSTNoData)
        CAUVI = VI[CAUValueLocation]
        CAULST = LST[CAUValueLocation]

        ValidTVDI = (CAULST - (WetA * CAUVI + WetB)) / ((DryA * CAUVI + DryB) - (WetA * CAUVI + WetB))

        TVDI = np.full(VI.shape, OutNoData, dtype = VI.dtype)
        TVDI[CAUValueLocation] = ValidTVDI
        return TVDI, XVI, WetLST, DryLST, [WetA, WetB], [DryA, DryB]

class CAL3I:
    '''3 要素指数'''
    def __init__(self, *args):  
        if len(args) != 3:
            raise ValueError(f'Require 3 elements of data! Number of inputs: {len(args)}!')
        self.Data = INITArray(*args)
        
    def EVI(self):
        '''【EVI】。计算增强植被指数。'''
        Blue, Red, Nir = self.Data
        EVI = 2.5 * (Nir - Red) / (Nir + 6 * Red - 7.5 * Blue + 1)
        return EVI

def CALIndex(*args):
    '''初始化指数。【波长由短到长】'''
    if len(args) in [2,3,6]:
        return eval(f'CAL{len(args)}I')(*args)
    else:
        raise TypeError(f'Exponents of {len(args)} elements are not supported at this time!')

