# -*- coding: utf-8 -*-

from .base import np, os, cached_property, fmg, plt, mpath, ReadRaster, ReadVector

class MarkerPath:
    """创建自定义标记形状"""
    @cached_property
    def Flower(self, size=1.0):
        # 创建花瓣形状
        vertices = []
        n_petals = 6
        for i in range(n_petals):
            # 花瓣外缘
            angle1 = 2*np.pi*i/n_petals
            angle2 = 2*np.pi*(i+0.5)/n_petals
            angle3 = 2*np.pi*(i+1)/n_petals
            
            vertices.append((0, 0))  # 中心点
            vertices.append((size*np.cos(angle1), size*np.sin(angle1)))
            vertices.append((0.7*size*np.cos(angle2), 0.7*size*np.sin(angle2)))
            vertices.append((size*np.cos(angle3), size*np.sin(angle3)))
        
        codes = []
        for i in range(n_petals):
            codes.extend([mpath.Path.MOVETO, mpath.Path.LINETO, 
                          mpath.Path.LINETO, mpath.Path.LINETO])
        
        return mpath.Path(vertices, codes)
        
    @cached_property
    def Spiral(self, size=1.0):  
        # 创建螺旋形状
        t = np.linspace(0, 4*np.pi, 50)
        r = 0.1 + 0.4*t/(4*np.pi)
        x = r * np.cos(t) * size
        y = r * np.sin(t) * size
        vertices = np.column_stack([x, y])
        codes = [mpath.Path.MOVETO] + [mpath.Path.LINETO] * (len(vertices)-1)
        return mpath.Path(vertices, codes)
    
    @cached_property
    def Heart(self):
        # 心形标记
        t = np.linspace(0, 2*np.pi, 100)
        x = 16 * np.sin(t) ** 3
        y = 13 * np.cos(t) - 5 * np.cos(2*t) - 2 * np.cos(3*t) - np.cos(4*t)
        # 归一化到 [-1, 1] 范围
        x = x / 16
        y = y / 13
        vertices = np.column_stack([x, y])
        codes = [mpath.Path.MOVETO] + [mpath.Path.LINETO] * (len(vertices)-1)
        return mpath.Path(vertices, codes)
    
    @cached_property
    def Gear(self, n_teeth = 8, outer_r = 1.0, inner_r = 0.7, tooth_depth = 0.2):
        # 齿轮标记
        vertices = []
        for i in range(n_teeth):
            # 齿根
            angle1 = 2 * np.pi * i / n_teeth
            x1 = inner_r * np.cos(angle1)
            y1 = inner_r * np.sin(angle1)
            vertices.append([x1, y1])
            
            # 齿尖
            angle2 = 2 * np.pi * (i + 0.25) / n_teeth
            x2 = (outer_r + tooth_depth) * np.cos(angle2)
            y2 = (outer_r + tooth_depth) * np.sin(angle2)
            vertices.append([x2, y2])
            
            # 齿根
            angle3 = 2 * np.pi * (i + 0.5) / n_teeth
            x3 = inner_r * np.cos(angle3)
            y3 = inner_r * np.sin(angle3)
            vertices.append([x3, y3])
        
        vertices.append(vertices[0])  # 闭合路径
        codes = [mpath.Path.MOVETO] + [mpath.Path.LINETO] * (len(vertices)-1)
        return mpath.Path(vertices, codes)
    
    @cached_property
    def Infinity(self):
        # 无穷大符号标记
        t = np.linspace(0, 2*np.pi, 50)
        # 无穷大曲线的参数方程
        x = np.sin(t)
        y = np.sin(2 * t) / 2
        
        # 缩放和调整位置
        x = x * 0.8
        y = y * 0.8
        
        vertices = np.column_stack([x, y])
        codes = [mpath.Path.MOVETO] + [mpath.Path.LINETO] * (len(vertices)-1)
        return mpath.Path(vertices, codes)

class WorldLayer:
    '''Open the world Layer provided by gma.'''
    def __init__(self):
        '''Initialize default parameters.'''
        MapDir = os.path.dirname(os.path.abspath(__file__))
        self._Path = f'{MapDir}/data/vector/'
        
    @cached_property
    def Country(self):
        '''Get gma default world country Layer.'''
        self._WorldPath = self._Path + 'GMA_World_Country_50m.shp'
        return self._OpenLayer()

    @cached_property
    def Land(self):
        '''Get gma default world land Layer.'''
        self._WorldPath = self._Path + 'GMA_World_Land_50m.shp'
        return self._OpenLayer()
    
    @cached_property
    def Ocean(self):
        '''Get gma default world ocean Layer.'''
        self._WorldPath = self._Path + 'GMA_World_Ocean_50m.shp'
        return self._OpenLayer()    

    @cached_property
    def River(self):
        '''Get gma default world river Layer.'''
        self._WorldPath = self._Path + 'GMA_World_River_50m.shp'
        return self._OpenLayer() 
    
    @cached_property
    def Lake(self):
        '''Get gma default world lake Layer.'''
        self._WorldPath = self._Path + 'GMA_World_Lake_50m.shp'
        return self._OpenLayer() 
        
    def _OpenLayer(self):
        WorldLayer = ReadVector(self._WorldPath)
        return WorldLayer
    
class WorldDataSet:
    '''Open the world DataSet provided by gma.'''
    def __init__(self):
        '''Initialize default parameters.'''
        MapDir = os.path.dirname(os.path.abspath(__file__))
        self._Path = f'{MapDir}/data/raster/'    
    
    @cached_property
    def DEM(self):
        '''Get gma default world DEM DataSet.'''
        self._WorldPath = self._Path + 'GMA_World_DEM_GEBCO.jp2'
        return self._OpenDataSet() 
    
    @cached_property
    def NaturalEarth(self):
        '''Get gma default world n atural earth (Cross-blended Hypsometric Tints) DataSet.'''
        self._WorldPath = self._Path + 'GMA_World_NaturalEarth.webp'
        return self._OpenDataSet() 
    
        
    def _OpenDataSet(self):
        WorldDS = ReadRaster(self._WorldPath) 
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
    
