# -*- coding: utf-8 -*-

from ..algos.climet import et0 as _ET0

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
    return _ET0.GeneralDay(Day).Declination()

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
    return _ET0.GeneralDay(Day).RDBSunAndEarth() ** -1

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
    return _ET0.GeneralLAT(Day, LAT).TimeAngle()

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
    return _ET0.GeneralLAT(Day, LAT).SolarRadiationFluxOA()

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
    return _ET0.GeneralLAT(Day, LAT).DaylightHours()

