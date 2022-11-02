# -*- coding: utf-8 -*-

from .algorithm.climet import clindex as _CI
from .algorithm.climet import cmana as _CANA
from .algorithm.climet import et0 as _ET0

def SPEI(PRE, PET, Axis = None, Scale = 1, Periodicity = 12):
    '''
    Standardized Precipitation Evapotranspiration Index
    ----------    
    Calculates the normalized precipitation evapotranspiration index based on the 
    Log-Logistic distribution.

    Parameters
    ----------
    PRE: array. 
        Precipitation (mm).

    PET: array. 
        Potential evapotranspiration (mm).

    **Optional
    ----------
    Axis = int. Default None. 
        Calculate axis. If not set (None), multidimensional data will expand all data into 
        one-dimensional calculations.

    Scale = int. Default 1.
        Time scale. For example: 1, 3 or others.
    
    Periodicity = int. Default 12. 
        Periodicity of data. For example: the monthly scale can have a period of 12.
    
    *Note: Scale, Periodicity are based on calculated axis!

    Returns
    ----------
    Type: array.
    
    References
    ----------
    Vicente-Serrano S M , S Beguería, JI López-Moreno. A Multiscalar Drought Index 
    Sensitive to Global Warming: The Standardized Precipitation Evapotranspiration Index[J]. 
    Journal of Climate, 2010, 23(7):1696-1718.  
    
    '''


def SPI(PRE, Axis = None, Scale = 1, Periodicity = 12):
    '''
    Standardized Precipitation Index
    ---------- 
    Calculates the normalized precipitation index based on the Gamma distribution.
    
    Parameters
    ----------
    PRE: array. 
        Precipitation (mm).

    **Optional
    ----------
    Axis = int. Default None. 
        Calculate axis. If not set (None), multidimensional data will expand all data into 
        one-dimensional calculations.

    Scale = int. Default 1.
        Time scale. For example: 1, 3 or others.
    
    Periodicity = int. Default 12. 
        Periodicity of data. For example: the monthly scale can have a period of 12.
    
    *Note: Scale, Periodicity are based on calculated axis!

    Returns
    ----------
    Type: array.
    
    References
    ----------
    McKee T B, Doesken N J, Kleis J. The relationship of drought frequency and duration to time scales[R]. 
    Eighth Conf. on Applied Climatology, Anaheim, CA: American Meteor Society, 1993.
    
    '''

    return _CI.SPI(PRE, Axis, Scale, Periodicity)

def PAP(PRE, Axis = None, Scale = 1, Periodicity = 12):
    '''
    Precipitation Anomaly Percentage
    ----------
    Calculates fluctuations in precipitation values to multi-year averages.
    
    Parameters
    ----------
    PRE: array. 
        Precipitation (mm).

    **Optional
    ----------
    Axis = int. Default None. 
        Calculate axis. If not set (None), multidimensional data will expand all data into 
        one-dimensional calculations.

    Scale = int. Default 1.
        Time scale. For example: 1, 3 or others.
    
    Periodicity = int. Default 12. 
        Periodicity of data. For example: the monthly scale can have a period of 12.
    
    *Note: Scale, Periodicity are based on calculated axis!

    Returns
    ----------
    Type: array.(%)
    
    '''

    return _CI.PAP(PRE, Axis, Scale, Periodicity)


class ET0:
    
    def PenmanMonteith(PRS, WIN, TMAX, TMIN, RHU, SSH, LAT, Day, ELE):
        '''
        Penman-Monteith
        ----------
        Daily crop reference evapotranspiration was calculated based on the Penman-Monteith
        method (FAO-56).
    
        Parameters
        ----------
        PRS: float or array. 
            Daily mean air pressure (hPa).
    
        WIN: float or array. 
            Average daily wind speed of 10m (m/s).
    
        TMAX: float or array. 
            Daily maximum temperature (°C).
    
        TMIN: float or array. 
            Daily minimum temperature (°C).
    
        RHU: float or array. 
            Average daily relative humidity (%).
    
        SSH: float or array.
            Hours of sunshine (hr).
    
        LAT: float or array. 
            Latitude (°).
    
        Day: int or array. 
            Date, in day order (Julian day). 1-365 (normal year) or 366 (leap year).
    
        ELE: float or array. 
            Altitude (m).
        
        Returns
        ----------
        Type: float or array.
    
        '''
        
        return _ET0.PenmanMonteith(PRS, WIN, TMAX, TMIN, RHU, SSH, LAT, Day, ELE).CAL()
    
    
    def Thornthwaite(TEM, LAT = 34.6, Axis = None, StartYear = 1992, StartMonth = 1):
        '''
        Thornthwaite
        ----------
        Monthly potential evapotranspiration was calculated based on the Thornthwaite (1948) method.
    
        Parameters
        ----------
        TEM: array. 
        
            Monthly mean temperature (°C).
        
        **Optional
        ----------
        LAT = float or array. 
            Default 34.6° N. Data latitude value (°).
        
            *Note: If LAT is an array, it should have the same shape as the input data on the 
            non-computed axis!

        Axis = int. Default None. 
            Calculate axis. If not set (None), multidimensional data will expand all data into 
            one-dimensional calculations.
        
        StartYear = int. Default 1992.
            Data start year. 
    
        StartMonth = int. Defaults 1. 
            Data start month. 
        
        *Note: StartYear, StartMonth are based on calculated axis!

        Returns
        ----------
        Type: array.
              
        References
        ----------
        Thornthwaite, C.W. (1948) An approach toward a rational classification of climate.
        Geographical Review, Vol. 38, 55-94.
        
        '''
        
        return _ET0.Thornthwaite(TEM, LAT, Axis, StartYear, StartMonth).CAL()   
    
    def Hargreaves(TMAX, TMIN, LAT = 34.6, TMean = None, Axis = None, StartYear = 1992, StartDayOfYear = 1):
        '''
        Hargreaves
        ----------
        Daily potential evapotranspiration was calculated based on the Hargreaves (1998) method.
    
        Parameters
        ----------
        TMAX: float or array.
            Daily maximum temperature (°C).
        
        TMIN: float or array.
            Daily minimum temperature (°C).
        
        **Optional
        ----------
        LAT = float or array. Default 34.6° N. 
            Data latitude value (°).
        
            *Note: If LAT is an array, it should have the same shape as the input data on the 
            non-computed axis!
    
        TMean = float or array. Default None. 
            Daily maximum temperature (°C). The default (None) is (TMAX + TMIN) * 0.5.
        
        Axis = int. Default None. 
            Calculate axis. If not set (None), multidimensional data will expand all data into 
            one-dimensional calculations.
        
        StartYear = int. Default 1992. 
            Data start year.
        
        StartDayOfYear = int. Defaults 1. 
            Data start date sequence. 
              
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
        
        return _ET0.Hargreaves(TMAX, TMIN, LAT, TMean, Axis, StartYear, StartDayOfYear).CAL()   
    
def MKMutationTest(Data, Axis = None):
    '''
    Mann-Kendall mutation test
    ----------
    Mutation test for time series data based on Mann-Kendall method.

    Parameters
    ----------
    TEM: array. 
        Data to be checked.
    
    **Optional
    ----------
    Axis = int. Defaults None. 
        Calculate axis. If not set (None), multidimensional data will expand all data into 
        one-dimensional calculations.
    
    Returns
    ----------
    Type: namedtuple.
        Contains forward (UFk) and reverse (UBk).

    '''
    
    return _CANA.MKMutationTest(Data, Axis)

class Other:

    def Declination(Day):
        '''
        Declination
        ----------
        Declination (red) is calculated based on the method recommended by FAO-56.

        Parameters
        ----------
        Day: int or array. 
            Date, in day order (Julian day). 1-365 (normal year) or 366 (leap year).

        Returns
        ----------
        Type: array.
        
        '''
        return _ET0.GeneralDay(Day).Declination()

    def RDBSunAndEarth(Day):
        '''
        Relative distance between the sun and the earth
        ----------
        The Sun-Earth relative distance (AU) was calculated based on the method recommended by FAO-56.

        Parameters
        ----------
        Day: int or array. 
            Date, in day order (Julian day). 1-365 (normal year) or 366 (leap year).

        Returns
        ----------
        Type: array.
        
        '''
        return _ET0.GeneralDay(Day).RDBSunAndEarth() ** -1

    def HourAngle(Day, LAT):
        '''
        Hour angle
        ----------
        The Hour angle (t) is calculated based on the method recommended by FAO-56.

        Parameters
        ----------
        Day: int or array. 
            Date, in day order (Julian day). 1-365 (normal year) or 366 (leap year).

        LAT: float or array. 
            Latitude (°).

        Returns
        ----------
        Type: array.
        
        '''
        return _ET0.GeneralLAT(Day, LAT).TimeAngle()

    def SolarRadiationFluxOA(Day, LAT):
        '''
        Solar radiation flux outside the atmosphere.
        ----------
        The solar radiation flux in the outer atmosphere (MJ/m2) was calculated based on the method 
        recommended by FAO-56.

        Parameters
        ----------
        Day: int or array. 
            Date, in day order (Julian day). 1-365 (normal year) or 366 (leap year).

        LAT: float or array. 
            Latitude (°).

        Returns
        ----------
        Type: array.
        
        '''
        return _ET0.GeneralLAT(Day, LAT).SolarRadiationFluxOA()

    def DaylightHours(Day, LAT):
        '''
        Day light hours
        ----------
        Day light hours (h) were calculated based on the method recommended by FAO-56.

        Parameters
        ----------
        Day: int or array. 
            Date, in day order (Julian day). 1-365 (normal year) or 366 (leap year).

        LAT: float or array.
            Latitude (°).

        Returns
        ----------
        Type: array.
        
        '''
        return _ET0.GeneralLAT(Day, LAT).DaylightHours()





