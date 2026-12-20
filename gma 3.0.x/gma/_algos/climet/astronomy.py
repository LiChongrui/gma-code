# -*- coding: utf-8 -*-
"""历法换算与天文量：日序、赤纬、日地相对距离、时角、大气层外太阳辐射与白昼时数，取自 FAO-56。"""

from . import np, to_numeric_array

_DOY_CYCLE = None

def _day_of_year_(StartYear, StartDayOfYear, Length):
    '''
    构建从指定日期起逐日递增的日序（day of year）序列。

    日序按 400 年（146097 天）格里历周期查表，闰年规则在周期内完整重复，
    因此不必依赖日历库，也不受日历库年份范围的限制。

    Parameters
    ----------
    StartYear: int.
        The year of the first day.
    StartDayOfYear: int.
        The day of year of the first day.
    Length: int.
        The number of days.

    Returns
    ----------
    Type: 1D array.

    '''
    global _DOY_CYCLE

    if _DOY_CYCLE is None:
        years = np.arange(2000, 2400)
        is_leap_year = (years % 4 == 0) & ((years % 100 != 0) | (years % 400 == 0))
        year_days = np.where(is_leap_year, 366, 365)
        offset = np.repeat(np.concatenate(([0], np.cumsum(year_days)[:- 1])), year_days)
        _DOY_CYCLE = np.arange(146097) - offset + 1

    def days_before(Year):
        Year = Year - 1
        return 365 * Year + Year // 4 - Year // 100 + Year // 400

    start = (days_before(StartYear) - days_before(2000) + StartDayOfYear - 1) % 146097

    return _DOY_CYCLE.take(np.arange(start, start + Length), mode = 'wrap')

class SolarPosition:
    '''日序相关的几何量：赤纬、日地距离、时角、大气层外辐射、昼长'''

    def __init__(self, day):
        self._day = to_numeric_array(day)

    def declination(self):
        '''赤纬。（rad）'''
        return 0.409 * np.sin(2 * np.pi * self._day / 365 - 1.39)    #赤纬，取决于日序

    def earth_sun_relative_distance(self):
        '''日地相对距离。（-）'''
        return 1 + 0.033 * np.cos(2 * np.pi * self._day / 365)  #日地相对距离，取决于日序

    def time_angle(self, lat):
        '''时角。（rad）'''
        rad = np.deg2rad(lat)  # 弧度，取决于纬度
        dec = self.declination()
        # 极夜/极昼时 -tan(lat) * tan(dec) 会超出 [-1, 1]，裁剪后时角为 0 或 π
        return np.arccos(np.clip(-np.tan(rad) * np.tan(dec), -1, 1))

    def solar_radiation_flux_oa(self, lat):
        '''大气层外太阳辐射通量'''
        rad = np.deg2rad(lat)
        dec = self.declination()
        dr = self.earth_sun_relative_distance()
        ws = SolarPosition.time_angle(self, lat)

        return 24 * 60 / np.pi * 0.082 * dr * (ws * np.sin(rad) * np.sin(dec) + np.cos(rad) * np.cos(dec) * np.sin(ws))

    def day_light_hours(self, lat):
        '''白昼时数。（h）'''
        return 24 * SolarPosition.time_angle(self, lat) / np.pi #白昼时数

class SolarPositionGrid(SolarPosition):
    '''日序与纬度共同决定的几何量：返回一个日序 × 纬度的二维数组'''

    def __init__(self, day, lat):
        super().__init__(day)
        lat = to_numeric_array(lat)

        if self._day.ndim >= 2:
            raise ValueError('Only 1D day sequence is supported!')
        if lat.ndim >= 2:
            raise ValueError('Only 1D latitude sequence is supported!')

        self._lat = np.expand_dims(lat, 0)
        self._day = np.expand_dims(self._day, 1)

    def time_angle(self):
        '''时角。（rad）'''
        return SolarPosition.time_angle(self, self._lat)

    def solar_radiation_flux_oa(self):
        '''大气层外太阳辐射通量'''
        return SolarPosition.solar_radiation_flux_oa(self, self._lat)

    def day_light_hours(self):
        '''白昼时数。（h）'''
        return SolarPosition.day_light_hours(self, self._lat)
