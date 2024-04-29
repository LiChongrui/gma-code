# -*- coding: utf-8 -*-

from ..core.iplib import gdal, np
from ..core import env


def GDALWarp(GDALDataset, Output = "", **kwargs):
    '''Use gdal.Warp. -> gdal.Dataset'''
    kwargs.update({'callback': env.CallBack})
    
    try:
        Options = gdal.WarpOptions(**kwargs)
        GDALResult = gdal.Warp(Output, GDALDataset, options = Options)

    except Exception as E:
        raise eval(f'{type(E).__name__}("""{E.args[0]}""")') from None
    
    return GDALResult

def GDALTranslate(GDALDataset, OutFile = "", **kwargs):
    '''Use gdal.Translate. -> gdal.Dataset'''
    kwargs.update({'callback': env.CallBack})
    try:
        Options = gdal.TranslateOptions(**kwargs)
        GDALResult = gdal.Translate(OutFile, GDALDataset, options = Options)
  
    except Exception as E:
        raise eval(f'{type(E).__name__}("""{E.args[0]}""")') from None
    
    return GDALResult

def GDALVectorTranslate(GDALDataset, OutFile = "", **kwargs):
    '''Use gdal.VectorTranslate. -> gdal.Dataset'''
    kwargs.update({'callback': env.CallBack})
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

def _MEMTempPath(EXT = ''):
    '''Temp layer file path in work space(GPKG). -> str'''
    return f'{env.WorkSpace}/{np.random.randint(1e7, 1e8)}{EXT}'


