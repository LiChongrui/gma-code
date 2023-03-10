# -*- coding: utf-8 -*-

import os
from ..algorithm.core.dataio import *
from .utils import fmg


def GetWorldDataSource():
    '''Get gma default world layer.'''
    MapDir = os.path.dirname(os.path.abspath(__file__))
    
    WorldPath = f'{MapDir}/data/vector/GMA_World.shp'

    WorldDS = VectorOpen(WorldPath)

    return WorldDS

def GetWorldDEMDataSet():
    '''Get gma default world DEM dataset.'''
    MapDir = os.path.dirname(os.path.abspath(__file__))
    
    WorldPath = f'{MapDir}/data/raster/ELE_Global_GEBCO.tif'

    WorldDS = RasterOpen(WorldPath)

    return WorldDS

def GetSystemFonts():
    '''Returns a list of all font names that can be set in the current system!'''

    return set([f.name for f in fmg.fontManager.ttflist])
