# -*- coding: utf-8 -*-

from ..core.iplib import gdal, ogr, os
from ..core import check
from ..dataio.format import RAFORProcessing
from ..dataio import io 

# 回调数据和回调函数
CallBack = gdal.TermProgress_nocb
CallBackData = None

    