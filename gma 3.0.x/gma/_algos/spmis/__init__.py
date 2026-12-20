# -*- coding: utf-8 -*-

from ..core import np, combinations_with_replacement, namedtuple, partial, error, env
from ..core.units import get_unit
from ..arrmt import to_numeric_array
from ..geo.base import get_xy_resolution
from ..geo.crs import CoordinateTransformation, CoordinateReferenceSystem
from ..geo.dataset import Dataset, VirtualRasterDataset
from ..geo.feature import Feature
from ..geo.geometry import Geometry
from ..geo.layer import Layer
from .prepare import init_points, init_points_and_values, init_boundary

from scipy import spatial, optimize, interpolate, linalg
import pandas as pd
from .meatran import SpatialMeasure
