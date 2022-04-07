# -*- coding: utf-8 -*-

import psutil
import pandas as pd
import os

ScriptPath = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


#########################################栅格
class RasterFormatInfo:
    '''栅格驱动信息'''
    def __init__(self):

        PARLFile = os.path.join(ScriptPath, 'config\\rainfo.luo')
        try:
            RAConfig = pd.read_csv(PARLFile, encoding = 'utf-8', keep_default_na = False)
        except:
            raise RuntimeError('栅格配置文件异常，请重新安装 gma !') from None
            
        NeedColumns = ['DCAP_CREATECOPY', 'DCAP_OPEN', 'DCAP_RASTER', 'DCAP_VIRTUALIO',
                       'DMD_CREATIONDATATYPES', 'DMD_EXTENSION', 
                       'DMD_LONGNAME', 'DCAP_CREATE', 'DMD_SUBDATASETS','DCAP_UPDATE',
                       'DCAP_MULTIDIM_RASTER', 'DCAP_VECTOR', 'DCAP_FEATURE_STYLES',
                       'DCAP_MULTIPLE_VECTOR_LAYERS', 'DCAP_COORDINATE_EPOCH',
                       'DMD_CONNECTION_PREFIX', 'DMD_MIMETYPE','DMD_GEOREFERENCING',
                       'DMD_CREATIONFIELDDATASUBTYPES', 'DMD_CREATIONFIELDDATATYPES',
                       'DCAP_DEFAULT_FIELDS', 'DCAP_NOTNULL_FIELDS', 'DCAP_NOTNULL_GEOMFIELDS',
                       'DCAP_UNIQUE_FIELDS', 'SQLITE_HAS_COLUMN_METADATA', 'LIBHEIF_VERSION',
                       'DCAP_CREATE_MULTIDIMENSIONAL', 'GDAL_HAS_HDF4', 'GDAL_HAS_HDF5',
                       'NETCDF_CONVENTIONS', 'NETCDF_HAS_NC2', 'NETCDF_HAS_NC4',
                       'NETCDF_HAS_NETCDF_MEM', 'NETCDF_VERSION', 'BLOSC_COMPRESSORS',
                       'COMPRESSORS', 'FILTERS', 'DMD_SHORTNAME','DCAP_COLORABLE_DATATYPE',
                       'DCAP_MULTIBAND','DCAP_COMPRESS','DCAP_UPDATE']
        
        if set(NeedColumns) != set(RAConfig.columns):
            raise RuntimeError('栅格配置文件异常，请重新安装 gma !') from None
         
        self._RAConfig = RAConfig.set_index('DMD_SHORTNAME')

    def GetReadableFormats(self):
        '''获取所有可读取的栅格驱动。--> set'''
        return set(self._RAConfig.loc[self._RAConfig['DCAP_OPEN'] == 'Yes'].index)

    def GetCreatableFormats(self):
        '''获取支持创建的栅格驱动。--> set'''
        return set(self._RAConfig.loc[self._RAConfig['DCAP_CREATE'] == 'Yes'].index)

    def GetCopyableFormats(self):
        '''获取支持复制的栅格驱动。--> set'''
        return set(self._RAConfig.loc[self._RAConfig['DCAP_CREATECOPY'] == 'Yes'].index)
    
    def GetTransformableFormats(self):
        '''获取支持转换的栅格驱动。--> set'''
        return set(self._RAConfig.loc[(self._RAConfig['DCAP_CREATECOPY'] == 'Yes') | (self._RAConfig['DCAP_CREATE'] == 'Yes')].index)
    
    def GetUpdatableFormats(self):
        '''获取可更新的栅格驱动。--> set'''
        return set(self._RAConfig.loc[self._RAConfig['DCAP_UPDATE'] == 'Yes'].index)
    
    def GetAddableColorTableFormats(self):
        '''获取可添加色彩映射表的栅格驱动。--> set'''
        return set(self._RAConfig.loc[self._RAConfig['DCAP_COLORABLE_DATATYPE'].isnull() == False].index)
   
    def GetSUPMultibandFormats(self):
        '''获取支持多波段的栅格驱动。--> set'''
        return set(self._RAConfig.loc[self._RAConfig['DCAP_MULTIBAND'] == 'Yes'].index)
    
    def GetCompressibleFormats(self):
        '''获取可压缩的的栅格驱动。--> set'''
        return set(self._RAConfig.loc[self._RAConfig['DCAP_COMPRESS'].isnull() == False].index)

class GetRasterFormat:
    
    def __init__(self, Format):
        RAConfig = RasterFormatInfo()._RAConfig
        self.Format = str(Format)
        if self.Format not in RAConfig.index:
            raise TypeError(f'不支持的驱动格式：{Format} ！') from None
        self._Details = RAConfig.loc[self.Format, :].to_dict()
        self._Details['DMD_SHORTNAME'] = self.Format
     
    @property
    def Details(self):
        '''获取栅格驱动的详细信息。--> dict'''
        return {k:v for k,v in self._Details.items() if v != ''}
     
    @property
    def CompressMode(self):
        '''获取栅格驱动支持的压缩方式。--> list'''
        return self._Details['DCAP_COMPRESS'].split()
    
    @property
    def GeoReferencing(self):
        '''查看栅格驱动是否支持地理参考。--> str'''
        return self._Details['DMD_GEOREFERENCING']
    
    @property
    def LongName(self):
        '''获取栅格驱动长名称。--> str'''  
        return self._Details['DMD_LONGNAME']
    
    @property
    def Extension(self):
        '''获取栅格驱动扩展名。--> str'''    
        Extension = self._Details['DMD_EXTENSION'].split()
        if Extension:
            Extension = Extension[0]
        else:
            Extension = ''
        return Extension
    
    @property
    def SUPDataType(self):
        '''获取栅格驱动支持的数据存储类。--> dict'''
        SDTNL = self._Details['DMD_CREATIONDATATYPES'].split()
        SDT = GetRasterFormat._GetDTNameAndCode(SDTNL)
        return SDT
    
    @property
    def SUPDTOfColorTable(self):
        '''获取栅格驱动支持色彩映射表的数据类型。--> dict'''
        CTDTNL = self._Details['DCAP_COLORABLE_DATATYPE'].split()
        CTDT = GetRasterFormat._GetDTNameAndCode(CTDTNL)
        return CTDT
    
    @property
    def Update(self):
        '''检测目标驱动是否可进行修改/更新。--> str'''
        return self._Details['DCAP_UPDATE'] 
    
    @property
    def Multiband(self):
        '''检测目标驱动是否支持多波段，或其支持的波段数！--> str 或 list'''
        Multiband = self._Details['DCAP_MULTIBAND']
        if Multiband not in ['Yes', 'No']:
            try:
                Multiband = [int(i) for i in Multiband.split()]
            except:
                raise RuntimeError('栅格配置文件异常，请重新安装 gma !') from None
        return Multiband
    
    def _GetDTNameAndCode(DataTypeNameList): 
        DataType = SupportedDataType.DataType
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
    PARLFile = os.path.join(ScriptPath, 'config\\racreationoption.luo')
    try:
        RACOption = pd.read_csv(PARLFile, encoding = 'utf-8')
    except:
        raise RuntimeError('栅格配置文件异常，请重新安装 gma !') from None
        
    NeedColumns = ['name', 'type', 'description', 'default', 'Value', 'min', 'scope',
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
        CData = pd.DataFrame(columns = ['name', 'default'])
    
    return CData

RasterFormat = RasterFormatInfo().GetCreatableFormats()



FillingMethod = {'time', 'index', 'values', 'pad', 'nearest', 'zero', 'slinear', 
                 'quadratic', 'cubic', 'spline', 'barycentric', 'polynomial', 
                 'from_derivatives', 'linear', 'krogh', 'piecewise_polynomial',
                 'pchip', 'akima', 'cubicspline'}

class SupportedDataType:
    '''支持的数据类型'''
    DataType = {'Unknown': 0,
                'Byte': 1,
                'UInt16': 2,
                'Int16': 3,
                'UInt32': 4,
                'Int32': 5,
                'Float32': 6,
                'Float64': 7,
                'CInt16': 8,
                'CInt32': 9,
                'CFloat32': 10,
                'CFloat64': 11
                }
    
    FieldDataType = {'Integer': 0,
                     'IntegerList': 1,
                     'Real': 2,
                     'RealList': 3,
                     'String': 4,
                     'StringList': 5,
                     'WideString': 6,
                     'WideStringList': 7,
                     'Binary': 8,
                     'Date': 9,
                     'Time': 10,
                     'DateTime': 11,
                     'Integer64': 12,
                     'Integer64List': 13
                     }

ResampleMethod = {'Nearest Neighbour': 0,
                  'Bilinear': 1,
                  'Cubic': 2,
                  'CubicSpline': 3,
                  'Lanczos': 4,
                  'Average': 5,
                  'RMS': 6,
                  'Mode': 7
                  }

FeatureType = {'Unknown': 0,
               'Point': 1,
               'Line': 2,
               'Polygon': 3,
               'Multipoint': 4,
               'Multiline': 5,
               'Multipolygon': 6,
               'LinearRing': 101
               }

def GenRCOptions(Format):
    '''根据栅格格式生成创建选项。--> list''' 
    CreationOptionInfo = GetRACreationOption(Format)
    if len(CreationOptionInfo) == 0:
        CreationOption =  []
    else:
        NAIndex = CreationOptionInfo.index[CreationOptionInfo['default'].isna()]
        CreationOptionInfo = CreationOptionInfo.drop(index = NAIndex)
        CreationOption = list(CreationOptionInfo['name'] + '=' + CreationOptionInfo['default'])
    return CreationOption
    
def GetRasterEXTFromDriver(Driver):
    '''根据栅格驱动名称输出扩展名。--> str'''
    return GetRasterFormat(Driver).Extension

#########################################矢量

class VectorFormatInfo:
    '''栅格驱动信息'''
    def __init__(self):

        PARLFile = os.path.join(ScriptPath, 'config\\veinfo.luo')
        try:
            VEConfig = pd.read_csv(PARLFile, encoding = 'utf-8', keep_default_na = False)
        except:
            raise RuntimeError('栅格配置文件异常，请重新安装 gma !') from None
            
        NeedColumns = ['DMD_SHORTNAME', 'DCAP_COORDINATE_EPOCH', 'DCAP_CREATE', 'DCAP_CREATECOPY',
                       'DCAP_CREATE_MULTIDIMENSIONAL', 'DCAP_DEFAULT_FIELDS',
                       'DCAP_FEATURE_STYLES', 'DCAP_MULTIDIM_RASTER','DMD_GEOREFERENCING',
                       'DCAP_MULTIPLE_VECTOR_LAYERS', 'DCAP_NONSPATIAL', 'DCAP_NOTNULL_FIELDS',
                       'DCAP_NOTNULL_GEOMFIELDS', 'DCAP_OPEN', 'DCAP_RASTER',
                       'DCAP_UNIQUE_FIELDS', 'DCAP_VECTOR', 'DCAP_VIRTUALIO',
                       'DMD_CONNECTION_PREFIX', 'DMD_CREATIONDATATYPES', 'DMD_GEOREFERENCING',
                       'DMD_CREATIONFIELDDATASUBTYPES', 'DMD_CREATIONFIELDDATATYPES',
                       'DMD_EXTENSION', 'DMD_LONGNAME', 'DMD_SUBDATASETS', 'GDAL_HAS_HDF4',
                       'GDAL_HAS_HDF5', 'NETCDF_CONVENTIONS', 'NETCDF_HAS_NC2',
                       'NETCDF_HAS_NC4', 'NETCDF_HAS_NETCDF_MEM', 'NETCDF_VERSION',
                       'OGR_DRIVER', 'SQLITE_HAS_COLUMN_METADATA', 'DCAP_UPDATE']
        
        if set(NeedColumns) != set(VEConfig.columns):
            raise RuntimeError('矢量配置文件异常，请重新安装 gma !') from None
         
        self._VEConfig = VEConfig.set_index('DMD_SHORTNAME')

    def GetReadableFormats(self):
        '''获取所有可读取的矢量驱动。--> set'''
        return set(self._VEConfig.loc[self._VEConfig['DCAP_OPEN'] == 'Yes'].index)

    def GetCreatableFormats(self):
        '''获取支持创建的矢量驱动。--> set'''
        return set(self._VEConfig.loc[self._VEConfig['DCAP_CREATE'] == 'Yes'].index)

    def GetCopyableFormats(self):
        '''获取支持复制的矢量驱动。--> set'''
        return set(self._VEConfig.loc[self._VEConfig['DCAP_CREATECOPY'] == 'Yes'].index)
    
    def GetTransformableFormats(self):
        '''获取支持转换的矢量驱动。--> set'''
        return set(self._VEConfig.loc[(self._VEConfig['DCAP_CREATECOPY'] == 'Yes') | (self._VEConfig['DCAP_CREATE'] == 'Yes')].index)

    def GetUpdatableFormats(self):
        '''获取可更新的矢量驱动。--> set'''
        return set(self._VEConfig.loc[self._VEConfig['DCAP_UPDATE'] == 'Yes'].index)
   
    def GetSUPMultiVectorFormats(self):
        '''获取支持多图层的矢量驱动。--> set'''
        return set(self._VEConfig.loc[self._VEConfig['DCAP_MULTIPLE_VECTOR_LAYERS'] == 'Yes'].index)
    
class GetVectorFormat:
    
    def __init__(self, Format):
        VEConfig = VectorFormatInfo()._VEConfig
        self.Format = str(Format)
        if self.Format not in VEConfig.index:
            raise TypeError(f'不支持的驱动格式：{Format} ！') from None
        self._Details = VEConfig.loc[self.Format, :].to_dict()
        self._Details['DMD_SHORTNAME'] = self.Format
     
    @property
    def Details(self):
        '''获取矢量驱动格式的详细信息。--> dict'''
        return {k:v for k,v in self._Details.items() if v != ''}
    
    @property
    def GeoReferencing(self):
        '''查看矢量驱动是否支持地理参考。--> str'''
        return self._Details['DMD_GEOREFERENCING']
    
    @property
    def LongName(self):
        '''获取矢量驱动长名称。--> str'''  
        return self._Details['DMD_LONGNAME']
    
    @property
    def Extension(self):
        '''获取矢量驱动扩展名。--> str'''    
        Extension = self._Details['DMD_EXTENSION'].split()
        if Extension:
            Extension = Extension[0]
        else:
            Extension = ''
        return Extension
    
    @property
    def SUPFieldDataType(self):
        '''获取矢量驱动支持的数据存储类。--> dict'''
        SDTNL = self._Details['DMD_CREATIONFIELDDATATYPES'].split()
        print(SDTNL)
        SDT = GetVectorFormat._GetDTNameAndCode(SDTNL)
        return SDT
    
    @property
    def Update(self):
        '''检测目标驱动是否可进行修改/更新。--> str'''
        return self._Details['DCAP_UPDATE'] 
    
    @property
    def MultiLayer(self):
        '''检测目标驱动是否支持多图层！--> str 或 list'''
        return self._Details['DCAP_MULTIPLE_VECTOR_LAYERS']
    
    def _GetDTNameAndCode(DataTypeNameList): 
        DataType = SupportedDataType.FieldDataType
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
    PARLFile = os.path.join(ScriptPath, 'config\\velayercreationoption.luo')
    try:
        RACOption = pd.read_csv(PARLFile, encoding = 'utf-8')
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
        CData = pd.DataFrame(columns = ['name', 'default'])
    
    return CData


def GenVCLayerOptions(Format):
    '''根据栅格格式生成创建选项。--> list''' 
    CreationOptionInfo = GetVELayerCreationOption(Format)
    if len(CreationOptionInfo) == 0:
        CreationOption =  []
    else:
        NAIndex = CreationOptionInfo.index[CreationOptionInfo['default'].isna()]
        CreationOptionInfo = CreationOptionInfo.drop(index = NAIndex)
        CreationOption = list(CreationOptionInfo['name'] + '=' + CreationOptionInfo['default'])
    return CreationOption


def GetVectorEXTFromDriver(Driver):
    '''根据矢量驱动名称输出扩展名。--> str'''
    return GetVectorFormat(Driver).Extension

VectorFormat = VectorFormatInfo().GetCreatableFormats()


def GetSHPOptions(ENCODING = 'UTF-8',
                  RESIZE = True,
                  LIMIT_2GB = False,
                  SPATIAL_INDEX = False
                  ):
    '''
    简介
    ----------
    获取创建 ESRI Shapefile 矢量文件的 【选项】列表!

    参数
    ----------
    ENCODING = 'UTF-8' 或 其他格式。创建矢量文件的字段编码。默认为'utf-8'。

        其他格式 可参考 'https://baike.baidu.com/item/%E5%AD%97%E7%AC%A6%E7%BC%96%E7%A0%81/8446880?fr=aladdin'。

    RESIZE = bool。是否调整字段大小为最佳。默认自动调整（True）。

    LIMIT_2GB = bool。是否强制解除 '.SHP'、'.DBF' 文件2GB大小的限制。默认不解除（False）。

    SPATIAL_INDEX = bool。是否生成空间索引文件（.qix）。默认不生成（False）。

    返回
    ----------
    创建矢量文件选项，类型为列表（list）。

    '''
    LCOptions = []

    LCOptions.append('ENCODING=%s' % ENCODING)

    if RESIZE is True:
        LCOptions.append('RESIZE=YES')

    if LIMIT_2GB is True:
        LCOptions.append('2GB_LIMIT=YES')

    if SPATIAL_INDEX is True:
        LCOptions.append('SPATIAL_INDEX=YES')

    return LCOptions

def GenVCOptions(Format):
    '''根据矢量格式生成创建选项。'''
    if Format == 'ESRI Shapefile':
        return GetSHPOptions()
    else:
        return []

def SetMemoryUse(Size = None, Percentage = 0.9):
    '''
    简介
    ----------
    设置函数执行过程中最大的内存使用量。

    **可选参数
    ----------
    Size = number。设置函数可调用的内存大小，单位为 MB。默认不设置（None）。如果设置了 Size 且设置值正确，则 Percentage 参数不在生效；否则，将返回 Percentage 参数的结果。

    Percentage = number。设置函数可调用的内存占比。默认（0.9）为系统可用内存的 90%。如果 Percentage 设置值异常，则返回默认大小。

    返回
    ----------
    可调用内存大小，单位为 Byte。

    '''

    if Size is None:
        pass
    elif isinstance(Size, (int, float)):
        if Size > 0:
            MS = Size * 1024 ** 2
            return MS

    if isinstance(Size, (int, float)):
        if Percentage > 0:
            MP = psutil.virtual_memory().free * Percentage
        else:
            MP = psutil.virtual_memory().free * 0.9
    else:
        MP = psutil.virtual_memory().free * 0.9

    return MP



