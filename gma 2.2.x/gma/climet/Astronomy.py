# -*- coding: utf-8 -*-

from .._algos.climet import et0 as _et0

def Declination(Day):
    '''
    Calculate declination (red) based on the method recommended by FAO-56.

    Parameters
    ----------
    Day: int or array. 
        Day of year. 1-365 (normal year) or 366 (leap year).

    Returns
    ----------
    Type: array.
    
    '''
    return _et0.GeneralDay(Day).declination()

def RDBSunAndEarth(Day):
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
    return _et0.GeneralDay(Day).earth_sun_relative_distance() ** -1

def HourAngle(Day, LAT):
    '''
    Calculate hour angle based on the method recommended by FAO-56 (t).

    Parameters
    ----------
    Day: int or array. 
        Day of year. 1-365 (normal year) or 366 (leap year).

    LAT: float or array. 
        Latitude (°).

    Returns
    ----------
    Type: array.
    
    '''
    return _et0.GeneralLAT(Day, LAT).time_angle()

def SolarRadiationFluxOA(Day, LAT):
    '''
    Calculate extraatmospheric solar radiation flux (MJ/m2) based on the method recommended by FAO-56.

    Parameters
    ----------
    Day: int or array. 
        Day of year. 1-365 (normal year) or 366 (leap year).

    LAT: float or array. 
        Latitude (°).

    Returns
    ----------
    Type: array.
    
    '''
    return _et0.GeneralLAT(Day, LAT).solar_radiation_flux_oa()

def DaylightHours(Day, LAT):
    '''
    Calculate daylight hours (h) based on the method recommended by FAO-56.

    Parameters
    ----------
    Day: int or array. 
        Day of year. 1-365 (normal year) or 366 (leap year).

    LAT: float or array.
        Latitude (°).

    Returns
    ----------
    Type: array.
    
    '''
    return _et0.GeneralLAT(Day, LAT).day_light_hours()

