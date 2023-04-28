# -*- coding: utf-8 -*-

from .raster import DataSet, SubDataSet, gdal
from .vector import DataSource, ogr
from ..core.iplib import os
from ..core.driver import RasterFormatInfo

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
    
    InFile = str(InFile)
        
    # 按照 gma 的思路打开
    if os.path.exists(InFile) is False:
        raise RuntimeError(f'Input file {InFile} does not exist!') from None
    
    # 尝试以栅格的方式打开
    try:
        return OpenRaster(InFile, Mode)
  
    except Exception as E:
        if str(E) == 'Read mode error!':
            raise RuntimeError(f'Raster file {InFile} does not support update!') from None
        else:
            pass
    
    # 尝试以矢量的方式打开
    try: 
        return OpenVector(InFile, Mode)
        
    except Exception as E:
        if str(E) == 'Read mode error!':
            raise RuntimeError(f'Vector file {InFile} does not support update!') from None
        else:
            raise RuntimeError(f'Unable to read {InFile}! Unsupported raster/vector data format!') from None
            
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
    if Mode == 1:
        UpdateFormat = RasterFormatInfo().UpdatableFormats
        try:
            Driver = gdal.Info(InFile, format = 'json')['driverShortName']
        except:
            raise RuntimeError('Read error!') from None
        if Driver not in UpdateFormat:
            raise RuntimeError('Read mode error!') from None

    try:
        RasterTran = gdal.Open(InFile, Mode)
    except:
        raise RuntimeError('Read error!') from None

    SubDS = RasterTran.GetSubDatasets()
    
    if SubDS == []:
        return DataSet(RasterTran)
    else:
        return SubDataSet(RasterTran)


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

    VectorTran = ogr.Open(InFile, Mode)
    
    if VectorTran is None:
        if Mode == 1: 
            VDS = ogr.Open(InFile)
            if VDS is not None:
                raise RuntimeError('Read mode error!') from None
            else:
                raise RuntimeError('Read error!') from None
        else:
            raise RuntimeError('Read error!') from None    
    else:
        return DataSource(VectorTran)

