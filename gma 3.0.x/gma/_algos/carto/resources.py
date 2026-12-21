# -*- coding: utf-8 -*-
'''内置资源：世界底图、标记形状与标记登记表。'''

from . import (np, mpath, mtransforms, error, const, GMA_Data, open_file,
               open_raster)
from .utils import PlotMarkerStyle


class MarkerPathBase(PlotMarkerStyle):
    '''Base class of a marker shape, a matplotlib marker that carries its name.'''

    def __init__(self, size = 1.0, rotate = 0.0):
        '''
        Create the shared state of a marker shape.

        Optional
        --------
        size = float. Default 1.0.
            The extent of the shape, from its centre to the farthest vertex. A
            custom marker is rescaled to the marker box when it is drawn, so the
            drawn size comes from pointsizes of the geometry style, not here.

        rotate = float. Default 0.0.
            The rotation in degrees, counter clockwise from the upright shape.

        Attributes
        ----------
        name: str.
            The member name of the shape, the class name without its prefix.

        vertices: array.
            The vertex array of the shape, after size and rotation are applied.

        codes: array.
            The path code of every vertex.
        '''

        route = self._build_()
        route = self._fit_(route, size, rotate)

        ## 基类只认路径，标记名由 name 单独给出，str 才有可读名字
        super().__init__(route)

        self._size = size
        self._rotate = rotate

    def __str__(self):
        return self.name

    __repr__ = __str__

    def __eq__(self, other):
        if type(self) is not type(other):
            return NotImplemented

        same = np.array_equal(self.vertices, other.vertices)

        return same

    def __hash__(self):
        vertices = self.vertices
        key = (type(self).__name__, vertices.shape, vertices.tobytes())

        return hash(key)

    @property
    def name(self):
        '''形状的成员名，取自类名去掉前缀。'''
        cls_name = type(self).__name__
        name = cls_name[len('Marker'):]

        return name

    @property
    def vertices(self):
        '''形状的顶点数组。'''
        return self._path.vertices

    @property
    def codes(self):
        '''形状每个顶点的路径码。'''
        return self._path.codes

    def _build_(self):
        '''由子类实现：返回未缩放的形状路径。'''
        raise NotImplementedError('A marker shape needs a _build_ method.')

    def _fit_(self, path, size, rotate):
        '''把路径归一到 size，再按角度旋转。'''
        vertices = np.asarray(path.vertices, dtype = float)

        extent = np.abs(vertices).max()
        if extent:
            vertices = vertices / extent * size

        if rotate:
            transform = mtransforms.Affine2D().rotate_deg(rotate)
            vertices = transform.transform(vertices)

        route = mpath.Path(vertices, path.codes)

        return route


class MarkerFlower(MarkerPathBase):
    '''A flower, a ring of petals around a shared centre.'''

    def __init__(self, petals = 6, waist = 0.7, points = 120, **kwargs):
        '''
        Create a flower marker.

        Optional
        --------
        petals = int. Default 6.
            The number of petals, at least three.

        waist = float. Default 0.7.
            The radius of the notch between two petals, as a fraction of the
            radius of a petal tip.

        points = int. Default 120.
            The number of vertices along the curve, at least three.

        **kwargs
            Other parameters of MarkerPathBase, such as size and rotate.
        '''

        if petals < 3:
            raise error.ParameterError(f'A flower needs at least 3 petals, got '
                                       f'{petals!r}.')

        if points < 3:
            raise error.ParameterError(f'A flower needs at least 3 points, got '
                                       f'{points!r}.')

        self._petals = petals
        self._waist = waist
        self._points = points

        super().__init__(**kwargs)

    def _build_(self):
        '''花瓣半径随角度按余弦起伏，峰为花瓣尖、谷为花瓣间的凹口。'''
        theta = np.linspace(0, 2 * np.pi, self._points)
        swell = (1 + np.cos(self._petals * theta)) / 2
        radius = self._waist + (1 - self._waist) * swell

        vertices = np.column_stack([radius * np.cos(theta),
                                    radius * np.sin(theta)])
        codes = [mpath.Path.MOVETO] + [mpath.Path.LINETO] * (len(vertices) - 1)

        route = mpath.Path(vertices, codes)

        return route


class MarkerSpiral(MarkerPathBase):
    '''A spiral, the radius grows with the angle.'''

    def __init__(self, turns = 2, points = 50, start = 0.1, **kwargs):
        '''
        Create a spiral marker.

        Optional
        --------
        turns = float. Default 2.0.
            The number of turns, may be fractional.

        points = int. Default 50.
            The number of vertices along the curve, at least three.

        start = float. Default 0.1.
            The radius at the innermost point, as a fraction of the outermost.

        **kwargs
            Other parameters of MarkerPathBase, such as size and rotate.
        '''

        if turns <= 0:
            raise error.ParameterError(f'A spiral needs turns above 0, got '
                                       f'{turns!r}.')

        if points < 3:
            raise error.ParameterError(f'A spiral needs at least 3 points, got '
                                       f'{points!r}.')

        self._turns = turns
        self._points = points
        self._start = start

        super().__init__(**kwargs)

    def _build_(self):
        '''按圈数采样螺旋线，半径从内圈线性增到外圈。'''
        theta = np.linspace(0, 2 * np.pi * self._turns, self._points)
        ratio = theta / theta[-1]
        radius = self._start + (1 - self._start) * ratio

        vertices = np.column_stack([radius * np.cos(theta),
                                    radius * np.sin(theta)])
        codes = [mpath.Path.MOVETO] + [mpath.Path.LINETO] * (len(vertices) - 1)

        route = mpath.Path(vertices, codes)

        return route


class MarkerHeart(MarkerPathBase):
    '''A heart, two lobes at the top and a point at the bottom.'''

    def __init__(self, points = 100, **kwargs):
        '''
        Create a heart marker.

        Optional
        --------
        points = int. Default 100.
            The number of vertices along the curve, at least three.

        **kwargs
            Other parameters of MarkerPathBase, such as size and rotate.
        '''

        if points < 3:
            raise error.ParameterError(f'A heart needs at least 3 points, got '
                                       f'{points!r}.')

        self._points = points

        super().__init__(**kwargs)

    def _build_(self):
        '''按参数曲线采样心形。'''
        theta = np.linspace(0, 2 * np.pi, self._points)
        x = 16 * np.sin(theta) ** 3
        y = (13 * np.cos(theta) - 5 * np.cos(2 * theta)
             - 2 * np.cos(3 * theta) - np.cos(4 * theta))

        vertices = np.column_stack([x, y])
        codes = [mpath.Path.MOVETO] + [mpath.Path.LINETO] * (len(vertices) - 1)

        route = mpath.Path(vertices, codes)

        return route


class MarkerGear(MarkerPathBase):
    '''A gear wheel, teeth of a given count around a ring.'''

    def __init__(self, teeth = 8, radius = 1.0, inner = 0.7, depth = 0.2,
        **kwargs):
        '''
        Create a gear marker.

        Optional
        --------
        teeth = int. Default 8.
            The number of teeth, at least three.

        radius = float. Default 1.0.
            The radius of the ring that the teeth sit on.

        inner = float. Default 0.7.
            The radius of the tooth root, as a fraction of radius.

        depth = float. Default 0.2.
            The height of a tooth above the ring, as a fraction of radius.

        **kwargs
            Other parameters of MarkerPathBase, such as size and rotate.
        '''

        if teeth < 3:
            raise error.ParameterError(f'A gear needs at least 3 teeth, got '
                                       f'{teeth!r}.')

        self._teeth = teeth
        self._radius = radius
        self._inner = inner
        self._depth = depth

        super().__init__(**kwargs)

    def _build_(self):
        '''按齿数在齿根圆与齿尖圆之间往返，得到齿轮轮廓。'''
        root = self._radius * self._inner
        tip = self._radius * (1 + self._depth)
        step = 2 * np.pi / self._teeth
        vertices = []

        for i in range(self._teeth):
            ## 一个齿：齿根 -> 齿尖 -> 下一个齿根
            angles = ((i, root), (i + 0.25, tip), (i + 0.5, root))
            for angle, radius in angles:
                theta = angle * step
                vertices.append([radius * np.cos(theta),
                                 radius * np.sin(theta)])

        vertices.append(vertices[0])
        codes = [mpath.Path.MOVETO] + [mpath.Path.LINETO] * (len(vertices) - 1)

        route = mpath.Path(vertices, codes)

        return route


class MarkerInfinity(MarkerPathBase):
    '''An infinity sign, the lemniscate of Gerono.'''

    def __init__(self, height = 0.8, points = 50, **kwargs):
        '''
        Create an infinity marker.

        Optional
        --------
        height = float. Default 0.8.
            The height of the two lobes, as a fraction of the width of the sign.

        points = int. Default 50.
            The number of vertices along the curve, at least three.

        **kwargs
            Other parameters of MarkerPathBase, such as size and rotate.
        '''

        if points < 3:
            raise error.ParameterError(f'An infinity sign needs at least 3 points, '
                                       f'got {points!r}.')

        self._height = height
        self._points = points

        super().__init__(**kwargs)

    def _build_(self):
        '''按参数曲线采样双纽线，宽度归一到两个单位。'''
        theta = np.linspace(0, 2 * np.pi, self._points)
        x = np.sin(theta)
        y = 0.5 * self._height * np.sin(2 * theta)

        vertices = np.column_stack([x, y])
        codes = [mpath.Path.MOVETO] + [mpath.Path.LINETO] * (len(vertices) - 1)

        route = mpath.Path(vertices, codes)

        return route


class MarkerPin(MarkerPathBase):
    '''A map pin, a round head over a tapering tail that ends in a tip.'''

    def __init__(self, head = 0.6, points = 24, **kwargs):
        '''
        Create a pin marker.

        Optional
        --------
        head = float. Default 0.6.
            The radius of the head, as a fraction of the half height of the pin.

        points = int. Default 24.
            The number of vertices along the arc of the head, at least three.

        **kwargs
            Other parameters of MarkerPathBase, such as size and rotate.
        '''

        if not 0 < head < 1:
            raise error.ParameterError('A pin needs a head above 0 and below 1, '
                                       f'got {head!r}.')

        if points < 3:
            raise error.ParameterError(f'A pin needs at least 3 points, got '
                                       f'{points!r}.')

        self._head = head
        self._points = points

        super().__init__(**kwargs)

    def _build_(self):
        '''头部画 300 度圆弧，尾部用两段二次贝塞尔收向针尖。'''
        head = self._head
        centre = np.array([0, 1 - head])
        theta = np.linspace(np.radians(-60), np.radians(240), self._points)
        arc = np.column_stack([centre[0] + head * np.cos(theta),
                               centre[1] + head * np.sin(theta)])

        ## 圆弧两端各引一条向内收的曲线到针尖，底部的缺口由这两条曲线闭合
        tail = np.linspace(0, 1, 6)[:, None]
        taper = (1 - tail) ** 2, 2 * (1 - tail) * tail, tail ** 2
        tip = np.array([0.0, -1.0])

        left = np.array([arc[-1][0] * 0.35, 0.5 * (arc[-1][1] + tip[1])])
        left_tail = (taper[0] * arc[-1] + taper[1] * left + taper[2] * tip)

        right = np.array([arc[0][0] * 0.35, 0.5 * (arc[0][1] + tip[1])])
        right_tail = (taper[0] * tip + taper[1] * right + taper[2] * arc[0])

        vertices = np.vstack([arc, left_tail[1:], right_tail[1:]])
        codes = [mpath.Path.MOVETO] + [mpath.Path.LINETO] * (len(vertices) - 1)

        route = mpath.Path(vertices, codes)

        return route


class MarkerStar(MarkerPathBase):
    '''A star, the points alternate between an outer and an inner radius.'''

    def __init__(self, points = 5, inner = 0.38, **kwargs):
        '''
        Create a star marker.

        Optional
        --------
        points = int. Default 5.
            The number of points of the star, at least three.

        inner = float. Default 0.38.
            The radius of the inner corners, as a fraction of the outer radius.

        **kwargs
            Other parameters of MarkerPathBase, such as size and rotate.
        '''

        if points < 3:
            raise error.ParameterError(f'A star needs at least 3 points, got '
                                       f'{points!r}.')

        self._points = points
        self._inner = inner

        super().__init__(**kwargs)

    def _build_(self):
        '''外顶点与内顶点交替，第一点在正上方。'''
        index = np.arange(2 * self._points)
        theta = index * np.pi / self._points + np.pi / 2
        radius = np.where(index % 2 == 0, 1.0, self._inner)

        vertices = np.column_stack([radius * np.cos(theta),
                                    radius * np.sin(theta)])
        vertices = np.vstack([vertices, vertices[:1]])
        codes = [mpath.Path.MOVETO] + [mpath.Path.LINETO] * (len(vertices) - 1)

        route = mpath.Path(vertices, codes)

        return route


## 标记形状名表：按成员名给出标记类，pointmarkers 可按类名取用
@const
class MarkerPath:
    '''
    Catalog of the built-in marker shapes. Every member is a marker class, so
    instantiate the member where matplotlib takes a marker, or give the instance
    to pointmarkers of a geometry style. Main entry: from gma.carto import inres.

    Each member documents the whole parameter set it takes, with the defaults of
    that member.

    Members
    --------
    Flower: MarkerFlower.
        A ring of petals around a shared centre.

    Gear: MarkerGear.
        A gear wheel, teeth of a given count around a ring.

    Heart: MarkerHeart.
        A heart, two lobes at the top and a point at the bottom.

    Infinity: MarkerInfinity.
        An infinity sign, the lemniscate of Gerono.

    Pin: MarkerPin.
        A map pin, a round head over a tapering tail that ends in a tip.

    Spiral: MarkerSpiral.
        A spiral, the radius grows with the angle.

    Star: MarkerStar.
        A star, the points alternate between an outer and an inner radius.
    '''

    Flower = MarkerFlower
    Gear = MarkerGear
    Heart = MarkerHeart
    Infinity = MarkerInfinity
    Pin = MarkerPin
    Spiral = MarkerSpiral
    Star = MarkerStar


## 标记登记表：名字 -> 标记类；名字统一取类名，由名表派生，避免两处维护
def _markers_table_():
    '''由名表派生标记登记表。'''
    table = {}
    for name in dir(MarkerPath):
        if name.startswith('_'):
            continue

        marker = getattr(MarkerPath, name)
        if isinstance(marker, type):
            table[marker.__name__] = marker

    return table

MARKERS = _markers_table_()

def register_marker(*markers, overwrite = False):
    '''
    Register marker shape classes, so pointmarkers of a geometry style finds them
    by class name.

    Use it for your own shape: subclass MarkerPathBase, implement _build_ to
    return an mpath.Path, give the class a name, then register it. The class name
    is the key, the same rule as the built-in catalog.

    Parameters
    ----------
    *markers: type.
        The marker shape classes. Each one needs a _build_ method, see
        MarkerPathBase.

    Optional
    --------
    overwrite = bool. Default False.
        Whether a class may take a name that is already registered. Default(False)
        raises, so a typo in a class name does not silently shadow a built-in
        shape.

    Returns
    --------
    tuple of str
        The registered names.
    '''
    names = []
    for marker in markers:
        if not isinstance(marker, type):
            raise error.ParameterError(f'A marker needs to be a class, got '
                                       f'{marker!r}.')

        if not callable(getattr(marker, '_build_', None)):
            raise error.ParameterError(f'Marker {marker.__name__!r} needs a '
                                       '_build_ method.')

        name = marker.__name__
        if name in MARKERS and MARKERS[name] is not marker and not overwrite:
            raise error.ParameterError(f'Marker name {name!r} is taken by '
                                       f'{MARKERS[name]!r}, pass overwrite = True '
                                       'to take it over.')

        MARKERS[name] = marker
        names.append(name)

    res = tuple(names)

    return res


class WorldLayer:
    '''
    The built-in world base layers of gma, all opened from the 50m world file
    geodatabase shipped with the package and in WGS 84.
    '''
    def __init__(self):
        '''
        Create the built-in world base layers.

        Each member is a property that returns a fresh Layer, so it can be given
        to MapFrame.add_vector directly. Main entry: from gma.carto import inres.

        Members
        --------
        Country: Layer.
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
        Create the built-in world base datasets.

        Each member is a property that opens a raster with open_raster, so it can
        be given to MapFrame.add_raster directly. Main entry: from gma.carto import
        inres.

        Members
        --------
        DEM: Dataset.
            GMA_World_DEM_GEBCO, a single band global elevation, 900 x 1800 cells.

        NaturalEarth: Dataset.
            GMA_World_NaturalEarth, three bands of cross-blended hypsometric tints,
            3600 x 1800 cells.
        '''
        self._path = f'{GMA_Data}/'

    @property
    def DEM(self):
        '''Get gma default world DEM Dataset.'''
        return open_raster(self._path + 'GMA_World_DEM_GEBCO.jp2')

    @property
    def NaturalEarth(self):
        '''Get gma default world natural earth Dataset.'''
        return open_raster(self._path + 'GMA_World_NaturalEarth.webp')
