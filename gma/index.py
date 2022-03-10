# -*- coding: utf-8 -*-
"""
遥感、气象的指数运算的相关算法。
"""

import numpy as np

def EVI(Nir, Red, Blue):
    '''
    简介
    ----------
    【EVI】。计算增强植被指数。

    参数
    ----------
	Nir: float 或 array。近红外波段数据。

	Red: float 或 array。近红外波段数据。

	Blue: float 或 array。蓝光波段数据。
    
    返回
    ----------
    类型：float 或 array。
    
	'''
    _EVI = 2.5 * (Nir - Red) / (Nir + 6 * Red - 7.5 * Blue + 1)
    return _EVI

def NDBI(Nir, Swir):
    '''
    简介
	----------
	【NDBI】。计算归一化建筑指数。

	参数
	----------
	Nir: float 或 array。近红外波段数据。

	Swir: float 或 array。短波红光波段数据。

    返回
    ----------
    类型：float 或 array。
    
	'''
    _NDBI = (Swir - Nir) / (Swir + Nir)
    return _NDBI

def NDVI(Nir, Red):
    '''
    简介
    ----------
    【NDVI】。计算归一化植被指数。

    参数
    ----------
    Nir: float 或 array。近红外波段数据。

    Red: float 或 array。近红外波段数据。
    
    返回
    ----------
    类型：float 或 array。

    '''
    _NDVI = (Nir - Red) / (Nir + Red)

    return _NDVI

def NDWI(Nir, Green):
    '''
    简介
    ----------
    【NDWI】。计算归一化水指数。

    参数
    ----------
    Nir: float 或 array。近红外波段数据。

    Green: float 或 array。绿光波段数据。
    
    返回
    ----------
    类型：float 或 array。

    '''
    return (Green - Nir) / (Green + Nir)

def PM_ET0(Pres, Wind, MaxT, MinT, Rh, Shour, Lat, Day, Ele,
          AS = 0.25,
          BS = 0.5,
          A = 0.23
          ):
    '''
    简介
    ----------
    【PM_ET0】。彭曼法（Penman Monteith）计算【日】【作物参考蒸散量（ET0）】。

    参数
    ----------
    Pres: float 或 array。日平均气压（hPa）。

    Wind: float 或 array。日平均10m风速（m/s）。

    MaxT: float 或 array。日最高气温（℃）。

    MaxT: float 或 array。日最低气温（℃）。

    Rh: float 或 array。日平均相对湿度（%）。

    Shour: float 或 array。日日照时数（hr）。

    Lat: float 或 array。纬度（°）。

    Day: int 或 array。以日序（儒略日）表示。1-365（平年）或366（闰年）。

    Ele: float 或 array。海拔高度（m）。

    **常量
    ----------
    AS = 0.25。

    BS = 0.5。

    A = 0.23。

    返回
    ----------
    类型: float 或 array。

    '''

    Dec = 0.409 * np.sin(2 * np.pi * Day / 365 - 1.39)    #赤纬，取决于日序

    DR = 1 + 0.033 * np.cos(2 * np.pi * Day / 365)  #日地相对距离，取决于日序

    RAD = Lat * np.pi / 180  # 弧度，取决于纬度

    WS  = np.arccos(-np.tan(RAD) * np.tan(Dec)) # 时角,取决于纬度

    RA = 24 * 60 / np.pi * 0.082 * DR * (WS * np.sin(RAD) * np.sin(Dec) + np.cos(RAD) * np.cos(Dec) * np.sin(WS)) #大气层外太阳辐射通量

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

def TVDI(VI, LST, ValidVIRange = [0.2, 0.8], ValidLSTRange = [200, 350], Delta = 0.01,
         VINoData = None, LSTNoData = None, OutNoData = -1):

    '''
    简介
    ----------
    【TVDI】。计算温度植被干旱指数。

    参数
    ----------
    VI: array。植被指数。

    LST: array。陆表温度（K）。

    **可选参数
    ----------
    ValidVIRange = list。参与干湿边拟合植被指数的有效值范围，默认 0.2 ~ 0.8。

    ValidLSTRange = list。参与干湿边拟合陆表温度的有效值范围，默认 200 ~ 350（K）。

    Delta = float。干湿边拟合过程中植被指数采样的样本间距。默认为 0.01。

    VINoData = float。植被指数数据中的无效值。默认不设置（None）。

    LSTNoData = float。陆表温度数据中的无效值。默认不设置（None）。

    OutNoData = float。TVDI结果中的无效值，默认 VINoData， LSTNoData 的区域都将被改为 OutNoData。默认值为 -1。

    返回
    ----------
    返回值（类型）: TVDI（array）, 参与拟合的VI（array）, 参与拟合的湿边LST（array）, 参与拟合的干边LST（array）,

                    [湿边方程系数, 湿边方程常数]（list）, [干边方程系数, 干边方程常数]（list）。

    '''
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

        SectionLST = ValidLST[np.where((ValidVI >= Left) & (ValidVI >= Right))]

        if SectionLST.size == 0:
            NoVI.append(i)
        else:
            DryLST = np.append(DryLST, min(SectionLST))
            WetLST = np.append(WetLST, max(SectionLST))

    XVI = np.delete(XVI, NoVI)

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

# def SPEI(PRE, ET0):
    
    
#     '''
#     简介
#     ----------
#     【标准化降水整散指数】。
    
#     '''
    
    
    
    
    
    
    
