# -*- coding: utf-8 -*-

from .base import open_ex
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

    bds = open_ex(InFile, *args, **kwargs)
    
    return GeoDataBase(bds)
         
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
        gdatabase = Open(InFile, *args, **kwargs)  # nOpenFlags = 4,
    except:
        raise RuntimeError(f'Unable to open {InFile}! Unsupported vector file!') from None

    glayer = gdatabase.GetLayer(LYIDOrName)
    glayer._encoding = Encoding if Encoding else 'UTF-8'

    return glayer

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
        gdatabase = Open(InFile, *args, **kwargs)  # nOpenFlags = 2, 
    except:
        raise RuntimeError(f'Unable to open {InFile}! Unsupported raster file!') from None
        
    gdataset = gdatabase.GetDataSet(DSIDOrName)
    
    return gdataset


