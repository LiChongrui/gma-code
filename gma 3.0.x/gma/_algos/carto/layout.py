# -*- coding: utf-8 -*-
'''地图框：范围、底框与要素装配。'''

from . import (env, CoordinateReferenceSystem, MapBoundary)

from .appearance import MapAppearance
from .grid import Graticule
from .raster import PlotRaster
from .styles import GeometryStyles
from .utils import init_axes, LineCollection, PolyCollection
from .vector import PlotVector


class MapFrameBase:

    '''地图框基类：投影、范围与底框。'''
    def __init__(self, ax = None, crs = 'WGS84', bounds = None, **kwargs):
        '''初始化子图。'''

        # 绘图坐标系
        self.crs = CoordinateReferenceSystem(crs)

        # 初始化子图
        self.ax = init_axes(ax, **kwargs)

        # 绘图项信息
        self._map_layers = {}
        self._map_appearances = {}
        self._map_frame = {}
        self._map_grids = {}

        # 为边界参数指定的坐标系
        self._set_ext_(bounds)

    @property
    def _items_bounds(self):
        '''Bounds of MapFrame elements.'''
        xs, ys = [], []

        def set_bounds(item):
            '''设置地图的绘制范围。'''
            bounds = getattr(item, 'bounds', None)
            if not bounds:
                return

            left, bottom, right, top = bounds
            if left == right or bottom == top:
                return

            xs.extend([left, right])
            ys.extend([bottom, top])

        for _, items in self._map_grids.items():
            for grat in items:
                set_bounds(grat)

        for _, item in self._map_layers.items():
            for _, pl in item.items():
                set_bounds(pl)

        for _, item in self._map_frame.items():
            set_bounds(item)

        if xs:
            xmin, xmax = min(xs), max(xs)
            ymin, ymax = min(ys), max(ys)
        else:
            xmin, ymin, xmax, ymax = self._frame.bounds

        return xmin, ymin, xmax, ymax

    def _sync_aspect_(self):
        '''按当前范围与画布把等比例轴框收紧一次（幂等，绘制前也可用）。'''
        self.ax.set_aspect('equal', adjustable = 'box')
        self.ax.apply_aspect()

    def _autoscale_(self, **kwargs):

        '''按已绘要素自动调整显示范围。'''
        xmin, ymin, xmax, ymax = self._items_bounds

        expand = env.Carto.get('autoscale', {}).get('expand', 0)
        ex_l = min([xmax - xmin, ymax - ymin]) * expand
        self.ax.set_xlim(xmin - ex_l, xmax + ex_l)
        self.ax.set_ylim(ymin - ex_l, ymax + ex_l)

        self._sync_aspect_()

    def _remove_layer_(self, lid):
        '''移除指定图层及其全部绘图元素。'''
        item = self._map_layers.pop(lid, None)
        if item is None:
            return

        for pl in item.values():
            pl._remove_()

    def _clear_layers_(self):
        '''移除当前全部图层。'''
        for lid in list(self._map_layers):
            self._remove_layer_(lid)

    def _set_ext_(self, bounds = None):

        '''按经纬度范围设置地图范围。'''
        if bounds is None:
            bounds = self.crs.area_of_use

        mb = MapBoundary(bounds, crs = self.crs)
        self._world = mb.world
        self._frame = mb.frame

        # 裁切框架
        xmin, ymin, xmax, ymax = self._frame.bounds
        self.ax.set_xlim(xmin, xmax)
        self.ax.set_ylim(ymin, ymax)
        self._sync_aspect_()

        self.bounds = xmin, ymin, xmax, ymax

    def _inset_axes_(self, **kwargs):

        '''在地图框内创建子图。'''
        base_pars = env.Carto.get('sub_ax', {}).copy()
        base_pars.update(kwargs)

        sub_ax = self.ax.inset_axes(**base_pars)
        sub_ax.axis('off')

        return sub_ax

    def __repr__(self):
        return self.__str__()

    def __str__(self):
        return f'<{self.__class__.__name__}:{self.crs.name}>'

    def _get_frame_points_(self):

        '''取地图框的四角坐标。'''
        data = self._map_frame.get('verts and codes', None)
        if data:
            verts, codes = data
        else:
            verts, codes = self._frame.to_points(node = True)['polygon']
            self._map_frame['verts and codes'] = verts, codes

        return verts, codes

    def set_border(self, color = 'black', **kwargs):
        '''
        Set map frame's border properties.

        Optional
        --------
        color = str, tuplt, list. Default 'black'.
            The border line color. For more, matplotlib.colors.

        **kwargs
            Other parameters passed to matplotlib.collections.Collections.

        Returns
        --------
        matplotlib.collections.LineCollection
        '''
        border = self._map_frame.get('border', None)
        kwargs['edgecolor'] = color

        if border:
            border.set(**kwargs)
            return border

        verts, codes = self._get_frame_points_()

        base_pars = env.Carto.get('border', {}).copy()
        base_pars.update(kwargs)

        border = LineCollection([verts], [codes], **base_pars)
        self.ax.add_collection(border)

        self._map_frame['border'] = border
        self._autoscale_()

        return border

    def set_background(self, color = 'none', **kwargs):
        '''
        Set map frame's background properties.

        Optional
        --------
        color = str, tuplt, list. Default 'none'.
            The background color. For more, matplotlib.colors.

        **kwargs
            Other parameters passed to matplotlib.collections.Collections.

        Returns
        --------
        matplotlib.collections.LineCollection
        '''
        background = self._map_frame.get('background', None)
        kwargs['facecolor'] = color

        if background:
            background.set(**kwargs)
            return background

        verts, codes = self._get_frame_points_()
        base_pars = env.Carto.get('background', {}).copy()
        base_pars.update(kwargs)

        background = PolyCollection([verts], [codes], **base_pars)
        self.ax.add_collection(background)

        self._map_frame['background'] = background
        self._autoscale_()

        return background

class MapFrame(MapFrameBase):
    '''
    Main entry of cartography: from gma.carto.plot import MapFrame.
    '''

    def __init__(self, ax = None, crs = 'WGS84', bounds = None, **kwargs):
        '''
        Create a map frame that holds the axes, the layers and the styles.

        Optional
        --------
        ax = None or matplotlib.axes.Axes. Default None.
            A matplotlib subplot. If None, a default axes will be created.

        crs = str, int or a class of SpatRef/SpatialReference. Default 'WGS84'.
            Base map coordinate system. All data that added to this frame will be
            reprojected to this coordinate system. Can be EPSG, WKT, Proj4 and other
            types of coordinate characters or SpatRef/SpatialReference class.

        bounds = list or None. Default None.
            Plot [left, bottom, right, top] extent(In WGS84). All data that added to
            this map frame will be clipped to this extent. Default(None) is the maximum
            extent supported by the base map coordinate system.

        **kwargs
            Other parameters passed to matplotlib.pyplot.subplots.

        Examples
        --------
        >>> from gma import gio, sample_data
        >>> from gma.carto import inres
        >>> from gma.carto.plot import MapFrame
        >>> mf = MapFrame(bounds = [72, 16, 136, 54])
        >>> print(mf, [round(v) for v in mf.bounds])
        <MapFrame:WGS 84> [72, 16, 136, 54]
        >>> pv = mf.add_vector(inres.WorldLayer.Country)
        >>> gl = mf.add_graticule(lon_range = range(70, 140, 15),
        ...                       lat_range = range(15, 60, 10))
        >>> tk = gl.set_ticks()
        >>> lb = gl.set_labels()
        >>> print(len(pv.info), sorted(tk['bottom']), sorted(lb['left']))
        22 [85, 100, 115, 130] [25, 35, 45]
        >>> ma = mf.add_appearance(inres.Composs.Arrow,
        ...                        loc = (0.04, 0.86), size = 0.06)
        >>> sb = mf.add_appearance(inres.ScaleBar.Alternating,
        ...                        loc = (0.66, 0.10), size = 0.30,
        ...                        app_kwargs = {'divisions': 5, 'unit': 'km'})
        >>> print(ma)
        <MapAppearance:compass-CompassArrow>
        >>> print(sb)
        <MapAppearance:scale bar-ScaleBarAlternating>
        >>> fig = mf.ax.figure
        >>> fig.savefig('country.png', dpi = 300, bbox_inches = 'tight')
        >>> ds = gio.open_raster(sample_data.path('lst'))
        >>> mf = MapFrame(bounds = [93.975, 39.478, 94.025, 39.522])
        >>> pr = mf.add_raster(ds, cmap = 'Spectral_r')
        >>> lgd = pr.add_legend(loc = (0.74, 0.06), title = 'LST (K)')
        >>> print(pr, [round(v, 3) for v in mf.bounds])
        <PlotRaster:grid_lst> [93.975, 39.478, 94.025, 39.522]
        >>> lgd.ax.figure.savefig('lst.png', dpi = 300, bbox_inches = 'tight')
        '''
        super().__init__(ax, crs, bounds, **kwargs)

    def add_appearance(self, map_app = 'CompassArrow', loc = (0, 0), size = None,
        app_kwargs = None, **kwargs):
        '''
        Add a map appearance to this map frame.

        Optional
        --------
        map_app = str, type or object. Default 'CompassArrow'.
            Map appearance, given as a registered name (see MAP_APPS in ~.appearance),
            an appearance class (for example inres.Composs.Arrow), or an appearance
            instance. Register your own classes with ~.appearance.register_appearance,
            then pass their class name here.

        loc = tuple. Default (0, 0).
            The relative position (0 ~ 1) of the lower left corner of the map appearance
            within the map frame axes. loc = (0, 0) aligns it with the lower left corner
            of the map frame.

        size = float or None. Default None.
            The size of the map appearance, given as a fraction of the map frame width.
            Default(None) keep the size defined by the appearance itself.

        app_kwargs = dict or None. Default None.
            The parameters of the appearance constructor, for example
            {'unit': 'm', 'divisions': 5} for a scale bar. They are ignored when map_app
            is an appearance instance.

        **kwargs
            Other parameters passed to MapAppearance.plot.

        Returns
        --------
        MapAppearance.
        '''

        ma = MapAppearance(map_app, self, loc, size, app_kwargs = app_kwargs)
        ma.plot(**kwargs)

        self._map_appearances.setdefault(ma.mtype, []).append(ma)

        return ma

    def add_graticule(self, lon_range = range(-180, 180, 30),
        lat_range = range(-90, 90, 15), **kwargs):
        '''
        Add longitude and latitude grid.

        Optional
        --------
        lon_range = list or range. Default range(-180, 180, 30).
            Grid longitude value.

        lat_range = list or range. Default range(-90, 90, 15).
            Grid latitude value.

        **kwargs
            Other parameters passed to matplotlib.collections.Collections.

        Returns
        --------
        ~appearances.Graticule.
        '''
        gl = Graticule(self)
        gl.set_grid_lines(lon_range, lat_range, **kwargs)

        ### 经纬网可重复添加：每次调用新增一套，旧的保留，与图例、标注一致
        self._map_grids.setdefault('graticule', []).append(gl)

        return gl

    def add_vector(self, vector, facecolors = None, edgecolors = None, hatchs = None,
                   hatchs_linewidths = None, linewidths = None, linestyles = 'solid',
                   pointmarkers = 'o', pointsizes = None, field = None, method = None,
                   k = None, cmap = None, **kwargs):
        '''
        Add a map vector(Layer/Feature/Geometry) to this map frame.

        Parameters
        ----------
        vector: Layer, Feature or Geometry.
            A vector object to be added to this map frame.

        Optional
        --------
        facecolors = str, tuplt, list or None. Default None.
            Polygon fill color. Only for 'Polygon' or 'Point' geometries. If it is a
            list, assign a different color to each feature's geometry. For more,
            matplotlib.colors. Default(None) take the default by geometry type from
            env.Carto['vector'].

        edgecolors = str, tuplt, list or None. Default None.
            The edge or line color. If it is a list, assign a different color to each
            feature's geometry. For more, matplotlib.colors. Default(None) take the
            default by geometry type from env.Carto['vector'].

        hatchs = str, list or None. Default None.
            Polygon fill style. Only for 'Polygon' geometries. May be {'/', '', '|',
            '-', '+', 'x', 'o', 'O', '.', '*'} or a combination thereof. Default(None)
            no filling style. If it is a list, assign a different hatch to each feature.
            For more, see matplotlib.hatch.

        hatchs_linewidths = str, list or None. Default None.
            Hatch line width. Only for 'Polygon' geometries. If it is a list, assign a
            different line width to each hatch.

        linewidths = float or list. Default None.
            The edge or line width. If it is a list, assign a different line width to
            each feature's geometry.

        linestyles = str, list or tuple. Default 'solid'.
            The edge or line style. Only for 'Polygon' or 'Line' geometries. May be
            {'-', '--', '-.', ':', '', (offset, on-off-seq), ...}. If it is a list,
            assign a different line style to each feature's geometry. For more, see
            matplotlib.lines.lineStyles.

        pointmarkers = str, list. Default 'o'.
            The point marker. Only for 'Point' geometries. May be {'.', ',', 'o', 'v',
            '^', '<', '>', '1', '2', '3', '4', '8', 's', 'p', 'P', '*', 'h', 'H', '+',
            'x', 'X', 'D', 'd', '|', '_', 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 'None',
            ' ', '', '$...$', Path, ...}. If it is a list, assign a different marker to
            each feature's geometry. For more, see matplotlib.lines.lineMarkers.

        pointsizes = float, list or None. Default None.
            The point size. Only for 'Point' geometries. If it is a list, assign a
            different size to each feature's geometry.

        field = str or None. Default None.
            Vector field used to color the features by classes. Once it is set,
            'facecolors' is ignored and each feature takes the color of the class it
            falls in. Call 'add_legend' afterwards to place the class intervals. A text
            field is also accepted: with method='unique' each distinct value becomes one
            class.

        method = str or None. Default None.
            Classification method: 'quantile' (equal count), 'equal' (equal interval) or
            'jenks' (natural breaks). Use 'unique' on a text field to take each distinct
            value as one class, where 'k' does not apply. Default(None) take
            env.Carto['vector']['classed.method'].

        k = int or None. Default None.
            Number of classes, at least 1. Default(None) take
            env.Carto['vector']['classed.k'].

        cmap = str or None. Default None.
            Name of the matplotlib colormap used to color the classes. Default(None)
            take env.Carto['vector']['classed.cmap'].

        **kwargs
            Other parameters passed to matplotlib.collections.Collections.

        Returns
        --------
        PlotVector
        '''
        map_layer = PlotVector(vector, self)

        ## 未指定的面/线色按几何类型取默认值（纯线图层另有默认）
        if field is None:
            facecolors, edgecolors = map_layer._default_colors_(facecolors, edgecolors)
        else:
            ### 分级色只走逐要素通道；样式表保持单行，免得按色分组把要素拆散
            map_layer._class_colors_(field, method, k, cmap)
            facecolors, edgecolors = map_layer._default_colors_(None, edgecolors)

        ### 与要素数等长的列表按要素逐条取色（样式表按行去重后会错位）
        n_ft = len(map_layer.info)
        for column, colors in (('feature_facecolors', facecolors),
                               ('feature_edgecolors', edgecolors)):
            if not isinstance(colors, str) and hasattr(colors, '__len__'
                ) and len(colors) == n_ft:
                map_layer.info.loc[:, column] = list(colors)

        style = GeometryStyles(pointmarkers, pointsizes, ax = self.ax,
                               facecolors = facecolors, edgecolors = edgecolors,
                               hatchs = hatchs, hatchs_linewidths = hatchs_linewidths,
                               linewidths = linewidths, linestyles = linestyles,
                               **kwargs)

        map_layer.plot(style)
        self._map_layers[id(map_layer)] = {'vector': map_layer}

        self._autoscale_()

        return map_layer

    def add_raster(self, raster, bands = None, cmap = None, **kwargs):
        '''
        Add a discrete dataset to the map frame.

        Parameters
        ----------
        raster: A gma Dataset.
            A raster object to be added to this map frame.

        Optional
        --------
        bands = int, list or None. Default None.
            The band ID to be plotted. For multi-band data, only 1, 3 (RGB), and 4
            (RGBA) bands are supported for selection. Duplicate bands will only keep
            one. Default is the first four bands.

        cmap = str, list, matplotlib.color.Colormap or None. Default None.
            color map. For more, see matplotlib.color.Colormap. Note:
                1. If CMap is a list, the list must be in the format (R, G, B),(R, G, B,
                A) or HEX colors!
                    Otherwise, create your own matplotlib cmap!
                2. If the input dataset has a color table, do not configure CMap,
                otherwise the dataset color table will be ignored. Color priority: CMap
                > ColorTable.

        **kwargs
            Other parameters passed to matplotlib.image.AxesImage.

        Returns
        --------
        PlotRaster
        '''
        map_layer = PlotRaster(raster, self, bands)
        map_layer.plot(cmap, **kwargs)

        self._map_layers[id(map_layer)] = {'raster': map_layer}

        self._autoscale_()

        return map_layer



