# -*- coding: utf-8 -*-

import matplotlib.colors as cor
import matplotlib.pyplot as plt
import matplotlib.patches as ptc
import matplotlib.markers as mk 
import matplotlib.font_manager as fmg
import matplotlib.collections as clt
import matplotlib.lines as lines
import matplotlib.axes as axes
import matplotlib.cbook as cbook
import matplotlib.text as text
import matplotlib.path as mpath
import matplotlib.transforms as mtransforms
from mpl_toolkits.axes_grid1.inset_locator import inset_axes
import pandas as pd

from .._algos.core.iplib import np, re, partial, os, GMA_Data
from .._algos.core import tools, env, error, dtype

from .._algos.dataio.create import create_feature
from .._algos.dataio.veds import Feature, Layer
from .._algos.dataio.rads import DataSet, GMARasterTranslate
from .._algos.dataio.open import ReadRaster, ReadVector, Open

from .._algos.core.tools import is_iterable

from .._algos.spat.exspat import SpatRef, creat_extent_bou, create_original_feature, DEFAULT_MAX_BOU
from .._algos.dataio.spatref import CoordinateTransformation

# from .._algos.arrmt.enhance import Stretch, Correction
from .._algos.spmis.meatran import Miscellaneous



