# -*- coding: utf-8 -*-

from osgeo import ogr, osr, gdal
import os, io

ogr.UseExceptions()
gdal.UseExceptions()
gdal.SetConfigOption('GTIFF_VIRTUAL_MEM_IO', 'IF_ENOUGH_RAM')
gdal.SetConfigOption('OGR_ENABLE_PARTIAL_REPROJECTION', 'TRUE')
gdal.PushErrorHandler('CPLQuietErrorHandler')


import psutil
import pandas as pd

from collections import namedtuple
from functools import partial
from itertools import combinations
import xml.etree.ElementTree as ET
from collections.abc import Iterable

import numpy as np
np.seterr(all = 'ignore')

from scipy import special, signal, stats, spatial, optimize, interpolate, linalg

## osf 专用
import glob, tqdm, zipfile
from concurrent.futures import ThreadPoolExecutor


import types
# import importlib

# SciModule = ['special', 'signal', 'stats', 'spatial', 'optimize', 'interpolate', 'linalg']
# sp = types.ModuleType('sp')
# for SM in SciModule:
#     Module = importlib.import_module(f'scipy.{SM}')
#     setattr(sp, SM, Module)
    
# import sys
# sys.modules["sp"] = sp   

