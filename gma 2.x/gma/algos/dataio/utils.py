# -*- coding: utf-8 -*-

from ..spat.spatref import SpatialReference
from ..core.iplib import ogr, gdal, np
from ..core import dtype

# 回调数据和回调函数
CallBack = gdal.TermProgress_nocb
CallBackData = None

def CreateFieldDefn(FieldsDefn = {}):
    '''生成 OGR FieldDefn！'''
    if isinstance(FieldsDefn, dict) is False:
        FieldsDefn = {}    

    OGRFieldsDefn = []
    
    for Name, Defn in FieldsDefn.items():
        if isinstance(Defn, dict) is False:
            continue

        if 'Data Type Code' in Defn:
            try:
                FDefn = ogr.FieldDefn(Name, Defn['Data Type Code'])
            except:
                continue  
        if 'Precision' in Defn:
            try:
                FDefn.SetPrecision(Defn['Precision'])
            except:
                pass    
            
        if 'Width' in Defn:
            try:
                FDefn.SetWidth(Defn['Width'])
            except:
                pass   
        OGRFieldsDefn.append(FDefn)
  
    return OGRFieldsDefn

def CreateOGRFeature(Points, Type = 'Polygon', Projection = 'WGS84', FieldsDefn = {}):
    '''创建 OGR Feature!'''
    if isinstance(Points, np.ndarray):
        Points = np.array(Points).tolist()

    OGRFieldsDefn = CreateFieldDefn(FieldsDefn)
    
    FeatureDefn = ogr.FeatureDefn()
    for OGRFD in OGRFieldsDefn:
        FeatureDefn.AddFieldDefn(OGRFD)
    
    
    TypeCode = dtype.GMAToOGRCode(Type)
    Type = dtype.GMAToOGRDT(Type)
    
    FeatureDefn.SetGeomType(TypeCode)

    FT = ogr.Feature(FeatureDefn)
    
    Spat = SpatialReference(Projection)
    Proj = Spat.Export()
    
    JSONP = {"type":Type, "coordinates": Points}
    JSONP['crs'] = {'type':'name', "properties":{ "name": Proj} }   
    GEOM = ogr.CreateGeometryFromJson(str(JSONP))

    def CGEOM(Points):

        for i in range(3):
            Points = [Points]
            JSONP["coordinates"] = Points
            GEOM = ogr.CreateGeometryFromJson(str(JSONP))
            
            if GEOM is None:
                continue
            elif GEOM.IsEmpty() is False:
                break

        if GEOM is None:
            raise RuntimeError('Unable to create input points as Feature!')    
        elif GEOM.IsEmpty():   
            raise RuntimeError('Unable to create input points as Feature!')  

        return GEOM
    
    if GEOM is None:
        GEOM = CGEOM(Points)
    elif GEOM.IsEmpty():
        GEOM = CGEOM(Points)

    FT.SetGeometry(GEOM)   
    
    return FT

def GMAFeatureToOGR(GMAFeature):
    '''GMAFeature 转到 ogr Feature!'''
    FieldsInfo = GMAFeature.FieldsInfo
    
    DefnInfo = FieldsInfo[['Field Name', 'Data Type Code', 'Precision', 'Width']]
    DefnInfo = DefnInfo.set_index('Field Name').T.to_dict()
    
    OGRFeature = CreateOGRFeature(GMAFeature.GeomPoints, 
                                  GMAFeature.GeomType,
                                  GMAFeature.Projection,
                                  DefnInfo)
    Fields = GMAFeature.Fields
    for k, v in Fields.items():
        OGRFeature.SetField(k, v)
        
    return OGRFeature
