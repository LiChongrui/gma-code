# -*- coding: utf-8 -*-

from .algos.vesp import basic as _bas
from .algos.vesp import extract as _ex
from .algos.vesp import geometry as _geom
from .algos.core.utils import _InitAPIClass 

@_InitAPIClass
class Basic:
    '''Basic vector tools.'''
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
        OutFormat = str. Default 'ESRI Shapefile'.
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
    
        OutFormat = str. Default 'ESRI Shapefile'.
            Output file format. For other formats, see vesp.ToOtherFormat.
            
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
        OutFormat = str. Default 'ESRI Shapefile'.
            Output file format. For other formats, see vesp.ToOtherFormat.
            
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
            
        OutFormat = str. Default 'ESRI Shapefile'.
            Output file format. For other formats, see vesp.ToOtherFormat.
            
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

@_InitAPIClass
class Extraction:
    '''Extraction analysis tools.'''
    
    def Split(InFile, OutPath, FieldName = None, Connector = None, OutFormat = 'ESRI Shapefile'):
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
        FieldName = str, list or None. Default None.
            The field name or list of field names that mark the output filename.
            The default (None) is output in the form of <0.shp, 1.shp, ...>.
    
        Connector = str or None. Default None.
            Multi-field connection method. If OutNameField defines a list of multi-field names, 
            Separator is the connection method of different fields in the output file name, 
            and the default (None) does not use any field connection. For example:
            
                FieldName = ['City', 'Country'], Connector = '_'
    
                > > > City_County.shp
    
        OutFormat = str. Default 'ESRI Shapefile'.
            Output file format. For other formats, see vesp.ToOtherFormat.
    
        '''
    
        return _ex.ExtToVector(InFile, OutPath, OutFormat).SplitFeature(FieldName, Connector)
   
    def ToRaster(InFile, OutFile, Resolution, Boundary = None, Attribute = None, NoData = None, OutFormat = 'GTiff'):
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
            
        Returns
        ----------
        Type: DataSet.
    
        '''
        return _ex.ExtToRaster(InFile, OutFile, OutFormat).ToRaster(Resolution, Boundary, Attribute, NoData)

@_InitAPIClass
class Geometry:
    '''Geometry processing tools.'''   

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
        OutFormat = str. Default 'ESRI Shapefile'.
            Output file format. For other formats, see vesp.ToOtherFormat.
            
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
        OutFormat = str. Default 'ESRI Shapefile'.
            Output file format. For other formats, see vesp.ToOtherFormat.
            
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
        OutFormat = str. Default 'ESRI Shapefile'.
            Output file format. For other formats, see vesp.ToOtherFormat.
            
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
        OutFormat = str. Default 'ESRI Shapefile'.
            Output file format. For other formats, see vesp.ToOtherFormat.
            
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
        OutFormat = str. Default 'ESRI Shapefile'.
            Output file format. For other formats, see vesp.ToOtherFormat.
            
        Returns
        ----------
        Type: Layer.
    
        '''
        return _geom.GeomPro(InFile, MethodFile, OutFile, OutFormat).SymDifference()
    
    
    
    
    
