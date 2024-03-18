# -*- coding: utf-8 -*-

from ..core.iplib import gdal, np

def GDALWarp(GDALDataset, Output = "", **kwargs):
    '''Use gdal.Warp. -> gdal.Dataset'''
    try:
        Options = gdal.WarpOptions(**kwargs)
        GDALResult = gdal.Warp(Output, GDALDataset, options = Options)

    except Exception as E:
        raise eval(f'{type(E).__name__}("""{E.args[0]}""")') from None
    
    return GDALResult

def GDALTranslate(GDALDataset, OutFile = "", **kwargs):
    '''Use gdal.Translate. -> gdal.Dataset'''
    try:
        Options = gdal.TranslateOptions(**kwargs)
        GDALResult = gdal.Translate(OutFile, GDALDataset, options = Options)
  
    except Exception as E:
        raise eval(f'{type(E).__name__}("""{E.args[0]}""")') from None
    
    return GDALResult

def GDALVectorTranslate(GDALDataset, OutFile = "", **kwargs):
    '''Use gdal.VectorTranslate. -> gdal.Dataset'''
    try:
        Options = gdal.VectorTranslateOptions(**kwargs)
        GDALResult = gdal.VectorTranslate(OutFile, GDALDataset, options = Options)
  
    except Exception as E:
        raise eval(f'{type(E).__name__}("""{E.args[0]}""")') from None
    
    return GDALResult    
    
def CreateLayerMEMDS():
    '''Create memory Layer Dataset(GPKG). -> gdal.Dataset'''
    
    Driver = gdal.GetDriverByName('GPKG')
    GDALDataSet = Driver.Create(_MEMTempPath(), 0, 0, 0, 0)
    
    return GDALDataSet

def _MEMTempPath(EXT = '.gpkg'):
    '''Temp layer file path in memory(GPKG). -> str'''
    return f'/vsimem/{np.random.uniform(10000, 100000)}{EXT}'


