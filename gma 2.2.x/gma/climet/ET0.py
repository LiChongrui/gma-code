# -*- coding: utf-8 -*-

from .._algos.climet import et0 as _et0

def PenmanMonteith(PRS, WIN, TMAX, TMIN, RHU, SSH, LAT, Day, ELE):
    '''
    Calculate daily crop reference evapotranspiration based on the 
    Penman-Monteith (FAO-56) method.

    Parameters
    ----------
    PRS: float or array. 
        Daily mean air pressure (hPa).

    WIN: float or array. 
        Average daily wind speed of 10m (m/s).

    TMAX: float or array. 
        Daily maximum temperature (℃).

    TMIN: float or array. 
        Daily minimum temperature (℃).

    RHU: float or array. 
        Average daily relative humidity (%).

    SSH: float or array.
        Hours of sunshine (hr).

    LAT: float or array. 
        Latitude (°).

    Day: int or array. 
        Day of year. 1-365 (normal year) or 366 (leap year).

    ELE: float or array. 
        Altitude (m).
    
    Returns
    ----------
    Type: float or array.

    '''
    
    return _et0.PenmanMonteith(PRS, WIN, TMAX, TMIN, RHU, SSH, LAT, Day, ELE).cal()


def Thornthwaite(TEM, LAT = 34.6, Axis = None, StartYear = 1992, StartMonth = 1):
    '''
    Calculate monthly potential evapotranspiration based on the Thornthwaite (1948) method.

    Parameters
    ----------
    TEM: array. 
    
        Monthly mean temperature (℃).
    
    **Optional
    ----------
    LAT = float or array. Default 34.6° N. 
        Data latitude value (°).
    
        *Note: If LAT is an array, it should have the same shape as the input data on the 
        non-computed axis!

    Axis = int. Default None. 
        Calculation axis. If not set (None), multidimensional data will be expanded to 1 dimension for calculation.
    
    StartYear = int. Default 1992.
        Data start year. 

    StartMonth = int. Defaults 1. 
        Data start month of year. 
    
    *Note: StartYear, StartMonth are based on calculated axis!

    Returns
    ----------
    Type: array.
          
    References
    ----------
    Thornthwaite, C.W. (1948) An approach toward a rational classification of climate.
    Geographical Review, Vol. 38, 55-94.
    
    '''
    
    return _et0.Thornthwaite(TEM, LAT, Axis, StartYear, StartMonth).cal()   

def Hargreaves(TMAX, TMIN, LAT = 34.6, TMean = None, Axis = None, StartYear = 1992, StartDayOfYear = 1):
    '''
    Calculate daily potential evapotranspiration based on the Hargreaves (1998) method.

    Parameters
    ----------
    TMAX: float or array.
        Daily maximum temperature (℃).
    
    TMIN: float or array.
        Daily minimum temperature (℃).
    
    **Optional
    ----------
    LAT = float or array. Default 34.6° N. 
        Data latitude value (°).
    
        *Note: If LAT is an array, it should have the same shape as the input data on the 
        non-computed axis!

    TMean = float or array. Default None. 
        Daily maximum temperature (℃). The default (None) is (TMAX + TMIN) * 0.5.
    
    Axis = int. Default None. 
        Calculation axis. If not set (None), multidimensional data will be expanded to 1 dimension for calculation.
    
    StartYear = int. Default 1992. 
        Data start year.
    
    StartDayOfYear = int. Default 1. 
        Data start day of year. 
          
        *Note: StartYear, StartMonth are based on calculated axis!
        
    Returns
    ----------
    Type: array.
          
    References
    ----------
    Allen, Richard et al (1998) Crop evapotranspiration - Guidelines for computing crop 
    water requirements - FAO Irrigation and drainage paper 56
    ISBN 92-5-104219-5
    
    '''
    
    return _et0.Hargreaves(TMAX, TMIN, LAT, TMean, Axis, StartYear, StartDayOfYear).cal()   
