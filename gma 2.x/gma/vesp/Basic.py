# -*- coding: utf-8 -*-

from ..algos.vesp import basic as _bas

def Reproject(InFile, OutFile, Projection, OutFormat = 'ESRI Shapefile'):
    '''
    Project a vector from one coordinate system to another.

    Parameters
    ----------
    InFile: str.
        The input vector file path.

    OutFile: str.
        The output raster file path.

    Projection: str, int or a class of gma SpatialReference. Default 'WGS84'.
        Coordinate system. Can be EPSG, WKT, Proj4, and other types of coordinate
        characters or SpatialReference class.

    **Optional
    ----------
    OutFormat = str or a class of gma VectorFormat. Default 'ESRI Shapefile'.
        Output file format. For more, see vesp.Basic.ToOtherFormat.
        
    Returns
    ----------
    Type: Layer.

    '''

    return _bas.SingleInPro(InFile, OutFile, OutFormat).Reproject(Projection)

def ToOtherFormat(InFile, OutFile, OutFormat = 'ESRI Shapefile'):
    '''
    Convert one vector format to another vector format.

    Parameters
    ----------
    InFile: str.
        The input vector file path.

    OutFile: str.
        The output raster file path.

    **Optional
    ----------
    OutFormat = str or a class of gma VectorFormat. Default 'ESRI Shapefile'.
        Output file format. Supported formats include:

            'ESRI Shapefile', 'PCIDSK', 'PDS4', 'PDF', 'MBTiles',
            'MapInfo File', 'Memory', 'CSV', 'GML', 'LIBKML', 'KML',
            'GeoJSON', 'OGR_GMT', 'GPKG', 'SQLite', 'WAsP',
            'FlatGeobuf', 'Geoconcept', 'GeoRSS', 'ODS', 'XLSX',
            'JML', 'VDV', 'MVT', 'MapML'.

    Returns
    ----------
    Type: Layer.

    '''
    
    return _bas.SingleInPro(InFile, OutFile, OutFormat).ToOtherFormat()
    
def ChangeGeometryType(InFile, OutFile, GType = 'MultiPolygon', OutFormat = 'ESRI Shapefile'):
    '''
    Change the geometric type of the input vector.

    Parameters
    ----------
    InFile: str.
        The input vector file path.

    OutFile: str.
        The output vector file path.

    **Optional
    ----------
    GType = str. Default 'MultiPolygon'.
        Output geometry type. Supported geometry type include:

            'Point', 'MultiPoint', 'Line', 'MultiLine', 'Polygon', 'MultiPolygon'.

    OutFormat = str or a class of gma VectorFormat. Default 'ESRI Shapefile'.
        Output file format. For more, see vesp.Basic.ToOtherFormat.
        
    Returns
    ----------
    Type: Layer.

    '''    
    
    return _bas.SingleInPro(InFile, OutFile, OutFormat).ChangeGeometryType(GType)

def FixGeometry(InFile, OutFile, OutFormat = 'ESRI Shapefile'):
    '''
    Fix invalid geometric features in the vector.

    Parameters
    ----------
    InFile: str.
        The input vector file path.

    OutFile: str.
        The output vector file path. 
        
    **Optional
    ----------
    OutFormat = str or a class of gma VectorFormat. Default 'ESRI Shapefile'.
        Output file format. For more, see vesp.Basic.ToOtherFormat.
        
    Returns
    ----------
    Type: Layer.
    
    '''
 
    return _bas.SingleInPro(InFile, OutFile, OutFormat).FixGeometry()

def Simplify(InFile, OutFile, Tolerance = 0.0, OutFormat = 'ESRI Shapefile'):
    '''
    Simplify features in the vector.

    Parameters
    ----------
    InFile: str.
        The input vector file path.

    OutFile: str.
        The output raster file path.

    **Optional
    ----------
    Tolerance = float. Default 0.0.
        Tolerance allowed when simplifying geometric features.
        
    OutFormat = str or a class of gma VectorFormat. Default 'ESRI Shapefile'.
        Output file format. For more, see vesp.Basic.ToOtherFormat.
        
    Returns
    ----------
    Type: Layer.

    '''
    
    return _bas.SingleInPro(InFile, OutFile, OutFormat).Simplify(Tolerance)

def Check(InFile):
    '''
    Check the validity of each vector feature.

    Parameters
    ----------
    InFile: str.
        The input vector file path.

    Returns
    ----------
    Type: 'Pass' or a list of invalid features ID.

    '''

    return _bas.SingleSelfPro(InFile).Check()

