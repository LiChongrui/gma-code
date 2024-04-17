# -*- coding: utf-8 -*-
import os, io
import datetime as dt

## 将 osgeo 添加到 Python 目录
import sys
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from osgeo import ogr, osr, gdal

os.environ['GDAL_DISABLE_ALL_WARNINGS'] = 'TRUE' 
ogr.UseExceptions()
gdal.UseExceptions()
gdal.SetConfigOption('GTIFF_VIRTUAL_MEM_IO', 'IF_ENOUGH_RAM')
gdal.SetConfigOption('OGR_ENABLE_PARTIAL_REPROJECTION', 'TRUE')
gdal.PushErrorHandler('CPLQuietErrorHandler')

import psutil
import re
import pandas as pd

from collections import namedtuple
from functools import partial
from itertools import combinations
import xml.etree.ElementTree as ET
from collections.abc import Iterable

import numpy as np
np.seterr(all = 'ignore')
np.set_printoptions(suppress = True)

from scipy import special, signal, stats, spatial, optimize, interpolate, linalg

## osf 专用
import glob, tqdm, zipfile
from concurrent.futures import ThreadPoolExecutor


import types

from functools import cached_property, lru_cache

GDALkwargs = dict(callback = gdal.TermProgress_nocb, callback_data = None)

