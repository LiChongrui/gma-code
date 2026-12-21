# -*- coding: utf-8 -*-
'''内置资源：世界底图与标记形状。'''

from . import np, mpath, GMA_Data, open_file, open_raster


class MarkerPath:
    '''
    A factory of custom marker shapes. Every shape is a method that returns a
    matplotlib.path.Path, so the result can be given to pointmarkers of GeometryStyles
    or to matplotlib directly. Main entry: from gma.carto import inres.

    Members -------- Flower: method.
        A six petal flower.

    Spiral: method.
        A two turn spiral, the radius grows with the angle.

    Heart: method.
        A heart, normalized to [-1, 1] before scaling.

    Gear: method.
        A gear wheel, the teeth are given by counts and radii.

    Infinity: method.
        An infinity sign, the lemniscate of Gerono.
    '''
    def Flower(self, size = 1.0):
        # 创建花瓣形状
        '''A petal-shaped marker.'''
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

    def Spiral(self, size = 1.0):
        # 创建螺旋形状
        '''A spiral marker.'''
        t = np.linspace(0, 4*np.pi, 50)
        r = 0.1 + 0.4*t/(4*np.pi)
        x = r * np.cos(t) * size
        y = r * np.sin(t) * size
        vertices = np.column_stack([x, y])
        codes = [mpath.Path.MOVETO] + [mpath.Path.LINETO] * (len(vertices)-1)
        return mpath.Path(vertices, codes)

    def Heart(self, size = 1.0):
        '''A heart-shaped marker.'''
        t = np.linspace(0, 2*np.pi, 100)
        x = 16 * np.sin(t) ** 3
        y = 13 * np.cos(t) - 5 * np.cos(2*t) - 2 * np.cos(3*t) - np.cos(4*t)
        # 归一化到 [-1, 1] 范围后按 size 缩放
        x = x / 16 * size
        y = y / 13 * size
        vertices = np.column_stack([x, y])
        codes = [mpath.Path.MOVETO] + [mpath.Path.LINETO] * (len(vertices)-1)
        return mpath.Path(vertices, codes)

    def Gear(self, n_teeth = 8, outer_r = 1.0, inner_r = 0.7, tooth_depth = 0.2):
        # 齿轮标记
        '''A gear-shaped marker.'''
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

    def Infinity(self, size = 1.0):
        '''An infinity-shaped marker.'''
        t = np.linspace(0, 2*np.pi, 50)
        # 无穷大曲线的参数方程
        x = np.sin(t)
        y = np.sin(2 * t) / 2

        # 缩放和调整位置
        x = x * 0.8 * size
        y = y * 0.8 * size

        vertices = np.column_stack([x, y])
        codes = [mpath.Path.MOVETO] + [mpath.Path.LINETO] * (len(vertices)-1)
        return mpath.Path(vertices, codes)

class WorldLayer:
    '''
    The built-in world base layers of gma, all opened from the 50m world file
    geodatabase shipped with the package and in WGS 84.
    '''
    def __init__(self):
        '''
        Each member is a property that returns a fresh Layer, so it can be given to
        MapFrame.add_vector directly. Main entry: from gma.carto import inres.

        Members -------- Country: Layer.
            GMA_World_Country_50m, 239 country polygons.

        Land: Layer.
            GMA_World_Land_50m, the land polygons.

        Ocean: Layer.
            GMA_World_Ocean_50m, the ocean polygons.

        River: Layer.
            GMA_World_River_50m, the river lines.

        Lake: Layer.
            GMA_World_Lake_50m, 412 lake polygons.
        '''
        self._path = f'{GMA_Data}/world.gdb.zip'

    def _open_gdb_(self):
        '''打开内置的世界底图数据库。'''
        gdb = getattr(self, '_gdb', None)
        if not gdb:
            gdb = open_file(self._path)
            self._gdb = gdb
        return gdb

    def _get_(self, name):
        '''按名称取内置图层。'''
        gdb = self._open_gdb_()
        return gdb.get_layer(name)

    @property
    def Country(self):
        '''Get gma default world country Layer.'''
        return self._get_('GMA_World_Country_50m')

    @property
    def Land(self):
        '''Get gma default world land Layer.'''
        return self._get_('GMA_World_Land_50m')

    @property
    def Ocean(self):
        '''Get gma default world ocean Layer.'''
        return self._get_('GMA_World_Ocean_50m')

    @property
    def River(self):
        '''Get gma default world river Layer.'''
        return self._get_('GMA_World_River_50m')

    @property
    def Lake(self):
        '''Get gma default world lake Layer.'''
        return self._get_('GMA_World_Lake_50m')

class WorldDataset:
    '''
    The built-in world base datasets of gma.
    '''
    def __init__(self):
        '''
        Each member is a property that opens a raster with open_raster, so it can be
        given to MapFrame.add_raster directly. Main entry: from gma.carto import inres.

        Members -------- DEM: Dataset.
            GMA_World_DEM_GEBCO, a single band global elevation, 900 x 1800 cells.

        NaturalEarth: Dataset.
            GMA_World_NaturalEarth, three bands of cross-blended hypsometric tints, 3600
            x 1800 cells.
        '''
        self._path = f'{GMA_Data}/'

    @property
    def DEM(self):
        '''Get gma default world DEM Dataset.'''
        return open_raster(self._path + 'GMA_World_DEM_GEBCO.jp2')

    @property
    def NaturalEarth(self):
        '''
        Get gma default world n atural earth (Cross-blended Hypsometric Tints) Dataset.
        '''
        return open_raster(self._path + 'GMA_World_NaturalEarth.webp')

