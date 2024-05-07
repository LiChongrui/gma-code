# -*- coding: utf-8 -*-
try:
    from .extlib import _gdal, _gdal_array, _ogr, _osr
except:
    try:
        from osgeo import _gdal, _gdal_array, _ogr, _osr
    except:
        raise ImportError('Failed to load gdal kernel!') from None
    
from ..core import env, check, arrpro
from ..format import get
from ..core.tools import const
from ..core.iplib import (os, np, json, io, cached_property, os, 
                          Iterable, pd, lru_cache)

TermProgress_nocb = _gdal.TermProgress_nocb
DatasetIONumPy = _gdal_array.DatasetIONumPy
BandRasterIONumPy = _gdal_array.BandRasterIONumPy
OpenEx = _gdal.OpenEx

_ogr._UseExceptions()
_gdal._UseExceptions()
_osr._UseExceptions()

_gdal.SetConfigOption('GTIFF_VIRTUAL_MEM_IO', 'IF_ENOUGH_RAM')
_gdal.SetConfigOption('OGR_ENABLE_PARTIAL_REPROJECTION', 'TRUE')
_gdal.PushErrorHandler('CPLQuietErrorHandler')

class BaseDataSet: 
    '''Base DataSet.'''
    def __init__(self, *args, **kwargs):
        raise AttributeError("No constructor defined!")
        
    __swig_destroy__ = _gdal.delete_Dataset
    
class BaseSpatialReference: 
    '''Base Spatial Reference.'''
    def __init__(self, *args, **kwargs):
        this = _osr.new_SpatialReference(*args, **kwargs)
        _osr.SpatialReference_swiginit(self, this)
        
    __swig_destroy__ = _osr.delete_SpatialReference
    
class BaseLayer: 
    '''Base Layer.'''
    def __init__(self, *args, **kwargs):
        raise AttributeError("No constructor defined!")

class BaseFeature: 
    '''Base Feature.'''
    def __init__(self, *args, **kwargs):
        '''FeatureDefn'''
        _ogr.Feature_swiginit(self, _ogr.new_Feature(*args, **kwargs))
        
    __swig_destroy__ = _ogr.delete_Feature
    
class BaseGeometry:
    '''Base Geometry.'''
    def __init__(self, *args, **kwargs):
        '''type=wkbUnknown, wkt=None, wkb=0, gml=None'''
        _ogr.Geometry_swiginit(self, _ogr.new_Geometry(*args, **kwargs))
        
    def Intersection(self, *args):
        return _ogr.Geometry_Intersection(self, *args)
    
    def GetArea(self, *args):
        return _ogr.Geometry_GetArea(self, *args)

    def GetLength(self, *args):
        return _ogr.Geometry_GetLength(self, *args)
    
    def GetPoints(self, *args):
        return _ogr.Geometry_GetPoints(self, *args)

    def GetGeometryRef(self, *args):
        return _ogr.Geometry_GetGeometryRef(self, *args)
    
    def Centroid(self, *args):
        return _ogr.Geometry_Centroid(self, *args)
    
    def PointOnSurface(self, *args):
        return _ogr.Geometry_PointOnSurface(self, *args)

    def AddPoint(self, *args, **kwargs):
        return _ogr.Geometry_AddPoint(self, *args, **kwargs)
    
    def CloseRings(self, *args):
        return _ogr.Geometry_CloseRings(self, *args)
    
    def AddGeometry(self, *args):
        return _ogr.Geometry_AddGeometry(self, *args)
    
    def GetSpatialReference(self):
        return _ogr.Geometry_GetSpatialReference(self)
        
    __swig_destroy__ = _ogr.delete_Geometry
    
class BaseDriver:
    '''Base Driver.'''
    def __init__(self, *args, **kwargs):
        raise AttributeError("No constructor defined")
        
class BaseDataSource:
    '''Base DataSource.'''
    def __init__(self, *args, **kwargs):
        raise AttributeError("No constructor defined")

    __swig_destroy__ = _ogr.delete_DataSource
    
class BaseFeatureDefn:
    '''Base Feature Defn.'''
    def __init__(self, *args, **kwargs):
        '''name_null_ok=None'''
        _ogr.FeatureDefn_swiginit(self, _ogr.new_FeatureDefn(*args, **kwargs))

    __swig_destroy__ = _ogr.delete_FeatureDefn    
    
class BaseInfoOptions:
    '''Base Info.'''
    def __init__(self, *args):
        '''char ** options'''
        _gdal.GDALInfoOptions_swiginit(self, _gdal.new_GDALInfoOptions(*args))
        
    __swig_destroy__ = _gdal.delete_GDALInfoOptions
    
class BaseAreaOfUse:
    '''Base AreaOfUse.'''
    def __init__(self, *args):
        '''west_lon_degree,south_lat_degree, east_lon_degree,north_lat_degree, name'''
        _osr.AreaOfUse_swiginit(self, _osr.new_AreaOfUse(*args))
        
    __swig_destroy__ = _osr.delete_AreaOfUse
    
class BaseFieldDefn:
    '''Base Field Defn.'''

    def __init__(self, *args, **kwargs):
        '''name_null_ok="unnamed", field_type=OFTString'''
        _ogr.FieldDefn_swiginit(self, _ogr.new_FieldDefn(*args, **kwargs))
        
    __swig_destroy__ = _ogr.delete_FieldDefn
    
class BaseCoordinateTransformation(object):
    '''Base Coordinate Transformation.'''

    def __init__(self, *args):
        """SpatialReference src, SpatialReference dst, 
        CoordinateTransformationOptions options
        """
        _osr.CoordinateTransformation_swiginit(self, _osr.new_CoordinateTransformation(*args))
    __swig_destroy__ = _osr.delete_CoordinateTransformation
    
    def TransformPoints(self, *args):
        return _osr.CoordinateTransformation_TransformPoints(self, *args)
    
class BaseColorTable:
    r"""Base Color Table."""

    def __init__(self, *args, **kwargs):
        r"""GDALPaletteInterp palette=GPI_RGB"""
        _gdal.ColorTable_swiginit(self, _gdal.new_ColorTable(*args, **kwargs))
    __swig_destroy__ = _gdal.delete_ColorTable

    def GetCount(self, *args):
        return _gdal.ColorTable_GetCount(self, *args)

    def GetColorEntry(self, *args):
        return _gdal.ColorTable_GetColorEntry(self, *args)

    def SetColorEntry(self, *args):
        return _gdal.ColorTable_SetColorEntry(self, *args)

    def CreateColorRamp(self, *args):
        return _gdal.ColorTable_CreateColorRamp(self, *args)


## 注册 GDAL 功能
#### gdal
_gdal.Dataset_swigregister(BaseDataSet)
_gdal.Driver_swigregister(BaseDriver)
_gdal.GDALInfoOptions_swigregister(BaseInfoOptions)
_gdal.ColorTable_swigregister(BaseColorTable)

#### osr
_osr.SpatialReference_swigregister(BaseSpatialReference)
_osr.AreaOfUse_swigregister(BaseAreaOfUse)
_osr.CoordinateTransformation_swigregister(BaseCoordinateTransformation)

#### ogr
_ogr.Layer_swigregister(BaseLayer)
_ogr.Feature_swigregister(BaseFeature)
_ogr.Geometry_swigregister(BaseGeometry)
_ogr.Driver_swigregister(BaseDriver)
_ogr.DataSource_swigregister(BaseDataSource)
_ogr.FeatureDefn_swigregister(BaseFeatureDefn)
_ogr.FieldDefn_swigregister(BaseFieldDefn)
