# -*- coding: utf-8 -*-

import pandas as _pd
import os as _os
# import gma.relation.key as _key
from gma.relation import dtype as _dt

_ConfigPath = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))

#########################################栅格
class RasterFormatInfo:
    '''栅格驱动信息'''
    def __init__(self):

        PARLFile = _os.path.join(_ConfigPath, 'configure\\rainfo.luo')
        try:
            RAConfig = _pd.read_csv(PARLFile, encoding = 'utf-8', keep_default_na = False)
        except:
            raise RuntimeError('栅格配置文件异常，请重新安装 gma !') from None
            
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
            raise RuntimeError('栅格配置文件异常，请重新安装 gma !') from None
         
        self._RAConfig = RAConfig.set_index('Short Name')
    
    @property
    def ReadableFormats(self):
        '''获取所有可读取的栅格驱动。--> set'''
        return set(self._RAConfig.loc[self._RAConfig['Open'] == 'Yes'].index)

    @property
    def CreatableFormats(self):
        '''获取支持创建的栅格驱动。--> set'''
        return set(self._RAConfig.loc[self._RAConfig['Creation'] == 'Yes'].index)
    
    @property
    def CopyableFormats(self):
        '''获取支持复制的栅格驱动。--> set'''
        return set(self._RAConfig.loc[self._RAConfig['Copy'] == 'Yes'].index)
    
    @property
    def TransformableFormats(self):
        '''获取支持转换的栅格驱动。--> set'''
        return set(self._RAConfig.loc[(self._RAConfig['Copy'] == 'Yes') | (self._RAConfig['Creation'] == 'Yes')].index)
    
    @property
    def UpdatableFormats(self):
        '''获取可更新的栅格驱动。--> set'''
        return set(self._RAConfig.loc[self._RAConfig['Update'] == 'Yes'].index)
    
    @property
    def AddableColorTableFormats(self):
        '''获取可添加色彩映射表的栅格驱动。--> set'''
        return set(self._RAConfig.loc[self._RAConfig['Color Table Data Type'].isnull() == False].index)
    
    @property
    def MultibandFormats(self):
        '''获取支持多波段的栅格驱动。--> set'''
        return set(self._RAConfig.loc[self._RAConfig['Multiband'] == 'Yes'].index)
    
    @property
    def CompressibleFormats(self):
        '''获取可压缩的的栅格驱动。--> set'''
        return set(self._RAConfig.loc[self._RAConfig['Compress'].isnull() == False].index)

class GetRasterFormat:
    
    def __init__(self, Format):
        RAConfig = RasterFormatInfo()._RAConfig
        self.Format = str(Format)
        if self.Format not in RAConfig.index:
            raise TypeError(f'不支持的驱动格式：{Format} ！') from None
        self._Details = RAConfig.loc[self.Format, :].to_dict()
        self._Details['Short Name'] = self.Format
     
    @property
    def Details(self):
        '''获取栅格驱动的详细信息。--> dict'''
        return {k:v for k,v in self._Details.items() if v != ''}
     
    @property
    def CompressMode(self):
        '''获取栅格驱动支持的压缩方式。--> list'''
        return self._Details['Compress'].split()
    
    @property
    def GeoReferencing(self):
        '''查看栅格驱动是否支持地理参考。--> str'''
        return self._Details['Geo Referencing']
    
    @property
    def LongName(self):
        '''获取栅格驱动长名称。--> str'''  
        return self._Details['Long Name']
    
    @property
    def Extension(self):
        '''获取栅格驱动扩展名。--> str'''    
        Extension = self._Details['Extension'].split()
        if Extension:
            Extension = Extension[0]
        else:
            Extension = ''
        return Extension
    
    @property
    def CreationDataType(self):
        '''获取栅格驱动支持的数据存储类。--> dict'''
        SDTNL = self._Details['Creation Data Types'].split()
        SDT = GetRasterFormat._GetDTNameAndCode(SDTNL)
        return SDT
    
    @property
    def ColorTableDataType(self):
        '''获取栅格驱动支持色彩映射表的数据类型。--> dict'''
        CTDTNL = self._Details['Color Table Data Type'].split()
        CTDT = GetRasterFormat._GetDTNameAndCode(CTDTNL)
        return CTDT
    
    @property
    def Update(self):
        '''检测目标驱动是否可进行修改/更新。--> str'''
        return self._Details['Update'] 
    
    @property
    def Multiband(self):
        '''检测目标驱动是否支持多波段，或其支持的波段数！--> str 或 list'''
        Multiband = self._Details['Multiband']
        if Multiband not in ['Yes', 'No']:
            try:
                Multiband = [int(i) for i in Multiband.split()]
            except:
                raise RuntimeError('栅格配置文件异常，请重新安装 gma !') from None
        return Multiband
    
    def _GetDTNameAndCode(DataTypeNameList): 
        DataType = _dt.SupportedDataType.RasterDataType
        AllDTN = DataType.keys()
        if DataTypeNameList == ['']:
            DataType = {}
        elif set(DataTypeNameList).issubset(set(AllDTN)):
            DataType = {k:v for k,v in DataType.items() if k in DataTypeNameList}
        else:
            raise RuntimeError('栅格配置文件异常，请重新安装 gma !') from None
        return  DataType    
    
def GetRACreationOption(Format):
    '''获取某一栅格驱动支持的创建信息。--> DataFrame'''
    PARLFile = _os.path.join(_ConfigPath, 'configure\\racreationoption.luo')
    try:
        RACOption = _pd.read_csv(PARLFile, encoding = 'utf-8')
    except:
        raise RuntimeError('栅格配置文件异常，请重新安装 gma !') from None
        
    NeedColumns = ['name', 'type', 'description', 'default', 'Value', 'min', 
                   'max', 'alias', 'maxsize', 'FORMAT']
    
    if set(NeedColumns) != set(RACOption.columns):
        raise RuntimeError('栅格配置文件异常，请重新安装 gma !') from None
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
    '''矢量驱动信息'''
    def __init__(self):

        PARLFile = _os.path.join(_ConfigPath, 'configure\\veinfo.luo')
        try:
            VEConfig = _pd.read_csv(PARLFile, encoding = 'utf-8', keep_default_na = False)
        except:
            raise RuntimeError('矢量配置文件异常，请重新安装 gma !') from None
            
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
            raise RuntimeError('矢量配置文件异常，请重新安装 gma !') from None
         
        self._VEConfig = VEConfig.set_index('Short Name')
    
    @property
    def ReadableFormats(self):
        '''获取所有可读取的矢量驱动。--> set'''
        return set(self._VEConfig.loc[self._VEConfig['Open'] == 'Yes'].index)

    @property
    def CreatableFormats(self):
        '''获取支持创建的矢量驱动。--> set'''
        return set(self._VEConfig.loc[self._VEConfig['Creation'] == 'Yes'].index)
    
    @property
    def CopyableFormats(self):
        '''获取支持复制的矢量驱动。--> set'''
        return set(self._VEConfig.loc[self._VEConfig['Copy'] == 'Yes'].index)
    
    @property
    def TransformableFormats(self):
        '''获取支持转换的矢量驱动。--> set'''
        return set(self._VEConfig.loc[(self._VEConfig['Copy'] == 'Yes') | (self._VEConfig['Creation'] == 'Yes')].index)
    
    @property
    def UpdatableFormats(self):
        '''获取可更新的矢量驱动。--> set'''
        return set(self._VEConfig.loc[self._VEConfig['Update'] == 'Yes'].index)
   
    @property
    def MultiLayersFormats(self):
        '''获取支持多图层的矢量驱动。--> set'''
        return set(self._VEConfig.loc[self._VEConfig['Multiple Vector Layers'] == 'Yes'].index)
    
class GetVectorFormat:
    
    def __init__(self, Format):
        VEConfig = VectorFormatInfo()._VEConfig
        self.Format = str(Format)
        if self.Format not in VEConfig.index:
            raise TypeError(f'不支持的驱动格式：{Format} ！') from None
        self._Details = VEConfig.loc[self.Format, :].to_dict()
        self._Details['Short Name'] = self.Format
     
    @property
    def Details(self):
        '''获取矢量驱动格式的详细信息。--> dict'''
        return {k:v for k,v in self._Details.items() if v != ''}
    
    @property
    def GeoReferencing(self):
        '''查看矢量驱动是否支持地理参考。--> str'''
        return self._Details['Geo Referencing']
    
    @property
    def LongName(self):
        '''获取矢量驱动长名称。--> str'''  
        return self._Details['Long Name']
    
    @property
    def Extension(self):
        '''获取矢量驱动扩展名。--> str'''    
        Extension = self._Details['Extension'].split()
        if Extension:
            Extension = Extension[0]
        else:
            Extension = ''
        return Extension
    
    @property
    def CreationFieldDataType(self):
        '''获取矢量驱动支持的数据存储类。--> dict'''
        SDTNL = self._Details['Creation Field Data Types'].split()
        SDT = GetVectorFormat._GetDTNameAndCode(SDTNL)
        return SDT
    
    @property
    def Update(self):
        '''检测目标驱动是否可进行修改/更新。--> str'''
        return self._Details['Update'] 
    
    @property
    def MultiLayer(self):
        '''检测目标驱动是否支持多图层！--> str 或 list'''
        return self._Details['Multiple Vector Layers']
    
    def _GetDTNameAndCode(DataTypeNameList): 
        DataType = _dt.SupportedDataType.FieldDataType
        AllDTN = DataType.keys()
        if DataTypeNameList == ['']:
            DataType = {}
        elif set(DataTypeNameList).issubset(set(AllDTN)):
            DataType = {k:v for k,v in DataType.items() if k in DataTypeNameList}
        else:
            raise RuntimeError('栅格配置文件异常，请重新安装 gma !') from None
        return  DataType    

def GetVELayerCreationOption(Format):
    '''获取某一栅格驱动支持的创建信息。--> DataFrame'''
    PARLFile = _os.path.join(_ConfigPath, 'configure\\velayercreationoption.luo')
    try:
        RACOption = _pd.read_csv(PARLFile, encoding = 'utf-8')
    except:
        raise RuntimeError('矢量配置文件异常，请重新安装 gma !') from None
        
    NeedColumns = ['FORMAT', 'name', 'type', 'description', 'default', 'alias', 'Value',
                   'deprecated_alias', 'min', 'max']
    
    if set(NeedColumns) != set(RACOption.columns):
        raise RuntimeError('栅格配置文件异常，请重新安装 gma !') from None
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




