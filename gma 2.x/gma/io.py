# -*- coding: utf-8 -*-

from .algos.dataio import create as _GCT
from .algos.dataio import save as _SAV

from .algos.dataio.open import Open, ReadVector, ReadRaster

def CreateLayer(*GMAFeature, Projection = 'WGS84', GeomType = 'Polygon'):
    '''
    Create a layer from Features.

    Parameters
    ----------
    *GMAFeature: gma.algorithm.core.dataio.Feature.
        One or more gma vector Feature.
        
    Projection = str or int. Default 'WGS84'.
        The output coordinate system. Can be EPSG, WKT, Proj4, and other types of coordinate
        characters.
        
    GeomType = str. Default 'Polygon'.
        Layer type! Can be 'Point', 'MultiPoint', 'Line', 'MultiLine', 'MultiPolygon' or 'Polygon'.
        
    Returns
    ----------
    Type: Layer.        
    '''

    Layer = _GCT.CreateLayer(*GMAFeature, Name = 'GMALayer',
                             Projection = Projection,
                             GeomType = GeomType)
    
    return Layer
    
def CreateFeatureFromPoints(Points, GeomType = 'Polygon', Projection = 'WGS84', FieldsDefn = {}):
    '''
    Read ponits as gma Feature.
    
    Parameters
    ----------
    Points: list.
        The X (longitude), Y (latitude) coordinates of the point. Must be a list!

        For example： Points = [(130.1, 45.2), (131.5, 40.2)]

    **Optional
    ----------
    GeomType = str. Default 'Polygon'.
        Feature type! Can be 'Point', 'MultiPoint', 'Line', 'MultiLine', 'MultiPolygon' or 'Polygon'.
    
    Projection = str or int. Default 'WGS84'.
        The output coordinate system. Can be EPSG, WKT, Proj4, and other types of coordinate
        characters.
        
    Returns
    ----------
    Type: Feature.
    '''
    
    print("This function will be deprecated in gma 2.0.10, please use CreateFeature instead.")

    return _GCT.CreateFeature(Points, GeomType, Projection)

def CreateFeature(GeomStrOrPoints, GeomType = 'Polygon', Projection = 'WGS84'):
    r'''
    Creating Features from Points or Geometric Strings.
    
    Parameters
    ----------
    GeomStrOrPoints: list or str.
        Geometry text or list of geometry points. For example:
            
            list: GeomStrOrPoints = [[130.1, 45.2], [131.5, 40.2]]
            
            Wkt: GeomStrOrPoints = 'MULTIPOINT ((130.1 45.2),(131.5 40.2))'
            
            Json: GeomStrOrPoints = '{ "type": "MultiPoint", "coordinates": [ [ 130.1, 45.2 ], [ 131.5, 40.2 ] ] }'

            GML: GeomStrOrPoints = """<gml:MultiPoint srsName="EPSG:4326"><gml:pointMember><gml:Point>
                                      <gml:coordinates>130.1,45.2</gml:coordinates></gml:Point>
                                      </gml:pointMember><gml:pointMember><gml:Point>
                                      <gml:coordinates>131.5,40.2</gml:coordinates>
                                      </gml:Point></gml:pointMember></gml:MultiPoint>"""
            
            Wkb: GeomStrOrPoints = bytearray(b"\x00\x00\x00\x00\x04\x00\x00\x00\x02\x00\x00\x00\x00\
                                             x01@`C33333@F\x99\x99\x99\x99\x99\x9a\x00\x00\x00\x00\
                                             x01@`p\x00\x00\x00\x00\x00@D\x19\x99\x99\x99\x99\x9a'
                                             
    **Optional
    ----------
    GeomType = str. Default 'Polygon'.
        Only for list of geometry points! Can be 'Point', 'MultiPoint', 'Line', 'MultiLine', 'MultiPolygon' or 'Polygon'.
    
    Projection = str or int. Default 'WGS84'.
        The output coordinate system. Can be EPSG, WKT, Proj4, and other types of coordinate
        characters.
        
    Type: Feature.
    '''

    return _GCT.CreateFeature(GeomStrOrPoints, GeomType, Projection)

def ReadDataFrameAsLayer(DataFrame, Projection = 'WGS84', KeepWKT = False):
    '''
    Read pandas DataFrame as gma Layer. Where the WKT (geometry string in WKT format)
    column will be parsed as geometry.
    
    Parameters
    ----------
    DataFrame: DataFrame.
        The pandas DataFrame that needs to be read.

    **Optional
    ----------
    Projection = str, int or None. Default None.
        The output coordinate system. Can be EPSG, WKT, Proj4, and other types of coordinate
        characters. The default is no coordinate system!
        
    KeepWKT = bool. Default False.
        Whether to retain the WKT geometry field in the parsed Layer attribute table.     

    Returns
    ----------
    Type: Layer.
    
    '''
    
    return _GCT.ReadDataFrameAsLayer(DataFrame, Projection, KeepWKT)

def CreateGeoDataBase(DBPath, Format = 'GPKG'):
    '''
    Create a layer from Features.

    Parameters
    ----------
    DBPath: str.
        The GeoDataBase path.
        
    **Optional
    ----------
    Format = str or a class of gma VectorFormat. Default 'GPKG'.
        Output file format. Supported formats include:
        
        'NGW', 'S57', 'GPKG', 'KML', 'GML', 'DGN', 'ODS', 'LIBKML', 'PostgreSQL', 
        'PDF', 'SQLite', 'DXF', 'GPX', 'MSSQLSpatial', 'XLSX'
 
    Returns
    ----------
    Type: GeoDataBase.        
    '''

    Layer = _GCT.CreateGeoDataBase(DBPath, Format = Format)
    
    return Layer    

def ReadArrayAsDataSet(Array, Projection = None, Transform = None, DataType = None, NoData = None):
    '''
    Read NumPy array as gma DataSet.
    
    Parameters
    ----------
    Array: array.
        The NumPy array that needs to be read.

    **Optional
    ----------
    Projection = str, int or None. Default None.
        The output coordinate system. Can be EPSG, WKT, Proj4, and other types of coordinate
        characters. The default is no coordinate system!
        
    Transform = tuple. Default None.
        Affine transformation of the output raster. The affine transformation is not 
        specified by default (None).        
          
    DataType = str or None. Default None.
        A code or string tag for the output raster data type. The default (None) is determined 
        according to the data type of the written array. For other types, see rasp.ChangeDataType.

    NoData = float. Default None.
        Invalid value for output raster. The default is not specified (None).
    
    Returns
    ----------
    Type: DataSet.
    
    '''
    
    DataSet = _SAV.SaveArrayAsRaster(Array, '', Projection, Transform, DataType, NoData, 'MEM')
  
    return DataSet

def SaveArrayAsRaster(Array, Output, Projection = None, Transform = None, DataType = None, NoData = None, Format = 'GTiff'):
    '''
    Save NumPy array to a raster file.

    Parameters
    ----------
    Array: array.
        The NumPy array that needs to be written out.

    Output: str.
        The output raster file path.

    **Optional
    ----------
    Projection = str, int or None. Default None.
        The output coordinate system. Can be EPSG, WKT, Proj4, and other types of coordinate
        characters. The default is no coordinate system!
        
    Transform = tuple. Default None.
        Affine transformation of the output raster. The affine transformation is not 
        specified by default (None).        
          
    DataType = str or None. Default None.
        A code or string tag for the output raster data type. The default (None) is determined 
        according to the data type of the written array. For other types, see rasp.ChangeDataType.

    NoData = float. Default None.
        Invalid value for output raster. The default is not specified (None).
        
    Format = str. Default 'GTiff'.
        Output file format. For other formats, see rasp.ToOtherFormat.
    
    '''
    DataSet = _SAV.SaveArrayAsRaster(Array, Output, Projection, Transform, DataType, NoData, Format)
  
    # return DataSet
