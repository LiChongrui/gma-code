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
class RasterDataType(GMADataType):

    def __init__(self, name, code, default):
        super().__init__(name, code)
        self.default = default

    def is_int(self):
        return True if self.code in [1, 2, 3, 4, 5, 12, 13, 14] else False
    
    def is_float(self):
        return True if self.code in [6, 7, 8, 9, 10] else False

    @property
    def v_range(self):
        np_dt = self.to_np_dtype()
        kind = np_dt.kind

        if kind == 'f':
            info = np.finfo(np_dt)
        else:
            info = np.iinfo(np_dt)
            
        return info.min, info.max
    
    def to_field_dtype(self):
        if self.code in [1, 2, 3, 4, 5, 12, 13, 14]:
            return get_field_dtype('Integer')
        elif self.code in [6, 7, 8, 9, 10]:
            return get_field_dtype('Real')
        else:
            return get_field_dtype('String')
    
    def to_np_dtype(self):
   
        if self.code in [1]:
            return np.dtypes.UInt8DType()
        elif self.code in [2]:
            return np.dtypes.UInt16DType()
        elif self.code in [3]:
            return np.dtypes.Int16DType()
        elif self.code in [4]:
            return np.dtypes.UInt32DType()
        elif self.code in [5]:
            return np.dtypes.Int32DType()
        elif self.code in [6]:
            return np.dtypes.Float32DType()
        elif self.code in [7]:
            return np.dtypes.Float64DType()
        elif self.code in [8, 9]:
            return np.dtypes.Complex64DType()
        elif self.code in [10, 11]:
            return np.dtypes.Complex64DType()
        elif self.code in [12]:
            return np.dtypes.UInt64DType()
        elif self.code in [13]:
            return np.dtypes.Int64DType()
        elif self.code in [14]:
            return np.dtypes.Int8DType()
        else:
            return np.dtypes.Float32DType()

@const
class DefinedRaterDataTypes:

    BOOL = UINT8 = BYTE = RasterDataType('Byte', 1, 255)

    UINT16 = RasterDataType('UInt16', 2, 65535)
    INT16 = RasterDataType('Int16', 3, -32768)
    
    UINT32 = RasterDataType('UInt32', 4, 4294967293)
    INT32 = UNKNOWN = RasterDataType('Int32', 5, -2147483647)
    FLOAT16 = FLOAT32 = RasterDataType('Float32', 6, 3.402823466e+38)
    FLOAT64 = RasterDataType('Float64', 7, 1.7976931348623157e+308)

    CINT16 = RasterDataType('CInt16', 8, -32768+0j)
    CINT32 = RasterDataType('CInt32', 9, -2147483647+0j)
    CFLOAT32 = RasterDataType('CFloat32', 10, 3.402823466e+38+0j)
    COMPLEX64 = COMPLEX128 = CFLOAT64 = RasterDataType('CFloat64', 11, 1.7976931348623157e+308+0j)
    
    UINT64 = RasterDataType('UInt64', 12, 18446744073709551615)
    INT64 = RasterDataType('Int64', 13, -9223372036854775808)
    INT8 = RasterDataType('Int8', 14, 127)

def _first_by_code_(space):
    '''按名称字母序取每个编码的首个类型定义。-> dict'''
    types = {}
    for name in dir(space):
        if name.startswith('_'):
            continue
        dtype = getattr(space, name)
        types.setdefault(dtype.code, dtype)

    return types

_RASTER_TYPES = _first_by_code_(DefinedRaterDataTypes)

def get_raster_dtype(name_or_code):

    if isinstance(name_or_code, RasterDataType):
        return name_or_code

    if isinstance(name_or_code, int):
        rdtype = _RASTER_TYPES.get(name_or_code)
        if rdtype:
            return rdtype
    else:
        if not isinstance(name_or_code, str):
            name_or_code = getattr(name_or_code, 'name', '')

        rdtype_name = name_or_code.upper()
        rdtype = getattr(DefinedRaterDataTypes, rdtype_name, None)
        if rdtype:
            return rdtype  
 
    raise error.GMAError(f'Undefined raster data type: "{name_or_code}".')

###↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑栅格数据


###↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓属性表字段
class FieldDataType(GMADataType):

    def __init__(self, name, code, default = ''):
        super().__init__(name, code)
        self.default = default

    def is_str(self):
        return True if self.code in [4, 6] else False
    
    def is_int(self):
        return True if self.code in [0, 12] else False
    
    def is_list(self):
        return True if self.code in [1, 3, 5, 7, 13] else False
    
    def is_datetime(self):
        return True if self.code in [9, 10, 11] else False
    
    def is_real(self):
        return True if self.code in [2] else False
    
    def is_binary(self):
        return True if self.code in [8] else False 

    def to_ra_dtype(self):

        if self.code in [0]:
            return get_raster_dtype('Int32')
        elif self.code in [12]:
            return get_raster_dtype('Int64')
        elif self.code in [2]:
            return get_raster_dtype('float32')
        else:
            return get_raster_dtype('Unknown')  
        
    def to_pd_dtype(self):

        if self.code in [0]:
            return 'Int32'
        elif self.code in [2]:
            return 'float64'
        elif self.code in [1, 3, 5, 7, 13]:
            return 'category'
        elif self.code in [9, 10, 11]:
            return 'datetime64[ns]'
        elif self.code in [12]:
            return 'Int64'
        else:
            return 'object'

@const
class DefinedFieldDataTypes:
    
    INTEGER = INT8 = INT32 = INT = BYTE = FieldDataType('Integer', 0, -2147483647)
    INTEGERLIST = FieldDataType('IntegerList', 1, '')
    FLOAT = FLOAT32 = FLOAT64 = FLOAT16 = REAL = DOUBLE = FieldDataType('Real', 2, 1.7976931348623157e+308)
    REALLIST = FieldDataType('RealList', 3,  '')
    STR = STRING = OBJECT = FieldDataType('String', 4, '')
    UNKNOWN = FieldDataType('String', 4, '')
    STRLIST = STRINGLIST = CATEGORY = FieldDataType('StringList', 5, '')
    WIDESTR = WIDESTRING = FieldDataType('WideString', 6, '')
    WIDESTRLIST = WIDESTRINGLIST = FieldDataType('WideStringList', 7, '') 
    BINARY = FieldDataType('Binary', 8, '')
    DATE = FieldDataType('Date', 9, '')
    TIME = FieldDataType('Time', 10, '')
    DATETIME = DATETIME64 = FieldDataType('DateTime', 11, '')
    INT64 = INTEGER64 = FieldDataType('Integer64', 12, 9223372036854775808)
    INT64LIST = INTEGER64LIST = FieldDataType('Integer64List', 13, '')

_FIELD_TYPES = _first_by_code_(DefinedFieldDataTypes)

def get_field_dtype(name_or_code):

    if isinstance(name_or_code, FieldDataType):
        return name_or_code

    if isinstance(name_or_code, int):
        fdtype = _FIELD_TYPES.get(name_or_code)
        if fdtype:
            return fdtype
    else:
        if not isinstance(name_or_code, str):
            name_or_code = getattr(name_or_code, 'name', '')

        fdtype_name = name_or_code.upper()
        fdtype = getattr(DefinedFieldDataTypes, fdtype_name, None)
        if fdtype:
            return fdtype  
 
    raise error.GMAError(f'Undefined field data type: "{name_or_code}".')

###↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑属性表字段

###↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓↓几何体
class GeometryType(GMADataType):
    def __init__(self, name, code):
        super().__init__(name, code)

    def is_3d(self):
        return '3D' in self.name
    
    def is_measured(self):
        return 'Measured' in self.name
    
    def is_multi(self):
        return 'Multi' in self.name
    
    def is_line(self):
        return 'Line' in self.name
    
    def is_polygon(self):
        return 'Polygon' in self.name
    
    def is_point(self):
        return 'Point' in self.name

    @property
    def level(self):
        is_m = self.is_multi()
        if self.is_point():
            return 2 if is_m else 1
        
        if self.is_line():
            return 3 if is_m else 2
        
        if self.is_polygon():
            return 4 if is_m else 3

        return -1

    @property
    def dim(self):
        dim = 'XY'
        if self.is_3d():
            dim += 'Z'
        if self.is_measured():
            dim += 'M'
        return dim
    
    @property
    def base_type(self):
        base = self.name.replace('Measured', '').replace('3D', '')
        return base
    
    @property
    def simple_type(self):
        newbase = self.name.replace('Multi', '')
        return newbase

    @property
    def multi_type(self):

        if self.is_multi():
            return self.name

        z = '3D' if self.is_3d() else ''
        m = 'Measured' if self.is_measured() else ''
        base = self.base_type

        newbase = f'{z}{m}Multi{base}'
        try:
            newbase = get_gtype(newbase)
            return newbase
        except:
            return base
    
    def to_sql_wkb(self):

        base = get_gtype(self.base_type)

        if 'Unknown' in base:
            return 'wkbUnknown'

        z = 'Z' if self.is_3d() else ''
        m = 'M' if self.is_measured() else ''
        wkb_dtype = f'wkb{self.base_type}{z}{m}'

        return wkb_dtype

@const
class DefinedGeomTypes:
    GT0 = UNKNOWN = GeometryType('Unknown', 0)
    GT1 = POINT = GeometryType('Point', 1)
    GT2 = LINE = LINESTRING = GeometryType('LineString', 2)
    GT3 = POLYGON = GeometryType('Polygon', 3)
    GT4 = MULTIPOINT = GeometryType('MultiPoint', 4)
    GT5 = MULTILINE = MULTILINESTRING = GeometryType('MultiLineString', 5)
    GT6 = MULTIPOLYGON = GeometryType('MultiPolygon', 6)
    GT7 = GEOMETRYCOLLECTION = GeometryType('GeometryCollection', 7)
    GT8 = CIRCULARSTRING = GeometryType('CircularString', 8)
    GT9 = COMPOUNDCURVE = GeometryType('CompoundCurve', 9)
    GT10 = CURVEPOLYGON = GeometryType('CurvePolygon', 10)
    GT11 = MULTICURVE = GeometryType('MultiCurve', 11)
    GT12 = MULTISURFACE = GeometryType('MultiSurface', 12)
    GT13 = CURVE = GeometryType('Curve', 13)
    GT14 = SURFACE = GeometryType('Surface', 14)
    GT15 = POLYHEDRALSURFACE = GeometryType('PolyhedralSurface', 15)
    GT16 = TIN = GeometryType('TIN', 16)
    GT17 = TRIANGLE = GeometryType('Triangle', 17)

    NONE = GeometryType('None', 100)

    UNKNOWN3D = GeometryType('3DUnknown', -2147483648)
    POINT3D = GeometryType('3DPoint', -2147483647)
    LINESTRING3D = LINE3D = GeometryType('3DLineString', -2147483646)
    POLYGON3D = GeometryType('3DPolygon', -2147483645)
    MULTIPOINT3D = GeometryType('3DMultiPoint', -2147483644)
    MULTILINESTRING3D = MULTILINE3D = GeometryType('3DMultiLineString', -2147483643)
    MULTIPOLYGON3D = GeometryType('3DMultiPolygon', -2147483642)
    GEOMETRYCOLLECTION3D = GeometryType('3DGeometryCollection', -2147483641)
    CIRCULARSTRING3D = GeometryType('3DCircularString', 1008)
    COMPOUNDCURVE3D = GeometryType('3DCompoundCurve', 1009)
    CURVEPOLYGON3D = GeometryType('3DCurvePolygon', 1010)
    MULTICURVE3D = GeometryType('3DMultiCurve', 1011)
    MULTISURFACE3D = GeometryType('3DMultiSurface', 1012)
    CURVE3D = GeometryType('3DCurve', 1013)
    SURFACE3D = GeometryType('3DSurface', 1014)
    POLYHEDRALSURFACE3D = GeometryType('3DPolyhedralSurface', 1015)
    TIN3D = GeometryType('3DTIN', 1016)
    TRIANGLE3D = GeometryType('3DTriangle', 1017)

    MEASUREDUNKNOWN = GeometryType('MeasuredUnknown', 2000)
    MEASUREDPOINT = GeometryType('MeasuredPoint', 2001)
    MEASUREDLINESTRING = MEASUREDLINE = GeometryType('MeasuredLineString', 2002)
    MEASUREDPOLYGON = GeometryType('MeasuredPolygon', 2003)
    MEASUREDMULTIPOINT = GeometryType('MeasuredMultiPoint', 2004)
    MEASUREDMULTILINESTRING = MEASUREDMULTILINE = GeometryType('MeasuredMultiLineString', 2005)
    MEASUREDMULTIPOLYGON = GeometryType('MeasuredMultiPolygon', 2006)
    MEASUREDGEOMETRYCOLLECTION = GeometryType('MeasuredGeometryCollection', 2007)
    MEASUREDCIRCULARSTRING = GeometryType('MeasuredCircularString', 2008)
    MEASUREDCOMPOUNDCURVE = GeometryType('MeasuredCompoundCurve', 2009)
    MEASUREDCURVEPOLYGON = GeometryType('MeasuredCurvePolygon', 2010)
    MEASUREDMULTICURVE = GeometryType('MeasuredMultiCurve', 2011)
    MEASUREDMULTISURFACE = GeometryType('MeasuredMultiSurface', 2012)
    MEASUREDCURVE = GeometryType('MeasuredCurve', 2013)
    MEASUREDSURFACE = GeometryType('MeasuredSurface', 2014)
    MEASUREDPOLYHEDRALSURFACE = GeometryType('MeasuredPolyhedralSurface', 2015)
    MEASUREDTIN = GeometryType('MeasuredTIN', 2016)
    MEASUREDTRIANGLE = GeometryType('MeasuredTriangle', 2017)

    MEASUREDUNKNOWN3D = GeometryType('3DMeasuredUnknown', 3000)
    MEASUREDPOINT3D = GeometryType('3DMeasuredPoint', 3001)
    MEASUREDLINESTRING3D = GeometryType('3DMeasuredLineString', 3002)
    MEASUREDPOLYGON3D = GeometryType('3DMeasuredPolygon', 3003)
    MEASUREDMULTIPOINT3D = GeometryType('3DMeasuredMultiPoint', 3004)
    MEASUREDMULTILINESTRING3D = MEASUREDMULTILINE3D = GeometryType('3DMeasuredMultiLineString', 3005)
    MEASUREDMULTIPOLYGON3D = GeometryType('3DMeasuredMultiPolygon', 3006)
    MEASUREDGEOMETRYCOLLECTION3D = GeometryType('3DMeasuredGeometryCollection', 3007)
    MEASUREDCIRCULARSTRING3D = GeometryType('3DMeasuredCircularString', 3008)
    MEASUREDCOMPOUNDCURVE3D = GeometryType('3DMeasuredCompoundCurve', 3009)
    MEASUREDCURVEPOLYGON3D = GeometryType('3DMeasuredCurvePolygon', 3010)
    MEASUREDMULTICURVE3D = GeometryType('3DMeasuredMultiCurve', 3011)
    MEASUREDMULTISURFACE3D = GeometryType('3DMeasuredMultiSurface', 3012)
    MEASUREDCURVE3D = GeometryType('3DMeasuredCurve', 3013)
    MEASUREDSURFACE3D = GeometryType('3DMeasuredSurface', 3014)
    MEASUREDPOLYHEDRALSURFACE3D = GeometryType('3DMeasuredPolyhedralSurface', 3015)
    MEASUREDTIN3D = GeometryType('3DMeasuredTIN', 3016)
    MEASUREDTRIANGLE3D = GeometryType('3DMeasuredTriangle', 3017)

_GEOM_TYPES = {getattr(DefinedGeomTypes, _n).code: getattr(DefinedGeomTypes, _n) 
               for _n in dir(DefinedGeomTypes) if not _n.startswith('_')}

def get_gtype(name_or_code):
    ''' 获取  gma/ogr 几何体类型'''

    name_or_code = 'None' if name_or_code is None else name_or_code

    if isinstance(name_or_code, int):
        gtype = _GEOM_TYPES.get(name_or_code)
        if gtype:
            return gtype

    elif isinstance(name_or_code, str):        
        gtype_name = name_or_code.upper()

        if gtype_name.startswith('WKB'):
            gtype_name = gtype_name[3:]

        elif gtype_name.startswith('3D'):
            gtype_name = gtype_name[2:] + '3D'

        gtype = getattr(DefinedGeomTypes, gtype_name, None)
        if gtype:
            return gtype
        
    elif isinstance(name_or_code, GeometryType):
        return name_or_code
        
    raise error.GMAError(f'Undefined geometry type: "{name_or_code}".')

###↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑↑几何体

def get_numpy_dtype_range(np_dtype):
    '''根据 数据类型生成 imshow 中 vmin、vmax 范围！'''
    kind = np_dtype.kind
    if kind in ['i', 'u']:
        iinfo = np.iinfo(np_dtype)
        vmin = iinfo.min
        vmax = iinfo.max
    elif kind in ['f', 'c']:
        finfo = np.finfo(np_dtype)
        vmin = finfo.min
        vmax = finfo.max
    else:
        vmin = -np.inf
        vmax = np.inf

    return vmin, vmax

