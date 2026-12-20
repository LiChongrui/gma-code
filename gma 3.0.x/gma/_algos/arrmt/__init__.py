# -*- coding: utf-8 -*-
"""
数组运算模块：邻域运算、平滑、拉伸矫正、精度评估与缺失值插补，并统一对外提供依赖。
"""

from ..core import np, partial, namedtuple, error, env
from ..core.tools import keep_iterable
from scipy import stats, ndimage as _ndi, signal as _sg
import pandas as pd

from .arrays import (to_numeric_array, _unmask_values_, to_arrays,
                     to_num_arrays_with_same_shape, axis_init, axes_init)
