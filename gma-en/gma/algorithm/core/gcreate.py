# -*- coding: utf-8 -*-


from .dataio import *
from ..spmis.poly import *

def CreateFeature(Points, Type = 'Polygon'):
    '''创建多边形'''
    FU = ogr.Feature(ogr.FeatureDefn())
    if Type == 'Polygon':
        GEOM = CreatePolygon(Points)
    elif Type == 'Line':
        GEOM = CreateLine(Points)
    else:
        GEOM = CreatePoint(Points)

    FU.SetGeometry(GEOM)   
    
    return Feature(FU)

def CreateLayer(Name = '',  Projection = 'WGS84'):
    
    # 初始化坐标系
    InWKT = osr.GetUserInputAsWKT(Projection)

    if InWKT in [5, 6]:
        raise ValueError(f'Unsupported coordinate system: {Projection}!')
    
    InSpat = osr.SpatialReference(InWKT)
    
    # 创建图层
    Driver = ogr.GetDriverByName('Memory')
    DS = Driver.CreateDataSource('')
    LY = DS.CreateLayer(str(Name), srs = InSpat, geom_type = ogr.wkbUnknown)
    
    return Layer(LY)
    

    