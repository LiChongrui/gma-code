# -*- coding: utf-8 -*-
from . import error, np
from .gdata import const, GMADataType

def get_attr(pycls, name, default = None):
    
    if default:
        gma_dtype = getattr(pycls, name, default) 
    else:
        gma_dtype = getattr(pycls, name, None) 
        if gma_dtype is None:
            raise error.GMAError(f'Undefined type or method "{name}".')
    return gma_dtype

@const
class ResampleMethod:
    ### warp & Translate
    M0 = NEAREST = NEAR = NEARESTNEIGHBOUR = GMADataType('near', 0)
    M5 = AVERAGE = GMADataType("average", 5)
    M1 = BILINEAR = GMADataType('bilinear', 1)
    M2 = CUBIC = GMADataType('cubic', 2)
    M3 = CUBICSPLINE = GMADataType('cubicspline', 3)
    M4 = LANCZOS = GMADataType("lanczos", 4)
    M6 = MODE = GMADataType("mode", 6)
    M14 = RMS = GMADataType("rms", 14)
    
    ### warp
    M8 = MAX = GMADataType("max", 8)
    M10 = MEDIAN = MED = GMADataType("med", 10)
    M9 = MIN = GMADataType("min", 9)
    M11 = Q1 = GMADataType("q1", 11)
    M12 = Q3 = GMADataType("q3", 12)
    M13 = SUM = GMADataType("sum", 13)
    
    # Translate
    M7 = GAUSS = GMADataType("Gauss", 7)
    
def _get_resample_method_(name_or_code): ## 不允许例外
    if isinstance(name_or_code, int):
        name = f'M{name_or_code}'
    elif isinstance(name_or_code, str):
        name = name_or_code.upper()
    else:
        name = str(name_or_code).upper()
        
        error.GMAError(f'Undefined type or method "{name}".')
   
    method = get_attr(ResampleMethod, name)

    return method
    
def get_resample_method_name(name_or_code): 
    name = _get_resample_method_(name_or_code).name
    return name

def get_resample_method_code(name_or_code): 
    code = _get_resample_method_(name_or_code).code
    return code

###↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓栅格数据
@const
class RaterDataType:
    UNKNOWN = GMADataType('Unknown', 6, np.dtypes.Float32DType(), 3.402823466e+38, fd_dt = 'Integer')
    BOOL = UINT8 = BYTE = GMADataType('Byte', 1, np.dtypes.UInt8DType(), 255, fd_dt = 'Integer')

    UINT16 = GMADataType('UInt16', 2, np.dtypes.UInt16DType(), 65535, fd_dt = 'Integer')
    INT16 = GMADataType('Int16', 3, np.dtypes.Int16DType(), -32768, fd_dt = 'Integer')
    
    UINT32 = GMADataType('UInt32', 4, np.dtypes.UInt32DType(), 4294967293, fd_dt = 'Integer')
    INT32 = GMADataType('Int32', 5, np.dtypes.Int32DType(), -2147483647, fd_dt = 'Integer')
    FLOAT16 = FLOAT32 = GMADataType('Float32', 6, np.dtypes.Float32DType(), 3.402823466e+38, fd_dt = 'Real')
    FLOAT64 = GMADataType('Float64', 7, np.dtypes.Float64DType(), 1.7976931348623157e+308, fd_dt = 'Real')

    CINT16 = GMADataType('CInt16', 8, np.dtypes.Complex64DType(), -32768+0j, fd_dt = 'String')
    CINT32 = GMADataType('CInt32', 9, np.dtypes.Complex64DType(), -2147483647+0j, fd_dt = 'String')
    CFLOAT32 = GMADataType('CFloat32', 10, np.dtypes.Complex64DType(), 3.402823466e+38+0j, fd_dt = 'String')
    COMPLEX64 = COMPLEX128 = CFLOAT64 = GMADataType('CFloat64', 11, np.dtypes.Complex64DType(), 
                                                    1.7976931348623157e+308+0j, fd_dt = 'String')
    
    UINT64 = GMADataType('UInt64', 12, np.dtypes.UInt64DType(), 18446744073709551615, fd_dt = 'Integer64')
    INT64 = GMADataType('Int64', 13, np.dtypes.Int64DType(), -9223372036854775808, fd_dt = 'Integer64')
    INT8 = GMADataType('Int8', 14, np.dtypes.Int8DType(), 127, fd_dt = 'Integer')
    
def _get_raster_dtype_(name_or_code):  ## 不允许例外
    if isinstance(name_or_code, int):
        from ..geo.dataset import get_data_type_name
        name = get_data_type_name(name_or_code)
    elif name_or_code is None:
        return RaterDataType.UNKNOWN
    elif isinstance(name_or_code, str) is False:
        name = str(name_or_code)
    else:
        name = name_or_code
        
    r_dtype = get_attr(RaterDataType, name.upper()) 

    return r_dtype

def get_raster_dtype_name(name_or_code):
    '''(gma or numpy) raster dtype name/code => gma dtype name'''
    name = _get_raster_dtype_(name_or_code).name
    return name

def get_raster_dtype_code(name_or_code):
    '''(gma or numpy) raster dtype name/code => gma dtype code'''
    code = _get_raster_dtype_(name_or_code).code
    return code

def raster_to_numpy_dtype(name_or_code):
    '''(gma or numpy) raster dtype name/code => numpy dtype'''
    np_dt = _get_raster_dtype_(name_or_code).opt_dt
    return np_dt

def raster_to_field_dtype(name_or_code):
    '''(gma or numpy) raster dtype name/code => gma field dtype'''
    fd_dt = _get_raster_dtype_(name_or_code).fd_dt
    
    return fd_dt

def raster_to_field_dtype_code(name_or_code):
    '''(gma or numpy) raster dtype name/code => gma field dtype code'''
    fd_dt = raster_to_field_dtype(name_or_code)
    fd_code = get_field_dtype_code(fd_dt)

    return fd_code

def get_default_nodata_value(name_or_code):
    ''''(gma or numpy) raster dtype name/code => default nodata'''
    default = _get_raster_dtype_(name_or_code).default
    return default

def get_raster_data_range(name_or_code):
    '''获取栅格数据支持的数据范围！'''
    np_dt = raster_to_numpy_dtype(name_or_code)
    kind = np_dt.kind

    if kind == 'f':
        info = np.finfo(np_dt)
    else:
        info = np.iinfo(np_dt)
    return info.min, info.max

###↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑栅格数据

###↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓属性表字段
@const
class FieldDataType:
    
    UNKNOWN = GMADataType('String', 4, 'object', '', ra_dt = 'Unknown')
    INTEGER = INT8 = INT32 = INT = GMADataType('Integer', 0, 'Int32', -2147483647, ra_dt = 'Int32')

    INTEGERLIST = GMADataType('IntegerList', 1, 'object', '', ra_dt = 'Unknown')
    FLOAT = FLOAT32 = FLOAT64 = FLOAT16 = REAL = DOUBLE = GMADataType('Real', 2, 'float64',
                                                               1.7976931348623157e+308,
                                                               ra_dt = 'float32')
 
    REALLIST = CATEGORY = GMADataType('RealList', 3, 'category', '', ra_dt = 'Unknown')
    STR = STRING = OBJECT = GMADataType('String', 4, 'object', '', ra_dt = 'Unknown')
    STRLIST = STRINGLIST = GMADataType('StringList', 5, 'object', '', ra_dt = 'Unknown')
    
    BINARY = GMADataType('Binary', 8, 'object', '', ra_dt = 'Unknown')
    DATE = GMADataType('Date', 9, 'datetime64[ns]', '', ra_dt = 'Unknown')
    TIME = GMADataType('Time', 10, 'datetime64[ns]', '', ra_dt = 'Unknown')
    DATETIME = DATETIME64 = GMADataType('DateTime', 11, 'datetime64[ns]', '', ra_dt = 'Unknown')
    INT64 = INTEGER64 = GMADataType('Integer64', 12, 'Int64', 9223372036854775808,
                                    ra_dt = 'Int64')

    INT64LIST = INTEGER64LIST = GMADataType('Integer64List', 13, 'category', '',
                                            ra_dt = 'Unknown')
    
def _get_field_dtype_(name_or_code):  ## 允许例外
    if isinstance(name_or_code, int):
        from ..geo.field import get_field_type_name
        name = get_field_type_name(name_or_code)
        if 'UNKNOWN' in name.upper():
            return FieldDataType.UNKNOWN
    elif name_or_code is None:
        return FieldDataType.UNKNOWN
    elif isinstance(name_or_code, str) is False:
        name = str(name_or_code)
    else:
        name = name_or_code
    f_dtype = get_attr(FieldDataType, name.upper(), FieldDataType.UNKNOWN)
    
    return f_dtype

def get_field_dtype_name(name_or_code):
    '''(gma or pandas) field dtype name/code => gma dtype name'''
    # name_or_code = str(name_or_code).split('[')[0]
    name = _get_field_dtype_(name_or_code).name
    return name

def get_field_dtype_code(name_or_code):
    '''(gma or pandas) field dtype name/code => gma dtype code'''
    # name_or_code = str(name_or_code).split('[')[0]
    code = _get_field_dtype_(name_or_code).code
    return code

def field_to_pandas_dtype(name_or_code):
    '''(gma or pandas) field dtype name/code => pandas dtype'''
    pd_dt = _get_field_dtype_(name_or_code).opt_dt
    return pd_dt

def field_to_raster_dtype(name_or_code):
    '''(gma or pandas) field dtype name/code => gma raster dtype'''
    ra_dt = _get_field_dtype_(name_or_code).ra_dt
    return ra_dt

def field_to_raster_dtype_code(name_or_code):
    '''(gma or pandas) field dtype name/code => gma raster dtype code'''
    ra_dt = field_to_raster_dtype(name_or_code)
    ra_dt_code = _get_raster_dtype_(ra_dt).code
    return ra_dt_code

###↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑属性表字段

###↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓几何体
@const
class GeomType:
    GT0 = UNKNOWN = GMADataType('Unknown', 0)
    
    GT8 = CIRCULARSTRING = GMADataType('CircularString', 8)
    CIRCULARSTRING3D = GMADataType('3DCircularString', 1008)
    GT9 = COMPOUNDCURVE = GMADataType('CompoundCurve', 9)
    COMPOUNDCURVE3D = GMADataType('3DCompoundCurve', 1009)
    GT13 = CURVE = GMADataType('Curve', 13)
    CURVE3D = GMADataType('3DCurve', 1013)
    GT10 = CURVEPOLYGON = GMADataType('CurvePolygon', 10)
    CURVEPOLYGON3D = GMADataType('3DCurvePolygon', 1010)
    GT7 = GEOMETRYCOLLECTION = GMADataType('GeometryCollection', 7)
    GEOMETRYCOLLECTION3D = GMADataType('3DGeometryCollection', -2147483641)
    GT2 = LINE = LINESTRING = GMADataType('LineString', 2)
    LINESTRING3D = LINE3D = GMADataType('3DLineString', -2147483646)
    MEASUREDCIRCULARSTRING = GMADataType('MeasuredCircularString', 2008)
    MEASUREDCIRCULARSTRING3D = GMADataType('3DMeasuredCircularString', 3008)
    MEASUREDCOMPOUNDCURVE = GMADataType('MeasuredCompoundCurve', 2009)
    MEASUREDCOMPOUNDCURVE3D = GMADataType('3DMeasuredCompoundCurve', 3009)
    MEASUREDCURVE = GMADataType('MeasuredCurve', 2013)
    MEASUREDCURVE3D = GMADataType('3DMeasuredCurve', 3013)
    MEASUREDCURVEPOLYGON = GMADataType('MeasuredCurvePolygon', 2010)
    MEASUREDCURVEPOLYGON3D = GMADataType('3DMeasuredCurvePolygon', 3010)
    MEASUREDGEOMETRYCOLLECTION = GMADataType('MeasuredGeometryCollection', 2007)
    MEASUREDGEOMETRYCOLLECTION3D = GMADataType('3DMeasuredGeometryCollection', 3007)
    MEASUREDLINESTRING = MEASUREDLINE = GMADataType('MeasuredLineString', 2002)
    MEASUREDLINESTRING3D = GMADataType('3DMeasuredLineString', 3002)
    MEASUREDMULTICURVE = GMADataType('MeasuredMultiCurve', 2011)
    MEASUREDMULTICURVE3D = GMADataType('3DMeasuredMultiCurve', 3011)
    MEASUREDMULTILINESTRING = MEASUREDMULTILINE = GMADataType('MeasuredMultiLineString', 2005)
    MEASUREDMULTILINESTRING3D = MEASUREDMULTILINE3D = GMADataType('3DMeasuredMultiLineString', 3005)
    MEASUREDMULTIPOINT = GMADataType('MeasuredMultiPoint', 2004)
    MEASUREDMULTIPOINT3D = GMADataType('3DMeasuredMultiPoint', 3004)
    MEASUREDMULTIPOLYGON = GMADataType('MeasuredMultiPolygon', 2006)
    MEASUREDMULTIPOLYGON3D = GMADataType('3DMeasuredMultiPolygon', 3006)
    MEASUREDMULTISURFACE = GMADataType('MeasuredMultiSurface', 2012)
    MEASUREDMULTISURFACE3D = GMADataType('3DMeasuredMultiSurface', 3012)
    MEASUREDPOINT = GMADataType('MeasuredPoint', 2001)
    MEASUREDPOINT3D = GMADataType('3DMeasuredPoint', 3001)
    MEASUREDPOLYGON = GMADataType('MeasuredPolygon', 2003)
    MEASUREDPOLYGON3D = GMADataType('3DMeasuredPolygon', 3003)
    MEASUREDPOLYHEDRALSURFACE = GMADataType('MeasuredPolyhedralSurface', 2015)
    MEASUREDPOLYHEDRALSURFACE3D = GMADataType('3DMeasuredPolyhedralSurface', 3015)
    MEASUREDSURFACE = GMADataType('MeasuredSurface', 2014)
    MEASUREDSURFACE3D = GMADataType('3DMeasuredSurface', 3014)
    MEASUREDTIN = GMADataType('MeasuredTIN', 2016)
    MEASUREDTIN3D = GMADataType('3DMeasuredTIN', 3016)
    MEASUREDTRIANGLE = GMADataType('MeasuredTriangle', 2017)
    MEASUREDTRIANGLE3D = GMADataType('3DMeasuredTriangle', 3017)
    GT11 = MULTICURVE = GMADataType('MultiCurve', 11)
    MULTICURVE3D = GMADataType('3DMultiCurve', 1011)
    GT5 = MULTILINE = MULTILINESTRING = GMADataType('MultiLineString', 5)
    MULTILINESTRING3D = MULTILINE3D = GMADataType('3DMultiLineString', -2147483643)
    GT4 = MULTIPOINT = GMADataType('MultiPoint', 4)
    MULTIPOINT3D = GMADataType('3DMultiPoint', -2147483644)
    GT6 = MULTIPOLYGON = GMADataType('MultiPolygon', 6)
    MULTIPOLYGON3D = GMADataType('3DMultiPolygon', -2147483642)
    GT12 = MULTISURFACE = GMADataType('MultiSurface', 12)
    MULTISURFACE3D = GMADataType('3DMultiSurface', 1012)
    NONE = GMADataType('None', 100)
    GT1 = POINT = GMADataType('Point', 1)
    POINT3D = GMADataType('3DPoint', -2147483647)
    GT3 = POLYGON = GMADataType('Polygon', 3)
    POLYGON3D = GMADataType('3DPolygon', -2147483645)
    GT15 = POLYHEDRALSURFACE = GMADataType('PolyhedralSurface', 15)
    POLYHEDRALSURFACE3D = GMADataType('3DPolyhedralSurface', 1015)
    GT14 = SURFACE = GMADataType('Surface', 14)
    SURFACE3D = GMADataType('3DSurface', 1014)
    GT16 = TIN = GMADataType('TIN', 16)
    TIN3D = GMADataType('3DTIN', 1016)
    GT17 = TRIANGLE = GMADataType('Triangle', 17)
    TRIANGLE3D = GMADataType('3DTriangle', 1017)
    
def _get_geom_dtype_(name_or_code, allow_error = False):  ## 不允许例外
    if isinstance(name_or_code, int):
        from ..geo.geometry import geometry_type_to_name
        name = geometry_type_to_name(name_or_code)
        if 'UNRECOGNIZED' in name.upper():
            return GeomType.UNKNOWN
        else:
            name = name.split('(')[0].replace(' ', '')
    elif name_or_code is None:
        return GeomType.UNKNOWN
    elif isinstance(name_or_code, str) is False:
        name = str(name_or_code)
    else:
        name = name_or_code
        
    name = name.upper()   

    if 'WKB' in name[:3]:
        name = name[:3]     
   
    if name[:2] in ['3D', '3d']:
        name = name[2:] + '3D'
        
    if allow_error:
        g_dtype = get_attr(GeomType, name, GeomType.UNKNOWN) 
    else:
        g_dtype = get_attr(GeomType, name) 

    return g_dtype
    
def get_geom_dtype_name(name_or_code):
    ''' 获取  gma/ogr 几何体名称'''   
    name = _get_geom_dtype_(name_or_code).name    
    return name
    
def get_geom_dtype_code(name_or_code):
    ''' 获取  gma/ogr 几何体代码'''
    code = _get_geom_dtype_(name_or_code).code    
    return code

def get_tran_geom_dtype_name(name_or_code, sdim = False):
    ''' 获取 可转换的 几何体代码 和 维度'''
    name = get_geom_dtype_name(name_or_code)
    base = name.replace('Measured', '').replace('3D', '') 
    if sdim:
        dim = 'XY'
        if '3D' in name:
            dim += 'Z'
        if 'Measured' in name:
            dim += 'M'
        return base, dim
    else:
        return base
    
def get_tran_multi_geom_dtype_name(name_or_code, sdim = False):
    ''' 获取 可转换的 多几何体代码 和 维度'''
    name = get_geom_dtype_name(name_or_code)
    base = name.replace('Measured', '').replace('3D', '') 
    if 'Multi' not in base:
        newbase = 'Multi' + base
        newbase = get_geom_dtype_name(newbase)
        if newbase != 'Unknown':
            base = newbase
  
    dim = 'XY'
    if '3D' in name:
        dim += 'Z'
    if 'Measured' in name:
        dim += 'M'
    
    if 'M' in dim:
       base = 'Measured' + base
    if 'Z' in dim:
       base = '3D' + base
       
    if sdim:
        return base, dim
    else:
        return base

@const
class WKBGeomType:
    
    GT0 = UNKNOWN = WKBUNKNOWN = NONE = GMADataType('wkbUnknown', 0)
    GT2 = LINE = LINESTRING = WKBLINESTRING = GMADataType('wkbLineString', 2)
    GT1 = POINT = WKBPOINT = GMADataType('wkbPoint', 1)
    GT3 = SURFACE = POLYGON = WKBPOLYGON = GMADataType('wkbPolygon', 3)
    GT5 = MULTILINE = MULTILINESTRING = WKBMULTILINESTRING = GMADataType('wkbMultiLineString', 5)
    GT4 = MULTIPOINT = WKBMULTIPOINT = GMADataType('wkbMultiPoint', 4)
    GT6 = MULTISURFACE = MULTIPOLYGON = WKBMULTIPOLYGON = GMADataType('wkbMultiPolygon', 6)
    GT7 = GEOMETRYCOLLECTION = WKBGEOMETRYCOLLECTION = GMADataType('wkbGeometryCollection', 7)
    
def _get_wkb_geom_dtype_(name_or_code):
    
    if name_or_code is None:
        return WKBGeomType.UNKNOWN
    elif isinstance(name_or_code, int):
        if name_or_code in range(8):
            name = f'GT{name_or_code}'
            return getattr(WKBGeomType, name)
        else:
            dt = _get_geom_dtype_(name_or_code, allow_error = True)
            name = dt.name
    else:
        if isinstance(name_or_code, str) is False:
            name = str(name_or_code).upper()
        else:
            name = name_or_code.upper()
    
        if 'WKB' in name[:3]:
            return get_attr(WKBGeomType, name) 
        else:
            dt = _get_geom_dtype_(name, allow_error = True)
    name = dt.name.replace('Measured', '').replace('3D', '').upper()
    w_dtype = get_attr(WKBGeomType, name) 

    return w_dtype
    
def get_wkb_geom_dtype_name(name_or_code):
    ''' 获取 VRT WKB 几何体名称'''
    dt = _get_wkb_geom_dtype_(name_or_code)
    name = dt.name
    return name

def get_wkb_geom_dtype_code(name_or_code):
    ''' 获取 VRT WKB 几何体代码'''
    dt = _get_wkb_geom_dtype_(name_or_code)
    code = dt.code
    return code

def get_wkb_multi_geom_dtype_name(name_or_code): 
    dt = _get_wkb_geom_dtype_(name_or_code)
    code = dt.code
    name = dt.name 
    if code in [1, 2, 3]:
        name = f'wkbMulti{name[3:]}'

    return name

###↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑几何体

def get_numpy_dtype_range(np_dtype):
    '''根据 数据类型生成 imshow 中 vmin、vmax 范围！'''
    kind = np_dtype.kind
    if kind == 'i':
        iinfo = np.iinfo(np_dtype)
        vmin = iinfo.min
        vmax = iinfo.max
    elif kind == 'f':
        finfo = np.finfo(np_dtype)
        vmin = finfo.min
        vmax = finfo.max
    elif kind == 'c':
        finfo = np.finfo(np_dtype)
        vmin = finfo.min
        vmax = finfo.max
    else:
        vmin = -np.inf
        vmax = np.inf

    return vmin, vmax

