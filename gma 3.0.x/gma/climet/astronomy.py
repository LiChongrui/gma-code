# -*- coding: utf-8 -*-
"""历法换算与天文量：日序、赤纬、日地相对距离、时角、大气层外太阳辐射与白昼时数，取自 FAO-56。"""

from .._algos.climet import astronomy as _as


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
    return _as.SolarPosition(day).declination()

def earth_sun_relative_distance(day):
    '''
    Calculate sun earth relative distance (AU) based on the method recommended by FAO-56.

    Parameters
    ----------
    day: int or array. 
        Day of year. 1-365 (normal year) or 366 (leap year).

    Returns
    ----------
    Type: array.
    
    '''
    return _as.SolarPosition(day).earth_sun_relative_distance() ** -1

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
    return _as.SolarPositionGrid(day, lat).time_angle()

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
    return _as.SolarPositionGrid(day, lat).solar_radiation_flux_oa()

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
    return _as.SolarPositionGrid(day, lat).day_light_hours()
