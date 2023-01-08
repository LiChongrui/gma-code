# -*- coding: utf-8 -*-


from .dataio import *
from ..spmis.poly import *
from .spat import SpatialReference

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
    Proj = CreateWKTProj(Projection)
    
    InSpat = osr.SpatialReference(Proj)
    
    # 创建图层
    Driver = ogr.GetDriverByName('Memory')
    DS = Driver.CreateDataSource('')
    LY = DS.CreateLayer(str(Name), srs = InSpat, geom_type = ogr.wkbUnknown)
    
    return Layer(LY)
      