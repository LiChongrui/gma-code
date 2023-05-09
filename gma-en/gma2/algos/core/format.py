# -*- coding: utf-8 -*-

from . import driver
from .iplib import pd
from .check import ValueType

class RAFORProcessing:
    
    def __init__(self, Format):
        
        '''驱动和输入参数检查'''
        self.Format = str(Format)
        CFormat = driver.RasterFormatInfo().TransformableFormats
        if self.Format not in CFormat:
            CreateFS = list(driver.RasterFormatInfo().CreatableFormats)
            CopyFS = list(driver.RasterFormatInfo().CopyableFormats)
            raise TypeError(f'Raster format "{Format}" is not supported for creation! \n Support creation: {CreateFS}; \n Support Copy: {CopyFS}.')
        self._FormatSet = driver.GetRasterFormat(self.Format)
        self.FormatInfo = pd.DataFrame(self._FormatSet._Details, index = [0])
        self.RCOptions = GenRCOptions(self.Format) 
        
    def _CheckBands(self, Bands = 1):
        '''波段检查'''
        Bands = ValueType(Bands, 'pint')
        
        MultibandS = self._FormatSet.Multiband
        
        if MultibandS == 'Yes':
            pass
        elif MultibandS != 'No':
            if Bands not in MultibandS:
                raise TypeError(f'Raster format "{self.Format}" does not support {Bands}. Supported {MultibandS}!')
        else:
            if Bands != 1:
                raise ValueError(f'Raster format "{self.Format}" only supports single band! Setted: {Bands}!') 
                
        return Bands
    
    def _CheckDataType(self, DataType = 'Byte'):
        '''数据类型检查'''
        DataType = ValueType(DataType, 'str')
        
        CDataTypeS = self._FormatSet.CreationDataType
        
        if DataType not in CDataTypeS:
            raise TypeError(f'Raster format "{self.Format}" does not support "{DataType}". Supported {CDataTypeS}!')

        return DataType

class VEFORProcessing:
    
    def __init__(self, Format):
        
        '''驱动和输入参数检查'''
        self.Format = str(Format)
        CFormat = driver.VectorFormatInfo().TransformableFormats
        if self.Format not in CFormat:
            CreateFS = list(driver.VectorFormatInfo().CreatableFormats)
            CopyFS = list(driver.VectorFormatInfo().CopyableFormats)
            raise TypeError(f'Vector format "{Format}" is not supported for creation! \n Support creation: {CreateFS}；\n Support copy: {CopyFS}.')
        self._FormatSet = driver.GetVectorFormat(Format)
        self.VLCOptions = GenVLCOptions(Format) 

def GenRCOptions(Format):
    '''根据栅格格式生成创建选项。--> list''' 
    CreationOptionInfo = driver.GetRACreationOption(Format)
    if len(CreationOptionInfo) == 0:
        CreationOption =  []
    else:
        NAIndex = CreationOptionInfo.index[CreationOptionInfo['default'].isna()]
        CreationOptionInfo = CreationOptionInfo.drop(index = NAIndex)
        CreationOption = list(CreationOptionInfo['name'] + '=' + CreationOptionInfo['default'])
    return CreationOption

def GenVLCOptions(Format):
    '''根据栅格格式生成创建选项。--> list''' 
    CreationOptionInfo = driver.GetVELayerCreationOption(Format)
    if len(CreationOptionInfo) == 0:
        CreationOption =  []
    else:
        NAIndex = CreationOptionInfo.index[CreationOptionInfo['default'].isna()]
        CreationOptionInfo = CreationOptionInfo.drop(index = NAIndex)
        CreationOption = list(CreationOptionInfo['name'] + '=' + CreationOptionInfo['default'])
    return CreationOption        
