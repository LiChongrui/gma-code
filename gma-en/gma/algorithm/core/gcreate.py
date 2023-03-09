# -*- coding: utf-8 -*-


from .dataio import *
from ..spmis.poly import *
from .spat import SpatialReference
from .dtype import *

def CreateFeature(Points, Type = 'Polygon', Projection = 'WGS84'):
    '''创建多边形'''
    
    Spat = SpatialReference(Projection)
    Proj = Spat.Export()
    
    FeatureDefn = ogr.FeatureDefn()
    FeatureDefn.SetGeomType(ogr.wkbPolygon)
    
    FT = ogr.Feature(FeatureDefn)
    
    JSONP = {"type":Type, "coordinates": Points}
    JSONP['crs']  = {'type':'name', "properties":{ "name": Projection} }   
    GEOM = ogr.CreateGeometryFromJson(str(JSONP))
    if GEOM is None:
        
        for i in range(3):
            Points = [Points]
            JSONP["coordinates"] = Points
            GEOM = ogr.CreateGeometryFromJson(str(JSONP))
            
            if GEOM is not None:
                break
        if GEOM is None:
            raise RuntimeError('Unable to create input points as Feature!')   

    FT.SetGeometry(GEOM)   
    NewF = Feature(FT)
    
    return NewF


def CreateLayer(Name = '',  Projection = 'WGS84'):
    
    # 初始化坐标系
    InSpat = SpatialReference(Projection)._Spat
    
    # 创建图层
    Driver = ogr.GetDriverByName('GPKG')
    DS = Driver.CreateDataSource('')
    LY = DS.CreateLayer(str(Name), srs = InSpat, geom_type = ogr.wkbUnknown)
    
    return Layer(LY)

def CreateDataSet(Bands, Rows, Columns, DataType = 'Float32', Transform = None, Projection = None):
    '''创建栅格数据集'''
    # 初始化坐标系
    InSpat = SpatialReference(Projection)._Spat
    DTCode = GMADTToGDALCode(DataType)
    
    # 创建图层
    Driver = gdal.GetDriverByName('MEM')

    GDALDataset = Driver.Create("", Columns, Rows, Bands, DTCode)

    if Projection is not None:
        Projection = SpatialReference(Projection).Export()
        GDALDataset.SetProjection(Projection)
    if Transform is not None:
        GDALDataset.SetGeoTransform(Transform)
    
    return DataSet(GDALDataset)
      
