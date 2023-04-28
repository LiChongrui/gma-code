# -*- coding: utf-8 -*-

from ..core.iplib import gdal, ogr
from ..dataio.format import RAFORProcessing
from ..dataio import io 

# 回调数据和回调函数
CallBack = gdal.TermProgress_nocb
CallBackData = None

def OpenNORRaster(InFile, Mode = 0):
    '''打开普通栅格！'''
    DataSet = io.RasterOpen(InFile, Mode)
    
    if DataSet.__name__ != 'DataSet':
        raise TypeError('Direct processing of multidimensional data containing sub-datasets is not supported! Please extract sub-datasets first!')
    else:
        return DataSet


