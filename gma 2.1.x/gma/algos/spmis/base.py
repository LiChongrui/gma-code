# -*- coding: utf-8 -*-
"""
空间杂项计算。
"""
from ..core.check import ValueType, INITBoundary
from ..core.iplib import (np, pd, namedtuple, spatial, optimize, interpolate, 
                          linalg, combinations, partial)

from ..core.arrpro import ToNumericArray, ToArrays
from ..core import env

from ..dataio.rads import DataSet
from ..dataio.create import CreateFeature
from ..dataio.base import BaseGeometry
from ..dataio.spatref import CoordinateTransformation
from ..dataio.utils import GetResolution

from ..spat.exspat import SpatRef





