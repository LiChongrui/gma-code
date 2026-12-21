# -*- coding: utf-8 -*-
'''
Typed constants of field, geometry, raster data types and resample methods. Every name
is a constant object rather than a plain int, so it keeps its own name and code and can
be passed to gma functions directly.

Naming rule: <prefix><type name> ---------- FiDT_ Field data type FieldDataType(name,
code, default) GeDT_ Geometry type GeometryType(name, code) RaDT_ Raster data type
RasterDataType(name, code, default) RspM_ Resample method GMADataType(name, code)

The prefixed names are the ones to use. The bare names they point to, such as
`FiDT_String` -> `OBJECT` or `GeDT_LineString` -> `LINE`, are the older GDAL spellings
kept for existing code; they are not aliases of the same kind of thing.

Examples
--------
>>> from gma import const
>>> const.RaDT_Float32.name, const.RaDT_Float32.code
('Float32', 6)
>>> const.GeDT_3DPoint.dim, const.GeDT_3DPoint.level
('XYZ', 1)
>>> const.FiDT_String.is_str()
True
'''

from ._algos.core import dtypes as _gdt

FiDT_Binary = _gdt.DefinedFieldDataTypes.BINARY
FiDT_RealList = _gdt.DefinedFieldDataTypes.CATEGORY
FiDT_Date = _gdt.DefinedFieldDataTypes.DATE
FiDT_DateTime = _gdt.DefinedFieldDataTypes.DATETIME
FiDT_Real = _gdt.DefinedFieldDataTypes.FLOAT16
FiDT_Integer = _gdt.DefinedFieldDataTypes.INT32
FiDT_Integer64 = _gdt.DefinedFieldDataTypes.INT64
FiDT_Integer64List = _gdt.DefinedFieldDataTypes.INT64LIST
FiDT_IntegerList = _gdt.DefinedFieldDataTypes.INTEGERLIST
FiDT_String = _gdt.DefinedFieldDataTypes.OBJECT
FiDT_StringList = _gdt.DefinedFieldDataTypes.STRINGLIST
FiDT_Time = _gdt.DefinedFieldDataTypes.TIME

GeDT_CircularString = _gdt.DefinedGeomTypes.CIRCULARSTRING
GeDT_3DCircularString = _gdt.DefinedGeomTypes.CIRCULARSTRING3D
GeDT_CompoundCurve = _gdt.DefinedGeomTypes.COMPOUNDCURVE
GeDT_3DCompoundCurve = _gdt.DefinedGeomTypes.COMPOUNDCURVE3D
GeDT_Curve = _gdt.DefinedGeomTypes.CURVE
GeDT_3DCurve = _gdt.DefinedGeomTypes.CURVE3D
GeDT_CurvePolygon = _gdt.DefinedGeomTypes.CURVEPOLYGON
GeDT_3DCurvePolygon = _gdt.DefinedGeomTypes.CURVEPOLYGON3D
GeDT_GeometryCollection = _gdt.DefinedGeomTypes.GEOMETRYCOLLECTION
GeDT_3DGeometryCollection = _gdt.DefinedGeomTypes.GEOMETRYCOLLECTION3D
GeDT_LineString = _gdt.DefinedGeomTypes.LINE
GeDT_3DLineString = _gdt.DefinedGeomTypes.LINE3D
GeDT_MeasuredCircularString = _gdt.DefinedGeomTypes.MEASUREDCIRCULARSTRING
GeDT_3DMeasuredCircularString = _gdt.DefinedGeomTypes.MEASUREDCIRCULARSTRING3D
GeDT_MeasuredCompoundCurve = _gdt.DefinedGeomTypes.MEASUREDCOMPOUNDCURVE
GeDT_3DMeasuredCompoundCurve = _gdt.DefinedGeomTypes.MEASUREDCOMPOUNDCURVE3D
GeDT_MeasuredCurve = _gdt.DefinedGeomTypes.MEASUREDCURVE
GeDT_3DMeasuredCurve = _gdt.DefinedGeomTypes.MEASUREDCURVE3D
GeDT_MeasuredCurvePolygon = _gdt.DefinedGeomTypes.MEASUREDCURVEPOLYGON
GeDT_3DMeasuredCurvePolygon = _gdt.DefinedGeomTypes.MEASUREDCURVEPOLYGON3D
GeDT_MeasuredGeometryCollection = _gdt.DefinedGeomTypes.MEASUREDGEOMETRYCOLLECTION
GeDT_3DMeasuredGeometryCollection = _gdt.DefinedGeomTypes.MEASUREDGEOMETRYCOLLECTION3D
GeDT_MeasuredLineString = _gdt.DefinedGeomTypes.MEASUREDLINE
GeDT_3DMeasuredLineString = _gdt.DefinedGeomTypes.MEASUREDLINESTRING3D
GeDT_MeasuredMultiCurve = _gdt.DefinedGeomTypes.MEASUREDMULTICURVE
GeDT_3DMeasuredMultiCurve = _gdt.DefinedGeomTypes.MEASUREDMULTICURVE3D
GeDT_MeasuredMultiLineString = _gdt.DefinedGeomTypes.MEASUREDMULTILINE
GeDT_3DMeasuredMultiLineString = _gdt.DefinedGeomTypes.MEASUREDMULTILINE3D
GeDT_MeasuredMultiPoint = _gdt.DefinedGeomTypes.MEASUREDMULTIPOINT
GeDT_3DMeasuredMultiPoint = _gdt.DefinedGeomTypes.MEASUREDMULTIPOINT3D
GeDT_MeasuredMultiPolygon = _gdt.DefinedGeomTypes.MEASUREDMULTIPOLYGON
GeDT_3DMeasuredMultiPolygon = _gdt.DefinedGeomTypes.MEASUREDMULTIPOLYGON3D
GeDT_MeasuredMultiSurface = _gdt.DefinedGeomTypes.MEASUREDMULTISURFACE
GeDT_3DMeasuredMultiSurface = _gdt.DefinedGeomTypes.MEASUREDMULTISURFACE3D
GeDT_MeasuredPoint = _gdt.DefinedGeomTypes.MEASUREDPOINT
GeDT_3DMeasuredPoint = _gdt.DefinedGeomTypes.MEASUREDPOINT3D
GeDT_MeasuredPolygon = _gdt.DefinedGeomTypes.MEASUREDPOLYGON
GeDT_3DMeasuredPolygon = _gdt.DefinedGeomTypes.MEASUREDPOLYGON3D
GeDT_MeasuredPolyhedralSurface = _gdt.DefinedGeomTypes.MEASUREDPOLYHEDRALSURFACE
GeDT_3DMeasuredPolyhedralSurface = _gdt.DefinedGeomTypes.MEASUREDPOLYHEDRALSURFACE3D
GeDT_MeasuredSurface = _gdt.DefinedGeomTypes.MEASUREDSURFACE
GeDT_3DMeasuredSurface = _gdt.DefinedGeomTypes.MEASUREDSURFACE3D
GeDT_MeasuredTIN = _gdt.DefinedGeomTypes.MEASUREDTIN
GeDT_3DMeasuredTIN = _gdt.DefinedGeomTypes.MEASUREDTIN3D
GeDT_MeasuredTriangle = _gdt.DefinedGeomTypes.MEASUREDTRIANGLE
GeDT_3DMeasuredTriangle = _gdt.DefinedGeomTypes.MEASUREDTRIANGLE3D
GeDT_MultiCurve = _gdt.DefinedGeomTypes.MULTICURVE
GeDT_3DMultiCurve = _gdt.DefinedGeomTypes.MULTICURVE3D
GeDT_MultiLineString = _gdt.DefinedGeomTypes.MULTILINE
GeDT_3DMultiLineString = _gdt.DefinedGeomTypes.MULTILINE3D
GeDT_MultiPoint = _gdt.DefinedGeomTypes.MULTIPOINT
GeDT_3DMultiPoint = _gdt.DefinedGeomTypes.MULTIPOINT3D
GeDT_MultiPolygon = _gdt.DefinedGeomTypes.MULTIPOLYGON
GeDT_3DMultiPolygon = _gdt.DefinedGeomTypes.MULTIPOLYGON3D
GeDT_MultiSurface = _gdt.DefinedGeomTypes.MULTISURFACE
GeDT_3DMultiSurface = _gdt.DefinedGeomTypes.MULTISURFACE3D
GeDT_None = _gdt.DefinedGeomTypes.NONE
GeDT_Point = _gdt.DefinedGeomTypes.POINT
GeDT_3DPoint = _gdt.DefinedGeomTypes.POINT3D
GeDT_Polygon = _gdt.DefinedGeomTypes.POLYGON
GeDT_3DPolygon = _gdt.DefinedGeomTypes.POLYGON3D
GeDT_PolyhedralSurface = _gdt.DefinedGeomTypes.POLYHEDRALSURFACE
GeDT_3DPolyhedralSurface = _gdt.DefinedGeomTypes.POLYHEDRALSURFACE3D
GeDT_Surface = _gdt.DefinedGeomTypes.SURFACE
GeDT_3DSurface = _gdt.DefinedGeomTypes.SURFACE3D
GeDT_TIN = _gdt.DefinedGeomTypes.TIN
GeDT_3DTIN = _gdt.DefinedGeomTypes.TIN3D
GeDT_Triangle = _gdt.DefinedGeomTypes.TRIANGLE
GeDT_3DTriangle = _gdt.DefinedGeomTypes.TRIANGLE3D
GeDT_Unknown = _gdt.DefinedGeomTypes.UNKNOWN

RaDT_Byte = _gdt.DefinedRaterDataTypes.BOOL
RaDT_CFloat32 = _gdt.DefinedRaterDataTypes.CFLOAT32
RaDT_CFloat64 = _gdt.DefinedRaterDataTypes.CFLOAT64
RaDT_CInt16 = _gdt.DefinedRaterDataTypes.CINT16
RaDT_CInt32 = _gdt.DefinedRaterDataTypes.CINT32
RaDT_Float32 = _gdt.DefinedRaterDataTypes.FLOAT16
RaDT_Float64 = _gdt.DefinedRaterDataTypes.FLOAT64
RaDT_Int16 = _gdt.DefinedRaterDataTypes.INT16
RaDT_Int32 = _gdt.DefinedRaterDataTypes.INT32
RaDT_Int64 = _gdt.DefinedRaterDataTypes.INT64
RaDT_Int8 = _gdt.DefinedRaterDataTypes.INT8
RaDT_UInt16 = _gdt.DefinedRaterDataTypes.UINT16
RaDT_UInt32 = _gdt.DefinedRaterDataTypes.UINT32
RaDT_UInt64 = _gdt.DefinedRaterDataTypes.UINT64
RaDT_Unknown = _gdt.DefinedRaterDataTypes.UNKNOWN

RspM_Nearest = _gdt.ResampleMethod.NEAREST
RspM_Bilinear = _gdt.ResampleMethod.BILINEAR
RspM_Cubic = _gdt.ResampleMethod.CUBIC
RspM_CubicSpline = _gdt.ResampleMethod.CUBICSPLINE
RspM_Lanczos = _gdt.ResampleMethod.LANCZOS
RspM_Average = _gdt.ResampleMethod.AVERAGE
RspM_RMS = _gdt.ResampleMethod.RMS
RspM_Mode = _gdt.ResampleMethod.MODE
RspM_Gauss = _gdt.ResampleMethod.GAUSS

RspM_Max = _gdt.ResampleMethod.MAX
RspM_Min = _gdt.ResampleMethod.MIN
RspM_Median = _gdt.ResampleMethod.MEDIAN
RspM_Q1 = _gdt.ResampleMethod.Q1
RspM_Q3 = _gdt.ResampleMethod.Q3
RspM_Sum = _gdt.ResampleMethod.SUM


