# -*- coding: utf-8 -*-

import os
from ..algorithm.core.dataio import *
from .utils import fmg, plt


def GetWorldDataSource():
    '''Get gma default world DataSource.'''
    print('Warning: This function is no longer being updated and will be removed in a future version! Please use GetWorldCountryLayer instead!')
    MapDir = os.path.dirname(os.path.abspath(__file__))
    
    WorldPath = f'{MapDir}/data/vector/GMA_World_Country_50m.shp'

    WorldDS = VectorOpen(WorldPath)

    return WorldDS

def GetWorldCountryLayer():
    '''Get gma default world country Layer.'''
    MapDir = os.path.dirname(os.path.abspath(__file__))
    
    WorldPath = f'{MapDir}/data/vector/GMA_World_Country_50m.shp'

    WorldDS = VectorOpen(WorldPath)

    WorldLayer = WorldDS.GetLayer(0)

    return WorldLayer

def GetWorldLandLayer():
    '''Get gma default world land Layer.'''
    MapDir = os.path.dirname(os.path.abspath(__file__))
    
    WorldPath = f'{MapDir}/data/vector/GMA_World_Land_50m.shp'

    WorldDS = VectorOpen(WorldPath)

    WorldLayer = WorldDS.GetLayer(0)

    return WorldLayer

def GetWorldOceanLayer():
    '''Get gma default world ocean Layer.'''
    MapDir = os.path.dirname(os.path.abspath(__file__))
    
    WorldPath = f'{MapDir}/data/vector/GMA_World_Ocean_50m.shp'

    WorldDS = VectorOpen(WorldPath)

    WorldLayer = WorldDS.GetLayer(0)

    return WorldLayer

def GetWorldRiverLayer():
    '''Get gma default world river Layer.'''
    MapDir = os.path.dirname(os.path.abspath(__file__))
    
    WorldPath = f'{MapDir}/data/vector/GMA_World_River_50m.shp'

    WorldDS = VectorOpen(WorldPath)

    WorldLayer = WorldDS.GetLayer(0)

    return WorldLayer

def GetWorldDEMDataSet():
    '''Get gma default world DEM DataSet.'''
    MapDir = os.path.dirname(os.path.abspath(__file__))
    
    WorldPath = f'{MapDir}/data/raster/ELE_Global_GEBCO.tif'

    WorldDS = RasterOpen(WorldPath)

    return WorldDS

def GetSystemFonts(ShowFonts = False):
    '''Returns a list of all font names that can be set in the current system!'''
    Fonts = set([f.name for f in fmg.fontManager.ttflist if '-' not in f.name])
    
    if ShowFonts == True:
        # 计算每个色带在图中的高度和宽度
        NRows = len(Fonts)
        
        # 绘制所有色带
        Fig, Axes = plt.subplots(nrows = NRows, figsize = (10, int(0.35 * NRows)), dpi = 300)
        Text = 'Geographic and Meteorological Analysis!'
        for ax, Font in zip(Axes, Fonts):
            try:
                ax.text(0, 0.5, Text, va = 'center', ha = 'left', 
                        fontsize = 10, font = Font)
                ax.text(1, 0.5, Font, va = 'center', ha = 'right', 
                        fontsize = 10, font = 'Times New Roman')
                ax.set_yticks([])
                ax.set_xticks([])
                for spine in ax.spines.values():
                    spine.set_linewidth(0)
            except:
                continue
        
        # 去除图形周围的空白
        plt.tight_layout()
        plt.show()
    
    return Fonts

def GetPreDefinedCMaps(PlotCMap = False):
    '''Display a pre-defined color map in matplotlib and return its name!'''
    # 获取所有的色带
    CMaps = [m for m in plt.colormaps() if not m.endswith("_r")]
    
    # 计算每个色带在图中的高度和宽度
    if PlotCMap == True:
        NRows = len(CMaps)
        Gradient = np.linspace(0, 1, 256)
        Gradient = np.vstack((Gradient, Gradient))
        
        # 绘制所有色带
        Fig, Axes = plt.subplots(nrows = NRows, figsize = (8, int(0.5 * NRows)), dpi = 200)
        
        for ax, Name in zip(Axes, CMaps):
            # cmap = cm.get_cmap(name)
        
            ax.imshow(Gradient, aspect = 'auto', cmap = Name)
            ax.text(1.01, 0.5, Name, va = 'center', ha = 'left', fontsize = 10,
                    transform = ax.transAxes, font = 'Times New Roman')
            ax.set_yticks([])
            ax.set_xticks([])
            for spine in ax.spines.values():
                spine.set_linewidth(0.3)
        
        # 去除图形周围的空白
        plt.tight_layout()
        plt.show()

    return CMaps
    
