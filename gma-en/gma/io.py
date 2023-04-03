# -*- coding: utf-8 -*-

from .algorithm.core.dataio import Open, RasterOpen, VectorOpen

from .algorithm.core import gcreate as _GCT

def CreatMaskDataSetFromFeature(GMAFeature, Resolution = 1):
    '''
    Create a dataset consisting of 0 and 1.

    Parameters
    ----------
    GMAFeature: gma.algorithm.core.dataio.Feature.
        A gma vector feature.
        
    Resolution = float. Default '1'.
        Resolution of the dataset.
        
    Returns
    ----------
    Type: DataSet.        
    '''
    return _GCT.CreatMaskDataSetFromFeature(GMAFeature, Resolution)
    

def ReadPointsAsFeature(Points, Type = 'Polygon', Projection = 'WGS84'):
    '''
    Read ponits as gma Feature.
    
    Parameters
    ----------
    Points: list.
        The X (longitude), Y (latitude) coordinates of the point. Must be a list!

        For example： Points = [(130.1, 45.2), (131.5, 40.2)]

    **Optional
    ----------
    Type = str. Default 'Polygon'.
        Feature type! Can be 'Point', 'MultiPoint', 'Line', 'MultiLine', 'MultiPolygon' or 'Polygon'.
    
    Projection = str or int. Default 'WGS84'.
        The output coordinate system. Can be EPSG, WKT, Proj4, and other types of coordinate
        characters.
    
    Returns
    ----------
    Type: Feature.
    '''

    return _GCT.CreateFeature(Points, Type, Projection)

def ReadArrayAsDataSet(Array, Projection = None, Transform = None, DataType = None, NoData = None):
    '''
    Read NumPy array as gma DataSet.
    
    Parameters
    ----------
    Array: array.
        The NumPy array that needs to be read.

    **Optional
    ----------
    Projection = str or int. Default 'WGS84'.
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
    CreateRA = _GCT.CreateDataSet('MEM', '')
    
    DataSet = CreateRA.Create(Array, DataType, Transform, Projection, NoData)
  
    return DataSet

def SaveArrayToRaster(OutFile, Array, Projection = None, Transform = None, DataType = None, NoData = None, Format = 'GTiff'):
    '''
    Save NumPy array to a raster file.

    Parameters
    ----------
    OutFile: str.
        The output raster file path.

    Array: array.
        The NumPy array that needs to be written out.

    **Optional
    ----------
    Projection = str or int. Default 'WGS84'.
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
    CreateRA = _GCT.CreateDataSet(Format, OutFile)
    
    DataSet = CreateRA.Create(Array, DataType, Transform, Projection, NoData)
  
    return DataSet