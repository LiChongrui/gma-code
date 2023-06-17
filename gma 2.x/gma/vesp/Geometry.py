# -*- coding: utf-8 -*-

from ..algos.vesp import geometry as _geom

def Clip(InFile, MethodFile, OutFile, OutFormat = 'ESRI Shapefile'):

    '''
    Use vector to clip vector.

    Parameters
    ----------
    InFile: str.
        The input vector file path.

    MethodFile: str.
        Method vector file path.

    OutFile: str.
        The output raster file path.

    **Optional
    ----------
    OutFormat = str or a class of gma VectorFormat. Default 'ESRI Shapefile'.
        Output file format. For more, see vesp.Basic.ToOtherFormat.
        
    Returns
    ----------
    Type: Layer.

    '''
    
    return _geom.GeomPro(InFile, MethodFile, OutFile, OutFormat).Clip()

def Erase(InFile, MethodFile, OutFile, OutFormat = 'ESRI Shapefile'):

    '''
    Remove the intersecting part of the second vector from the first vector.

    Parameters
    ----------
    InFile: str.
        The input vector file path.

    MethodFile: str.
        Method vector file path.

    OutFile: str.
        The output raster file path.

    **Optional
    ----------
    OutFormat = str or a class of gma VectorFormat. Default 'ESRI Shapefile'.
        Output file format. For more, see vesp.Basic.ToOtherFormat.
        
    Returns
    ----------
    Type: Layer.

    '''
    return _geom.GeomPro(InFile, MethodFile, OutFile, OutFormat).Erase()

def Intersection(InFile, MethodFile, OutFile, OutFormat = 'ESRI Shapefile'):
    '''
    Take the intersection of two vectors.

    Parameters
    ----------
    InFile: str.
        The input vector file path.

    MethodFile: str.
        Method vector file path.

    OutFile: str.
        The output raster file path.

    **Optional
    ----------
    OutFormat = str or a class of gma VectorFormat. Default 'ESRI Shapefile'.
        Output file format. For more, see vesp.Basic.ToOtherFormat.
        
    Returns
    ----------
    Type: Layer.

    '''
    return _geom.GeomPro(InFile, MethodFile, OutFile, OutFormat).Intersection()

def Union(InFile, MethodFile, OutFile, OutFormat = 'ESRI Shapefile'):
    '''
    Take the union of two vectors.

    Parameters
    ----------
    InFile: str.
        The input vector file path.

    MethodFile: str.
        Method vector file path.

    OutFile: str.
        The output raster file path.

    **Optional
    ----------
    OutFormat = str or a class of gma VectorFormat. Default 'ESRI Shapefile'.
        Output file format. For more, see vesp.Basic.ToOtherFormat.
        
    Returns
    ----------
    Type: Layer.

    '''
    return _geom.GeomPro(InFile, MethodFile, OutFile, OutFormat).Union()

def Update(InFile, MethodFile, OutFile, OutFormat = 'ESRI Shapefile'):
    '''
    Update one vector with another.

    Parameters
    ----------
    InFile: str.
        The input vector file path.

    MethodFile: str.
        Method vector file path.

    OutFile: str.
        The output raster file path.

    **Optional
    ----------
    OutFormat = str or a class of gma VectorFormat. Default 'ESRI Shapefile'.
        Output file format. For more, see vesp.Basic.ToOtherFormat.
        
    Returns
    ----------
    Type: Layer.

    '''
    return _geom.GeomPro(InFile, MethodFile, OutFile, OutFormat).Update()

def SymDifference(InFile, MethodFile, OutFile, OutFormat = 'ESRI Shapefile'):
    '''
    Take the part where two vectors do not intersect.

    Parameters
    ----------
    InFile: str.
        The input vector file path.

    MethodFile: str.
        Method vector file path.

    OutFile: str.
        The output raster file path.

    **Optional
    ----------
    OutFormat = str or a class of gma VectorFormat. Default 'ESRI Shapefile'.
        Output file format. For more, see vesp.Basic.ToOtherFormat.
        
    Returns
    ----------
    Type: Layer.

    '''
    return _geom.GeomPro(InFile, MethodFile, OutFile, OutFormat).SymDifference()





