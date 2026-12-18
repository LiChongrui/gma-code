# -*- coding: utf-8 -*-

from .base import OpenEx#, os
from .database import GeoDataBase

def Open(InFile, *args, **kwargs):
    '''
    Open a raster or vector data file.
    
    Parameters
    ----------
    InFile: str.
        The input file path.

    **Optional
    ----------
    *args, **kwargs:
        Keyword args to be passed to the engine. For more information on possible keywords,
        see gdal.OpenEx.
    
    Returns
    ----------
    Type: GeoDataBase.
    
    '''

    if 'nOpenFlags' not in kwargs:
        kwargs['nOpenFlags'] = 1 
        DataBaseTran = OpenEx(InFile, *args, **kwargs) 
        if DataBaseTran is None:
            kwargs['nOpenFlags'] = 0
            DataBaseTran = OpenEx(InFile, *args, **kwargs)
    else:
        DataBaseTran = OpenEx(InFile, *args, **kwargs)

    if DataBaseTran is None:
        raise RuntimeError(f'Unable to open {InFile}!') from None
        
    return GeoDataBase(DataBaseTran)
         
def ReadVector(InFile, LYIDOrName = 0, Encoding = None, *args, **kwargs):
    '''
    Read a vector data file as Layer.
    
    Parameters
    ----------
    InFile: str.
        The input vector file path.

    **Optional
    ----------
    LYIDOrName = int or str. Default 0.
        Layer ID or name of the file to read.
        
    Encoding = str or None. Default None.
        The character encoding of the attribute table field. The default is automatically 
        recognized. If it appears garbled, try changing the character encoding.
        
    *args, **kwargs:
        Keyword args to be passed to the engine. For more information on possible keywords,
        see gdal.OpenEx.
        
    Returns
    ----------
    Type: Layer.
    
    '''
    
    if Encoding is not None:
        if 'open_options' in kwargs:
            kwargs['open_options'].append(f"ENCODING={Encoding}")
        else:
            kwargs['open_options'] = [f"ENCODING={Encoding}"]

    try:
        GMAResult = Open(InFile, nOpenFlags = 4, *args, **kwargs) 
    except:
        raise RuntimeError(f'Unable to open {InFile}! Unsupported vector file!') from None

    GMALayer = GMAResult.GetLayer(LYIDOrName)
    GMALayer._encoding = Encoding if Encoding else 'UTF-8'

    return GMALayer

def ReadRaster(InFile, DSIDOrName = 0, *args, **kwargs):
    '''
    Read a raster data file as DataSet.
    
    Parameters
    ----------
    InFile: str.
        The input vector file path.

    **Optional
    ----------
    DSIDOrName = int. Default 0.
        DataSet ID or name of the file to read.
        
    *args, **kwargs:
        Keyword args to be passed to the engine. For more information on possible keywords,
        see gdal.OpenEx.
        
    Returns
    ----------
    Type: DataSet.
    
    '''

    try:
        GMAResult = Open(InFile, nOpenFlags = 2, *args, **kwargs) 
    except:
        raise RuntimeError(f'Unable to open {InFile}! Unsupported raster file!') from None
        
    GMADataSet = GMAResult.GetDataSet(DSIDOrName)
    
    return GMADataSet

