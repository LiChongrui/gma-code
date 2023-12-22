# -*- coding: utf-8 -*-

from .rads import DataSet, MultiDataSets
from .veds import DataSource, Layer
from .create import ReadDataFrameAsLayer
from ..core.iplib import gdal, np# , ogr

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
        # VectorTran = ogr.Open(DataSet.GetDescription(), Mode)
    except:
        raise RuntimeError(f'Unable to open {InFile}! Unsupported vector file!') from None

    return DataSource(DataSet)

def ReadVector(InFile, LayerID = 0, Encoding = None, **kwargs):
    '''
    Read a vector data file as Layer.
    
    Parameters
    ----------
    InFile: str.
        The input vector file path.

    **Optional
    ----------
    LayerID = int. Default 0.
        Layer ID of the file to read.
        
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
        GDALResult = gdal.OpenEx(InFile, gdal.OF_VECTOR, **kwargs) 
    except:
        raise RuntimeError(f'Unable to open {InFile}! Unsupported vector file!') from None

    try:
        ## 将数据读取到虚拟文件系统  
        # LName = GDALResult.GetLayer(LayerID).GetName()
        # GDALResult = gdal.VectorTranslate(f'/vsimem/{np.random.uniform(10000, 100000)}.gpkg', 
        #                                   GDALResult, format = 'GPKG', layers = [LName])    
        
        # GMALayer = Layer(GDALResult)
        
        OGRLayer = GDALResult.GetLayer(LayerID)
        Driver = gdal.GetDriverByName('GPKG')
        GDALDataSet = Driver.Create(f'/vsimem/{np.random.uniform(10000, 100000)}.gpkg', 0, 0, 0, 0)
        GDALDataSet.CopyLayer(OGRLayer, OGRLayer.GetName())     
        GMALayer = Layer(GDALDataSet)
        
    except:
        raise RuntimeError(f'Cannot get a Layer with ID {LayerID}.') # from None 
    
    if Encoding is not None:
        ## 重新解码属性表
        GMALayer._Encoding = Encoding
        GMALayer = ReadDataFrameAsLayer(GMALayer.ToDataFrame())

    return GMALayer

def ReadRaster(InFile, DataSetID = 0, **kwargs):
    '''
    Read a raster data file as DataSet.
    
    Parameters
    ----------
    InFile: str.
        The input vector file path.

    **Optional
    ----------
    DataSetID = int. Default 0.
        DataSet ID of the file to read if the file has more than one DataSet.
        
    **kwargs:
        Keyword args to be passed to the engine. For more information on possible keywords,
        see gdal.OpenEx.
        
    Returns
    ----------
    Type: DataSet.
    
    '''

    try:
        GDALDataSet = gdal.OpenEx(InFile, gdal.OF_RASTER, **kwargs)
    except:
        raise RuntimeError(f'Unable to open {InFile}! Unsupported raster file!') from None
        
    SubDS = GDALDataSet.GetSubDatasets()
    SubLen = 1 if SubDS == [] else len(SubDS)
    SubDSIDs = list(range(SubLen))
    
    if DataSetID not in SubDSIDs:
        raise RuntimeError(f'Cannot get a DataSet with ID {DataSetID}.') 
    if SubDS == []:
        pass
    else:
        GDALDataSet = gdal.OpenEx(SubDS[DataSetID][0], gdal.OF_RASTER, **kwargs)
    
    return DataSet(GDALDataSet)    
