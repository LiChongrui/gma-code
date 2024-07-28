# -*- coding: utf-8 -*-

from .base import const, np, _gdal

@const
class ResampleMethod:
    # Translate
    Nearest = 'near'
    Bilinear = 'bilinear'
    Cubic = 'cubic'
    CubicSpline = 'cubicspline'
    Lanczos = 'lanczos'
    Average = 'average'
    RMS = 'rms'
    Mode = 'mode'
    Gauss = 'gauss'
    
    ### warp 
    Max = 'max'
    Min = 'min'
    Median = 'med'
    Q1 = 'q1'
    Q3 = 'q3'
    Sum = 'sum'

@const
class GeomType:
    Point = 'Point'
    Line = 'Line'
    Polygon = 'Polygon'
    MultiPoint = 'MultiPoint'
    MultiLine = 'MultiLine'
    MultiPolygon = 'MultiPolygon'
    GeometryCollection = 'GeometryCollection'

@const
class RaterDataType:
    Unknown = 'Unknown'
    Byte = 'Byte'
    UInt16 = 'UInt16'
    Int16 = 'Int16'
    UInt32 = 'UInt32'
    Int32 = 'Int32'
    Float32 = 'Float32'
    Float64 = 'Float64'
    CInt16 = 'CInt16'
    CInt32 = 'CInt32'
    CFloat32 = 'CFloat32'
    CFloat64 = 'CFloat64'
    UInt64 = 'UInt64'
    Int8 = 'Int8'
    Int64 = 'Int64'
    
@const    
class DefaultNoDataValue:
    Byte = 255
    UInt16 = 65535
    Int16 = -32768
    UInt32 = 4294967293
    Int32 = -2147483647
    Float32 = 3.402823466e+38
    Float64 = 1.7976931348623157e+308
    CInt16 = (-32768+0j)
    CInt32 = (-2147483647+0j)
    CFloat32 = (3.402823466e+38+0j)
    CFloat64 = (1.7976931348623157e+308+0j)
    UInt64 = 18446744073709551615
    Int8 = 127
    Int64 = 9223372036854775808
    Unknown = 0   

####### gma 和 numpy 数据类型互转
def GMAToNumpyDT(GMADT):
    '''返回 numpy 数据类型'''
    GMADT = str(GMADT).upper()
    if GMADT == 'BYTE':
        return np.uint8
    elif GMADT == 'UINT16':
        return np.uint16
    elif GMADT == 'INT16':
        return np.int16
    elif GMADT == 'UINT32':
        return np.uint32
    elif GMADT == 'INT32':
        return np.int32
    elif GMADT == 'FLOAT32':
        return np.float32
    elif GMADT in ['FLOAT64', 'UNKNOWN']:
        return np.float64
    elif GMADT in ['CINT16', 'CINT32', 'CFLOAT32', 'CFLOAT64']:
        return np.complex64  
    elif GMADT in ['INT8']:
        return np.int8
    elif GMADT in ['UINT64']:
        return np.uint64
    elif GMADT in ['INT64']:
        return np.int64
    else:    
        raise ValueError(f'Undefined data type: {GMADT}!')  

def NumpyToGMADT(NumPyDT):
    '''返回 gma 数据类型'''
    NumPyDT = str(NumPyDT).lower()
    if NumPyDT == 'uint8':
        return 'Byte'
    elif NumPyDT == 'uint16':
        return 'UInt16'
    elif NumPyDT == 'int16':
        return 'Int16'
    elif NumPyDT == 'uint32':
        return 'UInt32'
    elif NumPyDT == 'int32':
        return 'Int32'
    elif NumPyDT == 'float32':
        return 'Float32'
    elif NumPyDT == 'float64':
        return 'Float64'
    elif NumPyDT == 'int8':
        return 'Int8'    
    elif NumPyDT == 'int64':
        return 'Int64'  
    elif NumPyDT == 'uint64':
        return 'UInt64'
    elif 'complex' in NumPyDT:
        return 'CFloat32'
    elif 'uint' in NumPyDT:
        return 'UInt32'
    elif 'int' in NumPyDT:
        return 'Int32'
    else:
        return 'Float32'

####### gma 和 gdal 数据类型互转
def GMADTToGDALCode(GMADT):
    '''gma 数据类型到 gdal 数据类型代码！'''
    return _gdal.GetDataTypeByName(str(GMADT))

def GDALCodeToGMA(GDALDTCode):
    '''gdal 数据类型代码到 gma 数据类型！'''
    try:
        return _gdal.GetDataTypeName(GDALDTCode)
    except:
        raise ValueError('Invalid value for GMA!')

#### 矢量属性表数据类型转换
def OGRFieldToPandasDT(OGRFDT):
    '''ogr 字段数据类型 到 pandas 数据类型！'''
    OGRFDT = str(OGRFDT).upper()
    if OGRFDT in ['INT', 'INTEGER', '0']:
        return 'Int32'
    elif OGRFDT in ['INT64', 'INTEGER64', '12']:
        return 'Int64'
    elif OGRFDT in ['DATETIME', '11']: 
        return 'datetime64[ns]'
    elif OGRFDT in ['REAL', '2']: 
        return 'float64'
    elif OGRFDT in ['3', '7', '13']:
        return 'category'
    else:
        return 'object'

def OGRFieldDTToGDALCode(OGRFDT):
    '''ogr 字段数据类型 到 gdal 数据类型！'''
    OGRFDT = str(OGRFDT).upper()
    if OGRFDT in  ['INT', 'INTEGER', '0']:
        return 5
    elif OGRFDT in ['INT64', 'INTEGER64', '12']:
        return 7
    elif OGRFDT in ['DATETIME', '11']: 
        return 0
    elif OGRFDT in ['REAL', '2']: 
        return 7
    elif OGRFDT in ['3', '7', '13']:
        return 6
    else:
        return 0

def PandasToFieldDTCode(PDT):
    '''pandas 数据类型 到 ogr 字段数据类型！'''
    PDT = str(PDT).lower()
    if PDT in ['int32', 'int16', 'int8', 'bool',
               'uint32', 'uint16', 'uint8','int64', 'uint64']:
        return 0
    # elif PDT in ['int64', 'uint64']:
    #     return 12
    elif PDT.split('[')[0] in ['datetime64', 'timedelta']: 
        return 11
    elif PDT in ['object', 'string']: 
        return 4
    else:
        return 2

#### 几何数据类型转换
def GMAToOGRCode(GMADT):
    ''' gma 几何数据类型 到 ogr 几何数据类型代码！'''
    GMADT = str(GMADT).upper()
    if GMADT == 'POINT':
        return 1
    elif GMADT == 'LINE':
        return 2
    elif GMADT == 'POLYGON':
        return 3
    elif GMADT == 'MULTIPOINT':
        return 4
    elif GMADT == 'MULTILINE':
        return 5
    elif GMADT == 'MULTIPOLYGON':
        return 6
    elif GMADT in ['GEOMETRYCOLLECTION', 'UNKNOWN']:
        return 0
    else:
        raise ValueError(f'Undefined data type: {GMADT}!')  
    
def GMAToOGRDT(GMADT):
    ''' gma 几何数据类型 到 ogr 几何数据类型！'''
    GMADT = str(GMADT).upper()
    if GMADT == 'POINT':
        return 'POINT'
    elif GMADT == 'LINE':
        return 'LINESTRING'
    elif GMADT == 'POLYGON':
        return 'POLYGON'
    elif GMADT == 'MULTIPOINT':
        return 'MULTIPOINT'
    elif GMADT == 'MULTILINE':
        return 'MULTILINESTRING'
    elif GMADT == 'MULTIPOLYGON':
        return 'MULTIPOLYGON'
    elif GMADT == 'GEOMETRYCOLLECTION':
        return 'GEOMETRYCOLLECTION'
    else:
        raise ValueError(f'Undefined data type: {GMADT}!')  
    
def OGRToGMADT(OGRDT):
    '''ogr 几何数据类型 到 gma 几何数据类型！'''
    OGRDT = str(OGRDT).upper()
    if OGRDT in ['POINT', '1']:
        return 'Point'
    elif OGRDT in ['LINESTRING', '2']:
        return 'Line'
    elif OGRDT in ['POLYGON','3']:
        return 'Polygon'
    elif OGRDT in ['MULTIPOINT', '4']:
        return 'MultiPoint'
    elif OGRDT in ['MULTILINE', '5']:
        return 'MultiLine'
    elif OGRDT in ['MULTIPOLYGON', '6']:
        return 'MultiPolygon'
    elif 'MULTIPOLYGON' in OGRDT:
        return 'MultiPolygon'
    elif 'MULTILINE' in OGRDT:
        return 'MultiLine'
    else:
        return 'GeometryCollection'
     
def GetDefaultNoDataValue(DT):
    '''返回数据默认对应的无效值'''
    return DefaultNoDataValue[DT]

