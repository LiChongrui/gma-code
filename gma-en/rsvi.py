# -*- coding: utf-8 -*-
"""
遥感、气象的指数运算的相关算法。
"""

from .algorithm.calrsvi import CALIndex as _CALI

def EVI(Blue, Red, Nir):
    '''
    Calculate the Enhanced Vegetation Index.
    
    Parameters
    ----------
    Blue: array.
        Blu-ray band data.
    
    Red: array.
        Red-infrared band data.
    
	Nir: array.
        Near-infrared band data.
    
    Returns
    ----------
    Type：array.
    
	'''
    return _CALI(Blue, Red, Nir).EVI()

def NDBI(Nir, Swir):
    '''
    Calculate the Normalized Differnce Building Index.

    Parameters
    ----------
	Nir: array.
        Near-infrared band data.

	Swir: array。
        Short-wave red band data.

    返回
    ----------
    类型：float 或 array。
    
	'''
    return _CALI(Nir, Swir).NDBI()

def NDVI(Red, Nir):
    '''
    Calculate the Normalized Differnce Vegetation Index.

    Parameters
    ----------
    Red: array.
        Red-infrared band data.
    
	Nir: array.
        Near-infrared band data.
    
    Returns
    ----------
    Type：array.

    '''

    return _CALI(Red, Nir).NDVI()

def NDWI(Green, Nir):
    '''
    Calculate the Normalized Difference Water Index.

    Parameters
    ----------
    Green: array.
        Green light band data.
    
	Nir: array.
        Near-infrared band data.

    Returns
    ----------
    Type：array.

    '''
    return _CALI(Green, Nir).NDWI()


def TVDI(VI, LST, ValidVIRange = [0.2, 0.8], ValidLSTRange = [200, 350], Delta = 0.01,
         VINoData = None, LSTNoData = None, OutNoData = -1.0):

    '''
    Calculate the Temperature Vegetation Drought Index.

    Parameters
    ----------
    VI: array.
        Vegetation Index data.

    LST: array.
        Land surface temperature (K).

    **Optional
    ----------
    ValidVIRange = list. Default [0.2, 0.8]. 
        Valid value range of vegetation index participating in wet and dry edge fitting

    ValidLSTRange = list. Default [200, 350]. 
        The effective value range (K) of the land surface temperature participating in the 
        fitting of the dry and wet edges.

    Delta = float. Default 0.01. 
        The sample spacing for vegetation index sampling during wet and dry edge fitting.

    VINoData = float. Default None.
        Invalid value in vegetation index data.

    LSTNoData = float. Default None.
        Invalid value in land surface temperature data.

    OutNoData = float. Default -1.0.
        Invalid values in TVDI results, default VINoData, LSTNoData fields will be changed to
        OutNoData. 

    Returns
    ----------
    Type: 
        array: TVDI.
        
        array: VI involved in fitting.
        
        array: Wet edge LST involved in fitting.
        
        array: Dry edge LST involved in fitting.
        
        list:  [wet side equation coefficients, wet side equation constants].
        
        list: [dry side equation coefficients, dry side equation constants].


    '''

    return _CALI(VI, LST).TVDI(ValidVIRange = ValidVIRange, ValidLSTRange = ValidLSTRange,
                               Delta = Delta,
                               VINoData = VINoData,
                               LSTNoData = LSTNoData,
                               OutNoData = OutNoData)

    
    
    
    
