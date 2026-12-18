# -*- coding: utf-8 -*-

from .base import np, fmg, plt, mpath, GMA_Data, Open, ReadRaster

class MarkerPath:
    """创建自定义标记形状"""
    @property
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
        
    @property
    def Spiral(self, size=1.0):  
        # 创建螺旋形状
        t = np.linspace(0, 4*np.pi, 50)
        r = 0.1 + 0.4*t/(4*np.pi)
        x = r * np.cos(t) * size
        y = r * np.sin(t) * size
        vertices = np.column_stack([x, y])
        codes = [mpath.Path.MOVETO] + [mpath.Path.LINETO] * (len(vertices)-1)
        return mpath.Path(vertices, codes)
    
    @property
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
    
    @property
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
    
    @property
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
        path = f'{GMA_Data}/world.gdb.zip'
        self._gdb = Open(path)
  
    @property
    def Country(self):
        '''Get gma default world country Layer.'''
        return self._gdb.GetLayer('GMA_World_Country_50m')

    @property
    def Land(self):
        '''Get gma default world land Layer.'''
        return self._gdb.GetLayer('GMA_World_Land_50m')
    
    @property
    def Ocean(self):
        '''Get gma default world ocean Layer.'''
        return self._gdb.GetLayer('GMA_World_Ocean_50m')

    @property
    def River(self):
        '''Get gma default world river Layer.'''
        return self._gdb.GetLayer('GMA_World_River_50m')
    
    @property
    def Lake(self):
        '''Get gma default world lake Layer.'''
        return self._gdb.GetLayer('GMA_World_Lake_50m')
        
class WorldDataSet:
    '''Open the world DataSet provided by gma.'''
    def __init__(self):
        '''Initialize default parameters.'''
        self._path = f'{GMA_Data}/'
    
    @property
    def DEM(self):
        '''Get gma default world DEM DataSet.'''
        return ReadRaster(self._path + 'GMA_World_DEM_GEBCO.jp2')
    
    @property
    def NaturalEarth(self):
        '''Get gma default world n atural earth (Cross-blended Hypsometric Tints) DataSet.'''
        return ReadRaster(self._path + 'GMA_World_NaturalEarth.tif')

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
    import warnings

    # 方法2: 只抑制特定的字体警告
    warnings.filterwarnings("ignore", message=".*Glyph.*missing from font.*")

    fonts = {f.name for f in fmg.fontManager.ttflist if '-' not in f.name}
    text = 'Geographic and Meteorological Analysis!'
    if ShowFonts == True:
        # 计算每个色带在图中的高度和宽度
        n_rows = len(fonts)
        
        # 绘制所有色带
        fig, all_ax = plt.subplots(nrows = n_rows, figsize = (10, int(0.35 * n_rows)), dpi = 300)
        for ax, font in zip(all_ax, fonts):
            ax.text(0, 0.5, text, va = 'center', ha = 'left', 
                    fontsize = 10, font = font)
            ax.text(1, 0.5, font, va = 'center', ha = 'right', 
                    fontsize = 10, font = 'Times New Roman')
            ax.set_yticks([])
            ax.set_xticks([])
            for spine in ax.spines.values():
                spine.set_linewidth(0)
    
        # 去除图形周围的空白
        plt.tight_layout()
        plt.show()
    
    return fonts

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
    cmaps = {m for m in plt.colormaps() if not m.endswith("_r")}
    
    # 计算每个色带在图中的高度和宽度
    if PlotCMap == True:
        l = len(cmaps)
        n_rows = l // 2 + l % 2
        n_columns = 2

        gradient = np.linspace(0, 1, 256)
        gradient = np.vstack((gradient, gradient))
        
        # 绘制所有色带
        fig, all_ax = plt.subplots(nrows = n_rows, ncols = n_columns, figsize = (8, int(0.4 * n_rows)), dpi = 200)

        for ax, name in zip(all_ax.flat, cmaps):
 
            ax.imshow(gradient, aspect = 'auto', cmap = name)
            ax.text(1.01, 0.5, name, va = 'center', ha = 'left', fontsize = 10,
                    transform = ax.transAxes, font = 'Times New Roman')
            ax.set_yticks([])
            ax.set_xticks([])
            for spine in ax.spines.values():
                spine.set_linewidth(0.3)
        
        # 去除图形周围的空白
        plt.tight_layout()
        plt.show()

    return cmaps
    
