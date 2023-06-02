# -*- coding: utf-8 -*-

from ..algos.rasp import multidim as _mtd

def ToNORRaster(InFile, OutPath, Variable = None, ExtAllBands = True, Projection = None, OutFormat = 'GTiff'):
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
    Variable = list. Default None.
        The str list of variables to extract. Default all variables (None).

    ExtAllBands = bool. Default True.
        Whether to extract each waveform of each subdata to a single waveform file.

    Projection = str, int, None or a class of gma SpatialReference. Default None.
        Coordinate system. Can be EPSG, WKT, Proj4, and other types of coordinate
        characters or SpatialReference class. By default(None), the coordinate system 
        will be automatically read.
        
    OutFormat = str or a class of gma RasterFormat. Default 'GTiff'.
        Output file format. For more, see rasp.Basic.ToOtherFormat.

    '''
    
    _mtd.ExtractionPro(InFile, OutPath, OutFormat).ToNORRaster(Variable, 
                                                               ExtAllBands, 
                                                               Projection)

