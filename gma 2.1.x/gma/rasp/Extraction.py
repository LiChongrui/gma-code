# -*- coding: utf-8 -*-

from ..algos.rasp import extract as _ex

def Isopleth(InFile, OutVector, Band = 1, Interval = 50.0, Base = 0.0, OutFormat = 'ESRI Shapefile'):
    '''
    Generate a smooth curve formed by connecting points with equal quantity index values.

    Parameters
    ----------
    InFile: str.
        The input raster file path.

    OutVector: str.
        The output vector file path.

    **Optional
    ----------
    Band = int. Default 0.
        The number of the band to be calculated starts from 1.

    Interval = float. Default 50.0.
        Isopleth interval.

    Base = float. Default 0.0.
        The offset from the zero point of the start of the interval.
    
    OutFormat = str or a class of gma VectorFormat. Default 'ESRI Shapefile'.
        Output file format. For more, see vesp.Basic.ToOtherFormat.
        
    Returns
    ----------
    Type: Layer.

    '''

    return _ex.ExtractToVector(InFile, OutVector, OutFormat).Isopleth(Interval, Base, Band) 

def Reclassify(InFile, OutFile, Remap, ReClaMethod = 'Range', OutFormat = 'GTiff'):
    '''
    Reclassifies (or changes) the values in a raster.

    Parameters
    ----------
    InFile: str.
        The input raster file path.

    OutFile: str.
        The output vector file path.
        
    Remap: list.
        Remap object. Used to remap an input value or range definition to a new value. 
        The format is [[mapping1, value1], [mapping2, value2],...].
        
        Note: Items containing NAN will be rejected directly.
        
    **Optional
    ----------
    ReClaMethod = str. Default 'Range'.
        Specifies how to reclassify the values of the input raster. May be: 'Range' or 'Unique'.
        
        'Range': The data in the range will be mapped.
            
        'Unique': Mapped strictly on a one-to-one basis.
        
        For example:
            Remap = [[1000, 1],
                     [2000, 2],
                     [3000, 3]]
            
            1. ReClaMethod = 'Range'.
                Data <= 1000: --> 1
                1000 < Data <= 1000: --> 2
                2000 < Data <= 3000: --> 3
                Data > 3000: --> NoData
            
            2. ReClaMethod = 'Unique'.
                Data == 1000: --> 1
                Data == 2000: --> 2   
                Data == 3000: --> 3 
                Other values: --> NoData
        
    OutFormat = str or a class of gma RasterFormat. Default 'GTiff'.
        Output file format. For more, see rasp.Basic.ToOtherFormat.
    
    Returns
    ----------
    Type: DataSet.

    '''

    return _ex.ExtractToRaster(InFile, OutFile, OutFormat).Reclassify(Remap, ReClaMethod)

def ToVector(InFile, OutVector, FieldName = 'Value', Band = 1, GeomType = 'Polygon', 
             OutFormat = 'ESRI Shapefile'):
    '''
    Convert a raster file to a vector file.

    Parameters
    ----------
    InFile: str.
        The input raster file path.

    OutVector: str.
        The output vector path.

    **Optional
    ----------
    FieldName = str. Default 'Value'.
        The name of the output vector field.
        
    Band = int. Default 0.
        The number of the band to be calculated starts from 1.

    GeomType = str. Default 'Polygon'.
        Vector geometry type. Can be 'Point', 'MultiPoint', 'Line', 'MultiLine', 'MultiPolygon' or 'Polygon'.

    OutFormat = str or a class of gma VectorFormat. Default 'ESRI Shapefile'.
        Output file format. For more, see vesp.Basic.ToOtherFormat.
    
    Returns
    ----------
    Type: Layer.

    '''
    
    return _ex.ExtractToVector(InFile, OutVector, OutFormat).ToVector(FieldName, GeomType, Band)

