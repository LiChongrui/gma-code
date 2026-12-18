# -*- coding: utf-8 -*-

from ..algos.rasp import multidim as _mtd

def ToNORRaster(InFile, OutPath, Projection = None, OutFormat = 'GTiff'):
    '''
    Extract Multi-dimensional raster with subdatasets to normal raster files.

    Parameters
    ----------
    InFile: str.
        The input raster file path.

    OutPath: str.
        The output folder path.

    **Optional
    ----------
    Projection = str, int, None or a class of gma SpatialReference. Default None.
        Coordinate system. Can be EPSG, WKT, Proj4, and other types of coordinate
        characters or SpatialReference class. By default(None), the coordinate system 
        will be automatically read.
        
    OutFormat = str or a class of gma RasterFormat. Default 'GTiff'.
        Output file format. For more, see rasp.Basic.ToOtherFormat.

    '''
    
    _mtd.MultiExtractToSingle(InFile, OutPath, OutFormat).ToNORRaster(Projection)

