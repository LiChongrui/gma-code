# -*- coding: utf-8 -*-
"""
"""
from . import np, pd, error, env, to_numeric_array, to_num_arrays_with_same_shape, to_arrays, is_leap

from .utils import DataPreparation

from .static import ET0PM, MonthDays

class GeneralDay:
    
    def __init__(self, day):
        self._day = to_numeric_array(day)
    
    def declination(self):
        '''赤纬。（red）'''
        dec = 0.409 * np.sin(2 * np.pi * self._day / 365 - 1.39)    #赤纬，取决于日序
        return dec
    
    def earth_sun_relative_distance(self):
        '''日地相对距离。（m）'''
        dr = 1 + 0.033 * np.cos(2 * np.pi * self._day / 365)  #日地相对距离，取决于日序
        return dr
    
class GeneralLat(GeneralDay):
    
    def __init__(self, day, lat):
        '''计算基于纬度和日序的通用指标。返回一个 lat × Day 的二维数组！'''
        super().__init__(day)
        self._lat = to_numeric_array(lat)
        
        if self._day.ndim >= 2:
            raise ValueError('Only 1D day sequence is supported!')
        if self._lat.ndim >= 2:
            raise ValueError('Only 1D day sequence is supported!')        

        self._lat = np.expand_dims(self._lat, 0)
        self._day = np.expand_dims(self._day, 1)

    def time_angle(self):
        '''时角。（AU）'''
        self._rad = np.deg2rad(self._lat)  # 弧度，取决于纬度
        self._dec = self.declination()
        ws  = np.arccos(-np.tan(self._rad) * np.tan(self._dec)) # 时角,取决于纬度
        return ws
    
    def solar_radiation_flux_oa(self):
        '''大气层外太阳辐射通量'''
        dr = self.earth_sun_relative_distance()
        ws = self.time_angle()
        ra = 24 * 60 / np.pi * 0.082 * dr * (ws * np.sin(self._rad) * np.sin(self._dec) + np.cos(self._rad) * np.cos(self._dec) * np.sin(ws))  # 大气层外太阳辐射通量  
        return ra
    
    def day_light_hours(self):
        '''白昼时数。（h）'''
        ws = self.time_angle()
        nd = 24 * ws / np.pi #白昼时数
        return nd

class ETPenmanMonteith:
    
    def __init__(self, prs, win, tmax, tmin, rhu, ssh, lat, day, ele):
        
        datas = to_arrays(prs, win, tmax, tmin, rhu, ssh) 
        self._prs, self._win, self._tmax, self._tmin, self._rhu, self._ssh = datas
        
        self._lat, self._day, self._ele = to_arrays(lat, day, ele)
               
    def cal(self):
        '''【PM_ET0】。彭曼法（Penman Monteith）计算【日】【作物参考蒸散量（ET0）】。'''
        # a_s = 0.25, b_s = 0.5, a = 0.23
        
        a_s, b_s, a = ET0PM
            
        dec = 0.409 * np.sin(2 * np.pi * self._day / 365 - 1.39)    #赤纬，取决于日序

        dr = 1 + 0.033 * np.cos(2 * np.pi * self._day / 365)  #日地相对距离，取决于日序

        rad = np.deg2rad(self._lat)  # 弧度，取决于纬度

        ws  = np.arccos(-np.tan(rad) * np.tan(dec)) # 时角,取决于纬度

        ra = 24 * 60 / np.pi * 0.082 * dr * (ws * np.sin(rad) * np.sin(dec) + np.cos(rad) * np.cos(dec) * np.sin(ws)) # 大气层外太阳辐射通量

        nd = 24 * ws / np.pi #白昼时数

        e0_tmax = 0.6108 * np.exp((17.27 * self._tmax) / (self._tmax + 237.3))
        e0_tmin = 0.6108 * np.exp((17.27 * self._tmin) / (self._tmin + 237.3))
        es = 0.5 * (e0_tmax + e0_tmin) # 饱和水气压

        u = 4.87 * self._win / np.log(67.8 * 10 - 5.42) # 2m高风速

        ea = (self._rhu / 100) * es # 水气压

        rso = (0.75 + 2 * self._ele / 100000) * ra # 晴天地表短波辐射通量
        rs = (a_s + b_s * self._ssh / nd) * ra   # 地表短波辐射

        rn = (1 - a) * rs - (4.903 / (10 ** 9) * 0.5 * ((self._tmax + 273.15) ** 4 + (self._tmin + 273.15) ** 4) * (0.34 - 0.14 * (ea ** 0.5)) * (1.35 * rs / rso - 0.35)) # 地表净辐射

        rc = 0.00163 * self._prs * 0.1 / 2.45  # 干湿表常数
        t_mean = (self._tmax + self._tmin) * 0.5
        dt = 4098 * 0.6108 * np.exp((17.27 * t_mean) / (t_mean + 237.3)) / (t_mean + 237.3) ** 2 # Δ值

        res = (rc * 900 * u * (es - ea) / (t_mean + 273.15) / (dt + rc * (1 + 0.34 * u)) + 0.408 * dt * rn / (dt + rc * (1 + 0.34 * u)))
        
        return res

class ETThornthwaite:

    def __init__(self, tem, lat = None, axis = None, start_year = None, start_month = 1):

        p_data = DataPreparation(tem, axis)
        self._tem = p_data._data
        self._axis = p_data._axis
        self._start_year = start_year
        self._lat = lat
        self._start_month = start_month
        self._shp = self._tem.shape
     
        self._check_()
        
    def _check_(self):
        '''检查其他参数'''
        if self._start_year is None or self._lat is None:
            self._lat = None
            self._start_year = None
        else:
            if isinstance(self._start_year, int) is False:
                raise error.ClimetError('The starting year of the data should be an integer!')
            shape = list(self._shp)
            shape.pop(self._axis)
            self._lat = to_numeric_array(self._lat)
            if shape == list(self._lat.shape) or self._lat.size == 1:
                pass
            else:
                raise error.ClimetError('The non-calculated axial monthly temperature data should have the same shape as the latitude data! '
                                        'Furthermore, the latitude data must be one dimension lower than the temperature data or a single value.'
                                        )
            self._lat = self._lat.flatten()   
        if isinstance(self._start_month, int) is False:
            raise error.ClimetError('The starting month of the data should be an integer and between 1 and 12!')
        elif not (1 <= self._start_month <= 12):
            raise error.ClimetError('The starting month of the data should be an integer and between 1 and 12!') 
     
    def _correct_(self, shape):
        '''矫正参数'''
        if self._start_year is None:
            return 1
        
        # 若纬度为单个值，则进行填充
        if self._lat.size == 1:
            self._lat = np.full(shape[-1], self._lat)
        
        ## 第二个参数（月日数 / 30）
        ym_s = np.array([MonthDays.Leap] * shape[0])
        ym_s[:, 1] = [29 if is_leap(y) else 28 for y in range(self._start_year, self._start_year + shape[0])]
        md = ym_s / 30
        
        ## 第一个参数（月平均日日照时数 / 12）
        lat = self._lat.flatten()
        dlh = np.zeros(shape)
        sli = env.ClimetSlice

        for y in range(shape[0]):
            year_days = ym_s[y].sum()
            for i in range(0, lat.size, sli):
                dlh_at_lat = GeneralLat(range(1, year_days + 1), lat[i:i+sli]).day_light_hours()
                st_doy = np.cumsum(np.concatenate(([0], ym_s[y])))
                dlh[y,:,i:i+sli] = [np.mean(dlh_at_lat[st_doy[st]: st_doy[st + 1], :], axis = 0) / 12 
                                      for st in range(len(st_doy) - 1)]
                
        return np.expand_dims(md, -1) * dlh
        
    def cal(self):
        '''计算 Thornthwaite 法 ET0！'''
        if self._shp[self._axis] < 12:
            return np.full(self._shp, np.nan, dtype = np.float32)
        
        # 将所有数据展开到二维
        cal_tem = np.swapaxes(self._tem, 0, self._axis)
        s = cal_tem.shape
        
        s0, s1 = s[0], np.prod(s[1:], dtype = int)
        cal_tem = cal_tem.reshape((s0, s1))
        
        # 填充首末端不满整年的月份
        b = (cal_tem.shape[0] + self._start_month - 1) % 12
        pw = 0 if b == 0 else 12 - b
        cal_tem = np.pad(cal_tem, ((self._start_month - 1, pw), (0, 0)), mode = 'constant', constant_values = np.nan)
        years = (s0 + self._start_month - 1 + pw) // 12
        
        cal_tem = cal_tem.reshape(years, 12, s1)
        
        # 将负温度值调整为零，因为冰点以下无蒸发
        cal_tem[cal_tem < 0] = 0.0

        # 月轴上的月平均温度值
        mean_tht = np.nanmean(cal_tem, axis = 0)
        
        # 计算热指数（I）
        heat_index = np.nansum(np.power(mean_tht / 5.0, 1.514), axis = 0)
  
        # 计算a系数
        a = (6.75e-07 * heat_index ** 3) - (7.71e-05 * heat_index ** 2) + (1.792e-02 * heat_index) + 0.49239

        # 获取矫正量
        c = self._correct_((years, 12, s1))
   
        # 计算结果
        res = 16 * c * ((10.0 * cal_tem / heat_index) ** a)
        
        # 清除首末端添加的填充数据
        en = s0 + self._start_month - 1
        res.resize(s0 + self._start_month - 1 + pw, s1)
        res = res[self._start_month - 1: en]
        # 还原轴
        res = np.swapaxes(res, self._axis, 0)
        
        return res.reshape(self._shp)
    
class ETHargreaves:
    
    def __init__(self, tmax, tmin, lat = 34.6, t_mean = None, axis = None, start_year = 1992, start_day_of_year = 1):

        if t_mean is None:
            self._tmax, self._tmin = to_num_arrays_with_same_shape(tmax, tmin)
            self._t_mean = (self._tmax + self._tmin) * 0.5
        else:
            self._tmax, self._tmin, self._t_mean = to_num_arrays_with_same_shape(tmax, tmin, t_mean)
            
        self._lat = lat
           
        p_data = DataPreparation(self._tmax, axis) 
        self._tmax = p_data._data
        self._axis = p_data._axis
        
        self._shp = self._tmax.shape
        
        if self._shp != self._tmin.shape:
            self._tmin.resize(self._shp)
            self._t_mean.resize(self._shp)
        
        self._start_year = start_year
        
        self._start_day_of_year = start_day_of_year
        
        self._check_()
        
    def _check_(self):
        '''检查其他参数'''
        if isinstance(self._start_year, int) is False:
            raise error.ClimetError('The starting year of the data should be an integer!')

        shape = list(self._shp)
        shape.pop(self._axis)
        self._lat = to_numeric_array(self._lat)

        if shape == list(self._lat.shape) or self._lat.size == 1:
            pass
        else:
            raise error.ClimetError('The non-calculated axial monthly temperature data should have the same shape as the latitude data! '
                                    'Furthermore, the latitude data must be one dimension lower than the temperature data or a single value.'
                                    )

        self._lat = self._lat.flatten()

        year_days = 366 if is_leap(self._start_year) else 365
        
        if isinstance(self._start_day_of_year, int) is False:
            raise ValueError(f'The data start date sequence should be an integer and between 1 ~ {year_days}!')
        elif not (1 <= self._start_day_of_year <= year_days):
            raise ValueError(f'The data start date sequence should be an integer and between 1 ~ {year_days}!') 
            
    def _to_2d_array_(self):
        '''将所有数据展开到二维'''
        self._tmax = np.swapaxes(self._tmax, 0, self._axis)
        self._n_shp = self._tmax.shape
        
        s0, s1 = self._n_shp[0], np.prod(self._n_shp[1:], dtype = int)
        self._tmax = self._tmax.reshape((s0, s1))
        
        self._tmin = np.swapaxes(self._tmin, 0, self._axis)
        self._tmin = self._tmin.reshape((s0, s1))
        
        self._t_mean = np.swapaxes(self._t_mean, 0, self._axis)
        self._t_mean = self._t_mean.reshape((s0, s1))

    def cal(self):
        
        # 构建轴方向上的日序序列
        start_day = pd.to_datetime(f'{self._start_year}{self._start_day_of_year}', format = '%Y%j')
        doys = pd.date_range(start_day, periods = self._shp[self._axis]).dayofyear.values
        # 将数据展开到二维 
        self._to_2d_array_()
        
        res = np.full(self._tmax.shape, np.nan)

        sli = env.ClimetSlice
        for s in range(0, self._shp[self._axis], sli):
    
            ra = GeneralLat(doys[s:s+sli], self._lat).solar_radiation_flux_oa()

            res[s:s+sli] = 0.0023 * (self._t_mean[s:s+sli] + 17.8) * (self._tmax[s:s+sli] - self._tmin[s:s+sli]) ** 0.5 * 0.408 * ra

        res.resize(self._n_shp)

        return np.swapaxes(res, self._axis, 0).reshape(self._shp)
    
    
def PenmanMonteith(prs, win, tmax, tmin, rhu, ssh, lat, Day, ele):
    '''
    Calculate daily crop reference evapotranspiration based on the 
    Penman-Monteith (FAO-56) method.

    Parameters
    ----------
    prs: float or array. 
        Daily mean air pressure (hPa).

    win: float or array. 
        Average daily wind speed of 10m (m/s).

    tmax: float or array. 
        Daily maximum temperature (℃).

    tmin: float or array. 
        Daily minimum temperature (℃).

    rhu: float or array. 
        Average daily relative humidity (%).

    ssh: float or array.
        Hours of sunshine (hr).

    lat: float or array. 
        Latitude (°).

    Day: int or array. 
        Day of year. 1-365 (normal year) or 366 (leap year).

    ele: float or array. 
        Altitude (m).
    
    Returns
    ----------
    Type: float or array.

    '''
    
    return ETPenmanMonteith(prs, win, tmax, tmin, rhu, ssh, lat, Day, ele).cal()

def Thornthwaite(tem, lat = 34.6, axis = None, start_year = 1992, start_month = 1):
    '''
    Calculate monthly potential evapotranspiration based on the Thornthwaite (1948) method.

    Parameters
    ----------
    tem: array. 
    
        Monthly mean temperature (℃).
    
    **Optional
    ----------
    lat = float or array. Default 34.6° N. 
        Data latitude value (°).
    
        *Note: If lat is an array, it should have the same shape as the input data on the 
        non-computed axis!

    axis = int. Default None. 
        Calculation axis. If not set (None), multidimensional data will be expanded to 1 dimension for calculation.
    
    start_year = int. Default 1992.
        Data start year. 

    start_month = int. Defaults 1. 
        Data start month of year. 
    
    *Note: start_year, start_month are based on calculated axis!

    Returns
    ----------
    Type: array.
          
    References
    ----------
    Thornthwaite, C.W. (1948) An approach toward a rational classification of climate.
    Geographical Review, Vol. 38, 55-94.
    
    '''
    
    return ETThornthwaite(tem, lat, axis, start_year, start_month).cal()   

def Hargreaves(tmax, tmin, lat = 34.6, TMean = None, axis = None, start_year = 1992, start_day_of_year = 1):
    '''
    Calculate daily potential evapotranspiration based on the Hargreaves (1998) method.

    Parameters
    ----------
    tmax: float or array.
        Daily maximum temperature (℃).
    
    tmin: float or array.
        Daily minimum temperature (℃).
    
    **Optional
    ----------
    lat = float or array. Default 34.6° N. 
        Data latitude value (°).
    
        *Note: If lat is an array, it should have the same shape as the input data on the 
        non-computed axis!

    TMean = float or array. Default None. 
        Daily maximum temperature (℃). The default (None) is (tmax + tmin) * 0.5.
    
    axis = int. Default None. 
        Calculation axis. If not set (None), multidimensional data will be expanded to 1 dimension for calculation.
    
    start_year = int. Default 1992. 
        Data start year.
    
    start_day_of_year = int. Default 1. 
        Data start day of year. 
          
        *Note: start_year, start_month are based on calculated axis!
        
    Returns
    ----------
    Type: array.
          
    References
    ----------
    Allen, Richard et al (1998) Crop evapotranspiration - Guidelines for computing crop 
    water requirements - FAO Irrigation and drainage paper 56
    ISBN 92-5-104219-5
    
    '''
    
    return ETHargreaves(tmax, tmin, lat, TMean, axis, start_year, start_day_of_year).cal()   

def declination(day):
    '''
    Calculate declination (red) based on the method recommended by FAO-56.

    Parameters
    ----------
    day: int or array. 
        Day of year. 1-365 (normal year) or 366 (leap year).

    Returns
    ----------
    Type: array.
    
    '''
    return GeneralDay(day).declination()

def earth_sun_relative_distance(Day):
    '''
    Calculate sun earth relative distance (AU) based on the method recommended by FAO-56.

    Parameters
    ----------
    Day: int or array. 
        Day of year. 1-365 (normal year) or 366 (leap year).

    Returns
    ----------
    Type: array.
    
    '''
    return GeneralDay(Day).earth_sun_relative_distance() ** -1

def time_angle(day, lat):
    '''
    Calculate hour angle based on the method recommended by FAO-56 (t).

    Parameters
    ----------
    day: int or array. 
        Day of year. 1-365 (normal year) or 366 (leap year).

    lat: float or array. 
        Latitude (°).

    Returns
    ----------
    Type: array.
    
    '''
    return GeneralLat(day, lat).time_angle()

def solar_radiation_flux_oa(day, lat):
    '''
    Calculate extraatmospheric solar radiation flux (MJ/m2) based on the method recommended by FAO-56.

    Parameters
    ----------
    day: int or array. 
        Day of year. 1-365 (normal year) or 366 (leap year).

    lat: float or array. 
        Latitude (°).

    Returns
    ----------
    Type: array.
    
    '''
    return GeneralLat(day, lat).solar_radiation_flux_oa()

def day_light_hours(day, lat):
    '''
    Calculate daylight hours (h) based on the method recommended by FAO-56.

    Parameters
    ----------
    day: int or array. 
        Day of year. 1-365 (normal year) or 366 (leap year).

    lat: float or array.
        Latitude (°).

    Returns
    ----------
    Type: array.
    
    '''
    return GeneralLat(day, lat).day_light_hours()