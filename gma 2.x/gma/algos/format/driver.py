# -*- coding: utf-8 -*-

from .summary import VectorSummary, RasterSummary
from .get import VectorFormat, RasterFormat
from ..core.check import ValueType
from ..core.iplib import GDALkwargs 

class RAFORProcessing:
    
    def __init__(self, Format):

        '''驱动和输入参数检查'''
        if isinstance(Format, RasterFormat):
            self.FormatPro = Format
        else:
            self.FormatPro = RasterFormat(Format)
   
        if self.FormatPro.Transformable != 'Yes':
            TranFS = list(RasterSummary().TransformableFormats)
            raise TypeError(f'Does not support "{Format}" raster! Please select one from: {TranFS}.')
        
        self.Format = self.FormatPro.Format

        self.RCOptions = self.FormatPro.RCOptions
        
        self._kwargs = GDALkwargs 

    def _CheckBands(self, Bands = 1):
        '''波段检查'''
        Bands = ValueType(Bands, 'pint')
        
        MultibandS = self.FormatPro.Multiband
        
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
        
        CDataTypeS = self.FormatPro.CreationDataTypes
        
        if DataType not in CDataTypeS:
            raise TypeError(f'Raster format "{self.Format}" does not support "{DataType}". Supported {CDataTypeS}!')

        return DataType

class VEFORProcessing:
    
    def __init__(self, Format = 'ESRI Shapefile'):
        
        '''驱动和输入参数检查'''
        
        if isinstance(Format, VectorFormat):
            self.FormatPro = Format
        else:
            self.FormatPro = VectorFormat(Format)
   
        if self.FormatPro.Transformable != 'Yes':
            TranFS = list(VectorSummary().TransformableFormats)
            raise TypeError(f'Does not support "{Format}" vector! Please select one from: {TranFS}.')
        
        self.Format = self.FormatPro.Format
        
        self.VLCOptions = self.FormatPro.VLCOptions
        
        self._kwargs = GDALkwargs

