# -*- coding: utf-8 -*-
"""
气象气候指数。

其他参考
----------
Goswami, D. Yogi (2015) Principles of Solar Engineering, Third Edition
ISBN 97-8-146656-3780

"""

from gma.algorithm.climet import clindex as _CI
from gma.algorithm.climet import et0 as _ET0

def SPEI(PRE, PET, Axis = None, Scale = 1, Periodicity = 12):
    '''
    简介
    ----------
    【标准化降水蒸散指数】。利用 Log-Logistic 分布拟合参数计算标准化降水蒸散指数。
    
    参数
    ----------
    PRE: array。降水量（mm）。

    PET: array。潜在蒸散量（mm）。

    **可选参数
    ----------
    Axis = int。计算轴。如果不设置（None），多维数据会将所有数据展开到一维计算。

    Scale = int。时间尺度。默认为 1。例如：1月、3月或其他。
    
    Periodicity = int。周期。默认为 12。例如：月尺度可以以 12 为周期。

    返回
    ----------
    类型: array。
    
    参考文献
    ----------
    Vicente-Serrano S M , S Beguería, JI López-Moreno. A Multiscalar Drought Index 
    Sensitive to Global Warming: The Standardized Precipitation Evapotranspiration Index[J]. 
    Journal of Climate, 2010, 23(7):1696-1718.  
    '''

    return _CI.SPEI(PRE, PET, Axis, Scale, Periodicity)


def SPI(PRE, Axis = None, Scale = 1, Periodicity = 12):
    '''
    简介
    ----------
    【标准化降水指数】。利用 Gamma 分布拟合参数计算标准化降水指数。
    
    参数
    ----------
    PRE: array。降水量（mm）。

    **可选参数
    ----------
    Axis = int。计算轴。如果不设置（None），多维数据会将所有数据展开到一维计算。

    Scale = int。时间尺度。默认为 1。例如：1月、3月或其他。
    
    Periodicity = int。周期。默认为 12。例如：月尺度可以以 12 为周期，日尺度可以以 365 为周期。

    返回
    ----------
    类型: array。
    
    参考文献
    ----------
    McKee T B, Doesken N J, Kleis J. The relationship of drought frequency and duration to time scales[R]. 
    Eighth Conf. on Applied Climatology, Anaheim, CA: American Meteor Society, 1993.
    '''

    return _CI.SPI(PRE, Axis, Scale, Periodicity)


class ETO:
    
    def PenmanMonteith(PRS, WIN, TMAX, TMIN, RHU, SSH, LAT, Day, ELE):
        '''
        简介
        ----------
        【Penman-Monteith】。基于 彭曼-蒙提斯法（FAO-56）计算日作物参考蒸散量。
    
        参数
        ----------
        PRS: float 或 array。日平均气压（hPa）。
    
        WIN: float 或 array。日平均10m风速（m/s）。
    
        TMAX: float 或 array。日最高气温（℃）。
    
        TMIN: float 或 array。日最低气温（℃）。
    
        RHU: float 或 array。日平均相对湿度（%）。
    
        SSH: float 或 array。日日照时数（hr）。
    
        LAT: float 或 array。纬度（°）。
    
        Day: int 或 array。以日序（儒略日）表示。1-365（平年）或 366（闰年）。
    
        ELE: float 或 array。海拔高度（m）。
        
        返回
        ----------
        类型: float 或 array。
    
        '''
        
        return _ET0.PenmanMonteith(PRS, WIN, TMAX, TMIN, RHU, SSH, LAT, Day, ELE).CAL()
    
    
    def Thornthwaite(TEM, StartYear = 1992, LAT = 34.6, StartMonth = 1, Axis = None):
        '''
        简介
        ----------
        【Thornthwaite】。基于 桑斯维特（Thornthwaite 1948）法计算月潜在蒸散量。
    
        参数
        ----------
        TEM: float 或 array。月平均气温（℃）。
        
        **可选参数
        ----------
        StartYear = int。（计算轴上）数据起始年份（用于月辐射矫正）。默认为 1992 年。
    
        LAT = float 或 array。数据纬度值（用于月辐射矫正）（°）。默认为 34.6N。
    
        StartMonth = int。（计算轴上）数据起始月份。默认为 1。
    
        Axis = int。计算轴。如果不设置（None），多维数据会将所有数据展开到一维计算。
        
        返回
        ----------
        类型: array。
              
        参考文献
        ----------
        Thornthwaite, C.W. (1948) An approach toward a rational classification of climate.
        Geographical Review, Vol. 38, 55-94.
        '''
        
        return _ET0.Thornthwaite(TEM, StartYear, LAT, StartMonth, Axis).CAL()   
    
    def Hargreaves(TMAX, TMIN, LAT = 35, TMean = None, StartYear = 1992, StartDayOfYear = 1, Axis = None):
        '''
        简介
        ----------
        【Hargreaves】。基于 哈格里夫斯（Hargreaves 1998）法计算日潜在蒸散量。
    
        参数
        ----------
        TMAX: float 或 array。日最高气温（℃）。
        
        TMIN: float 或 array。日最低气温（℃）。
        
        **可选参数
        ----------
        LAT = float 或 array。数据纬度值（°）。默认北纬 35°。
    
        TMean = float 或 array。日最高气温（℃）。默认（None）为最高最低气温的平均值（TMAX + TMIN） * 0.5。
        
        StartYear = int。（计算轴上）数据起始年份。默认 1992 年。
        
        StartDayOfYear = int。（计算轴上）数据起始日序。默认为 1。
    
        Axis = int。计算轴。如果不设置（None），多维数据会将所有数据展开到一维计算。
        
        返回
        ----------
        类型: array。
        
        参考文献
        ----------
        Allen, Richard et al (1998) Crop evapotranspiration - Guidelines for computing crop 
        water requirements - FAO Irrigation and drainage paper 56
        ISBN 92-5-104219-5
        '''
        
        return _ET0.Hargreaves(TMAX, TMIN, LAT, TMean, StartYear, StartDayOfYear, Axis).CAL()   
    
    
    
