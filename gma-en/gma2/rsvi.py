# -*- coding: utf-8 -*-

from .algorithm.rsidx import norvi as _NVI
from .algorithm.rsidx import recalvi as _RCVI


class SimpleVI:
    '''Simple vegetation index.'''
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
        return _NVI.MultiPARVI(Blue, Red, Nir).EVI()
    
    def NDBI(Nir, Swir):
        '''
        Calculate the Normalized Differnce Building Index.
    
        Parameters
        ----------
        Nir: array.
            Near-infrared band data.
    
        Swir: array. 
            Short-wave red band data.
    
        Returns
        ----------
        Type：array.
        
        '''
        return _NVI.SimpleVI(Nir, Swir).NDBI()
    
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
    
        return _NVI.SimpleVI(Red, Nir).NDVI()
    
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
        return _NVI.SimpleVI(Green, Nir).NDWI()


class ReCalVI:
    '''Re-calculate vegetation index.'''

    def TVDI(VI, LST, ValidVIRange = [0.2, 0.8], ValidLSTRange = [200, 350], Delta = 0.01,
             VINoData = None, LSTNoData = None, OutNoData = -1.0):
    
        '''
        Calculate the Temperature Vegetation Drought Index.
    
        Parameters
        ----------
        VI: array.
            Vegetation index data.
    
        LST: array.
            Land surface temperature (K).
    
        **Optional
        ----------
        ValidVIRange = list. Default [0.2, 0.8]. 
            Valid value range of vegetation index participating in wet and dry edge fitting.
    
        ValidLSTRange = list. Default [200, 350]. 
            Valid value range of land surface temperature participating in wet and dry edge fitting.
    
        Delta = float. Default 0.01. 
            The sample spacing for vegetation index sampling during wet and dry edge fitting.
    
        VINoData = float. Default None.
            Invalid value in vegetation index data.
    
        LSTNoData = float. Default None.
            Invalid value in land surface temperature data.
    
        OutNoData = float. Default -1.0.
            Invalid values in TVDI results. The value of the corresponding position of VINoData and LSTNoData   
            will also be changed to OutNoData.
    
        Returns
        ----------
        Type: namedtuple.
                           
            TVDI: TVDI results.
            
            XVI: VI involved in fitting.
            
            WetLST: Wet edge LST involved in fitting.
            
            DryLST: Dry edge LST involved in fitting.
            
            WetA: Wet side equation coefficients.
            
            WetB: Wet side equation constants.
            
            DryA: Dry side equation coefficients.
            
            DryB: Dry side equation constants
            
        '''
    
        return _RCVI.MoistureVI(VI, LST).TVDI(ValidVIRange = ValidVIRange,
                                              ValidLSTRange = ValidLSTRange,
                                              Delta = Delta,
                                              VINoData = VINoData,
                                              LSTNoData = LSTNoData,
                                              OutNoData = OutNoData)
    
        
        
        
    
