# -*- coding: utf-8 -*-

from . import (env, CoordinateReferenceSystem, MapBoundary)

from .utils import init_axes, LineCollection, PolyCollection
from .styles import GeometryStyles, StylesBase
from .grid import Graticule
from .vector import PlotVector
from .raster import PlotRaster

class MapFrameBase:
    
    def __init__(self, ax = None, crs = 'WGS84', bounds = None, **kwargs):
        '''初始化子图'''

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

    def _autoscale_(self, **kwargs):

        xmin, ymin, xmax, ymax = self._items_bounds

        expand = env.Carto.get('autoscale', {}).get('expand', 0)
        ex_l = min([xmax - xmin, ymax - ymin]) * expand
        self.ax.set_xlim(xmin - ex_l, xmax + ex_l)
        self.ax.set_ylim(ymin - ex_l, ymax + ex_l)

    def _set_ext_(self, bounds = None):

        if bounds is None:
            bounds = self.crs.area_of_use

        mb = MapBoundary(bounds, crs = self.crs)
        self._world = mb.world
        self._frame = mb.frame

        # 裁切框架
        xmin, ymin, xmax, ymax = self._frame.bounds
        self.ax.set_xlim(xmin, xmax)
        self.ax.set_ylim(ymin, ymax)

        self.bounds = xmin, ymin, xmax, ymax

    def _inset_axes_(self, **kwargs):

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
        
        **Optional
        ----------
        color = str, tuplt, list. Default 'black'.
            The border line color. For more, matplotlib.colors.
 
        **kwargs:
            Other parameters passed to matplotlib.collections.Collections.

        Returns
        ----------
        ~.utils.LineCollection
        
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
        
        **Optional
        ----------
        color = str, tuplt, list. Default 'none'.
            The background color. For more, matplotlib.colors.
 
        **kwargs:
            Other parameters passed to matplotlib.collections.Collections.

        Returns
        ----------
        ~.utils.LineCollection
        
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
    Like ArcGIS, create a map frame to draw a map.
    '''
    
    def __init__(self, ax = None, crs = 'WGS84', bounds = None, **kwargs):
        '''
        Initialize a map frame for plotting a map!

        **Optional
        ----------
        ax = None or matplotlib.~.AxesSubplot. Default None.
            A matplotlib subplot. If None, a default axes will be created. 

        crs = str, int or a class of SpatRef/SpatialReference. Default 'WGS84'.
            Base map coordinate system. All data that added to this frame will be reprojected
            to this coordinate system. Can be EPSG, WKT, Proj4 and other types of coordinate
            characters or SpatRef/SpatialReference class.

        bounds = list or None. Default None.
            Plot [left, bottom, right, top] extent(In WGS84). All data that added to this map
            frame will be clipped to this extent. Default(None) is the maximum extent supported
            by the base map coordinate system.

        '''
        super().__init__(ax, crs, bounds, **kwargs)

    def add_appearance(self, map_app = 'CompassNormal1', loc = (0, 0), size = 0.3, **kwargs):
        '''
        Add a map appearance to this map frame.

        **Optional
        ----------
        map_app = str. Default 'CompassNormal1'.
            Map appearance type. For more, see ~.appearance.MapAppearance.

        loc = tuple. Default (0, 0).
            The relative position (0 ~ 1) of the lower left corner of the map appearance within the map frame axes.
            loc = (0, 0) aligns it with the lower left corner of the map frame.

        size = float. Default 0.3.
            The size of the map appearance, given as a fraction of the map frame width.

        **kwargs
            Other parameters passed to ~.appearance.MapAppearance.plot.
        
        Returns
        ----------
        ~.appearance.MapAppearance.
        
        '''

        from .appearance import MapAppearance

        ma = MapAppearance(map_app, self, loc, size)
        ma.plot(**kwargs)

        if ma.mtype in self._map_appearances:
            self._map_appearances[ma.mtype].append(ma)
        else:
            self._map_appearances[ma.mtype] = [ma]

        return ma

    def add_graticule(self, lon_range = range(-180, 180, 30), lat_range = range(-90, 90, 15), **kwargs):
        '''
        Add longitude and latitude grid.
        
        **Optional
        ----------
        lon_range = list or range. Default range(-180, 180, 30).
            Grid longitude value.
        
        lat_range = list or range. Default range(-90, 90, 15).
            Grid latitude value.

        **kwargs
            Other parameters passed to matplotlib.collections.Collections.

        Returns
        ----------
        ~appearances.Graticule.
        
        '''
        kwargs['zorder'] = 1000
        gl = Graticule(self)
        gl.set_grid_lines(lon_range, lat_range, **kwargs)

        if 'graticule' in self._map_grids:
            self._map_grids['graticule'].append(gl)
        else:
            self._map_grids['graticule'] = [gl]

        return gl

    def add_vector(self, vector, facecolors = '#BED2FF', edgecolors = '#B2B2B2', hatchs = None,
                   hatchs_linewidths = None, linewidths = None, linestyles = 'solid', 
                   pointmarkers = 'o', pointsizes = None, **kwargs):
        '''
        Add a map vector(Layer/Feature/Geometry) to this map frame.

        Parameters
        ----------
        vector: Layer, Feature or Geometry.
            A vector object to be added to this map frame.

        **Optional
        ----------
        facecolors = str, tuplt, list. Default '#BED2FF'.
            Polygon fill color. Only for 'Polygon' or 'Point' geometries. If it is a list, 
            assign a different color to each feature's geometry. For more, matplotlib.colors.

        edgecolors = str, tuplt, list. Default '#B2B2B2'.
            The edge or line color. If it is a list, assign a different color to each feature's geometry. 
            For more, matplotlib.colors.

        hatchs = str, list or None. Default None.
            Polygon fill style. Only for 'Polygon' geometries. May be {'/', '\\', '|', '-', '+', 'x', 'o', 'O', '.', '*'}
            or a combination thereof. Default(None) no filling style. If it is a list, assign a different hatch to 
            each feature. For more, see matplotlib.hatch.

        hatchs_linewidths = str, list or None. Default None.
            Hatch line width. Only for 'Polygon' geometries. If it is a list, assign a different line width to each hatch. 

        linewidths = float or list. Default None.
            The edge or line width. If it is a list, assign a different line width to each feature's geometry. 

        linestyles = str, list or tuple. Default 'solid'.
            The edge or line style. Only for 'Polygon' or 'Line' geometries. May be {'-', '--', '-.', ':', '', (offset, on-off-seq), ...}. If it is a list,
            assign a different line style to each feature's geometry. For more, see matplotlib.lines.lineStyles.
     
        pointmarkers = str, list. Default 'o'.
            The point marker. Only for 'Point' geometries. May be {'.', ',', 'o', 'v', '^', '<', '>', '1', '2',
            '3', '4', '8', 's', 'p', 'P', '*', 'h', 'H', '+', 'x', 'X', 'D', 'd', '|', '_', 0, 1, 2, 3, 4,
            5, 6, 7, 8, 9, 10, 11, 'None', ' ', '', '$...$', Path, ...}. If it is a list, assign a different
            marker to each feature's geometry. For more, see matplotlib.lines.lineMarkers.

        pointsizes = float, list or None. Default None.
            The point size. Only for 'Point' geometries. If it is a list, assign a different size to each feature's geometry.       
        
        **kwargs
            Other parameters passed to matplotlib.collections.Collections.

        Returns
        ----------
        ~.vector.PlotVector.

        '''
        lid = len(self._map_layers)
        if 'zorder' not in kwargs:
            kwargs['zorder'] = lid

        style = GeometryStyles(pointmarkers, pointsizes, ax = self.ax, 
                               facecolors = facecolors, edgecolors = edgecolors, 
                               hatchs = hatchs, hatchs_linewidths = hatchs_linewidths, 
                               linewidths = linewidths, linestyles = linestyles, 
                               **kwargs)

        map_layer = PlotVector(vector, self)
        map_layer.plot(style)
        self._map_layers[lid] = {'vector': map_layer}

        self._autoscale_()

        return map_layer
    
    def add_raster(self, raster, bands = None, cmap = None, **kwargs):
        '''
        Add a discrete dataset to the map frame.

        Parameters
        ----------
        raster: A gma Dataset.
            A raster object to be added to this map frame.

        **Optional
        ----------
        bands = int, list or None. Default None.
            The band ID to be plotted. For multi-band data, only 1, 3 (RGB), and 4 (RGBA) bands are
            supported for selection. Duplicate bands will only keep one. Default is the first four bands.

        cmap = str, list, matplotlib.color.Colormap or None. Default None.
            color map. For more, see matplotlib.color.Colormap.
            *Note:
                1. If CMap is a list, the list must be in the format (R, G, B),(R, G, B, A) or HEX colors!
                    Otherwise, create your own matplotlib cmap!
                2. If the input dataset has a color table, do not configure CMap, otherwise the dataset
                    color table will be ignored. Color priority: CMap > ColorTable.

        **kwargs:
            Other parameters passed to matplotlib.image.AxesImage.

        Returns
        ----------
        ~.raster.PlotRaster.

        '''

        lid = len(self._map_layers)
        if 'zorder' not in kwargs:
            kwargs['zorder'] = lid

        map_layer = PlotRaster(raster, self, bands)
        map_layer.plot(cmap, **kwargs)

        self._map_layers[lid] = {'raster': map_layer}

        self._autoscale_()

        return map_layer
    

        
 