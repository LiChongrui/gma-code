# -*- coding: utf-8 -*-
"""
潜在蒸散量。
"""

from .._algos.climet import et0 as _et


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
    
    return _et.ETPenmanMonteith(prs, win, tmax, tmin, rhu, ssh, lat, Day, ele).calculate()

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
    
    return _et.ETThornthwaite(tem, lat, axis, start_year, start_month).calculate()   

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
        Daily mean temperature (℃). The default (None) is (tmax + tmin) * 0.5.
    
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
    
    return _et.ETHargreaves(tmax, tmin, lat, TMean, axis, start_year, start_day_of_year).calculate()
