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

# def CreateOGRFeature(Points, Type = 'Polygon', Projection = 'WGS84', FieldsDefn = {}):
#     '''创建 OGR Feature!'''
#     if isinstance(Points, np.ndarray):
#         Points = np.array(Points).tolist()

#     OGRFieldsDefn = CreateFieldDefn(FieldsDefn)
    
#     FeatureDefn = ogr.FeatureDefn()
#     for OGRFD in OGRFieldsDefn:
#         FeatureDefn.AddFieldDefn(OGRFD)
    
    
#     TypeCode = dtype.GMAToOGRCode(Type)
#     Type = dtype.GMAToOGRDT(Type)
    
#     FeatureDefn.SetGeomType(TypeCode)

#     FT = ogr.Feature(FeatureDefn)
    
#     Spat = SpatialReference(Projection)
#     Proj = Spat.Export()
    
#     JSONP = {"type":Type, "coordinates": Points}
#     JSONP['crs'] = {'type':'name', "properties":{ "name": Proj} }   
#     GEOM = ogr.CreateGeometryFromJson(str(JSONP))

#     def CGEOM(Points):

#         for i in range(3):
#             Points = [Points]
#             JSONP["coordinates"] = Points
#             GEOM = ogr.CreateGeometryFromJson(str(JSONP))
            
#             if GEOM is None:
#                 continue
#             elif GEOM.IsEmpty() is False:
#                 break

#         if GEOM is None:
#             raise RuntimeError('Unable to create input points as Feature!')    
#         elif GEOM.IsEmpty():   
#             raise RuntimeError('Unable to create input points as Feature!')  

#         return GEOM
    
#     if GEOM is None:
#         GEOM = CGEOM(Points)
#     elif GEOM.IsEmpty():
#         GEOM = CGEOM(Points)

#     FT.SetGeometry(GEOM)   
    
#     return FT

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

def TryFrom(Geom, Type = 'Json', Proj = 'WGS84'):
    '''尝试不同的方法转 ogr 几何体'''

    if isinstance(Geom, bytearray) is False:
        Geom = f'"""{Geom}"""'

    OGRGeom = eval(f'ogr.CreateGeometryFrom{Type}({Geom})')
    

    Spat = SpatialReference(Proj)._Spat

    if OGRGeom is not None:
        OGRGeom.AssignSpatialReference(Spat)
    else:
        raise RuntimeError('Unable to create input as OGR Geometry!')  
        
    return OGRGeom
    
def CreateOGRGeometry(GeomStr, Proj = 'WGS84'):
    '''创建 ogr 几何体'''

    CType = ['Wkt', 'Json', 'EsriJson', 'GML', 'Wkb']
    OGRGeom = None
    
    for Type in CType:
        try:
            OGRGeom = TryFrom(GeomStr, Type = Type, Proj = Proj)
            break
        except:
            pass

    if OGRGeom is None:  
        raise RuntimeError('Unable to create input as OGR Feature!')  
        
    return OGRGeom

def CreateOGRGeomFromPoints(Points, GeomType = None, Proj = 'WGS84'):
    '''创建 ogr 几何体'''
    
    from ..core.arrpro import ToNumericArray
    # if isinstance(Points, np.ndarray):
    Points = ToNumericArray(Points).tolist()
        
    if GeomType is None:
        GeomType = 'MultiPolygon'
    else:
        GeomType = dtype.GMAToOGRDT(GeomType)

    Spat = SpatialReference(Proj)
    Proj = Spat.Export()
    
    JSONP = {"type":GeomType, "coordinates": Points}
    JSONP['crs'] = {'type':'name', "properties":{ "name": Proj} }

    GEOM = ogr.CreateGeometryFromJson(str(JSONP))

    def CGEOM(Points):

        for i in range(3):
            Points = [Points]
            JSONP["coordinates"] = Points
            GEOM = ogr.CreateGeometryFromJson(str(JSONP))
            
            if GEOM is None:
                continue
            else:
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
    
    return GEOM   

def CreateOGRFeature(GeomStrOrPoints, Proj = 'WGS84', GeomType = None, *args, **kwargs):
    '''创建 ogr Feature'''
    
    if isinstance(GeomStrOrPoints, list) is False:
        Geom = CreateOGRGeometry(GeomStrOrPoints, Proj = Proj)
    
    else:
        Geom = CreateOGRGeomFromPoints(GeomStrOrPoints, 
                                       GeomType = GeomType, Proj = Proj)
    
    OGRFeature = ogr.Feature(ogr.FeatureDefn())
    
    OGRFeature.SetGeometry(Geom)
    
    return OGRFeature
