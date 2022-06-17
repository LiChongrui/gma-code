# -*- coding: utf-8 -*-
"""
遥感、气象的指数运算的相关算法。
"""

from gma.algorithm.calindex import CALIndex as _CALI
from gma.algorithm.climate import climateindex as _CI

def EVI(Blue, Red, Nir):
    '''
    简介
    ----------
    【EVI】。计算增强植被指数。

    参数
    ----------
    Blue: float 或 array。蓝光波段数据。
    
    Red: float 或 array。近红外波段数据。
    
	Nir: float 或 array。近红外波段数据。
    
    返回
    ----------
    类型：float 或 array。
    
	'''
    return _CALI(Blue, Red, Nir).EVI()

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
    return _CALI(Nir, Swir).NDBI()

def NDVI(Red, Nir):
    '''
    简介
    ----------
    【NDVI】。计算归一化植被指数。

    参数
    ----------
    Red: float 或 array。近红外波段数据。
    
    Nir: float 或 array。近红外波段数据。

    返回
    ----------
    类型：float 或 array。

    '''

    return _CALI(Red, Nir).NDVI()

def NDWI(Green, Nir):
    '''
    简介
    ----------
    【NDWI】。计算归一化水指数。

    参数
    ----------
    Green: float 或 array。绿光波段数据。
    
    Nir: float 或 array。近红外波段数据。

    
    返回
    ----------
    类型：float 或 array。

    '''
    return _CALI(Green, Nir).NDWI()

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
    
    return _CALI(Pres, Wind, MaxT, MinT, Rh, Shour).PM_ET0(Lat, Day, Ele, AS = AS, BS = BS, A = A)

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

    return _CALI(VI, LST).TVDI(ValidVIRange = ValidVIRange, ValidLSTRange = ValidLSTRange,
                               Delta = Delta,
                               VINoData = VINoData,
                               LSTNoData = LSTNoData,
                               OutNoData = OutNoData)

def SPEI(PRE, PET, Axis = None, Scale = 1):
    '''
    简介
    ----------
    【标准化降水蒸散指数】。利用 Log-Logistic 分布拟合参数计算标准化降水蒸散指数。
    
    参数
    ----------
    PRE: array。降水量（mm）。

    PET: array。潜在蒸散量（mm）。指大片而均匀的自然表面在足够湿润条件下水体保持充分供应时的蒸散量，可用 Penman-Monteith 法、Thornthwaite 法或其他方法计算获得。

    **可选参数
    ----------
    Axis = int。计算轴。如果不设置（None），多维数据会将所有数据展开到一维计算。

    Scale = int。时间尺度。默认为 1。时间尺度建立在数据维度上，例如月、日或其他。

    返回
    ----------
    类型: array。
    
    '''
    return _CI.SPEI(PRE, PET, Axis, Scale)
    
    
    
    
    
    
