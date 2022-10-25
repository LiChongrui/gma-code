# -*- coding: utf-8 -*-
"""
遥感、气象的指数运算的相关算法。
"""

import numpy as np
from gma.algorithm.mathematics import ToNumericArray
from gma.algorithm.core.arraypro import *
np.seterr(all = 'ignore')

class CAL2I:
    '''2 要素指数'''
    def __init__(self, *args):  
        if len(args) != 2:
            raise ValueError(f'计算 2 要素指数要求有 2 个要素数据！输入要素个数 {len(args)} ！')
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
            raise ValueError(f'拟合植被指数的有效值范围值必须 [左边界, 右边界]。配置值 {ValidVIRange}')    
        ValidLSTRange = ToNumericArray(ValidLSTRange)
        if ValidLSTRange.size != 2:
            raise ValueError(f'拟合陆表温度的有效值范围值必须 [左边界, 右边界]。配置值 {ValidLSTRange}') 
        Delta = ToNumericArray(Delta)
        if Delta.size != 1:
            raise ValueError(f'样本间距只能为一个值。配置值 {Delta}')
        OutNoData = ToNumericArray(OutNoData)
        if OutNoData.size != 1:
            raise ValueError(f'输出无效值必须为一个值。配置值 {OutNoData}')
        
        if VINoData != None:
            VINoData = ToNumericArray(VINoData)
            if VINoData.size != 1:
                raise ValueError(f'拟合植被指数配置错误。配置值 {VINoData}')
        if LSTNoData != None:
            LSTNoData = ToNumericArray(LSTNoData)   
            if LSTNoData.size != 1:
                raise ValueError(f'拟合陆表温度配置错误。配置值 {LSTNoData}')
        
        # 格式化有效VI和LST
        ValidMinVI, ValidMaxVI = ValidVIRange
        ValidMinLST, ValidMaxLST = ValidLSTRange

        ValidValueLocation = (VI >= ValidMinVI) & (VI <= ValidMaxVI) & (LST >= ValidMinLST) & (LST <= ValidMaxLST)

        if ValidValueLocation is False:
            raise ValueError('输入数据的有效范围区间内不含有任何有效数据！')
            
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
            raise ValueError('输入的有效拟合数据过少，请检查原始数据或有效值配置！')
        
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
            raise ValueError(f'计算 3 要素指数要求有 3 个要素数据！输入要素个数 {len(args)} ！')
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
        raise TypeError(f'暂不支持 {len(args)} 个数要素的指数！')

