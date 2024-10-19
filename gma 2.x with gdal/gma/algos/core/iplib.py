# -*- coding: utf-8 -*-
import os, io, json ,glob, re

from collections import namedtuple
from collections.abc import Iterable
from functools import partial, cached_property, lru_cache
from itertools import combinations

import xml.etree.ElementTree as ET

import numpy as np
np.seterr(all = 'ignore')
np.set_printoptions(suppress = True)

import pandas as pd

from scipy import special, signal, stats, spatial, optimize, interpolate, linalg

def read_csv(inp, **kwargs):
    
    try:
        from pyarrow import csv
        kwargs['engine'] = 'pyarrow'
        kwargs['low_memory'] = True
        return pd.read_csv(inp, **kwargs)
    except:
        kwargs['engine'] = 'c'
        kwargs['low_memory'] = False
        return pd.read_csv(inp, **kwargs)



