# -*- coding: utf-8 -*-

from .algorithm.core.dataio import Open, RasterOpen, VectorOpen

from .algorithm.core import gcreate as _GCT

def TranslateLayerToDataSet(GMALayer, Resolution = 1, Attribute = None, Boundary = None):
    '''
    Translate a gma Layer to a gma DataSet.

    Parameters
    ----------
    GMALayer: gma.algorithm.core.dataio.Layer.
        A gma vector layer.
        
    Resolution = float. Default '1'.
        Resolution of the dataset.
        
    Attribute =str or None. Default None.
        The attribute table to be translated. By default (None), the DataSet will be generated with 0 and 1.
        
    Boundary = tuple. Default None.
        The four boundaries of the interpolation result are the minimum longitude (left), 
        the minimum latitude (bottom), the maximum longitude (right), and the maximum 
        latitude (top). The default (None) is the boundary of the input Layer.
        
    Returns
    ----------
    Type: DataSet.        
    '''
    return _GCT.TranslateLayerToDataSet(GMALayer, Resolution, Attribute, Boundary)

def TranslateFeatureToDataSet(GMAFeature, Resolution = 1, Attribute = None, Boundary = None):
    '''
    Translate a gma Feature to a gma DataSet.

    Parameters
    ----------
    GMAFeature: gma.algorithm.core.dataio.Feature.
        A gma vector feature.
        
    Resolution = float. Default '1'.
        Resolution of the dataset.
        
    Attribute =str or None. Default None.
        The attribute table to be translated. By default (None), the DataSet will be generated with 0 and 1.

    Boundary = tuple. Default None.
        The four boundaries of the interpolation result are the minimum longitude (left), 
        the minimum latitude (bottom), the maximum longitude (right), and the maximum 
        latitude (top). The default (None) is the boundary of the input Feature.
        
    Returns
    ----------
    Type: DataSet.        
    '''
    return _GCT.TranslateFeatureToDataSet(GMAFeature, Resolution, Attribute, Boundary)

def CreateLayerFromFeature(*GMAFeature, Projection = 'WGS84', Type = 'Polygon'):
    '''
    Create a dataset consisting of 0 and 1.

    Parameters
    ----------
    *GMAFeature: gma.algorithm.core.dataio.Feature.
        One or more gma vector Feature.
        
    Projection = str or int. Default 'WGS84'.
        The output coordinate system. Can be EPSG, WKT, Proj4, and other types of coordinate
        characters.
        
    Type = str. Default 'Polygon'.
        Layer type! Can be 'Point', 'MultiPoint', 'Line', 'MultiLine', 'MultiPolygon' or 'Polygon'.
        
    Returns
    ----------
    Type: DataSet.        
    '''

    CreateLY = _GCT.CreateLayerFromFeature('Memory', '')
    
    Layer = CreateLY.Create(*GMAFeature, '', Projection, Type)
    
    return Layer
    

def CreateFeatureFromPoints(Points, Type = 'Polygon', Projection = 'WGS84', FieldsDefn = {}):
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
    return SaveArrayToRaster('', Array, Projection, Transform, DataType, NoData, 'MEM')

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
    CreateRA = _GCT.CreateDataSetFromArray(Format, OutFile)
    
    DataSet = CreateRA.Create(Array, DataType, Transform, Projection, NoData)
  
    return DataSet
