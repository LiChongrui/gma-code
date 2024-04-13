# -*- coding: utf-8 -*-

from .database import GeoDataBase
from ..core.iplib import gdal# , ogr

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
    # if 'nOpenFlags' not in kwargs:
    #     kwargs['nOpenFlags'] = 1

    try:
        # InFile = InFile.strip("\\u202a")
        DataBaseTran = gdal.OpenEx(InFile, *args, **kwargs) 
    except:
        raise RuntimeError(f'Unable to read {InFile}! Unsupported raster/vector file!') from None
        
    return GeoDataBase(DataBaseTran)
         
def ReadVector(InFile, LYIDOrName = 0, Encoding = None, **kwargs):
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
        
    **kwargs:
        Keyword args to be passed to the engine. For more information on possible keywords,
        see gdal.OpenEx.
        
    Returns
    ----------
    Type: Layer.
    
    '''   

    try:
        GMAResult = Open(InFile, nOpenFlags = gdal.OF_VECTOR, **kwargs) 
    except:
        raise RuntimeError(f'Unable to open {InFile}! Unsupported vector file!') from None

    GMALayer = GMAResult.GetLayer(LYIDOrName)

    if Encoding is not None:
        ## 重新解码属性表
        from .create import ReadDataFrameAsLayer
        
        GMALayer._Encoding = Encoding
        GMALayer = ReadDataFrameAsLayer(GMALayer.ToDataFrame(WKTGeometry = True))

    return GMALayer

def ReadRaster(InFile, DSIDOrName = 0, **kwargs):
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
        
    **kwargs:
        Keyword args to be passed to the engine. For more information on possible keywords,
        see gdal.OpenEx.
        
    Returns
    ----------
    Type: DataSet.
    
    '''

    try:
        GMAResult = Open(InFile, nOpenFlags = gdal.OF_RASTER, **kwargs) 
    except:
        raise RuntimeError(f'Unable to open {InFile}! Unsupported raster file!') from None
        
    GMADataSet = GMAResult.GetDataSet(DSIDOrName)
    
    return GMADataSet
