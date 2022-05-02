# -*- coding: utf-8 -*-
"""
遥感、气象的指数运算的相关算法。
"""

import numpy as np
from gma.math import ToNumericArray
from gma.relation import initialize
np.seterr(divide = 'ignore', invalid = 'ignore')

def CALIndex(*args):
    '''初始化指数。【波长由短到长】'''
    if len(args) in [2,3,6]:
        return eval(f'CAL{len(args)}I')(*args)
    else:
        raise TypeError(f'暂不支持 {len(args)} 个数要素的指数！')

def INITArray(*args):    
    '''初始化数据'''
    Data = initialize.INITDataArray(*args)
    NUM = len(args)
    if NUM > 1:
        Data = [ToNumericArray(Data[i]) for i in range(NUM)]
        DShape = [Data[i].shape for i in range(len(args))]
        if len(set(DShape)) != 1:
            raise TypeError(f'参与计算的数据必须具有相同的形状！输入形状 {DShape} ！')
    else:
        Data = [ToNumericArray(Data)]
    
    return Data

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
                raise ValueError(f'拟合植被指数配置错误。配置值 {LSTNoData}')
        
        # 格式化有效VI和LST
        ValidMinVI, ValidMaxVI = ValidVIRange
        ValidMinLST, ValidMaxLST = ValidLSTRange

        ValidValueLocation = np.where((VI >= ValidMinVI) & (VI <= ValidMaxVI) & (LST >= ValidMinLST) & (LST <= ValidMaxLST))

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

            SectionLST = ValidLST[np.where((ValidVI >= Left) & (ValidVI <= Right))]
            if SectionLST.size == 0:
                NoVI.append(i)
            else:
                DryLST = np.append(DryLST, min(SectionLST))
                WetLST = np.append(WetLST, max(SectionLST))

        XVI = np.delete(XVI, NoVI)
        if len(XVI) < 2:
            print(XVI)
            raise ValueError('输入的有效拟合数据过少，请检查原始数据或有效值配置！')
        
        # 干湿边方程拟合
        WetA, WetB = np.polyfit(XVI, WetLST, deg = 1)
        DryA, DryB = np.polyfit(XVI, DryLST, deg = 1)

        # 计算TVDI
        CAUValueLocation = np.where((VI != VINoData) & (LST != LSTNoData))
        CAUVI = VI[CAUValueLocation]
        CAULST = LST[CAUValueLocation]

        ValidTVDI = (CAULST - (DryA * CAUVI + DryB)) / ((WetA * CAUVI + WetB) - (DryA * CAUVI + DryB))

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

class CAL6I:
    '''6 要素指数'''
    def __init__(self, *args):  
        if len(args) != 6:
            raise ValueError(f'计算 6 要素指数要求有 6 个要素数据！输入要素个数 {len(args)} ！')
        self.Data = INITArray(*args)
        
    def PM_ET0(self, Lat, Day, Ele, AS = 0.25, BS = 0.5, A = 0.23):
        '''【PM_ET0】。彭曼法（Penman Monteith）计算【日】【作物参考蒸散量（ET0）】。'''
        Lat, Day, Ele = ToNumericArray(Lat),ToNumericArray(Day),ToNumericArray(Ele)
        Pres, Wind, MaxT, MinT, Rh, Shour = self.Data
        
        ## 数据检查
        ### 1.纬度值检查
        LATShape = Lat.shape
        FACShape = Pres.shape
        ErrorInfo = '%s必须为单个数或与输入要素形状相同的数组型数据！输入纬度数据形状 %s，输入要素数据形状 %s !'
        if LATShape == FACShape or LATShape == ():
            pass
        else:
            raise ValueError(ErrorInfo % ('纬度', LATShape, FACShape))
        ### 2.日序检查
        DayShape = Day.shape
        if DayShape == () or DayShape == FACShape:
            pass
        else:
            raise ValueError(ErrorInfo % ('日序', DayShape, FACShape))
        ### 3.高程检查
        EleShape = Ele.shape
        if EleShape == () or EleShape == FACShape:
            pass
        else:
            raise ValueError(ErrorInfo % ('高程', EleShape, FACShape))
        
        Dec = 0.409 * np.sin(2 * np.pi * Day / 365 - 1.39)    #赤纬，取决于日序

        DR = 1 + 0.033 * np.cos(2 * np.pi * Day / 365)  #日地相对距离，取决于日序

        RAD = Lat * np.pi / 180  # 弧度，取决于纬度

        WS  = np.arccos(-np.tan(RAD) * np.tan(Dec)) # 时角,取决于纬度

        RA = 24 * 60 / np.pi * 0.082 * DR * (WS * np.sin(RAD) * np.sin(Dec) + np.cos(RAD) * np.cos(Dec) * np.sin(WS)) # 大气层外太阳辐射通量

        ND = 24 * WS / np.pi #白昼时数

        E0T_MAX = 0.6108 * np.exp((17.27 * MaxT) / (MaxT + 237.3))
        E0T_MIN = 0.6108 * np.exp((17.27 * MinT) / (MinT + 237.3))
        ES = 0.5 * (E0T_MAX + E0T_MIN) # 饱和水气压

        U = 4.87 * Wind / np.log(67.8 * 10 - 5.42) # 2m高风速

        EA = (Rh / 100) * ES # 水气压

        RSO = (0.75 + 2 * Ele / 100000) * RA # 晴天地表短波辐射通量
        RS = (AS + BS * Shour / ND) * RA   # 地表短波辐射

        RN = (1 - A) * RS - (4.903 / (10 ** 9) * 0.5 * ((MaxT + 273.15) ** 4 + (MinT + 273.15) ** 4) * (0.34 - 0.14 * (EA ** 0.5)) * (1.35 * RS / RSO - 0.35)) # 地表净辐射

        RC = 0.00163 * Pres * 0.1 / 2.45  # 干湿表常数
        DT = 4098 * 0.6108 * np.exp((17.27 * (MaxT + MinT) * 0.5) / ((MaxT + MinT) * 0.5 + 237.3)) / ((MaxT + MinT) * 0.5 + 237.3) ** 2 # Δ值

        ET0 = (RC * 900 * U * (ES - EA) / ((MaxT + MinT) * 0.5+ 273.15) / (DT + RC * (1 + 0.34 * U)) + 0.408 * DT * RN / (DT + RC * (1 + 0.34 * U)))

        return ET0   
    
    

        
    
    
    
    
    
