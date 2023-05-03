# -*- coding: utf-8 -*-

from osgeo import ogr, osr

import pandas as pd
import os
import psutil

from collections import namedtuple
from functools import partial
from itertools import combinations
import xml.etree.ElementTree as ET
from collections.abc import Iterable

def _NumPy():
    import numpy
    numpy.seterr(all = 'ignore')
    return numpy

np = _NumPy()

def _GDAL():
    from osgeo import gdal
    gdal.SetConfigOption('GTIFF_VIRTUAL_MEM_IO', 'IF_ENOUGH_RAM')
    gdal.UseExceptions()
    gdal.PopErrorHandler()
    return gdal

gdal = _GDAL()

from scipy import special, signal, stats, spatial, optimize, interpolate, linalg

## osf 专用
import glob, tqdm, zipfile
from concurrent.futures import ThreadPoolExecutor

# import types
# import importlib

# SciModule = ['special', 'signal', 'stats', 'spatial', 'optimize', 'interpolate', 'linalg']
# sp = types.ModuleType('sp')
# for SM in SciModule:
#     Module = importlib.import_module(f'scipy.{SM}')
#     setattr(sp, SM, Module)
    
# import sys
# sys.modules["sp"] = sp   

