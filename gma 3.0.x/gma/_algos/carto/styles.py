# -*- coding: utf-8 -*-
'''样式表：几何与文本样式的轮换与图例句柄。'''

from . import tools, plt, pd, np, ftm

from .utils import (drop_duplicates, to_hex_list, to_marker_obj, to_linewidths,
                    PointCollection, PolyCollection, LineCollection)

def _row_pars_(style, i, columns = None):

    '''取第 i 行样式参数（超出轮转）并合并额外参数。-> dict'''
    ### 整行字典惰性缓存，避免逐个要素走 pandas 定位（样式表构造后不再改值）
    rows = getattr(style, '_rows', None)
    if rows is None or len(rows) != len(style.info):
        rows = style._rows = style.info.to_dict('records')

    i = i % len(rows)

    if columns is None:
        pars = dict(rows[i])
    else:
        pars = {c: rows[i][c] for c in columns}

    pars.update(getattr(style, '_kwargs', {}))

    return pars


class HandleStyles:

    '''图例句柄的生成器。'''
    def __init__(self, style):

        self.info = style.info
        self._kwargs = style._kwargs
        self._ax = style._ax
        self._columns = {'polygon'
            : ['facecolors', 'edgecolors', 'hatchs', 'hatchs_linewidths',
               'linewidths', 'linestyles'],
                         'line': ['edgecolors', 'linewidths', 'linestyles'],
                         'point': ['facecolors', 'edgecolors', 'pointmarkers',
                                   'pointsizes',
                                   'linewidths', 'linestyles'],
                        }

    def _build_handles_(self, func, gtype = 'polygon'):
        '''按样式表分组生成图例句柄。'''
        key_column = f'{gtype}_keys'
        info = drop_duplicates(self.info.loc[:, self._columns[gtype] + [key_column]])

        all_handles = {}
        for key, data in info.groupby(key_column):
            handles = []
            for kwargs in data[self._columns[gtype]].to_dict('records'):
                kwargs.update(self._kwargs)
                handles.append(func(**kwargs))

            all_handles[key] = handles

        return all_handles

    def polygons(self):

        '''多边形图例句柄。'''
        def build_handle(**kwargs):
            '''生成单个图例句柄。'''
            hatch = kwargs.pop('hatchs')
            hatch_linewidth = kwargs.pop('hatchs_linewidths')

            handle = PolyCollection(**kwargs)
            if hatch:
                handle.set_hatch(hatch)
            handle.set_hatch_linewidth(hatch_linewidth)

            return handle

        return self._build_handles_(build_handle, gtype = 'polygon')

    def lines(self):
        '''线图例句柄。'''
        return self._build_handles_(LineCollection, gtype = 'line')

    def points(self):
        '''点图例句柄。'''
        def build_handle(**kwargs):
            '''生成单个图例句柄。'''
            size = kwargs.pop("pointsizes")
            marker = kwargs.pop("pointmarkers")
            handle = PointCollection(ax = self._ax, sizes = size, marker = marker,
                **kwargs)
            return handle
        return self._build_handles_(build_handle, gtype = 'point')

class StylesBase:

    '''样式表基类：多边形、线与线型的样式组合。'''
    def __init__(self, facecolors = '#BED2FF', edgecolors = '#B2B2B2', hatchs = None,
        hatchs_linewidths = None,
                 linewidths = None, linestyles = 'solid', **kwargs):

        self.info = self._gen_style_df_(facecolors, edgecolors, hatchs,
            hatchs_linewidths,
                                        linewidths, linestyles)

        self._kwargs = kwargs

    def _gen_style_df_(self, facecolors = None, edgecolors = None, hatchs = None,
        hatchs_linewidths = None,
                       linewidths = None, linestyles = 'solid'):

        # 多边形/线
        '''按样式参数生成轮换的样式表。'''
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

        polygon_kwargs = {'facecolors':facecolors, 'edgecolors':edgecolors, 'linewidths'
            :linewidths, 'linestyles': linestyles}

        coll_base = PolyCollection(**polygon_kwargs)

        facecolors = to_hex_list(coll_base.get_facecolors())
        edgecolors = to_hex_list(coll_base.get_edgecolors())
        linewidths = coll_base.get_linewidths()
        linestyles = coll_base.get_linestyles()

        hatchs = tools.keep_iterable(hatchs)
        hatchs_linewidths = to_linewidths(hatchs_linewidths)

        l0, l1, l2, l3 = len(facecolors), len(edgecolors), len(linewidths), len(
            linestyles)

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

        info = pd.DataFrame(index = range(l), columns = GEOM_STYPE_NAME,
            dtype = 'object')
        info.loc[:, "facecolors"] = facecolors
        info.loc[:, "edgecolors"] = edgecolors
        info.loc[:, "hatchs"] = hatchs
        info.loc[:, "hatchs_linewidths"] = hatchs_linewidths
        info.loc[:, "linewidths"] = linewidths
        info.loc[:, "linestyles"] = linestyles

        return info

    def _get_line_stype_(self, i):
        '''取第 i 组线型参数。'''
        return _row_pars_(self, i, ["edgecolors", "linewidths", "linestyles"])

    def __getitem__(self, indices):

        return _row_pars_(self, indices)

class GeometryStyles(StylesBase):

    '''
    Style table of vector geometries: polygons, lines and points.
    '''

    def __init__(self, pointmarkers = 'o', pointsizes = None, ax = None, **kwargs):
        '''
        Main entry: from gma.carto.plot import GeometryStyles.

        Optional
        --------
        facecolors = str, tuple, list or None. Default '#BED2FF'.
            Polygon fill color. Only for 'Polygon' or 'Point' geometries. If it is a
            list, assign a different color to each style. For more, matplotlib.colors.

        edgecolors = str, tuple, list or None. Default '#B2B2B2'.
            The edge or line color. If it is a list, assign a different color to each
            style. For more, matplotlib.colors.

        hatchs = str, list or None. Default None.
            Polygon fill style. Only for 'Polygon' geometries. May be {'/', '\', '|',
            '-', '+', 'x', 'o', 'O', '.', '*'} or a combination thereof. If it is a
            list, assign a different hatch to each style. For more, matplotlib.hatch.

        hatchs_linewidths = float, list or None. Default None.
            Hatch line width. Only for 'Polygon' geometries. If it is a list, assign a
            different line width to each hatch.

        linewidths = float or list. Default None.
            The edge or line width. If it is a list, assign a different line width to
            each style. Default(None) matplotlib.pyplot.rcParams['lines.linewidth'].

        linestyles = str, list or tuple. Default 'solid'.
            The edge or line style. Only for 'Polygon' or 'Line' geometries. May be
            {'-', '--', '-.', ':', '', (offset, on-off-seq), ...}. If it is a list,
            assign a different line style to each style. For more,
            matplotlib.lines.lineStyles.

        pointmarkers = str, list or None. Default 'o'.
            The point marker. Only for 'Point' geometries. If it is a list, assign a
            different marker to each style. For more, matplotlib.lines.lineMarkers.

        pointsizes = float, list or None. Default None.
            The point size. Only for 'Point' geometries. If it is a list, assign a
            different size to each style.

        ax = matplotlib.axes.Axes or None. Default None.
            A matplotlib subplot that points are measured on. If None, take the subplot
            of the map frame when the style is plotted.

        **kwargs
            Other parameters passed to matplotlib.collections.Collection.

        Attributes
        ----------
        info: pandas.DataFrame.
            One row per style group, with the columns facecolors, edgecolors, hatchs,
            hatchs_linewidths, linewidths, linestyles, pointmarkers, pointsizes, plus
            the key columns polygon_keys, line_keys and point_keys filled by the
            builders.

        Examples
        --------
        >>> from gma import gio, sample_data
        >>> from gma.carto.plot import GeometryStyles, MapFrame
        >>> ly = gio.open_vector(sample_data.path('counties'))
        >>> mf = MapFrame(bounds = [93.9, 39.4, 94.1, 39.6])
        >>> pv = mf.add_vector(ly)
        >>> style = GeometryStyles(facecolors = ['#BED2FF', '#FFE3C6'],
        ...                        hatchs = ['', '//'], linewidths = 0.5)
        >>> print(len(style.info), style.info['hatchs'].to_list())
        2 ['', '//']
        >>> colls = pv.plot(style)
        >>> print(len(colls), type(colls[0]).__name__)
        2 PolyCollection
        >>> mf.ax.figure.savefig('counties.png', dpi = 300, bbox_inches = 'tight')
        '''

        super().__init__(**kwargs)
        self._add_style_df_(pointmarkers, pointsizes)

        self._ax = ax

    def _add_style_df_(self, pointmarkers = 'o', pointsizes = None):

        '''补充点标记与点大小的样式列。'''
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
            # 按整行重复补齐到 l 行，末尾截断（不能只取 l-l0 行）
            reps = -(-l // l0)
            self.info = pd.concat([self.info] * reps, ignore_index = True).iloc[:l]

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
        '''构建多边形图例句柄。'''

        polygons = {}

        for i, ((ht, htlw, ec),
            data) in enumerate(
            self.info.groupby(["hatchs", "hatchs_linewidths", 'edgecolors'],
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
        '''构建线图例句柄。'''

        lines = {}
        line_kwargs = {'edgecolors': self.info['edgecolors'].to_list(),
                       'linewidths': self.info['linewidths'].to_list(),
                       'linestyles': self.info['linestyles'].to_list()}
        line_kwargs.update(self._kwargs)
        lines['0'] = LineCollection(**line_kwargs)
        self.info.loc[:, 'line_keys'] = '0'

        return lines

    def build_points(self):
        '''构建点图例句柄。'''
        points = {}

        for i, ((mk, fc, ec),
            data) in enumerate(
            self.info.groupby(['pointmarkers', 'facecolors', 'edgecolors'],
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

    '''
    Style table of texts: font, color, size and position.
    '''

    def __init__(self, **kwargs):
        '''
        Main entry: from gma.carto.plot import TextStyles.

        Optional
        --------
        family = str, list or None. Default None.
            The font family. If it is a list, assign a different family to each style.
            Default(None) matplotlib.pyplot.rcParams['font.family'].

        color = str, tuple, list or None. Default None.
            The text color. If it is a list, assign a different color to each style.
            Default(None) matplotlib.pyplot.rcParams['text.color'].

        style = str, list or None. Default None.
            The font style, 'normal', 'italic' or 'oblique'. If it is a list, assign a
            different style to each style. Default(None) 'normal'.

        variant = str, list or None. Default None.
            The font variant, 'normal' or 'small-caps'. If it is a list, assign a
            different variant to each style. Default(None) 'normal'.

        weight = str, int, list or None. Default None.
            The font weight, a value in the range 0-1000 or one of 'ultralight',
            'light', 'normal', 'regular', 'book', 'medium', 'roman', 'semibold',
            'demibold', 'demi', 'bold', 'heavy', 'extra bold', 'black'. If it is a list,
            assign a different weight to each style. Default(None)
            matplotlib.pyplot.rcParams['font.weight'].

        stretch = str, int, list or None. Default None.
            The font stretch, a value in the range 0-1000 or one of 'ultra-condensed',
            'condensed', 'normal', 'expanded', 'ultra-expanded'. If it is a list, assign
            a different stretch to each style. Default(None) 'normal'.

        size = float, list or None. Default None.
            The font size. If it is a list, assign a different size to each style.
            Default(None) matplotlib.pyplot.rcParams['font.size'].

        fname = str, list or None. Default None.
            The path of a font file to load. If it is a list, assign a different font
            file to each style.

        math_fontfamily = str, list or None. Default None.
            The font family of math texts, such as 'dejavusans', 'stix' or 'cm'.
            Default(None) matplotlib.pyplot.rcParams['mathtext.fontset'].

        **kwargs
            Other text parameters, such as xytext for the label offset or ha and va for
            the anchor, kept in the style table and passed to the labels.

        Attributes
        ----------
        info: pandas.DataFrame.
            One row per style group, with the columns font (a
            matplotlib.font_manager.FontProperties) and color, plus one column per
            keyword argument passed in.

        Used by PlotVector.add_labels to style the labels of a layer.

        Examples
        --------
        >>> from gma.carto.plot import TextStyles
        >>> ts = TextStyles(family = 'serif', color = 'black',
        ...                 size = 8, xytext = (2, 2))
        >>> print(len(ts.info), list(ts.info.columns))
        1 ['font', 'color', 'xytext']
        >>> print(ts[0]['color'], ts[0]['xytext'].tolist())
        #000000ff [2, 2]
        '''

        self.info = self._add_style_df_(**kwargs)

    def _init_xytext_like_(self, pars):

        '''整理文本偏移与位置参数。'''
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

        '''按字体参数生成文本样式表。'''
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
            in zip(color, family, style, variant, weight, stretch, size, fname,
                math_fontfamily):

            sfont = ftm.FontProperties(family = f, style = stl, variant = vt,
                weight = wt, stretch = stt, size = s, fname = fn, math_fontfamily = mff)

            sfonts.append([sfont, c])

        info = pd.DataFrame(sfonts, columns = ['font', 'color'])

        for k, v in kwargs.items():
            v = tools.resize_items(v, l, True)
            info.loc[:, k] = v

        return info

    def __getitem__(self, indices):
        return _row_pars_(self, indices)

