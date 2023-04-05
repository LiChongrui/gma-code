# -*- coding: utf-8 -*-
import numpy as np

RasterDataType = {'Unknown': 0,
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
                  'CFloat64': 11}
    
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
                 'Integer64List': 13}

ResampleMethod = {'Nearest Neighbour': 0,
                  'Bilinear': 1,
                  'Cubic': 2,
                  'CubicSpline': 3,
                  'Lanczos': 4,
                  'Average': 5,
                  'RMS': 6,
                  'Mode': 7}

GeometryType = {'Point': 'POINT', 'MultiPoint': 'MULTIPOINT', 
                'Line': 'LINESTRING', 'MultiLine': 'MULTILINESTRING', 
                'MultiPolygon': 'MULTIPOLYGON', 'Polygon':'POLYGON'}

DefaultNDVLookup = {'Byte': 255,
                    'UInt16': 65535, 
                    'Int16': -32768,
                    'UInt32': 4294967293, 
                    'Int32': -2147483647,
                    'Float32': 3.402823466E+38, 
                    'Float64': 1.7976931348623158E+308,
                    'CInt16': -32768+0j, 
                    'CInt32': -2147483647+0j, 
                    'CFloat32': 3.402823466E+38+0j, 
                    'CFloat64': 1.7976931348623158E+308+0j,                    
                    }

####### gma 和 numpy 数据类型互转
def GMAToNumpyDT(GMADT):
    '''返回 numpy 数据类型'''
    if GMADT == 'Byte':
        return np.uint8
    elif GMADT == 'UInt16':
        return np.uint16
    elif GMADT == 'Int16':
        return np.int16
    elif GMADT == 'UInt32':
        return np.uint32
    elif GMADT == 'Int32':
        return np.int32
    elif GMADT == 'Float32':
        return np.float32
    elif GMADT in ['Float64', 'Unknown']:
        return np.float64
    else:
        return np.complex64    


def NumpyToGMADT(NumPyDT):
    '''返回 gma 数据类型'''
    NumPyDT = str(NumPyDT)
    if NumPyDT == 'int8':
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
    if GMADT == 'Byte':
        return 1
    elif GMADT == 'UInt16':
        return 2
    elif GMADT == 'Int16':
        return 3
    elif GMADT == 'UInt32':
        return 4
    elif GMADT == 'Int32':
        return 5
    elif GMADT == 'Float32':
        return 6
    elif GMADT == 'Float64':
        return 7
    elif GMADT == 'CInt16':
        return 8
    elif GMADT == 'CInt32':
        return 9
    elif GMADT == 'CFloat32':
        return 10
    elif GMADT == 'CFloat64':
        return 11
    else:
        return 0

def GDALCodeToGMA(GDALDTCode):
    '''gdal 数据类型代码到 gma 数据类型！'''
    if GDALDTCode == 1:
        return 'Byte'
    elif GDALDTCode == 2:
        return 'UInt16'
    elif GDALDTCode == 3:
        return 'Int16'
    elif GDALDTCode == 4:
        return 'UInt32'
    elif GDALDTCode == 5:
        return 'Int32'
    elif GDALDTCode == 6:
        return 'Float32'
    elif GDALDTCode == 7:
        return 'Float64'
    elif GDALDTCode == 8:
        return 'CInt16'
    elif GDALDTCode == 9:
        return 'CInt32'
    elif GDALDTCode == 10:
        return 'CFloat32'
    elif GDALDTCode == 11:
        return 'CFloat64'
    else:
        return 0   

#### ogr 数据类型转换
def OGRFieldToPandasDT(OGRFDT):
    '''ogr 字段数据类型 到 pandas 数据类型！'''
    if OGRFDT in ['Int', 'Integer', 0]:
        return 'Int32'
    elif OGRFDT in ['Int64', 'Integer64', 12]:
        return 'Int64'
    elif OGRFDT in ['DateTime', 11]: 
        return 'datetime64[ns]'
    elif OGRFDT in ['Real', 2]: 
        return 'float64'
    elif OGRFDT in [3, 7, 13]:
        return 'category'
    else:
        return 'object'

def OGRFieldDTToGDALCode(OGRFDT):
    '''ogr 字段数据类型 到 gdal 数据类型！'''
    if OGRFDT in ['Int', 'Integer',  0]:
        return 3
    elif OGRFDT in ['Int64', 'Integer64', 12]:
        return 3
    elif OGRFDT in ['DateTime', 11]: 
        return 0
    elif OGRFDT in ['Real', 2]: 
        return 6 # 7
    elif OGRFDT in [3, 7, 13]:
        return 0
    else:
        return 0  

def GMAToOGRCode(GMADT):
    ''' gma 几何数据类型 到 ogr 几何数据类型代码！'''
    if GMADT == 'Point':
        return 1
    elif GMADT == 'Line':
        return 2
    elif GMADT == 'Polygon':
        return 3
    elif GMADT == 'MultiPoint':
        return 4
    elif GMADT == 'MultiLine':
        return 5
    elif GMADT == 'MultiPolygon':
        return 6
    else:
        return 6 
    
def GMAToOGRDT(GMADT):
    ''' gma 几何数据类型 到 ogr 几何数据类型！'''
    if GMADT == 'Point':
        return 'POINT'
    elif GMADT == 'Line':
        return 'LINESTRING'
    elif GMADT == 'Polygon':
        return 'POLYGON'
    elif GMADT == 'MultiPoint':
        return 'MULTIPOINT'
    elif GMADT == 'MultiLine':
        return 'MULTILINESTRING'
    elif GMADT == 'MultiPolygon':
        return 'MULTIPOLYGON'
    else:
        return 'MULTIPOLYGON'
    
def OGRToGMADT(OGRDT):
    '''ogr 几何数据类型 到 gma 几何数据类型！'''
    OGRDT = str(OGRDT)
    if OGRDT.upper() in ['POINT', '1']:
        return 'Point'
    elif OGRDT.upper() in ['LINESTRING', '2']:
        return 'Line'
    elif OGRDT.upper() in ['Polygon','3']:
        return 'Polygon'
    elif OGRDT.upper() in ['MultiPoint', '4']:
        return 'MultiPoint'
    elif OGRDT.upper() in ['MultiLine', '5']:
        return 'MultiLine'
    elif OGRDT.upper() in ['MultiPolygon', '6']:
        return 'MultiPolygon'
    else:
        return OGRDT 
    
    
def GMAFieldToOGRCode(OGRDT):
    '''ogr 字段数据类型 到 gma 字段数据类型！'''

    if OGRDT in FieldDataType:
        return FieldDataType[OGRDT]
    else:
        return 2

        
def GetDefaultNoDataValue(DT):
    '''返回数据默认对应的无效值'''
    
    if DT in DefaultNDVLookup:
        return DefaultNDVLookup[DT]
    else:
        raise ValueError(f'Undefined data type: {DT}! Please select one from {", ".join(DefaultNDVLookup)}.')

        
