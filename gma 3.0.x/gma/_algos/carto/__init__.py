# -*- coding: utf-8 -*-

import base64
import copy
import warnings

from io import BytesIO

import matplotlib.pyplot as plt
import matplotlib.markers as mk
import matplotlib.collections as clt
import matplotlib.axes as axes
import matplotlib.projections as proj
import matplotlib.cbook as cbook
import matplotlib.path as mpath
import matplotlib.transforms as mtransforms
import matplotlib.patches as ptc
import matplotlib.colors as cor
import matplotlib.font_manager as ftm
import matplotlib.textpath as tph

import pandas as pd

from ..core import tools, env, dtypes, error, np, GMA_Data
from ..core.gdata import const
from ..geo.crs import (create_bou, create_ext,
                       CoordinateReferenceSystem, CoordinateTransformation,
                       MapBoundary,
                       UNIT_DEG_X, UNIT_DEG_Y)
from ..arrmt import to_numeric_array
from ..geo.geometry import Geometry, base_geom_to_points
from ..geo.layer import Layer
from ..geo.feature import Feature
from ..geo.dataset import Dataset, raster_translate, mask_array_nodata
from ..geo.geodatabase import open_file, open_raster
from ..spmis import SpatialMeasure

from .utils import to_bytes_io, init_axes, colortable_to_cmap