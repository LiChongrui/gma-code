# -*- coding: utf-8 -*-

from .info import RasterFormatInfo, VectorFormatInfo

def GetRasterFormat(Format = 'GTiff'):
    '''
    Get raster format!
    
    **Optional
    ----------
    Format = str. Default 'GTiff'.
        A raster format.     
        
    Returns
    ----------
    Type: class. A RasterFormat class.
    
    '''
    if isinstance(Format, RasterFormat):
        return Format

    return RasterFormat(Format)

def GetVectorFormat(Format = 'ESRI Shapefile'):
    '''
    Get vector format!
    
    **Optional
    ----------
    Format = str. Default 'ESRI Shapefile'.
        A vector format.   
    
    Returns
    ----------
    Type: class. A VectorFormat class.
    
    '''
    if isinstance(Format, VectorFormat):
        return Format

    return VectorFormat(Format)

class RasterFormat(RasterFormatInfo):

    def __init__(self, Format = 'GTiff'):
        super().__init__(Format)
        self.CreationOptions = self._RCOptions()
        
    def SetCreationOptions(self, **kwargs):
        '''Set create options! For more, see .CreationOptionInfo['name']!''' 
        OptionsName = list(self.CreationOptionInfo['name'])
        SetKeys = list(set(OptionsName) & set(kwargs.keys())) 

        ErrorKeys = list(set(kwargs.keys()) - set(SetKeys))
        if ErrorKeys:
            print(f'Format "{self.Format}" does not support {ErrorKeys}, these will be ignored.\nPlease select options from: {OptionsName}.')

        for k in SetKeys:
            self.CreationOptions[k] = kwargs[k]

    @property    
    def RCOptions(self):
       '''Generate create options list!--> list''' 
       return [f"{k}={v}" for k,v in self.CreationOptions.items()]

    def _RCOptions(self):
        '''根据栅格格式生成创建选项。--> list''' 
        CreationOptionInfo = self.CreationOptionInfo
        
        if len(CreationOptionInfo) == 0:
            CreationOption = {}
        else:
            NAIndex = CreationOptionInfo.index[CreationOptionInfo['default'].isna()]
            CreationOptionInfo = CreationOptionInfo.drop(index = NAIndex)
            
            CreationOption = dict(zip(CreationOptionInfo['name'], CreationOptionInfo['default']))
            
        return CreationOption

class VectorFormat(VectorFormatInfo):

    def __init__(self, Format = 'ESRI Shapefile'):

        super().__init__(Format)
        
        self.CreationOptions = self._VLCOptions()
        
    def SetCreationOptions(self, **kwargs):
        '''Set create options!''' 
        OptionsName = list(self.CreationOptionInfo['name'])
        SetKeys = list(set(OptionsName) & set(kwargs.keys()))   
        
        ErrorKeys = list(set(kwargs.keys()) - set(SetKeys))
        
        if ErrorKeys:
            print(f'Format "{self.Format}" does not support {ErrorKeys}, these will be ignored.\nPlease select options from: {OptionsName}.')

        for k in SetKeys:
            self.CreationOptions[k] = kwargs[k]

    @property    
    def VLCOptions(self):
       '''Generate create options list!--> list''' 
       return [f"{k}={v}" for k,v in self.CreationOptions.items()]


    def _VLCOptions(self):
        '''根据矢量格式生成创建选项。--> list''' 
        CreationOptionInfo = self.CreationOptionInfo
        
        if len(CreationOptionInfo) == 0:
            CreationOption = {}
        else:
            NAIndex = CreationOptionInfo.index[CreationOptionInfo['default'].isna()]
            CreationOptionInfo = CreationOptionInfo.drop(index = NAIndex)
            
            CreationOption = dict(zip(CreationOptionInfo['name'], CreationOptionInfo['default']))
            
        return CreationOption  
