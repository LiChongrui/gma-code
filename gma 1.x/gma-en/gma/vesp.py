# -*- coding: utf-8 -*-

from .algorithm import vector as _vesp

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

    OutFormat = str. Default 'ESRI Shapefile'.
        Output file format. For other formats, see vesp.ToOtherFormat.

    '''    
    
    _vesp.VEProcessing(OutFormat).ChangeGeometryType(InFile, OutFile, GType)

def Split(InFile, OutPath, OutNameField = None, Separator = None, OutFormat = 'ESRI Shapefile'):
    '''
    Split each feature in a vector file into a single vector file.

    Parameters
    ----------
    InFile: str.
        The input vector file path.

    OutFile: str.
        The output vector file path.

    **Optional
    ----------
    OutNameField = str or list. Default None.
        The field name or list of field names that mark the output filename.
        The default (None) is output in the form of <0.shp, 1.shp, ...>.

    Separator = str. Default None.
        Multi-field connection method. If OutNameField defines a list of multi-field names, 
        Separator is the connection method of different fields in the output file name, 
        and the default (None) does not use any field connection. For example:
        
            Outnamefield = ['City', 'Country'], Separator = '_'

            > > > City_County.shp

    OutFormat = str. Default 'ESRI Shapefile'.
        Output file format. For other formats, see vesp.ToOtherFormat.

    '''

    _vesp.VEProcessing(OutFormat).Split(InFile, OutPath, OutNameField = OutNameField, Separator = Separator)

def Check(InFile):
    '''
    Check the validity of each vector feature.

    Parameters
    ----------
    InFile: str.
        The input vector file path.

    Returns
    ----------
    Type: 'Pass' or dict.
        Returns 'Pass' if the input vector passes the check. Otherwise invalid information (dict) is returned.
        Invalid information consists of:
    
             Invalid number: The number of invalid features.
    
             Invalid layer&FID: Invalid layer and FID of invalid features within the layer.    

    '''

    return _vesp.Check(InFile)

def ToRaster(InFile, OutFile, Resolution, Attribute = None, OutNoData = None, OutFormat = 'GTiff'):
    '''
    Convert a vector file to a raster file

    Parameters
    ----------
    InFile: str.
        The input vector file path.

    OutFile: str.
        The output raster file path.

    Resolution: int.
        The resolution of the output raster.

    **Optional
    ----------
    Attribute = str. Default None.
        Fields of vector data to convert. If not set (None), a raster of 0s and 1s is generated, 
        with 0 being the nodata value.

    OutNoData = None. Default None.
        The value of the output raster is invalid. By default (None), no invalid value is set. 
        If Attribute is not None and OutNoData is not set, OutNoData is modified to infinity (inf).

    OutFormat = str. Default 'ESRI Shapefile'.
        Output file format. For other formats, see vesp.ToOtherFormat.

    '''
    _vesp.ToRaster(InFile, OutFile, Resolution, Attribute = Attribute,
                     OutNoData = OutNoData, OutFormat = OutFormat)

def Reproject(InFile, OutFile, Projection, OutFormat = 'ESRI Shapefile'):
    '''
    Project a vector from one coordinate system to another.

    Parameters
    ----------
    InFile: str.
        The input vector file path.

    OutFile: str.
        The output raster file path.

    Projection: str or int.
        The output coordinate system. Can be EPSG, WKT, Proj4, and other types of coordinate
        characters.

    **Optional
    ----------
    OutFormat = str. Default 'ESRI Shapefile'.
        Output file format. For other formats, see vesp.ToOtherFormat.

    '''

    _vesp.VEProcessing(OutFormat).Reproject(InFile, OutFile, Projection)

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
    OutFormat = str. Default 'ESRI Shapefile'.
        Output file format. For other formats, see vesp.ToOtherFormat.

    '''
    
    _vesp.VectorGEOProcessing(InFile, MethodFile, OutFile, OutFormat = OutFormat).Clip()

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
    OutFormat = str. Default 'ESRI Shapefile'.
        Output file format. For other formats, see vesp.ToOtherFormat.

    '''
    
    _vesp.VectorGEOProcessing(InFile, MethodFile, OutFile, OutFormat = OutFormat).Erase()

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
    OutFormat = str. Default 'ESRI Shapefile'.
        Output file format. For other formats, see vesp.ToOtherFormat.

    '''
    
    _vesp.VectorGEOProcessing(InFile, MethodFile, OutFile, OutFormat = OutFormat).Intersection()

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
    OutFormat = str. Default 'ESRI Shapefile'.
        Output file format. For other formats, see vesp.ToOtherFormat.

    '''

    _vesp.VectorGEOProcessing(InFile, MethodFile, OutFile, OutFormat = OutFormat).Union()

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
    OutFormat = str. Default 'ESRI Shapefile'.
        Output file format. For other formats, see vesp.ToOtherFormat.

    '''

    _vesp.VectorGEOProcessing(InFile, MethodFile, OutFile, OutFormat = OutFormat).Update()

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
    OutFormat = str. Default 'ESRI Shapefile'.
        Output file format. For other formats, see vesp.ToOtherFormat.

    '''

    _vesp.VectorGEOProcessing(InFile, MethodFile, OutFile, OutFormat = OutFormat).SymDifference()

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
    OutFormat = str. Default 'ESRI Shapefile'.
        Output file format. Supported formats include:

            'ESRI Shapefile', 'PCIDSK', 'PDS4', 'PDF', 'MBTiles',
            'MapInfo File', 'Memory', 'CSV', 'GML', 'LIBKML', 'KML',
            'GeoJSON', 'OGR_GMT', 'GPKG', 'SQLite', 'WAsP',
            'FlatGeobuf', 'Geoconcept', 'GeoRSS', 'ODS', 'XLSX',
            'JML', 'VDV', 'MVT', 'MapML'.

    '''
    
    _vesp.VEProcessing(OutFormat).ToOtherFormat(InFile, OutFile)
    
    
def Simplify(InFile, OutFile, Tolerance = 0.0):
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

    '''
    
    _vesp.GeometricProcessing(InFile, OutFile, OnlyHeal = False, Tolerance = Tolerance).Processing('Simplify')

def FixGeometry(InFile, OutFile = None):
    '''
    Fix invalid geometric features in the vector.

    Parameters
    ----------
    InFile: str.
        The input vector file path.

    **Optional
    ----------
    OutFile: str. Default None.
        The output raster file path. If not set (None), geometry errors are fixed directly on the input
        vector file.
    
    '''
 
    _vesp.GeometricProcessing(InFile, OutFile, OnlyHeal = True).Processing('Simplify')
    
    
