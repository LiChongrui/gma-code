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
        self.CreationOptions = self._get_creation_opts_()
        
    def SetCreationOptions(self, **kwargs):
        '''Set create options! For more, see .CreationOptionInfo['name']!''' 
        OptionsName = list(self.CreationOptionsInfo['name'])
        SetKeys = list(set(OptionsName) & set(kwargs.keys())) 

        ErrorKeys = list(set(kwargs.keys()) - set(SetKeys))
        if ErrorKeys:
            print(f'Format "{self.Name}" does not support {ErrorKeys}, these will be ignored.\nPlease select options from: {OptionsName}.')

        for k in SetKeys:
            self.CreationOptions[k] = kwargs[k]

    @property    
    def RCOptions(self):
       '''Generate create options list!--> list''' 
       return [f"{k}={v}" for k,v in self.CreationOptions.items()]

    def _get_creation_opts_(self):
        '''根据栅格格式生成创建选项。--> list''' 
        CreationOptionsInfo = self.CreationOptionsInfo
        
        if len(CreationOptionsInfo) == 0:
            CreationOptions = {}
        else:
            CreationOptionsInfo = CreationOptionsInfo.query("default != ''")
            
            CreationOptions = dict(zip(CreationOptionsInfo['name'], CreationOptionsInfo['default']))
            
        return CreationOptions

class VectorFormat(VectorFormatInfo):

    def __init__(self, Format = 'ESRI Shapefile'):

        super().__init__(Format)
        
        self.CreationOptions = self._get_creation_opts_()
        
    def SetCreationOptions(self, **kwargs):
        '''Set create options!''' 
        OptionsName = list(self.CreationOptionsInfo['name'])
        SetKeys = list(set(OptionsName) & set(kwargs.keys()))   
        
        ErrorKeys = list(set(kwargs.keys()) - set(SetKeys))
        
        if ErrorKeys:
            print(f'Format "{self.Name}" does not support {ErrorKeys}, '
                  f'these will be ignored.\nPlease select options from: {OptionsName}.')

        for k in SetKeys:
            self.CreationOptions[k] = kwargs[k]

    @property    
    def VLCOptions(self):
       '''Generate create options list!--> list''' 
       return [f"{k}={v}" for k,v in self.CreationOptions.items()]

    def _get_creation_opts_(self):
        '''根据矢量格式生成创建选项。--> list''' 
        CreationOptionsInfo = self.CreationOptionsInfo
        
        if len(CreationOptionsInfo) == 0:
            CreationOptions = {}
        else:
            CreationOptionsInfo = CreationOptionsInfo.query("default != ''")
            
            CreationOptions = dict(zip(CreationOptionsInfo['name'], CreationOptionsInfo['default']))
            
        return CreationOptions  
