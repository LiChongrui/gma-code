# -*- coding: utf-8 -*-

from ..algorithm.dataio.io import OpenRaster, OpenVector
from .utils import fmg, plt
from ..algorithm.core.iplib import np, os

def GetWorldDataSource():
    '''Get gma default world DataSource.'''
    print('Warning: This function is no longer being updated and will be removed in a future version! Please use inres.WorldLayer.Country instead!')
    MapDir = os.path.dirname(os.path.abspath(__file__))
    
    WorldPath = f'{MapDir}/data/vector/GMA_World_Country_50m.shp'

    WorldDS = OpenVector(WorldPath)

    return WorldDS

def GetWorldDEMDataSet():
    '''Get gma default world DEM DataSet.'''
    print('Warning: This function is no longer being updated and will be removed in a future version! Please use inres.WorldDataSet.DEM instead!')
    MapDir = os.path.dirname(os.path.abspath(__file__))
    
    WorldPath = f'{MapDir}/data/raster/GMA_World_DEM_GEBCO.jp2'

    WorldDS = OpenRaster(WorldPath)

    return WorldDS

class WorldLayer:
    '''Open the world Layer provided by gma.'''
    def __init__(self):
        '''Initialize default parameters.'''
        MapDir = os.path.dirname(os.path.abspath(__file__))
        self._Path = f'{MapDir}/data/vector/'
        
    @property
    def Country(self):
        '''Get gma default world country Layer.'''
        self._WorldPath = self._Path + 'GMA_World_Country_50m.shp'
        return self._OpenLayer()

    @property
    def Land(self):
        '''Get gma default world land Layer.'''
        self._WorldPath = self._Path + 'GMA_World_Land_50m.shp'
        return self._OpenLayer()
    
    @property
    def Ocean(self):
        '''Get gma default world ocean Layer.'''
        self._WorldPath = self._Path + 'GMA_World_Ocean_50m.shp'
        return self._OpenLayer()    

    @property
    def River(self):
        '''Get gma default world river Layer.'''
        self._WorldPath = self._Path + 'GMA_World_River_50m.shp'
        return self._OpenLayer() 
    
    @property
    def Lake(self):
        '''Get gma default world lake Layer.'''
        self._WorldPath = self._Path + 'GMA_World_Lake_50m.shp'
        return self._OpenLayer() 
        
    def _OpenLayer(self):
        WorldDS = OpenVector(self._WorldPath)
        WorldLayer = WorldDS.GetLayer(0)  
        return WorldLayer
    
class WorldDataSet:
    '''Open the world DataSet provided by gma.'''
    def __init__(self):
        '''Initialize default parameters.'''
        MapDir = os.path.dirname(os.path.abspath(__file__))
        self._Path = f'{MapDir}/data/raster/'    
    
    @property
    def DEM(self):
        '''Get gma default world DEM DataSet.'''
        self._WorldPath = self._Path + 'GMA_World_DEM_GEBCO.jp2'
        return self._OpenDataSet() 
    
    @property
    def NaturalEarth(self):
        '''Get gma default world n atural earth (Cross-blended Hypsometric Tints) DataSet.'''
        self._WorldPath = self._Path + 'GMA_World_NaturalEarth.webp'
        return self._OpenDataSet() 
    
        
    def _OpenDataSet(self):
        WorldDS = OpenRaster(self._WorldPath) 
        return WorldDS
    

def GetSystemFonts(ShowFonts = False):
    '''
    Returns a list of all font names that can be set in the current system!
    
    **Optional
    ----------
    PlotCMap = bool. Default False.
        Whether to preview the system font.
        
    Returns
    ----------
    Type: set.
        
    '''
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
    '''
    Display a pre-defined color map in matplotlib and return its name!
    
    **Optional
    ----------
    PlotCMap = bool. Default False.
        Whether to plot the default color map.  

    Returns
    ----------
    Type: set.
    
    '''
    # 获取所有的色带
    CMaps = {m for m in plt.colormaps() if not m.endswith("_r")}
    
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
    
