# -*- coding: utf-8 -*-

from .algos.dataio import create as _GCT

from .algos.dataio.open import Open, ReadVector, ReadRaster

def CreateLayer(*GMAFeature, Projection = 'WGS84', GeomType = 'Polygon', **kwargs):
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

    Layer = _GCT.CreateLayer(*GMAFeature, Name = None, Projection = Projection, 
                             GeomType = GeomType, **kwargs)
    
    return Layer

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
                                             x01@`p\x00\x00\x00\x00\x00@D\x19\x99\x99...")
                                             
    **Optional
    ----------
    GeomType = str. Default 'Polygon'.
        Only for list of geometry points! Can be 'Point', 'MultiPoint', 'Line', 'MultiLine', 'MultiPolygon' or 'Polygon'.
    
    Projection = str or int. Default 'WGS84'.
        The output coordinate system. Can be EPSG, WKT, Proj4, and other types of coordinate
        characters.
        
    Type: Feature.
    '''

    return _GCT.CreateFeature(GeomStrOrPoints, GeomType = GeomType, Projection = Projection)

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
    
    return _GCT.CreateLayerFromDataFrame(DataFrame, Projection, KeepWKT)

def CreateGeoDataBase(DBPath, Format = 'GPKG'):
    '''
    Create a layer from Features.

    Parameters
    ----------
    DBPath: str.
        The GeoDataBase path.
        
    **Optional
    ----------
    Format = str. Default 'GPKG'.
        Output file format. Supported formats include:
        
        'LIBKML', 'SQLite', 'ODS', 'GPKG', 'OpenFileGDB'
 
    Returns
    ----------
    Type: GeoDataBase.        
    '''

    Layer = _GCT.CreateGeoDataBase(DBPath, Format = Format)
    
    return Layer    

def ReadArrayAsDataSet(Array, Projection = None, GeoTransform = None, DataType = None, NoData = None,
                       ComputeStatistics = True, Metadata = {}, **kwargs):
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
        
    GeoTransform = tuple. Default None.
        Affine transformation of the output raster. The affine transformation is not 
        specified by default (None).        
          
    DataType = str or None. Default None.
        A code or string tag for the output raster data type. The default (None) is determined 
        according to the data type of the written array. For other types, see rasp.ChangeDataType.

    NoData = float. Default None.
        Invalid value for output raster. The default is not specified (None).
        
    ComputeStatistics = bool. Default True.
        Whether to calculate statistics.
        
    Metadata = dict. Default {}.
        Metadata to be added.      

    Returns
    ----------
    Type: DataSet.
    
    '''

    DataSet = _GCT.CreateDataSet(Array, Output = None, Projection = Projection, 
                                 GeoTransform = GeoTransform, DataType = DataType, 
                                 NoData = NoData, Format = None, ComputeStatistics = ComputeStatistics, 
                                 Metadata = Metadata, **kwargs)
  
    return DataSet

def SaveArrayAsRaster(Array, Output, Projection = None, GeoTransform = None, DataType = None, NoData = None, 
                      Format = 'GTiff', ComputeStatistics = False, Metadata = {}, **kwargs):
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
        
    GeoTransform = tuple. Default None.
        Affine transformation of the output raster. The affine transformation is not 
        specified by default (None).        
          
    DataType = str or None. Default None.
        A code or string tag for the output raster data type. The default (None) is determined 
        according to the data type of the written array. For other types, see rasp.ChangeDataType.

    NoData = float. Default None.
        Invalid value for output raster. The default is not specified (None).
        
    Format = str. Default 'GTiff'.
        Output file format. For other formats, see rasp.ToOtherFormat.
        
    ComputeStatistics = bool. Default False.
        Whether to calculate statistics.
        
    Metadata = dict. Default {}.
        Metadata to be added.
    
    '''
    
    _GCT.CreateDataSet(Array, Output = Output, Projection = Projection, GeoTransform = GeoTransform,
                       DataType = DataType, NoData = NoData, Format = Format,
                       ComputeStatistics = ComputeStatistics, 
                       Metadata = Metadata, **kwargs)
    
