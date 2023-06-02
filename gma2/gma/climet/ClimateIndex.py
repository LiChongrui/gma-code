# -*- coding: utf-8 -*-

from ..algos.climet import clindex as _CI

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

