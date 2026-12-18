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

from ..algos.core.check import ValueType
from ..algos.core.iplib import np, Iterable, pd, re, partial, os, cached_property
from ..algos.core.arrpro import ToNumericArray
from ..algos.core import tools, env

from ..algos.dataio.create import CreateFeature
from ..algos.dataio.veds import Feature, Layer
from ..algos.dataio.rads import DataSet
from ..algos.dataio.open import ReadRaster, ReadVector

from ..algos.spat.exspat import (SpatRef, CreatExtextBOU, DefaultMaxBOU)

from ..algos.arrmt.enhance import Stretch, Correction
from ..algos.spmis.meatran import Miscellaneous, INITCoordinatePoint



