# -*- coding: utf-8 -*-

import pandas as _pd
import os as _os
from . import dtype as _dt

_ConfigPath = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))

#########################################栅格
class RasterFormatInfo:
    '''Raster format info.'''
    def __init__(self):

        PARLFile = _os.path.join(_ConfigPath, 'configure\\rainfo.luo')
        try:
            RAConfig = _pd.read_csv(PARLFile, encoding = 'utf-8', keep_default_na = False)
        except:
            raise RuntimeError('The raster configuration file is abnormal, please reinstall gma!') from None
            
        NeedColumns = ['Short Name', 'Creation', 'Copy', 'Geo Referencing', 'Open', 'Raster',
                       'Virtualio', 'Creation Data Types', 'Extension', 'Long Name',
                       'Subdatasets', 'Multidim Raster', 'Vector', 'Feature Styles',
                       'Multiple Vector Layers', 'Coordinate Epoch', 'Connection Prefix',  
                       'Mime Type', 'Creation Field Data Subtypes', 'Creation Field Data Types',
                       'Default Fields', 'Not Null Fields', 'Not Null Geom Fields', 
                       'Unique Fields', 'SQLite Has Column Metadata', 'Libheif Version', 
                       'Create Multi Dimensional', 'Blosc Compress', 'Filters',
                       'Color Table Data Type', 'Update', 'Multiband', 'Compress']
        
        if set(NeedColumns) != set(RAConfig.columns):
            raise RuntimeError('The raster configuration file is abnormal, please reinstall gma!') from None
         
        self._RAConfig = RAConfig.set_index('Short Name')
    
    @property
    def ReadableFormats(self):
        '''Get all readable raster formats.--> set'''
        return set(self._RAConfig.loc[self._RAConfig['Open'] == 'Yes'].index)

    @property
    def CreatableFormats(self):
        '''Get creatable raster formats.--> set'''
        return set(self._RAConfig.loc[self._RAConfig['Creation'] == 'Yes'].index)
    
    @property
    def CopyableFormats(self):
        '''Get copyable raster formats.--> set'''
        return set(self._RAConfig.loc[self._RAConfig['Copy'] == 'Yes'].index)
    
    @property
    def TransformableFormats(self):
        '''Get transformable raster formats.--> set'''
        return set(self._RAConfig.loc[(self._RAConfig['Copy'] == 'Yes') | (self._RAConfig['Creation'] == 'Yes')].index)
    
    @property
    def UpdatableFormats(self):
        '''Get updatable raster formats.--> set'''
        return set(self._RAConfig.loc[self._RAConfig['Update'] == 'Yes'].index)
    
    @property
    def AddableColorTableFormats(self):
        '''Get addablecolortable raster formats.--> set'''
        return set(self._RAConfig.loc[self._RAConfig['Color Table Data Type'].isnull() == False].index)
    
    @property
    def MultibandFormats(self):
        '''Get multi-band raster formats.--> set'''
        return set(self._RAConfig.loc[self._RAConfig['Multiband'] == 'Yes'].index)
    
    @property
    def CompressibleFormats(self):
        '''Get compressible raster formats.--> set'''
        return set(self._RAConfig.loc[self._RAConfig['Compress'].isnull() == False].index)

class GetRasterFormat:
    
    def __init__(self, Format):
        RAConfig = RasterFormatInfo()._RAConfig
        self.Format = str(Format)
        if self.Format not in RAConfig.index:
            raise TypeError(f'Unsupported driver formats: {Format} ！') from None
        self._Details = RAConfig.loc[self.Format, :].to_dict()
        self._Details['Short Name'] = self.Format
     
    @property
    def Details(self):
        '''Get details of raster format.--> dict'''
        return {k:v for k,v in self._Details.items() if v != ''}
     
    @property
    def CompressMode(self):
        '''The compression methods supported by the raster format.--> list'''
        return self._Details['Compress'].split()
    
    @property
    def GeoReferencing(self):
        '''Check whether the raster format supports georeferencing.--> str'''
        return self._Details['Geo Referencing']
    
    @property
    def LongName(self):
        '''Raster format long name.--> str'''  
        return self._Details['Long Name']
    
    @property
    def Extension(self):
        '''Raster format extension.--> str'''    
        Extension = self._Details['Extension'].split()
        if Extension:
            Extension = Extension[0]
        else:
            Extension = ''
        return Extension
    
    @property
    def CreationDataType(self):
        '''Supported data storage types.--> dict'''
        SDTNL = self._Details['Creation Data Types'].split()
        SDT = GetRasterFormat._GetDTNameAndCode(SDTNL)
        return SDT
    
    @property
    def ColorTableDataType(self):
        '''Data types of color table.--> dict'''
        CTDTNL = self._Details['Color Table Data Type'].split()
        CTDT = GetRasterFormat._GetDTNameAndCode(CTDTNL)
        return CTDT
    
    @property
    def Update(self):
        '''Detects whether the target driver can be modified/updated.--> str'''
        return self._Details['Update'] 
    
    @property
    def Multiband(self):
        '''Detect whether the target drive supports multi-band or the number of bands!--> str or list'''
        Multiband = self._Details['Multiband']
        if Multiband not in ['Yes', 'No']:
            try:
                Multiband = [int(i) for i in Multiband.split()]
            except:
                raise RuntimeError('The raster configuration file is abnormal, please reinstall gma!') from None
        return Multiband
    
    def _GetDTNameAndCode(DataTypeNameList): 
        DataType = _dt.SupportedDataType.RasterDataType
        AllDTN = DataType.keys()
        if DataTypeNameList == ['']:
            DataType = {}
        elif set(DataTypeNameList).issubset(set(AllDTN)):
            DataType = {k:v for k,v in DataType.items() if k in DataTypeNameList}
        else:
            raise RuntimeError('The raster configuration file is abnormal, please reinstall gma!') from None
        return  DataType    
    
def GetRACreationOption(Format):
    '''Gets creation information supported by a raster driver.--> DataFrame'''
    PARLFile = _os.path.join(_ConfigPath, 'configure\\racreationoption.luo')
    try:
        RACOption = _pd.read_csv(PARLFile, encoding = 'utf-8')
    except:
        raise RuntimeError('The raster configuration file is abnormal, please reinstall gma!') from None
        
    NeedColumns = ['name', 'type', 'description', 'default', 'Value', 'min', 
                   'max', 'alias', 'maxsize', 'FORMAT']
    
    if set(NeedColumns) != set(RACOption.columns):
        raise RuntimeError('The raster configuration file is abnormal, please reinstall gma!') from None
    RACOption = RACOption.set_index('FORMAT') 
        
    DEL = []
    try:
        CData = RACOption.loc[Format]
        
        for c in CData.columns:
            if c in ['name','default']:
                continue
            if CData[c].isna().all() == True:
                DEL.append(c) 
        CData = CData.drop(columns = DEL).reset_index(drop=True) 
        CData[CData.columns] = CData[CData.columns].astype('object')
    except:
        CData = _pd.DataFrame(columns = ['name', 'default'])
    
    return CData

#########################################矢量

class VectorFormatInfo:
    '''Vextor format info.'''
    def __init__(self):

        PARLFile = _os.path.join(_ConfigPath, 'configure\\veinfo.luo')
        try:
            VEConfig = _pd.read_csv(PARLFile, encoding = 'utf-8', keep_default_na = False)
        except:
            raise RuntimeError('The vector configuration file is abnormal, please reinstall gma!') from None
            
        NeedColumns = ['Short Name', 'Coordinate Epoch', 'Creation', 'Copy',
                       'Create Multi Dimensional', 'Default Fields', 'Feature Styles',
                       'Multidim Raster', 'Multiple Vector Layers', 'Non Spatial',
                       'Not Null Fields', 'Not Null Geom Fields', 'Open', 'Raster',
                       'Unique Fields', 'Vector', 'Virtualio', 'Connection Prefix',
                       'Creation Data Types', 'Creation Field Data Subtypes',
                       'Creation Field Data Types', 'Extension', 'Long Name', 'Subdatasets',
                       'OGR Driver', 'SQLite Has Column Metadata', 'Update',
                       'Geo Referencing']
        
        if set(NeedColumns) != set(VEConfig.columns):
            raise RuntimeError('The vector configuration file is abnormal, please reinstall gma!') from None
         
        self._VEConfig = VEConfig.set_index('Short Name')
    
    @property
    def ReadableFormats(self):
        '''Get all readable vector formats.--> set'''
        return set(self._VEConfig.loc[self._VEConfig['Open'] == 'Yes'].index)

    @property
    def CreatableFormats(self):
        '''Get creatable vector formats.--> set'''
        return set(self._VEConfig.loc[self._VEConfig['Creation'] == 'Yes'].index)
    
    @property
    def CopyableFormats(self):
        '''Get copyable vector formats.--> set'''
        return set(self._VEConfig.loc[self._VEConfig['Copy'] == 'Yes'].index)
    
    @property
    def TransformableFormats(self):
        '''Get transformable vector formats.--> set'''
        return set(self._VEConfig.loc[(self._VEConfig['Copy'] == 'Yes') | (self._VEConfig['Creation'] == 'Yes')].index)
    
    @property
    def UpdatableFormats(self):
        '''Get updatable vector formats.--> set'''
        return set(self._VEConfig.loc[self._VEConfig['Update'] == 'Yes'].index)
   
    @property
    def MultiLayersFormats(self):
        '''Get supported Multi-layer vetor formats.--> set'''
        return set(self._VEConfig.loc[self._VEConfig['Multiple Vector Layers'] == 'Yes'].index)
    
class GetVectorFormat:
    
    def __init__(self, Format):
        VEConfig = VectorFormatInfo()._VEConfig
        self.Format = str(Format)
        if self.Format not in VEConfig.index:
            raise TypeError(f'Unsupported driver formats: {Format} ！') from None
        self._Details = VEConfig.loc[self.Format, :].to_dict()
        self._Details['Short Name'] = self.Format
     
    @property
    def Details(self):
        '''Get details of vector format.--> dict'''
        return {k:v for k,v in self._Details.items() if v != ''}
    
    @property
    def GeoReferencing(self):
        '''Check whether the vector format supports georeferencing.--> str'''
        return self._Details['Geo Referencing']
    
    @property
    def LongName(self):
        '''Vector format long name.--> str'''  
        return self._Details['Long Name']
    
    @property
    def Extension(self):
        '''Vector format extension.--> str'''    
        Extension = self._Details['Extension'].split()
        if Extension:
            Extension = Extension[0]
        else:
            Extension = ''
        return Extension
    
    @property
    def CreationFieldDataType(self):
        '''Supported data storage types of field.--> dict'''
        SDTNL = self._Details['Creation Field Data Types'].split()
        SDT = GetVectorFormat._GetDTNameAndCode(SDTNL)
        return SDT
    
    @property
    def Update(self):
        '''Detects whether the target driver can be modified/updated.--> str'''
        return self._Details['Update'] 
    
    @property
    def MultiLayer(self):
        '''Detect whether the target drive supports multi-layer.--> str or list'''
        return self._Details['Multiple Vector Layers']
    
    def _GetDTNameAndCode(DataTypeNameList): 
        DataType = _dt.SupportedDataType.FieldDataType
        AllDTN = DataType.keys()
        if DataTypeNameList == ['']:
            DataType = {}
        elif set(DataTypeNameList).issubset(set(AllDTN)):
            DataType = {k:v for k,v in DataType.items() if k in DataTypeNameList}
        else:
            raise RuntimeError('The vector configuration file is abnormal, please reinstall gma!') from None
        return  DataType    

def GetVELayerCreationOption(Format):
    '''Gets creation information supported by a vector driver.--> DataFrame'''
    PARLFile = _os.path.join(_ConfigPath, 'configure\\velayercreationoption.luo')
    try:
        RACOption = _pd.read_csv(PARLFile, encoding = 'utf-8')
    except:
        raise RuntimeError('The vector configuration file is abnormal, please reinstall gma!') from None
        
    NeedColumns = ['FORMAT', 'name', 'type', 'description', 'default', 'alias', 'Value',
                   'deprecated_alias', 'min', 'max']
    
    if set(NeedColumns) != set(RACOption.columns):
        raise RuntimeError('The vector configuration file is abnormal, please reinstall gma!') from None
    RACOption = RACOption.set_index('FORMAT') 
        
    DEL = []
    try:
        CData = RACOption.loc[Format]
        
        for c in CData.columns:
            if c in ['name','default']:
                continue
            if CData[c].isna().all() == True:
                DEL.append(c) 
        CData = CData.drop(columns = DEL).reset_index(drop=True) 
        CData[CData.columns] = CData[CData.columns].astype('object')
    except:
        CData = _pd.DataFrame(columns = ['name', 'default'])
    
    return CData




