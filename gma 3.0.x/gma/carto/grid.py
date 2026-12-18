# -*- coding: utf-8 -*-
from .styles import StylesBase, TextStyles
from .utils import LineCollection, get_coll_bounds
from . import np, env, tools, Geometry, UNIT_DEG_X

def deg_to_dms(deg, decimals = 0, unit = 'dsm', deg_side = 'lon'):

    if not unit:
        return f'{round(deg, decimals):g}'

    if deg_side == 'lon': 
        direct  = 'E' if deg > 0 else 'W' if deg < 0 else ''
    else:
        direct  = 'N' if deg > 0 else 'S' if deg < 0 else ''

    deg = abs(deg)
    if unit == 'd':
        deg = round(deg, decimals)
        return f'{deg:g}°{direct}'

    de0 = int(deg)
    minute = (deg - de0) * 0.6 * 100

    mi0 = round(minute, decimals)
    if unit == 'dm':
        if mi0 == 60:
            mi0 -= 60
            de0 += 1
        mi0 = round(mi0, decimals)
        return f"{de0}°{mi0:g}'{direct}"

    mi0 = int(minute)
    second = (minute - mi0) * 0.6 * 100
    se0 = round(second, decimals)
    
    if se0 == 60:
        se0 -= 60
        mi0 += 1
    if mi0 == 60:
        mi0 -= 60
        de0 += 1
    
    se0 = round(se0, decimals)
    return f'''{de0}°{mi0}'{se0:g}"{direct}'''

def extended_point(st, en, length = 0):
    
    x10 = en[0] - st[0]
    x11 = en[1] - st[1]
    xl = (x10 ** 2 + x11 ** 2) ** 0.5

    p20 = length * x10 / xl + en[0]
    p21 = length * x11 / xl + en[1]

    return (p20, p21)

#######格网#######################################################################################################
class GraticuleGrid:
    '''经纬网'''
    
    def __init__(self, map_frame):

        self._mf = map_frame
        
    def _gen_lon_lines_(self, lon_range):

        scale = env.Carto.get('graticule', {}).get('grid.lon_scale', 1.5)
        lon_num_int_points = env.Carto.get('graticule', {}).get('grid.lon_num_int_points', 500)
        int_points = int(lon_num_int_points * scale)

        top = 90 * scale
        button = -90 * scale

        lats = np.linspace(button, top, int_points, endpoint = True)
        size = len(lats)
        lon_lines = {}
        
        for lon in lon_range:
            name = lon
            if lon in [180, -180]: 
                lon = UNIT_DEG_X * 1.01 + lon  

            point = np.full((size, 2), lon)
            point[:, 1] = lats

            geom = Geometry(point, gtype = 'line')
            geom = geom.intersection(self._mf._world)

            if geom.is_empty():
                continue   
            if len(geom) > 2:
                continue
            geom = geom.to_crs(self._mf.crs)
            
            lon_lines[name] = geom

        return lon_lines
    
    def _gen_lat_lines_(self, lat_range):

        scale = env.Carto.get('graticule', {}).get('grid.lat_scale', 1.5)
        lat_num_int_points = env.Carto.get('graticule', {}).get('grid.lat_num_int_points', 500)
        int_points = int(lat_num_int_points * scale)
        
        right = 180 * scale
        left = -180 * scale

        lons = np.linspace(left, right, int_points, endpoint = True)
        size = len(lons)
        lat_lines = {}
        
        for lat in lat_range:
            
            if lat in [90, -90]:
                continue 
                
            point = np.full((size, 2), lat)
            point[:, 0] = lons

            geom = Geometry(point, gtype = 'line')
            geom = geom.intersection(self._mf._world)
            
            if geom.is_empty():
                continue   
            if len(geom) > 2:
                continue
            geom = geom.to_crs(self._mf.crs)
            
            lat_lines[lat] = geom
            
        return lat_lines

    def _add_lons_to_map_(self, lon_geoms, **kwargs):
        
        lon_colls = {}
        for i, (lon, lon_geom) in enumerate(lon_geoms.items()):
            lon_verts, lon_nodes = lon_geom.to_points(node = True).get('line', [[], []])
            lon_coll = LineCollection([lon_verts], [lon_nodes], **kwargs)
            self._mf.ax.add_collection(lon_coll)
            lon_colls[lon] = lon_coll
            
        return lon_colls
        
    def _add_lats_to_map_(self, lat_geoms, **kwargs):
        
        lat_colls = {}
        for lat, lat_geom in lat_geoms.items():
            lat_verts, lat_nodes = lat_geom.to_points(node = True).get('line', [[], []])
            lat_coll = LineCollection([lat_verts], [lat_nodes], **kwargs)
            self._mf.ax.add_collection(lat_coll)
            lat_colls[lat] = lat_coll
            
        return lat_colls  

    def _remove_grids_(self):
        grids = getattr(self, 'grids', {})
        for _, datas in grids.items():
            datas['coll'].remove()
        self.grids = {}
    
    def set_grid_lines(self, lon_range = range(-180, 180, 30), lat_range = range(-90, 90, 15), 
                       **kwargs):
        '''
        Add longitude and latitude grid.
        
        **Optional
        ----------
        lon_range = list or range. Default range(-180, 180, 30).
            Longitude lines to add.
        
        lat_range = list or range. Default range(-90, 90, 15).
            Latitude lines to add.

        **kwargs:
            Other parameters passed to matplotlib.collections.LineCollection.

        Returns
        ----------
        dict.
            {lon/lat: {deg: LineCollection}}
        
        ''' 
        self._remove_grids_()

        kwargs['zorder'] = env.Carto.get('graticule', {}).get('grid.zorder', 1001)
        styles = StylesBase(**kwargs)

        lon_geoms = self._gen_lon_lines_(lon_range)
        pl_kwargs0 = styles._get_line_stype_(0)
        lon_colls = self._add_lons_to_map_(lon_geoms, **pl_kwargs0)
        
        lat_geoms = self._gen_lat_lines_(lat_range)
        pl_kwargs1 = styles._get_line_stype_(1)
        lat_colls = self._add_lats_to_map_(lat_geoms, **pl_kwargs1)
        
        self._grids_geoms = {'lon': lon_geoms, 'lat': lat_geoms}
        self.grids = {'lon': lon_colls, 'lat': lat_colls}
        
        self._grids_styles = styles
        self._mf._autoscale_()

        return self.grids

class GraticuleTick:

    def __init__(self, map_frame):
        
        self._mf = map_frame
        
    def _gen_tick_(self, p0, p1, length):
        # 生成刻度点（2）
        xsp = extended_point(p0, p1, length)
        tick = [p1, xsp]
        return tick

    def _gen_tick_colls_(self, coll, lengths, par_kwargs):
        path = coll._paths[0]
        verts = path.vertices
        if len(verts) < 2:
            return
            
        codes = path.codes
        if sum(codes == 1) > 1:
            loc = np.argwhere(codes == 1).flatten()[1]
        else:
            loc = 0

        st0, st1 = verts[loc + 1], verts[loc]
        en0, en1 = verts[loc - 2], verts[loc - 1]
        sti = 2
        while (np.abs(st0 - st1) < 1e-4).all():
            st0 = verts[loc + sti]
            sti += 1
            
        eni = 2
        while (np.abs(en0 - en1) < 1e-4).all():
            en0 = verts[loc - eni]
            eni += 1
    
        starts = self._gen_tick_(st0, st1, lengths[0])
        ends = self._gen_tick_(en0, en1, lengths[1])

        tk_st = LineCollection([starts], **par_kwargs[0])
        tk_en = LineCollection([ends], **par_kwargs[1])
        
        self._mf.ax.add_collection(tk_st)
        self._mf.ax.add_collection(tk_en)
        
        return tk_st, tk_en

    def _hide_ticks_(self, hide = None):

        if hide is None:
            return
        ticks = getattr(self, 'ticks', {})
        for k in tools.keep_iterable(hide):
            dict_colls = ticks.get(k, {})
            for _, coll in dict_colls.items():
                coll.set_alpha(0)
                # coll.set_edgecolor('none')

    def _remove_ticks_(self):

        ticks = getattr(self, 'ticks', {})
        for _, colls in ticks.items():
            for _, coll in colls.items():
                coll.remove()
        self.ticks = {}

    def set_ticks(self, lengths = 0.02, hide = None, **kwargs):
        '''
        Add graticule tick labels to this map frame.

        **Optional
        ----------
        lengths = float or list. Default 0.02.
            Ticks length. It is a multiple of the length of the X-axis relative to the map frame.

        hide = str, list or None. Default None.
            Hide Coordinate Labels. May be 'left', 'right', 'bottom' or 'top'. Default(None) show all.

        **kwargs:
            Other parameters passed to matplotlib.text.Text.
           
        Returns
        ----------
        dict.
            {azimuth: {deg: LineCollection}}

        '''

        self._remove_ticks_()

        # 生成刻度点集
        maxl = self._max_lenght_()
        lengths = [max([maxl * l, 1e-4]) for l in tools.resize_items(lengths, 4, True)]
        
        kwargs['zorder'] = env.Carto.get('graticule', {}).get('tick.zorder', 1002)  
        self._tick_styles = StylesBase(**kwargs)
        self.ticks = {'left':{}, 'bottom':{}, 'right': {}, 'top': {}}

        lon_kwargs = [self._tick_styles._get_line_stype_(0), 
                      self._tick_styles._get_line_stype_(2)]
        lon_colls = self.grids.get('lon', {})
        lon_ls = lengths[0], lengths[2]
        
        for lon, coll in lon_colls.items():
            ticks = self._gen_tick_colls_(coll, lon_ls, lon_kwargs)
            if ticks:
                self.ticks['bottom'][lon] = ticks[0]
                self.ticks['top'][lon] = ticks[1]
                
        lat_kwargs = [self._tick_styles._get_line_stype_(1), 
                      self._tick_styles._get_line_stype_(3)]  
        lat_colls = self.grids.get('lat', {})
        lat_ls = lengths[1], lengths[3]
        for lat, coll in lat_colls.items():
            ticks = self._gen_tick_colls_(coll, lat_ls, lat_kwargs)
            if ticks:
                self.ticks['left'][lat] = ticks[0]
                self.ticks['right'][lat] = ticks[1]
                
        self._mf._autoscale_()        
        self._hide_ticks_(hide)
        
        return self.ticks
    
class GraticuleLabel:

    def __init__(self, map_frame):

        self._mf = map_frame

    def _set_kwargs_(self, pts, lb_kwargs):

        auto_pars = {}
        if 'rotation' not in lb_kwargs: 
            st, en = pts
            vec0, vec1 = en[0] - st[0], en[1] - st[1]
            rad = np.arctan2(vec1, vec0)
            if rad < 0:
                rad += 2 * np.pi
            angle = np.rad2deg(rad)  # 生成角度
        else:
            return lb_kwargs

        while angle > 360:
            angle -= 360
        while angle < -360:
            angle += 360
            
        if angle >= 315 or angle < 45:
            auto_pars['ha'] = 'left'
            auto_pars['va'] = 'center'
        elif (135 > angle >= 45):
            auto_pars['ha'] = 'center'
            auto_pars['va'] = 'bottom'   
        elif (225 > angle >= 135):
            auto_pars['ha'] = 'right'
            auto_pars['va'] = 'center'  
        else:
            auto_pars['ha'] = 'center'
            auto_pars['va'] = 'top'

        lb_kwargs.update(auto_pars)
        
        return lb_kwargs

    def _add_label_(self, deg, tick, pad, decimal, deg_side, unit, lb_kwargs):

        pts = tick._paths[0].vertices          
        lb_kwargs = self._set_kwargs_(pts, lb_kwargs)

        loc = extended_point(pts[0], pts[1], pad) ## 标签位置，延长点

        dms = deg_to_dms(deg, decimal, unit, deg_side)
        tx = self._mf.ax.annotate(dms, loc, **lb_kwargs) 

        return tx
    
    def _remove_labels_(self):
        labels = getattr(self, 'labels', {})
        for _, texts in labels.items():
            for _, text in texts.items():
                text.remove()
        self.labels = {}

    def _hide_labels_(self, hide = None):

        if hide is None:
            return
        labels = getattr(self, 'labels', {})
        for k in tools.keep_iterable(hide):
            texts = labels.get(k, {})
            for _, tx in texts.items():
                tx.set_alpha(0)
                # tx.set_color('none')
        
    def set_labels(self, pads = 0.005, decimals = 0, units = 'd', family = None, color = None, weight = None, 
                   size = None, hide = None, **kwargs):
        '''
        Add graticule tick labels to this map frame.

        **Optional
        ----------
        pads = float or list[str]. Default 0.005.
            Spacing of label and tick. It is a multiple of the length of the X-axis relative to the map frame.

        decimals = int or list[str]. Default 0.  
            The number of decimal places reserved when labeling the degrees of the latitude and longitude grid.

        uints = str or list[str]. Default 'd'.
            The unit of the tick value. May be 'd'(degree), 'dm'(degree minute), or 'dms'(degree minute second).

        family = str, list[str] or None. Default None.
            The font of the label. If it is a list, assign a different font to each label.
            Default(None) matplotlib.pyplot.rcParams['font.family']

        color = str, list[str], tuple or None. Default None.
            The label color. If it is a list, assign a different color to each label. If None,
            a random color will be generated. Default(None) matplotlib.pyplot.rcParams['text.color']

        weight = str, list[str], tuple or None. Default None.
            A numeric value in the range 0-1000 or one of 'ultralight', 'light', 'normal', 'regular', 
            'book', 'medium', 'roman', 'semibold', 'demibold', 'demi', 'bold', 'heavy',
            'extra bold', 'black'. Default(None) matplotlib.pyplot.rcParams['font.weight']     
        
        size = float or list[str]. Default None.
            The font size of the label. If it is a list, assign a different font size to each label.
            Default(None) matplotlib.pyplot.rcParams['font.size']  

        hide = str, list[str] or None. Default None.
            Hide Coordinate Labels. May be 'left', 'right', 'bottom' or 'top'. Default(None) show all.

        **kwargs:
            Other parameters passed to matplotlib.text.Text.
           
        Returns
        ----------
        dict.
            {side:[matplotlib.text.Text]}

        '''

        self._remove_labels_()

        if not self.ticks:
            self.set_ticks(lengths = 0)

        maxl = self._max_lenght_()
        pads = tools.IterList(pads)
        units = tools.IterList(units)
        decimals = tools.IterList(decimals)
        
        kwargs['zorder'] = env.Carto.get('graticule', {}).get('lable.zorder', 1004)
        styles = TextStyles(family = family, color = color, weight = weight, size = size, **kwargs)

        for i, ((side, ticks), pad, unit, decimal) in enumerate(zip(self.ticks.items(), pads, units, decimals)):
            
            pl_kwargs = styles[i]
            pad = pad * maxl
            deg_side = 'lat' if side in ['left', 'right'] else 'lon'

            self.labels[side] = {deg: self._add_label_(deg, tick, pad, decimal, deg_side, unit, pl_kwargs) 
                                 for deg, tick in ticks.items()}

        self._hide_labels_(hide)    
        self._mf._autoscale_() 

        return self.labels
    
class GraticuleOutline:

    def __init__(self, map_frame):

        self._mf = map_frame

    def _get_outline_vertices_(self):

        vertices = getattr(self, '_outline_vertices', None)
        if vertices is None:
            frame = self._mf._frame
            verts, codes = frame.to_points(node = True).get('polygon', [[], []])
            self._outline_vertices = [verts, codes]
        else:
            verts, codes = vertices

        return verts, codes

    def _remove_outline_(self):

        outline = getattr(self, 'outline', None)
        if outline:
            outline.remove()
        self.outline = None

    def set_outline(self, edgecolors = 'black', **kwargs):
        '''
        Add graticule outline to this map frame.

        **Optional
        ----------
        edgecolors = str, tuplt, list. Default '#B2B2B2'.
            The edge or line color. If it is a list, assign a different color to each feature's geometry. 
            For more, matplotlib.colors.
      
        **kwargs
             Other parameters passed to matplotlib.collections.Collections.

        Returns
        ----------
        ~.utils.LineCollection.

        '''

        if self.outline:
            kwargs['edgecolors'] = edgecolors
            self.outline.set(**kwargs)
            return

        styles = StylesBase(edgecolors = edgecolors, **kwargs)
        pl_kwargs = styles._get_line_stype_(0)

        pl_kwargs['facecolors'] = 'none'
        pl_kwargs['zorder'] = env.Carto.get('graticule', {}).get('outline.zorder', 1003)

        verts, codes = self._get_outline_vertices_()
        coll = LineCollection([verts], [codes], **pl_kwargs)
        self._mf.ax.add_collection(coll)
        self.outline = coll

        self._mf._autoscale_()

        return coll
    
class Graticule(GraticuleGrid, GraticuleTick, GraticuleLabel, GraticuleOutline):
    ''''''
    def __init__(self, map_frame):
        ''''''
        self._mf = map_frame

        self.ticks = {}
        self.labels = {}
        self.grids = {}
        self.outline = None

    def _max_lenght_(self):
        bounds = self._mf._frame.bounds
        maxl = bounds[2] - bounds[0]
        return maxl
    
    @property
    def _label_bounds(self):
        xs, ys = [], []
        for _, tk_texts in self.labels.items():
            for _, tk_text in tk_texts.items():
                x, y = tk_text.get_position()
                xs.append(x)
                ys.append(y)

        if xs and ys:
            xmin, xmax = min(xs), max(xs)
            ymin, ymax = min(ys), max(ys)
            return xmin, ymin, xmax, ymax
        
    @property    
    def _tick_bounds(self):
        xs, ys = [], []
        for _, tk_colls in self.ticks.items():
            for _, coll in tk_colls.items():
                left, bottom, right, top = get_coll_bounds(coll)
                xs += [left, right]
                ys += [bottom, top]

        if xs and ys:
            xmin, xmax = min(xs), max(xs)
            ymin, ymax = min(ys), max(ys)
            return xmin, ymin, xmax, ymax
        
    @property    
    def _grid_bounds(self):
        xs, ys = [], []
        for _, gd_colls in self.grids.items():
            for _, coll in gd_colls.items():
                left, bottom, right, top = get_coll_bounds(coll)
                xs += [left, right]
                ys += [bottom, top]

        if xs and ys:
            xmin, xmax = min(xs), max(xs)
            ymin, ymax = min(ys), max(ys)
            return xmin, ymin, xmax, ymax

    @property    
    def _outline_bounds(self):
        if self.outline:
            bounds = get_coll_bounds(self.outline)
            if bounds:
                return bounds
   
    @property
    def bounds(self):
        xs, ys = [], []
        lb_bounds = self._label_bounds
        if lb_bounds:
            left, bottom, right, top = lb_bounds
            xs += [left, right]
            ys += [bottom, top]

        tk_bounds = self._tick_bounds
        if tk_bounds:
            left, bottom, right, top = tk_bounds
            xs += [left, right]
            ys += [bottom, top]
        
        gd_bounds = self._grid_bounds
        if gd_bounds:  
            left, bottom, right, top = gd_bounds
            xs += [left, right]
            ys += [bottom, top]

        ol_bounds = self._outline_bounds

        if ol_bounds:
            left, bottom, right, top = ol_bounds
            xs += [left, right]
            ys += [bottom, top]
        
        if xs:
            xmin, xmax = min(xs), max(xs)
            ymin, ymax = min(ys), max(ys)
            return xmin, ymin, xmax, ymax

    def __str__(self):
        return f'<{self.__class__.__name__}:{self._mf}>'

    def __repr__(self):
        return self.__str__()
    
