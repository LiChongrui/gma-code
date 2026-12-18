# -*- coding: utf-8 -*-

from . import tools, plt, pd, np, ftm
from .utils import (drop_duplicates, to_hex_list, to_marker_obj, to_linewidths,
                    PointCollection, PolyCollection, LineCollection)
class HandleStyles:

    def __init__(self, style):

        self.info = style.info
        self._kwargs = style._kwargs
        self._ax = style._ax
        self._columns = {'polygon': ['facecolors', 'edgecolors', 'hatchs', 'hatchs_linewidths', 
                                     'linewidths', 'linestyles'], 
                         'line': ['edgecolors', 'linewidths', 'linestyles'], 
                         'point': ['facecolors', 'edgecolors', 'pointmarkers', 'pointsizes', 
                                   'linewidths', 'linestyles'], 
                        }

    def _build_handles_(self, func, gtype = 'polygon'):
        key_column = f'{gtype}_keys'
        info = drop_duplicates(self.info.loc[:, self._columns[gtype] + [key_column]])#.drop_duplicates()

        all_handles = {}
        for key, data in info.groupby(key_column):
            handles = []
            for i, d in data.iterrows():
                kwargs = d[:-1].to_dict()
                kwargs.update(self._kwargs)
                handle = func(**kwargs)
                handles.append(handle)

            all_handles[key] = handles

        return all_handles

    def polygons(self):

        def build_handle(**kwargs):
            hatch = kwargs.pop('hatchs')
            hatch_linewidth = kwargs.pop('hatchs_linewidths')

            handle = PolyCollection(**kwargs)
            if hatch:
                handle.set_hatch(hatch)
            handle.set_hatch_linewidth(hatch_linewidth)

            return handle

        return self._build_handles_(build_handle, gtype = 'polygon')

    def lines(self):
        return self._build_handles_(LineCollection, gtype = 'line')

    def points(self):
        def build_handle(**kwargs):
            size = kwargs.pop("pointsizes")
            marker = kwargs.pop("pointmarkers")
            handle = PointCollection(ax = self._ax, sizes = size, marker = marker, **kwargs)
            return handle
        return self._build_handles_(build_handle, gtype = 'point')
    
class StylesBase:
    
    def __init__(self, facecolors = '#BED2FF', edgecolors = '#B2B2B2', hatchs = None, hatchs_linewidths = None, 
                 linewidths = None, linestyles = 'solid', **kwargs):
        
        self.info = self._gen_style_df_(facecolors, edgecolors, hatchs, hatchs_linewidths, 
                                        linewidths, linestyles)
        
        self._kwargs = kwargs

    def _gen_style_df_(self, facecolors = None, edgecolors = None, hatchs = None, hatchs_linewidths = None,
                       linewidths = None, linestyles = 'solid'):

        # 多边形/线
        if facecolors is None:
            facecolors = plt.rcParams['patch.facecolor']
        if edgecolors is None:
            edgecolors = plt.rcParams['patch.edgecolor']
        if hatchs is None:
            hatchs = ''
        if hatchs_linewidths is None:
            hatchs_linewidths = plt.rcParams['hatch.linewidth']
        if linewidths is None:
            linewidths = plt.rcParams['lines.linewidth']
        if linestyles is None:
            linestyles = plt.rcParams['lines.linestyle']

        polygon_kwargs = {'facecolors':facecolors, 'edgecolors':edgecolors, 'linewidths':linewidths, 'linestyles': linestyles}

        coll_base = PolyCollection(**polygon_kwargs)

        facecolors = to_hex_list(coll_base.get_facecolors())
        edgecolors = to_hex_list(coll_base.get_edgecolors())
        linewidths = coll_base.get_linewidths()
        linestyles = coll_base.get_linestyles()

        hatchs = tools.keep_iterable(hatchs)
        hatchs_linewidths = to_linewidths(hatchs_linewidths)

        l0, l1, l2, l3 = len(facecolors), len(edgecolors), len(linewidths), len(linestyles)

        l4 = len(hatchs)
        l5 = l4
    
        l = max([l0, l1, l2, l3, l4, l5])

        if l0 != l:
            facecolors = tools.resize_items(facecolors, l, True)
        if l1 != l:
            edgecolors = tools.resize_items(edgecolors, l, True)
        if l2 != l:
            linewidths = tools.resize_items(linewidths, l, True)
        if l3 != l:
            linestyles = tools.resize_items(linestyles, l, True)                  
        if l4 != l:
            hatchs = tools.resize_items(hatchs, l, True)
        if l5 != l:
            hatchs_linewidths = tools.resize_items(hatchs_linewidths, l, True)

        GEOM_STYPE_NAME = ["facecolors", "edgecolors", "hatchs", 'hatchs_linewidths', 
                           "linewidths", "linestyles"]
        
        info = pd.DataFrame(index = range(l), columns = GEOM_STYPE_NAME, dtype = 'object')
        info.loc[:, "facecolors"] = facecolors
        info.loc[:, "edgecolors"] = edgecolors
        info.loc[:, "hatchs"] = hatchs
        info.loc[:, "hatchs_linewidths"] = hatchs_linewidths
        info.loc[:, "linewidths"] = linewidths
        info.loc[:, "linestyles"] = linestyles

        return info
    
    def _get_line_stype_(self, i):
        i = i % len(self.info)
        pars = self.info.loc[i, ["edgecolors", "linewidths", 
                                 "linestyles"]].to_dict()
        pars.update(self._kwargs)

        return pars

    def __getitem__(self, indices):

        i = indices % len(self.info)

        pars = self.info.loc[i].to_dict()
        pars.update(self._kwargs)

        return pars

class GeometryStyles(StylesBase):

    def __init__(self, pointmarkers = 'o', pointsizes = None, ax = None, **kwargs):
        
        super().__init__(**kwargs)
        self._add_style_df_(pointmarkers, pointsizes)

        self._ax = ax
    
    def _add_style_df_(self, pointmarkers = 'o', pointsizes = None):

        if pointmarkers is None:
            pointmarkers = plt.rcParams['lines.marker']
        if pointsizes is None:
            pointsizes = plt.rcParams['lines.markersize']

        ### 点
        pointmarkers = [to_marker_obj(mk) for mk in tools.keep_iterable(pointmarkers)]
        pointsizes = to_linewidths(pointsizes)
        l0 = len(self.info)
        l6 = len(pointmarkers)
        l7 = len(pointsizes)

        l = max([l0, l6, l7])

        if l > l0:
            self.info = pd.concat([self.info, self.info.iloc[:l-l0]])

        if l6 != l:
            pointmarkers = tools.resize_items(pointmarkers, l, True)                  
        if l7 != l:
            pointsizes = tools.resize_items(pointsizes, l, True)

        self.info.loc[:, "pointmarkers"] = pointmarkers
        self.info.loc[:, "pointsizes"] = pointsizes

        self.info = drop_duplicates(self.info) 

        self.info.loc[:, 'polygon_keys'] = ''
        self.info.loc[:, 'line_keys'] = ''
        self.info.loc[:, 'point_keys'] = '' 

    def build_polygons(self):
        '''构建图例 多边形 '''

        polygons = {}

        for i, ((ht, htlw, ec), data) in enumerate(self.info.groupby(["hatchs", "hatchs_linewidths", 'edgecolors'], 
                                                                      sort = False)):
            polygon_kwargs = {'facecolors': data['facecolors'].to_list(), 
                              'linewidths': data['linewidths'].to_list(),
                              'linestyles': data['linestyles'].to_list()}
            
            polygon_kwargs.update(self._kwargs)
            polygon_coll = PolyCollection(**polygon_kwargs)
            polygon_coll.set_edgecolor(ec)
            if ht:
                polygon_coll.set_hatch(ht)
                polygon_coll.set_hatch_linewidth(htlw)

            polygons[f'{i}'] = polygon_coll
            self.info.loc[data.index, 'polygon_keys'] = f'{i}'
        
        return polygons
    
    def build_lines(self):
        '''构建图例 线 '''

        lines = {}
        line_kwargs = {'edgecolors': self.info['edgecolors'].to_list(), 
                       'linewidths': self.info['linewidths'].to_list(),
                       'linestyles': self.info['linestyles'].to_list()}
        line_kwargs.update(self._kwargs)
        lines['0'] = LineCollection(**line_kwargs)
        self.info.loc[:, 'line_keys'] = '0'

        return lines

    def build_points(self):
        '''构建图例 点 '''
        points = {}

        for i, ((mk, fc, ec), data) in enumerate(self.info.groupby(['pointmarkers', 'facecolors', 'edgecolors'], 
                                                 sort = False)):
            
            point_kwargs = {'sizes': data["pointsizes"].to_list(),
                            'linewidths': data['linewidths'].to_list(),
                            'linestyles': data['linestyles'].to_list()}

            point_kwargs.update(self._kwargs)
            point_kwargs['marker'] = mk
            point_coll = PointCollection(ax = self._ax, **point_kwargs)
            point_coll.set_facecolors(fc)
            point_coll.set_edgecolors(ec)

            points[f'{i}'] = point_coll
            self.info.loc[data.index, 'point_keys'] = f'{i}'

        return points

class TextStyles:

    def __init__(self, **kwargs):

        self.info = self._add_style_df_(**kwargs)

    def _init_xytext_like_(self, pars):

        pars = np.atleast_2d(pars)
        if pars.shape[0] == 1 and pars.shape[1] > 2:
            pars = pars.T
        ndim = pars.ndim

        if ndim > 2:
            pars = pars.mean(axis = (0, 1))

        shape = pars.shape
        if shape[1] > 2:
            pars = pars[:, :2]
        elif shape[1] < 2:
            if pars.size == 0:
                pars = np.array([[0, 0]])
            else:
                pars = np.repeat(pars, 2, axis = 1)

        return pars

    def _add_style_df_(self, family = None, color = None, style = None, variant = None, 
                       weight = None, stretch = None, size = None, fname = None, 
                       math_fontfamily = None, **kwargs):
        
        if color is None:
            color = [plt.rcParams['text.color']]
        else:
            color = to_hex_list(color)

        family = tools.IterList(family)
        style = tools.IterList(style)
        variant = tools.IterList(variant)
        weight = tools.IterList(weight)
        stretch = tools.IterList(stretch)
        size = tools.IterList(size)
        fname = tools.IterList(fname)
        math_fontfamily = tools.IterList(math_fontfamily)

        par_lengths = [len(color), len(family), len(style), len(variant), len(weight),
                       len(stretch), len(size), len(fname), len(math_fontfamily)]
        
        for k, v in kwargs.items():
            if k == 'xytext':
                v = self._init_xytext_like_(v)
            else:
                v = tools.keep_iterable(v)
            kwargs[k] = v
            par_lengths.append(len(v))

        l = max(par_lengths)

        color = tools.resize_items(color, l, True)

        sfonts = []
        for c, f, stl, vt, wt, stt, s, fn, mff \
            in zip(color, family, style, variant, weight, stretch, size, fname, math_fontfamily):

            sfont = ftm.FontProperties(family = f, style = stl, variant = vt, weight = wt, 
                                       stretch = stt, size = s, fname = fn, math_fontfamily = mff)
            
            sfonts.append([sfont, c])

        info = pd.DataFrame(sfonts, columns = ['font', 'color'])

        for k, v in kwargs.items():
            v = tools.resize_items(v, l, True)
            info.loc[:, k] = v

        return info
    
    def __getitem__(self, indices):
        i = indices % len(self.info)
        pars = self.info.loc[i].to_dict()
        return pars
    
