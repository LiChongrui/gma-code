# -*- coding: utf-8 -*-
"""
气象气候指数。

其他参考
----------
Goswami, D. Yogi (2015) Principles of Solar Engineering, Third Edition
ISBN 97-8-146656-3780

"""

from gma.algorithm.climet import clindex as _CI
from gma.algorithm.climet import cmana as _CANA
from gma.algorithm.climet import et0 as _ET0

def SPEI(PRE, PET, Axis = None, Scale = 1, Periodicity = 12):
    '''
    简介
    ----------
    【标准化降水蒸散指数】。基于 Log-Logistic 分布计算标准化降水蒸散指数。
    
    参数
    ----------
    PRE: array。降水量（mm）。

    PET: array。潜在蒸散量（mm）。

    **可选参数
    ----------
    Axis = int。计算轴。如果不设置（None），多维数据会将所有数据展开到一维计算。

    Scale = int。时间尺度。默认为 1。例如：1月、3月或其他。
    
    Periodicity = int。周期。默认为 12。例如：月尺度可以以 12 为周期。
    
        *注意：Scale、Periodicity 基于计算轴！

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
    【标准化降水指数】。基于 Gamma 分布计算标准化降水指数。
    
    参数
    ----------
    PRE: array。降水量（mm）。

    **可选参数
    ----------
    Axis = int。计算轴。如果不设置（None），多维数据会将所有数据展开到一维计算。

    Scale = int。时间尺度。默认为 1。例如：1月、3月或其他。
    
    Periodicity = int。周期。默认为 12。例如：月尺度可以以 12 为周期，日尺度可以以 365 为周期。
    
        *注意：Scale、Periodicity 基于计算轴！

    返回
    ----------
    类型: array。
    
    参考文献
    ----------
    McKee T B, Doesken N J, Kleis J. The relationship of drought frequency and duration to time scales[R]. 
    Eighth Conf. on Applied Climatology, Anaheim, CA: American Meteor Society, 1993.
    '''

    return _CI.SPI(PRE, Axis, Scale, Periodicity)

def PAP(PRE, Axis = None, Scale = 1, Periodicity = 12):
    '''
    简介
    ----------
    【降水距平百分率】。计算降水值到多年平均值的波动情况。
    
    参数
    ----------
    PRE: array。降水量（mm）。

    **可选参数
    ----------
    Axis = int。计算轴。如果不设置（None），多维数据会将所有数据展开到一维计算。

    Scale = int。时间尺度。默认为 1。例如：1月、3月或其他。
    
    Periodicity = int。周期。默认为 12。例如：月尺度可以以 12 为周期，日尺度可以以 365 为周期。
    
        *注意：Scale、Periodicity 基于计算轴！

    返回
    ----------
    类型: array。
    
    '''

    return _CI.PAP(PRE, Axis, Scale, Periodicity)


class ET0:
    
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
    
        Day: int 或 array。日期，以日序（儒略日）表示。1-365（平年）或 366（闰年）。
    
        ELE: float 或 array。海拔高度（m）。
        
        返回
        ----------
        类型: float 或 array。
    
        '''
        
        return _ET0.PenmanMonteith(PRS, WIN, TMAX, TMIN, RHU, SSH, LAT, Day, ELE).CAL()
    
    
    def Thornthwaite(TEM, LAT = 34.6, Axis = None, StartYear = 1992, StartMonth = 1):
        '''
        简介
        ----------
        【Thornthwaite】。基于 桑斯维特（Thornthwaite 1948）法计算月潜在蒸散量。
    
        参数
        ----------
        TEM: array。月平均气温（℃）。
        
        **可选参数
        ----------
        LAT = float 或 array。数据纬度值（°）。默认为 34.6° N。
        
            *注意：若 LAT 为数组，其在非计算轴上应与输入数据具有相同的形状！

        Axis = int。计算轴。如果不设置（None），多维数据会将所有数据展开到一维计算。
        
        StartYear = int。数据起始年份。默认为 1992 年。
    
        StartMonth = int。数据起始月份。默认为 1。
        
            *注意：StartYear、StartMonth 基于计算轴！

        返回
        ----------
        类型: array。
              
        参考文献
        ----------
        Thornthwaite, C.W. (1948) An approach toward a rational classification of climate.
        Geographical Review, Vol. 38, 55-94.
        '''
        
        return _ET0.Thornthwaite(TEM, LAT, Axis, StartYear, StartMonth).CAL()   
    
    def Hargreaves(TMAX, TMIN, LAT = 34.6, TMean = None, Axis = None, StartYear = 1992, StartDayOfYear = 1):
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
        LAT = float 或 array。数据纬度值（°）。默认为 34.6° N。
        
            *注意：若 LAT 为数组，其在非计算轴上应与输入数据具有相同的形状！
    
        TMean = float 或 array。日最高气温（℃）。默认（None）为最高最低气温的平均值（TMAX + TMIN） * 0.5。
        
        Axis = int。计算轴。如果不设置（None），多维数据会将所有数据展开到一维计算。
        
        StartYear = int。数据起始年份。默认 1992 年。
        
        StartDayOfYear = int。数据起始日序。默认为 1。
        
            *注意：StartYear、StartDayOfYear 基于计算轴！
            
        返回
        ----------
        类型: array。
        
        参考文献
        ----------
        Allen, Richard et al (1998) Crop evapotranspiration - Guidelines for computing crop 
        water requirements - FAO Irrigation and drainage paper 56
        ISBN 92-5-104219-5
        '''
        
        return _ET0.Hargreaves(TMAX, TMIN, LAT, TMean, Axis, StartYear, StartDayOfYear).CAL()   
    
def MKMutationTest(Data, Axis = None):
    '''
    简介
    ----------
    【Mann-Kendall 突变检验】。基于 Mann-Kendall 方法对时间序列数据进行突变检验。

    参数
    ----------
    Data: 所有数据类型。需要检验的数据。
    
    **可选参数
    ----------
    Axis = int。计算轴。如果不设置（None），多维数据会将所有数据展开到一维计算。
    
    返回
    ----------
    类型: namedtuple。包含正向（UFk）和反向（UBk）。

    '''
    
    return _CANA.MKMutationTest(Data, Axis)

class Other:

    def Declination(Day):
        '''
        简介
        ----------
        【赤纬】。基于 FAO-56 推荐的方法计算赤纬（red）。

        参数
        ----------
        Day: int 或 array。日期，以日序（儒略日）表示。1-365（平年）或 366（闰年）。

        返回
        ----------
        类型: array。
        '''
        return _ET0.GeneralDay(Day).Declination()

    def RDBSunAndEarth(Day):
        '''
        简介
        ----------
        【日地相对距离】。基于 FAO-56 推荐的方法计算日地相对距离（AU）。

        参数
        ----------
        Day: int 或 array。日期，以日序（儒略日）表示。1-365（平年）或 366（闰年）。

        返回
        ----------
        类型: array。
        '''
        return _ET0.GeneralDay(Day).RDBSunAndEarth() ** -1

    def HourAngle(Day, LAT):
        '''
        简介
        ----------
        【时角】。基于 FAO-56 推荐的方法计算时角（t）。

        参数
        ----------
        Day: int 或 array。日期，以日序（儒略日）表示。1-365（平年）或 366（闰年）。

        LAT: float 或 array。纬度（°）。

        返回
        ----------
        类型: array。
        '''
        return _ET0.GeneralLAT(Day, LAT).TimeAngle()

    def SolarRadiationFluxOA(Day, LAT):
        '''
        简介
        ----------
        【大气层外太阳辐射通量】。基于 FAO-56 推荐的方法计算大气层外太阳辐射通量（MJ/m2）。

        参数
        ----------
        Day: int 或 array。日期，以日序（儒略日）表示。1-365（平年）或 366（闰年）。

        LAT: float 或 array。纬度（°）。

        返回
        ----------
        类型: array。
        '''
        return _ET0.GeneralLAT(Day, LAT).SolarRadiationFluxOA()

    def DaylightHours(Day, LAT):
        '''
        简介
        ----------
        【白昼时数】。基于 FAO-56 推荐的方法计算白昼时数（h）。

        参数
        ----------
        Day: int 或 array。日期，以日序（儒略日）表示。1-365（平年）或 366（闰年）。

        LAT: float 或 array。纬度（°）。

        返回
        ----------
        类型: array。
        '''
        return _ET0.GeneralLAT(Day, LAT).DaylightHours()





