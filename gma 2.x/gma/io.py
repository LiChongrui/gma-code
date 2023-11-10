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
        
    FieldsDefn = dict. Default {}.
        Definition of Field Format. The format is: 
            
            {
                Field Name:
                {
                    'Data Type Code': int,
                    'Precision': int, 
                    'Width': int
                    }
                }

    Returns
    ----------
    Type: Feature.
    '''

    return _GCT.CreateFeature(Points, GeomType, Projection, FieldsDefn)

def ReadDataFrameAsLayer(DataFrame, Projection = 'WGS84', KeepWKT = False):
    '''
    Read pandas DataFrame as gma Layer.
    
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
