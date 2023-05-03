# -*- coding: utf-8 -*-

from .utils.rads import DataSet, MultiDataSets
from .utils.veds import DataSource
from ..core.iplib import gdal, ogr

def Open(InFile, Mode = 0):
    '''
    Open a raster or vector data file.
    
    Parameters
    ----------
    InFile: str.
        The input file path.

    **Optional
    ----------
    Mode = int. Default 0.
        Read mode. It can be 0 (read-only) or 1 (writable mode). All other settings are considered to be 0.
    
    Returns
    ----------
    Multi-dimensional raster: return SubDataSet.
    Other raster: return DataSet.
    Vector: return DataSource.
    
    '''
    if Mode not in [0, 1]:
        Mode = 0

    # 尝试以栅格的方式打开
    try:
        return OpenRaster(InFile, Mode)
    except:
        pass
    
    # 尝试以矢量的方式打开
    try: 
        return OpenVector(InFile, Mode)
    except:
        raise RuntimeError(f'Unable to read {InFile}! Unsupported raster/vector file!') from None
            
def OpenRaster(InFile, Mode = 0):
    '''
    Open a raster data file.
    
    Parameters
    ----------
    InFile: str.
        The input raster file path.

    **Optional
    ----------
    Mode = int. Default 0.
        Read mode. It can be 0 (read-only) or 1 (writable mode). All other settings are considered to be 0.

    Returns
    ----------
    Multi-dimensional raster: return SubDataSet.
    Other raster: return DataSet.

    '''
    # 尝试以矢量的方式打开
    if Mode != 1:
        M = gdal.OF_RASTER
    else:
        M = gdal.OF_RASTER | gdal.OF_UPDATE
    
    try:
        RasterTran = gdal.OpenEx(InFile, M) 
    except:
        raise RuntimeError(f'Unable to open {InFile}! Unsupported raster file!') from None

    SubDS = RasterTran.GetSubDatasets()
    
    if SubDS == []:
        return DataSet(RasterTran)
    else:
        return MultiDataSets(RasterTran)

def OpenVector(InFile, Mode = 0):
    '''
    Open a vector data file.
    
    Parameters
    ----------
    InFile: str.
        The input vector file path.

    **Optional
    ----------
    Mode = int. Default 0.
        Read mode. It can be 0 (read-only) or 1 (writable mode). All other settings are considered to be 0.

    Returns
    ----------
    Type: DataSource.
    
    '''

    # 尝试以矢量的方式打开
    if Mode != 1:
        M = gdal.OF_VECTOR
        Mode = 0
    else:
        M = gdal.OF_VECTOR | gdal.OF_UPDATE 
    
    try:
        DataSet = gdal.OpenEx(InFile, M)
        VectorTran = ogr.Open(DataSet.GetDescription(), Mode)
    except:
        raise RuntimeError(f'Unable to open {InFile}! Unsupported vector file!') from None

    return DataSource(VectorTran)

