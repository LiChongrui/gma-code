# -*- coding: utf-8 -*-

from .algos.climet import clindex as _CI
from .algos.climet import cmana as _CANA
from .algos.climet import et0 as _ET0
from .algos.core.utils import _InitAPIClass 

@_InitAPIClass
class ClimateIndex:
    '''Climate index tools.'''
    def SPEI(PRE, PET, Axis = None, Scale = 1, Periodicity = 12, Distribution = 'LogLogistic'):
        '''
        Calculate the Standardized Precipitation Evapotranspiration Index. 
        
        Parameters
        ----------
        PRE: array. 
            Precipitation (mm).
    
        PET: array. 
            Potential evapotranspiration (mm).
    
        **Optional
        ----------
        Axis = int. Default None. 
            Calculation axis. If not set (None), multidimensional data will be expanded to 1 dimension for calculation.
    
        Scale = int. Default 1.
            Time scale. For example: 1, 3 or others.
        
        Periodicity = int. Default 12. 
            Periodicity of data. For example: the monthly scale can have a period of 12.
            
        Distribution = str. Default 'LogLogistic'.
            Distribution type to be used for the internal fitting/transform computation. 
            Supported distributions include: 
     
                'Gamma'(Maximum Likelihood Estimation), 
                
                'LogLogistic'(L-Moment Estimation(PWD)),
                
                'Pearson3'(L-Moment Estimation).
        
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
        
        return _CI.SPEI(PRE, PET, Axis, Scale, Periodicity, Distribution)
        
    def SPI(PRE, Axis = None, Scale = 1, Periodicity = 12, Distribution = 'Gamma'):
        '''
        Calculate the Standardized Precipitation Index.
        
        Parameters
        ----------
        PRE: array. 
            Precipitation (mm).
    
        **Optional
        ----------
        Axis = int. Default None. 
            Calculation axis. If not set (None), multidimensional data will be expanded to 1 dimension for calculation.
    
        Scale = int. Default 1.
            Time scale. For example: 1, 3 or others.
        
        Periodicity = int. Default 12. 
            Periodicity of data. For example: the monthly scale can have a period of 12.
            
        Distribution = str. Default 'Gamma'.
            Distribution type to be used for the internal fitting/transform computation.
            Supported distributions include: 
     
                'Gamma'(Maximum Likelihood Estimation), 
                
                'LogLogistic'(L-Moment Estimation(PWD)),
                
                'Pearson3'(L-Moment Estimation).
        
        *Note: Scale, Periodicity are based on calculated axis!
    
        Returns
        ----------
        Type: array.
        
        References
        ----------
        McKee T B, Doesken N J, Kleis J. The relationship of drought frequency and duration to time scales[R]. 
        Eighth Conf. on Applied Climatology, Anaheim, CA: American Meteor Society, 1993.
        
        '''
    
        return _CI.SPI(PRE, Axis, Scale, Periodicity, Distribution)
    
    def PAP(PRE, Axis = None, Scale = 1, Periodicity = 12):
        '''
        Calculate fluctuation of precipitation to multi-year averages.
        
        Parameters
        ----------
        PRE: array. 
            Precipitation (mm).
    
        **Optional
        ----------
        Axis = int. Default None. 
            Calculation axis. If not set (None), multidimensional data will be expanded to 1 dimension for calculation.
    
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

@_InitAPIClass
class ET0:
    '''Evaporation calculation tools.'''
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
        
        return _ET0.PenmanMonteith(PRS, WIN, TMAX, TMIN, RHU, SSH, LAT, Day, ELE).CAL()
    
    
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
        
        return _ET0.Thornthwaite(TEM, LAT, Axis, StartYear, StartMonth).CAL()   
    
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
        
        return _ET0.Hargreaves(TMAX, TMIN, LAT, TMean, Axis, StartYear, StartDayOfYear).CAL()   

@_InitAPIClass
class Diagnosis:
    '''Climate diagnostic tools.'''
    def MKMutationTest(Data, Axis = None):
        '''
        Mutation test for time series data based on Mann-Kendall method.

        Parameters
        ----------
        Data: array. 
            Data to be tested.

        **Optional
        ----------
        Axis = int. Default None. 
            Calculation axis. If not set (None), multidimensional data will be expanded to 1 dimension for calculation.

        Returns
        ----------
        Type: namedtuple.
            Contains both forward (UFk) and reverse (UBk) results.

        '''

        return _CANA.MKMutationTest(Data, Axis)
    
    def Buishand(Data, Axis = None, Method = 'Q'):
        '''
        Checks homogeneity test using Buishand's methods proposed in T. A. Buishand (1982).

        Parameters
        ----------
        Data: array. 
            Data to be tested.

        **Optional
        ----------
        Axis = int. Default None. 
            Calculation axis. If not set (None), multidimensional data will be expanded to 1 dimension for calculation.
            
        Method = str. Default 'Q'. 
            Buishand's method. Supported methods include: 

            'Q', 'Range', 'LL Ration', 'U'.

        Returns
        ----------
        Type: namedtuple.
            Statistic:
                R('Range'): Buishand's Q Statistics range divided by squire root of sample size [R/sqrt(n)].
                
                Q('Q'): Maximum of absolute Buishand's Q Statistics divided by squire root of sample size [Q/sqrt(n)].
                
                V('LL Ration'): Maximum of absolute Buishand's weighted adjusted partial sum S.
                
                U('U'): Buishand's U Statistics.
            LOC: Probable change point location index (Start from 1).
            
        '''

        return _CANA.Homogeneity(Data, Axis).Buishand(Method)
    
    def SNHT(Data, Axis = None):
        '''
        Checks homogeneity test using H. Alexandersson (1986) method.

        Parameters
        ----------
        Data: array. 
            Data to be tested.

        **Optional
        ----------
        Axis = int. Default None. 
            Calculation axis. If not set (None), multidimensional data will be expanded to 1 dimension for calculation.
            
        Returns
        ----------
        Type: namedtuple.
            MAXT: Maximum of SNHT T Statistics.
            
            LOC: Probable change point location index (Start from 1).
            
        '''

        return _CANA.Homogeneity(Data, Axis).SNHT()
    
    def Pettitt(Data, Axis = None):
        '''
        Checks homogeneity test using A. N. Pettitt's (1979) method.

        Parameters
        ----------
        Data: array. 
            Data to be tested.

        **Optional
        ----------
        Axis = int. Default None. 
            Calculation axis. If not set (None), multidimensional data will be expanded to 1 dimension for calculation.
            
        Returns
        ----------
        Type: namedtuple.
            MAXU: Maximum of absolute Pettitt's U Statistics.
            
            LOC: Probable change point location index (Start from 1).
            
            p: p-value of the significance test.
            
        '''

        return _CANA.Homogeneity(Data, Axis).Pettitt()

@_InitAPIClass
class Astronomy:
    '''Astronomical meteorological tools.'''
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

