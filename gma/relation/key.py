# -*- coding: utf-8 -*-

import psutil
import pandas as pd
import os

ScriptPath = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

class RasterFormatInfo:
    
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
        '''获取所有可读取的栅格驱动'''
        return set(self._RAConfig.loc[self._RAConfig['DCAP_OPEN'] == 'Yes'].index)

    def GetCreatableFormats(self):
        '''获取支持创建的栅格驱动'''
        return set(self._RAConfig.loc[self._RAConfig['DCAP_CREATE'] == 'Yes'].index)

    def GetCopyableFormats(self):
        '''获取支持复制的栅格驱动'''
        return set(self._RAConfig.loc[self._RAConfig['DCAP_CREATECOPY'] == 'Yes'].index)
    
    def GetTransformableFormats(self):
        '''获取支持转换的栅格驱动'''
        return set(self._RAConfig.loc[(self._RAConfig['DCAP_CREATECOPY'] == 'Yes') | (self._RAConfig['DCAP_CREATE'] == 'Yes')].index)
    
    def GetUpdatableFormats(self):
        '''获取可更新的栅格驱动'''
        return set(self._RAConfig.loc[self._RAConfig['DCAP_UPDATE'] == 'Yes'].index)
    
    def GetAddableColorTableFormats(self):
        '''获取可添加色彩映射表的栅格驱动'''
        return set(self._RAConfig.loc[self._RAConfig['DCAP_COLORABLE_DATATYPE'].isnull() == False].index)
   
    def GetSUPMultibandFormats(self):
        '''获取支持多波段的栅格驱动'''
        return set(self._RAConfig.loc[self._RAConfig['DCAP_MULTIBAND'] == 'Yes'].index)
    
    def GetCompressibleFormats(self):
        '''获取可压缩的的栅格驱动'''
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
    def CompressMode(self):
        '''获取驱动支持的压缩方式'''
        return self._Details['DCAP_COMPRESS'].split()
    
    @property
    def GeoReferencing(self):
        '''查看驱动是否支持地理参考'''
        return self._Details['DMD_GEOREFERENCING']
    
    @property
    def LongName(self):
        '''获取驱动长名称'''  
        return self._Details['DMD_LONGNAME']
    
    @property
    def Extension(self):
        '''获取驱动扩展名'''     
        return self._Details['DMD_EXTENSION']
    
    @property
    def SUPDataType(self):
        '''获取驱动支持的数据存储类型'''
        SDTNL = self._Details['DMD_CREATIONDATATYPES'].split()
        SDT = GetRasterFormat._GetDTNameAndCode(SDTNL)
        return SDT
    
    @property
    def SUPDTOfColorTable(self):
        '''获取驱动支持色彩映射表的数据类型'''
        CTDTNL = self._Details['DCAP_COLORABLE_DATATYPE'].split()
        CTDT = GetRasterFormat._GetDTNameAndCode(CTDTNL)
        return CTDT
    
    @property
    def Update(self):
        '''检测目标驱动是否可进行修改/更新'''
        return self._Details['DCAP_UPDATE'] 
    
    @property
    def Multiband(self):
        '''检测目标驱动是否支持多波段，或其支持的波段数！'''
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
    
def GetCreationOption(Format):
    '''获取某一栅格驱动支持的创建信息'''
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
            if CData[c].isna().all() == True:
                DEL.append(c) 
        CData = CData.drop(columns = DEL).reset_index(drop=True).fillna('None')
    except:
        CData = ''
    
    return CData
    
    
    
    
    
    
RasterFormat1 = {'AAIGrid', 'BT', 'CALS', 'COG', 'DTED', 'EHdr', 'ENVI', 'ERS',
                'EXR', 'FIT', 'GIF', 'GPKG', 'GRIB', 'GS7BG', 'GSAG', 'GSBG',
                'GTiff', 'HDF4Image','HF2', 'HFA', 'ISCE', 'ISIS2', 'ISIS3',
                'JP2OpenJPEG', 'JPEG', 'LAN', 'MBTiles', 'XPM', 'XYZ', 'netCDF',
                'MFF2', 'MRF', 'NITF', 'PAux', 'PCIDSK', 'PCRaster', 'PNG',
                'RST', 'Rasterlite', 'SIGDEM', 'USGSDEM', 'VICAR', 'VRT', 'BMP'}

VectorFormat = {'ESRI Shapefile', 'PCIDSK', 'PDS4', 'PDF', 'MBTiles',
                'MapInfo File', 'Memory', 'CSV', 'GML', 'LIBKML', 'KML',
                'GeoJSON', 'OGR_GMT', 'GPKG', 'SQLite', 'WAsP',
                'FlatGeobuf', 'Geoconcept', 'GeoRSS', 'ODS', 'XLSX',
                'JML', 'VDV', 'MVT', 'MapML'}

FillingMethod = {'time', 'index', 'values', 'pad', 'nearest', 'zero', 'slinear', 
                 'quadratic', 'cubic', 'spline', 'barycentric', 'polynomial', 
                 'from_derivatives', 'linear', 'krogh', 'piecewise_polynomial',
                 'pchip', 'akima', 'cubicspline'}

Compress = {'LZW': 0,
            'JPEG': 1,
            'DEFLATE': 2,
            'ZSTD': 3,
            'WEBP': 4,
            'LERC': 5,
            'LERC_DEFLATE': 6,
            'LERC_ZSTD': 7,
            'LZMA': 8}

RasterFormat = RasterFormatInfo().GetTransformableFormats()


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

FieldDataType = {'Int32':0,
                 'Int32List':1,
                 'Float64':2,
                 'Float64List':3,
                 'Str':4,
                 'StrList':5,
                 'WideStr':6,
                 'WideStrList':7,
                 'Binary':8,
                 'Date':9,
                 'Time':10, 
                 'DateTime':11,
                 'Int64':12,
                 'Int64List':13,
                 }

def GetGTiffOptions(TFW = False, RPB = False, NBITS = None, COMPRESS = 'LZW', BIGTIFF = 'IF_SAFER'):
    '''
    简介
    ----------
    获取创建 GTiff 栅格文件的 【选项】列表!

    参数
    ----------
    TFW = bool。是否生成 ESRI 世界文件（.tfw ）。默认不生成（False）。

    RPB = bool。是否生成（.RPB）文件来描述 RPC（有理多项式系数）。默认不生成（False）。

    NBITS = None 或 int。创建一个传递值。通常与 DISCARD_LSB 一同设置，组成影像位深。默认不设置（None）。

    COMPRESS = 'LZW' 或 其他支持的压缩方式。默认为'LZW'压缩。

        支持的压缩方式包括：'JPEG'，'LZW'，'PACKBITS'，'DEFLATE'，'CCITTRLE'，'CCITTFAX3'，'CCITTFAX4'，
        'LZMA'，'ZSTD'，'LERC'，'LERC_DEFLATE'，'LERC_ZSTD'，'WEBP'等，也可为 'NONE'(不压缩)。

    BIGTIFF = 'IF_SAFER' 或 其他方式。是否生成 BIGTIFF 文件。默认通过估算生成文件大小来确定是否生成 BIGTIFF 文件（'IF_SAFER'）。

        其他方式包括'YES'（是），'NO'（否），'IF_NEEDED'（如果需要。在 压缩 条件下此选项不准确）。

    '''

    RCOptions = ['NUM_THREADS=ALL_CPUS', 'PREDICTOR=2', 'ZLEVEL=9']
    if TFW is True:
        RCOptions.append('TFW=YES')

    if RPB is True:
        RCOptions.append('RPB=YES')

    if NBITS is not None:
        RCOptions.append('NBITS=%s' % int(NBITS))
        RCOptions.append('DISCARD_LSB=%s' % int(NBITS))

    RCOptions.append('COMPRESS=%s' % COMPRESS)
    RCOptions.append('BIGTIFF=%s' % BIGTIFF)

    return RCOptions

def GenRCOptions(Format):
    '''根据栅格格式生成创建选项。'''
    if Format == 'GTiff':
        return GetGTiffOptions()
    elif Format == 'HFA':
        return ['COMPRESSED=YES']
    elif Format == 'netCDF':
        return ['COMPRESS=DEFLATE', 'FORMAT=NC4C']
    elif Format == 'NITF':
        return ['IC=C8']
    elif Format == 'MBTiles':
        return ['TILE_FORMAT=JPEG']
    elif Format == 'R':
        return ['COMPRESS=YES']    
    else:
        return []

def GetRasterEXTFromDriver(Driver):

    '''根据栅格驱动名称输出扩展名。'''

    if Driver == 'GTiff' or Driver == 'COG':
        EXT = '.tif'
    elif Driver == 'HFA':
        EXT = '.img'
    elif Driver == 'JPEG':
        EXT = '.jpg'
    elif Driver == 'netCDF':
        EXT = '.nc'
    elif Driver == 'HDF4Image':
        EXT = '.hdf'
    elif Driver == 'JP2OpenJPEG':
        EXT = '.jp2'
    elif Driver == 'ENVI':
        EXT = '.dat'
    elif Driver == 'AAIGrid':
        EXT = '.asc'
    elif Driver == 'EHdr':
        EXT = '.bil'
    elif Driver == 'CALS':
        EXT = '.cal'
    elif Driver == 'ISIS3':
        EXT = '.cub'
    elif Driver == 'USGSDEM':
        EXT = '.dem'
    elif Driver == 'Rasterlite':
        EXT = '.db'
    else:
        EXT = '.%s' % Driver.lower()

    return EXT

def GetVectorEXTFromDriver(Driver):

    '''根据矢量驱动名称输出扩展名。'''

    if Driver == 'ESRI Shapefile':
        EXT = '.shp'
    elif Driver == 'FlatGeobuf':
        EXT = '.fgb'
    elif Driver == 'Geoconcept':
        EXT = '.gxt'
    elif Driver == 'LIBKML':
        EXT = '.kml'
    elif Driver == 'PGDUMP':
        EXT = '.sql'
    elif Driver == 'MapInfo File':
        EXT = '.tab'
    elif Driver == 'Geoconcept':
        EXT = '.txt'
    elif Driver == 'PDS4':
        EXT = '.xml'
    else:
        EXT = '.%s' % Driver.lower()

    return EXT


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



