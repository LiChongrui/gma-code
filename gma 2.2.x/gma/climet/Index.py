# -*- coding: utf-8 -*-

from .._algos.climet import clindex as _ci
from .._algos.climet import meindex as _mi

def SPEI(PRE, PET, Axis = None, Scale = 1, Periodicity = 12, Distribution = 'LogLogistic',
         FitMethod = 'LMoment', Calibration = None):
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
 
            'Gamma', 'LogLogistic', 'Pearson3'.
            
    FitMethod = str. Default 'LMoment'.
        Fitting methods for distribution parameters. 
        Supported method include: 
 
            'MLE': Maximum Likelihood Estimation, 
            
            'LMoment': L-Moment Estimation(PWD),
            
            'LMoment2': L-Moment Estimation.

    Calibration = list, slice or None. Default None.
        Fit the calibration interval of distribution parameter data, Based on the Periodicity.
        Default(None) using all data. For example: 
            
            Select the data from 1-5 Periodicity to fit parameters: 
                
                Calibration = [0, 5]
            
            Then apply the parameter fitting results to all data.
    
    *Note: Scale, Periodicity, Calibration are based on calculated axis!

    Returns
    ----------
    Type: array.
    
    References
    ----------
    Vicente-Serrano S M , S Beguería, JI López-Moreno. A Multiscalar Drought Index 
    Sensitive to Global Warming: The Standardized Precipitation Evapotranspiration Index[J]. 
    Journal of Climate, 2010, 23(7):1696-1718.  
    
    '''
    
    return _ci.spei(PRE, PET, Axis, Scale, Periodicity, Distribution, FitMethod, Calibration)
    
def SPI(PRE, Axis = None, Scale = 1, Periodicity = 12, Distribution = 'Gamma',
        FitMethod = 'MLE', Calibration = None):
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
 
            'Gamma', 'LogLogistic', 'Pearson3'.
            
    FitMethod = str. Default 'MLE'.
        Fitting methods for distribution parameters. 
        Supported method include: 
 
            'MLE': Maximum Likelihood Estimation, 
            
            'LMoment': L-Moment Estimation(PWD),
            
            'LMoment2': L-Moment Estimation.

    Calibration = list, slice or None. Default None.
        Fit the calibration interval of distribution parameter data, Based on the Periodicity.
        Default(None) using all data. For example: 
            
            Select the data from 1-5 Periodicity to fit parameters: 
                
                Calibration = [0, 5]
            
            Then apply the parameter fitting results to all data.
    
    *Note: Scale, Periodicity, Calibration are based on calculated axis!

    Returns
    ----------
    Type: array.
    
    References
    ----------
    McKee T B, Doesken N J, Kleis J. The relationship of drought frequency and duration to time scales[R]. 
    Eighth Conf. on Applied Climatology, Anaheim, CA: American Meteor Society, 1993.
    
    '''

    return _ci.spi(PRE, Axis, Scale, Periodicity, Distribution, FitMethod, Calibration)

def SWAP(PRE, a = 0.9, N = 44, Axis = None, Scale = 1, Periodicity = 365, Distribution = 'Gamma', 
        FitMethod = 'MLE', Calibration = None):
    '''
    Calculate the Standardized Weighted Average of Precipitation.
    
    Parameters
    ----------
    PRE: array. 
        Precipitation (mm).

    **Optional
    ----------
    a = float. Default 0.9. 
        The parameter of weight decay over time.
        
    N = int. Default 44. 
        Days of Impact in the Early Stage.  
    
    Axis = int. Default None. 
        Calculation axis. If not set (None), multidimensional data will be expanded to 1 dimension for calculation.

    Scale = int. Default 1.
        Time scale. For example: 1, 3 or others.
    
    Periodicity = int. Default 365. 
        Periodicity of data. For example: the monthly scale can have a period of 12.
        
    Distribution = str. Default 'Gamma'.
        Distribution type to be used for the internal fitting/transform computation. 
        Supported distributions include: 
 
            'Gamma', 'LogLogistic', 'Pearson3'.
            
    FitMethod = str. Default 'MLE'.
        Fitting methods for distribution parameters. 
        Supported method include: 
 
            'MLE': Maximum Likelihood Estimation, 
            
            'LMoment': L-Moment Estimation(PWD),
            
            'LMoment2': L-Moment Estimation.

    Calibration = list, slice or None. Default None.
        Fit the calibration interval of distribution parameter data, Based on the Periodicity.
        Default(None) using all data. For example: 
            
            Select the data from 1-5 Periodicity to fit parameters: 
                
                Calibration = [0, 5]
            
            Then apply the parameter fitting results to all data.
    
    *Note: Scale, Periodicity, Calibration are based on calculated axis!

    Returns
    ----------
    Type: array.
    
    References
    ----------
    J2009-Determining the start, duration, and strength of flood and drought with daily precipitation: Rational
    J2014-The day-to-day monitoring of the 2011 severe drought in China.
    GB/T 20481—201× Grades of meteorological drought.
    
    '''

    return _ci.swap(PRE, a, N, Axis, Scale, Periodicity, Distribution, FitMethod, Calibration)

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
    Type: array.
    
    References
    ----------
    https://image.data.cma.cn/staticDry/article/20170927151824947.pdf
    
    '''

    return _ci.pap(PRE, Axis, Scale, Periodicity)

def RMI(PRE, PET, Axis = None, Scale = 1):
    '''
    Calculate Relative Moisture Index.
    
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

    Returns
    ----------
    Type: array.
    
    References
    ----------
    https://image.data.cma.cn/staticDry/article/20170927151824947.pdf
    
    '''

    return _ci.rmi(PRE, PET, Axis, Scale)

def PCI(PRE, Axis = None, Scale = 1, Periodicity = 12):
    '''
    Calculate Precipitation Concentration Index.
    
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
    Type: array.
    
    *Note: 
        
        1.The PCI index scales down the amount of Axis data. On Axis, 
    there is only one set of results per Periodicity.
    
        2.Data on Axis with less than one Periodicity will not be computed!.
    
    References
    ----------
    De Luis M, González-Hidalgo J C, Raventós J, et al. 1997. Distribucion espacial de la 
    concentracion y agresividad de la lluvia en el territorio de la Comunidad Valenciana [J]. 
    Cuaternario y Geomorfologia, 11: 33–44.
    
    Oliver J E. 1980. Monthly precipitation distribution: A comparative index [J]. Professional
    Geographer, 32: 300–309.
    
    '''

    return _ci.pci(PRE, Axis, Scale, Periodicity)

def CWDI(PRE, ETc, Axis = None, Weights = [0.3, 0.25, 0.2, 0.15, 0.1], DurationPerWeight = 10):
    '''
    Calculate Crop Water Deficit Index.
    
    Parameters
    ----------
    PRE: array. 
        Precipitation (mm).
        
    ETc: array. 
        Crop water requirements (mm).

    **Optional
    ----------
    Axis = int. Default None. 
        Calculation axis. If not set (None), multidimensional data will be expanded to 1 dimension for calculation.

    Weights = list. Default [0.3, 0.25, 0.2, 0.15, 0.1].
        Weighting factors.

    DurationPerWeight = int. Default 10. 
        The length of water deficit corresponding to each weighting factor.
    
    *Note: The data used in calculating each CWDI is len(Weights) × DurationPerWeight.

    Returns
    ----------
    Type: array(%).
    
    References
    ----------
    Li Chongrui, You Songcai, Wu Yongfeng, Wang Yihao. Improved crop water deficit index for monitoring 
    drought disaster change process of spring maize in the Northeast China[J]. 
    Transactions of the Chinese Society of Agricultural Engineering (Transactions of the CSAE), 
    2019, 35(21): 175-185. DOI: 10.11975/j.issn.1002-6819.2019.21.021
    
    '''

    return _mi.MoistureIndex(PRE, ETc, Axis).cwdi(Weights, DurationPerWeight)