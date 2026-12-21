# -*- coding: utf-8 -*-
'''地图外观：指北针、比例尺与外观包装。'''

from . import copy, tools, tph, clt, mpath, const, np, error, SpatialMeasure, env

from .styles import TextStyles
from .utils import PolyCollection, LineCollection, PlotText, get_paths_bounds


def move_paths_to(paths, loc = (0, 0)):
    '''把路径集合平移到指定位置。'''
    verts_min = get_paths_bounds(paths)[:2]

    move_size = np.array(loc) - verts_min
    for path in paths:
        path.vertices = path.vertices + move_size

    return paths

def build_paths(t_paths = [], vertices_list = [], codes_list = []):

    '''按顶点与路径编码生成路径，并归零到原点。'''
    p_paths = [mpath.Path(vertices, codes) for vertices,
        codes in zip(vertices_list, codes_list)]

    norths = t_paths + p_paths
    norths = move_paths_to(norths, (0, 0))

    return norths

class MapAppearanceBase:
    '''
    Base class of a map appearance, and the contract MapAppearance relies on.

    An appearance turns itself into matplotlib artists inside the area that
    MapAppearance gives it. The contract has three parts: the class attribute mtype, the
    two default style tables, and a build method. Subclass this class both for the
    built-in styles and for your own.

    Attributes
    ----------
    mtype = str. Default 'custom'.
        The kind of the appearance. It is shown by str() and used as the key of
        MapFrame._map_appearances.

    _def_geom_style = dict. Default {}.
        Group name -> collection keywords, applied to every group of build() that has a
        matplotlib Collection in it.

    _def_text_style = dict. Default {}.
        Group name -> text keywords, applied to every group of build() that has a
        PlotText in it.

    build(): dict, or artist
        Called by MapAppearance on every plot. Return group name -> element, where an
        element is a matplotlib Collection, a PlotText, or a list of them. A bare
        artist or a bare list of artists is taken as group 'base'. Leave a group out
        when it has nothing in it; an empty collection breaks the bounds.

    _size = float. Default 0.3.
        The footprint of the appearance, as a fraction of the map frame width.
        MapAppearance overwrites it when add_appearance gets a size.
    '''

    mtype = 'custom'

    ## 外观自身的占地比例（占图框宽度），可由 MapAppearance 的 size 覆盖
    _size = 0.3

    def __init__(self, **kwargs):

        self._mf = kwargs.pop('map_frame', None)
        self._loc = tools.resize_items(kwargs.pop('loc', [0, 0]), 2)

        self._def_geom_style = {}
        self._def_text_style = {}

    def build(self):

        '''Turn this appearance into matplotlib artists. -> dict'''
        raise NotImplementedError(f'{self.__class__.__name__} has no build method, '
                                  'it should return a dict of group -> artist.')

    def _frame_span_(self, pad = 0.1):

        '''把占地比例换算成图框坐标：crs、左下角、间距与长度。'''
        pads = tools.keep_iterable(pad)

        if self._mf is None:
            mcrs = 'WGS84'
            mpads = tools.IterList(pads)
            mlength = self._size * (1 - mpads[-1])
            mloc = list(self._loc)
        else:
            xmin0, xmax0 = self._mf.ax.get_xlim() # 地图范围
            ymin0, ymax0 = self._mf.ax.get_ylim() # 地图范围

            length = (xmax0 - xmin0) * self._size
            mpads = tools.IterList([length * p for p in pads])
            mlength = length * (1 - pads[-1])
            mcrs = self._mf.crs

            mloc = [(xmax0 - xmin0) * self._loc[0] + xmin0,
                    (ymax0 - ymin0) * self._loc[1] + ymin0]

        res = (mcrs, mloc, mpads, mlength)

        return res

class ScaleBarBase(MapAppearanceBase):
    '''Base class of a scale bar, measuring the bar and drawing the unit.'''

    mtype = 'scale bar'

    def __init__(self, unit = 'km', pad = 0.1, length = 0.2, **kwargs):
        '''
        Create the shared state of a scale bar.

        Optional
        --------
        unit = str. Default 'km'.
            The distance unit. It is drawn at the right end of the bar, and it decides
            how the bar is measured on the map frame.

        pad = float or list. Default 0.1.
            The gap between the ticks and their labels, then between the bar and the
            unit.

        length = float. Default 0.2.
            The bar length, as a fraction of the map frame width.

        **kwargs
            Other parameters of TextStyles, such as family, size and color.
        '''

        super().__init__(**kwargs)

        self._unit = unit
        self._pad = pad
        self._size = length

        self._text_style = TextStyles(**kwargs)

        self._def_geom_style = {'main': {}, 'sub': {}}
        self._def_text_style = {'unit': {}, 'label': {}}

        self._text_styles_()

    def _text_styles_(self):
        '''把字体与颜色并进默认文本样式，与指北针共用一套文本参数。'''
        ts = self._text_style[0]
        for group in self._def_text_style:
            self._def_text_style[group]['fontproperties'] = ts['font']
            self._def_text_style[group]['color'] = ts['color']

    def _distance_(self, mcrs, mloc, mlength):

        '''整条比例尺在指定单位下的真实长度。'''
        p0 = mloc
        p1 = [p0[0] + mlength, p0[1]]
        mis = SpatialMeasure([p0, p1], mcrs)
        res = mis.distance(self._unit)

        return res

class ScaleBarTicks(ScaleBarBase):
    '''A scale line with ticks on the ends and in between.'''

    def __init__(self, unit = 'km', decimals = 1, pad = 0.02, length = 0.3,
                 spindle = 0.5, height = 0.12, minor_ticks = None, **kwargs):
        '''
        Create a Ticks scale bar.

        Optional
        --------
        unit = str. Default 'km'.
            The distance unit. It is drawn at the right end of the bar, and it decides
            how the bar is measured on the map frame.

        decimals = int. Default 1.
            The decimals of the labels.

        pad = float or list. Default 0.02.
            The gap between the ticks and their labels, then between the bar and the
            unit.

        length = float. Default 0.3.
            The bar length, as a fraction of the map frame width.

        spindle = float or list. Default 0.5.
            The positions of the main ticks, as fractions of the bar length. The two
            ends are always ticked, so 0.5 makes a three step bar.

        height = float. Default 0.12.
            The tick height, as a fraction of the bar length.

        minor_ticks = dict. Default {'position': [0.25, 0.75], 'height': 0.08}.
            The positions and the height of the minor ticks. The height is again a
            fraction of the bar length, and an empty position list drops the minor
            ticks.

        **kwargs
            Other parameters of TextStyles, such as family, size and color.
        '''

        super().__init__(unit, pad, length, **kwargs)

        if minor_ticks is None:
            minor_ticks = {'position': [0.25, 0.75], 'height': 0.08}

        self._height = height
        self._spindle = tools.keep_iterable(spindle)
        self._decimals = decimals
        self._minor_ticks = minor_ticks

        self._def_text_style = {'unit': dict(ha = 'left', va = 'bottom'),
                                'label': dict(ha = 'center', va = 'bottom')}

        self._def_geom_style = {'main': dict(edgecolors = 'black',
                                             capstyle = 'projecting'),
                                'minor': dict(edgecolors = 'black',
                                              capstyle = 'projecting')}

        self._text_styles_()

    def build(self):

        '''生成比例尺的线集合与文本要素。'''
        scale_bar = {}

        mcrs, mloc, mpads, mlength = self._frame_span_(self._pad)
        height = mlength * self._height

        p0 = mloc
        p1 = [p0[0] + mlength, p0[1]]
        bar_vertices = [p0, p1]
        bar_codes = [1, 2]

        main = LineCollection()
        main_paths = [mpath.Path(bar_vertices, bar_codes)]
        main._paths = main_paths

        spindle = np.sort(np.clip(self._spindle + [0, 1], 0, 1))
        mis = SpatialMeasure([p0, p1], mcrs)
        dis = mis.distance(self._unit)

        pad_label = mpads[0]
        texts = []
        for s in set(spindle):
            h_p0 = [mloc[0] + mlength * s, mloc[1]]
            h_p1 = [mloc[0] + mlength * s, mloc[1] + height]

            bar_vertices_s = [h_p0, h_p1]
            main_paths.append(mpath.Path(bar_vertices_s, bar_codes))

            t = f'{round(s * dis, self._decimals):g}'
            x, y = h_p1[0], h_p1[1] + pad_label
            texts.append(PlotText(x, y, t))

        pad_unit = mpads[1]
        u_x, u_y = [mloc[0] + mlength + pad_unit, mloc[1]]
        u_text = PlotText(u_x, u_y, self._unit)

        minor_pos = self._minor_ticks.get('position', [])
        minor_height = self._minor_ticks.get('height',
            self._height * 0.5) * mlength

        minor = LineCollection()
        minor_paths = []

        for pos in minor_pos:
            if pos in spindle or pos <= 0 or pos >= 1:
                continue

            m_p0 = [mloc[0] + mlength * pos, mloc[1]]
            m_p1 = [mloc[0] + mlength * pos, mloc[1] + minor_height]

            bar_vertices_m = [m_p0, m_p1]
            bar_codes_m = [1, 2]
            minor_paths.append(mpath.Path(bar_vertices_m, bar_codes_m))

        if minor_paths:
            minor._paths = minor_paths
            scale_bar['minor'] = minor

        scale_bar['unit'] = u_text
        scale_bar['main'] = main
        scale_bar['label'] = texts

        return scale_bar

class _SegmentBar(ScaleBarBase):

    '''比例尺分段基类：分段、数字与单位文本，子类只管几何。'''

    def __init__(self, unit = 'km', decimals = 1, pad = 0.02, length = 0.3,
                 height = 0.12, divisions = 4, subdivisions = 2,
                 colors = ('black', 'white'), numbers = 'divisions',
                 labels = 'above', marks = None, **kwargs):

        super().__init__(unit, pad, length, **kwargs)

        self._height = height
        self._decimals = decimals
        self._divisions = divisions
        self._subdivisions = subdivisions
        self._colors = list(colors)
        self._numbers = numbers
        self._labels = labels
        self._marks = {} if marks is None else dict(marks)

        self._check_()

        if self._labels == 'above':
            self._def_text_style = {'unit': dict(ha = 'left', va = 'bottom'),
                                    'label': dict(ha = 'center', va = 'bottom')}
        else:
            self._def_text_style = {'unit': dict(ha = 'left', va = 'top'),
                                    'label': dict(ha = 'center', va = 'top')}

        self._text_styles_()

    def _check_(self):

        '''校验分段与文本参数。'''
        if self._divisions < 1:
            raise error.ParameterError(
                f'divisions needs a positive int, got {self._divisions}.')
        if self._subdivisions < 0:
            raise error.ParameterError(
                'subdivisions needs a non-negative int, got '
                f'{self._subdivisions}.')
        if len(self._colors) != 2:
            raise error.ParameterError(
                f'colors needs two entries, got {len(self._colors)}.')
        if self._numbers not in ('divisions', 'ends', 'none'):
            raise error.ParameterError(
                "numbers needs 'divisions', 'ends' or 'none', got "
                f'{self._numbers!r}.')
        if self._labels not in ('above', 'below'):
            raise error.ParameterError(
                f"labels needs 'above' or 'below', got {self._labels!r}.")

    def _layout_(self):

        '''给出几何参数、分段格子与标签位置。'''
        mcrs, mloc, mpads, mlength = self._frame_span_(self._pad)
        height = mlength * self._height

        d, sb = self._divisions, self._subdivisions
        if sb:
            cells = [(i / (d * sb), (i + 1) / (d * sb)) for i in range(sb)]
        else:
            cells = [(0.0, 1 / d)]
        cells += [(k / d, (k + 1) / d) for k in range(1, d)]

        if self._numbers == 'divisions':
            ss = {0.0, 1.0} | {cell[0] for cell in cells}
        elif self._numbers == 'ends':
            ss = {0.0, 1.0}
        else:
            ss = set()

        res = (mcrs, mloc, mpads, mlength, height, cells, sorted(ss))

        return res

    def _texts_(self, mloc, mpads, mlength, height, ss, dis):

        '''生成刻度的数字与单位文本。'''
        sign = 1 if self._labels == 'above' else -1
        y = mloc[1] + sign * (height + mpads[0])

        texts = []
        for s in ss:
            x = mloc[0] + mlength * s
            t = f'{round(s * dis, self._decimals):g}'
            texts.append(PlotText(x, y, t))

        u_x = mloc[0] + mlength + mpads[1]
        u_text = PlotText(u_x, mloc[1], self._unit)

        res = (texts, u_text)

        return res

    def _cell_box_(self, mloc, mlength, s0, s1, y0, y1):

        '''一格对应的闭合矩形路径。'''
        x0 = mloc[0] + mlength * s0
        x1 = mloc[0] + mlength * s1

        res = [(x0, y0), (x0, y1), (x1, y1), (x1, y0), (x0, y0)]

        return res

    def _mark_heights_(self, cells, d, height):

        '''按主分割与细分给出每根标记的高度。'''
        h_div = height * self._marks.get('division', 1.0)
        h_sub = height * self._marks.get('subdivision', 0.6)

        mains = [k / d for k in range(d + 1)]
        marks = []
        for s in sorted({cell[0] for cell in cells} | {1.0}):
            near = min(abs(s - m) for m in mains)
            marks.append((s, h_div if near < 1e-9 else h_sub))

        res = marks

        return res

class ScaleBarAlternating(_SegmentBar):
    '''A bar of alternating blocks, the first division subdivided.'''

    def __init__(self, unit = 'km', decimals = 1, pad = 0.02, length = 0.3,
                 height = 0.12, divisions = 4, subdivisions = 2,
                 colors = ('black', 'white'), numbers = 'divisions',
                 labels = 'above', **kwargs):
        '''
        Create an alternating scale bar.

        Optional
        --------
        unit = str. Default 'km'.
            The distance unit. It is drawn at the right end of the bar, and it decides
            how the bar is measured on the map frame.

        decimals = int. Default 1.
            The decimals of the labels.

        pad = float or list. Default 0.02.
            The gap between the ticks and their labels, then between the bar and the
            unit.

        length = float. Default 0.3.
            The bar length, as a fraction of the map frame width.

        height = float. Default 0.12.
            The bar height, as a fraction of the bar length.

        divisions = int. Default 4.
            The number of divisions of the bar.

        subdivisions = int. Default 2.
            The cells the first division is split into, 0 keeps it undivided. Only the
            first division is ever subdivided, as in most printed maps.

        colors = tuple of two str. Default ('black', 'white').
            The fill colors, the first one is used by the first cell.

        numbers = str. Default 'divisions'.
            The labels to show, one of 'divisions', 'ends' and 'none'.

        labels = str. Default 'above'.
            The side of the labels, one of 'above' and 'below'.

        **kwargs
            Other parameters of TextStyles, such as family, size and color.
        '''

        super().__init__(unit, decimals, pad, length, height, divisions,
                         subdivisions, colors, numbers, labels, **kwargs)

        self._def_geom_style = {'fill': dict(edgecolors = 'black',
                                             linewidths = 0.6)}

    def build(self):

        '''生成交替块与文本要素。'''
        mcrs, mloc, mpads, mlength, height, cells, ss = self._layout_()

        vertices = []
        facecolors = []
        for i, (s0, s1) in enumerate(cells):
            vertices.append(self._cell_box_(mloc, mlength, s0, s1, mloc[1],
                                            mloc[1] + height))
            facecolors.append(self._colors[i % 2])

        fill = PolyCollection()
        fill.set_polygons(vertices, [[1, 2, 2, 2, 79]] * len(vertices))
        fill.set_facecolor(facecolors)

        dis = self._distance_(mcrs, mloc, mlength)
        texts, u_text = self._texts_(mloc, mpads, mlength, height, ss, dis)

        scale_bar = {'fill': fill, 'unit': u_text, 'label': texts}

        return scale_bar

class ScaleBarDoubleAlternating(_SegmentBar):
    '''Two rows of alternating blocks, the lower row in reverse colors.'''

    def __init__(self, unit = 'km', decimals = 1, pad = 0.02, length = 0.3,
                 height = 0.12, divisions = 4, subdivisions = 2,
                 colors = ('black', 'white'), numbers = 'divisions',
                 labels = 'above', **kwargs):
        '''
        Create a double alternating scale bar.

        Optional
        --------
        unit = str. Default 'km'.
            The distance unit. It is drawn at the right end of the bar, and it decides
            how the bar is measured on the map frame.

        decimals = int. Default 1.
            The decimals of the labels.

        pad = float or list. Default 0.02.
            The gap between the ticks and their labels, then between the bar and the
            unit.

        length = float. Default 0.3.
            The bar length, as a fraction of the map frame width.

        height = float. Default 0.12.
            The total height of the two rows, as a fraction of the bar length.

        divisions = int. Default 4.
            The number of divisions of the bar.

        subdivisions = int. Default 2.
            The cells the first division is split into, 0 keeps it undivided. Only the
            first division is ever subdivided, as in most printed maps.

        colors = tuple of two str. Default ('black', 'white').
            The fill colors of the two rows, the upper row starts with the first one.

        numbers = str. Default 'divisions'.
            The labels to show, one of 'divisions', 'ends' and 'none'.

        labels = str. Default 'above'.
            The side of the labels, one of 'above' and 'below'.

        **kwargs
            Other parameters of TextStyles, such as family, size and color.
        '''

        super().__init__(unit, decimals, pad, length, height, divisions,
                         subdivisions, colors, numbers, labels, **kwargs)

        self._def_geom_style = {'fill': dict(edgecolors = 'black',
                                             linewidths = 0.6)}

    def build(self):

        '''生成上下两行交替块与文本要素。'''
        mcrs, mloc, mpads, mlength, height, cells, ss = self._layout_()

        row = height / 2
        vertices = []
        facecolors = []
        for i, (s0, s1) in enumerate(cells):
            top = self._cell_box_(mloc, mlength, s0, s1, mloc[1] + row,
                                  mloc[1] + height)
            bottom = self._cell_box_(mloc, mlength, s0, s1, mloc[1],
                                     mloc[1] + row)
            vertices += [top, bottom]
            facecolors += [self._colors[i % 2], self._colors[(i + 1) % 2]]

        fill = PolyCollection()
        fill.set_polygons(vertices, [[1, 2, 2, 2, 79]] * len(vertices))
        fill.set_facecolor(facecolors)

        dis = self._distance_(mcrs, mloc, mlength)
        texts, u_text = self._texts_(mloc, mpads, mlength, height, ss, dis)

        scale_bar = {'fill': fill, 'unit': u_text, 'label': texts}

        return scale_bar

class ScaleBarHollow(_SegmentBar):
    '''An outlined bar with no fill, divided at the main divisions.'''

    def __init__(self, unit = 'km', decimals = 1, pad = 0.02, length = 0.3,
                 height = 0.12, divisions = 4, subdivisions = 0,
                 colors = ('white', 'white'), numbers = 'divisions',
                 labels = 'above', **kwargs):
        '''
        Create a hollow scale bar.

        Optional
        --------
        unit = str. Default 'km'.
            The distance unit. It is drawn at the right end of the bar, and it decides
            how the bar is measured on the map frame.

        decimals = int. Default 1.
            The decimals of the labels.

        pad = float or list. Default 0.02.
            The gap between the ticks and their labels, then between the bar and the
            unit.

        length = float. Default 0.3.
            The bar length, as a fraction of the map frame width.

        height = float. Default 0.12.
            The bar height, as a fraction of the bar length.

        divisions = int. Default 4.
            The number of divisions of the bar.

        subdivisions = int. Default 0.
            The cells the first division is split into, 0 keeps it undivided.

        colors = tuple of two str. Default ('white', 'white').
            The fill colors. Both are white, so only the outline shows.

        numbers = str. Default 'divisions'.
            The labels to show, one of 'divisions', 'ends' and 'none'.

        labels = str. Default 'above'.
            The side of the labels, one of 'above' and 'below'.

        **kwargs
            Other parameters of TextStyles, such as family, size and color.
        '''

        super().__init__(unit, decimals, pad, length, height, divisions,
                         subdivisions, colors, numbers, labels, **kwargs)

        self._def_geom_style = {'fill': dict(edgecolors = 'black',
                                             linewidths = 1.0),
                                'main': dict(edgecolors = 'black',
                                             capstyle = 'projecting')}

    def build(self):

        '''生成空心块、内部分割线与文本要素。'''
        mcrs, mloc, mpads, mlength, height, cells, ss = self._layout_()

        fill = PolyCollection()
        fill.set_polygons([self._cell_box_(mloc, mlength, 0.0, 1.0, mloc[1],
                                          mloc[1] + height)], [[1, 2, 2, 2, 79]])
        fill.set_facecolor(self._colors[0])

        main = LineCollection()
        main_paths = []
        for s, _ in self._mark_heights_(cells, self._divisions, height):
            if s <= 0 or s >= 1:
                continue
            x = mloc[0] + mlength * s
            main_paths.append(mpath.Path([(x, mloc[1]),
                                          (x, mloc[1] + height)], [1, 2]))

        dis = self._distance_(mcrs, mloc, mlength)
        texts, u_text = self._texts_(mloc, mpads, mlength, height, ss, dis)

        scale_bar = {'fill': fill, 'unit': u_text, 'label': texts}

        if main_paths:
            main._paths = main_paths
            scale_bar['main'] = main

        return scale_bar

class ScaleBarStepped(_SegmentBar):
    '''One folded line that steps between the full and half bar height.'''

    def __init__(self, unit = 'km', decimals = 1, pad = 0.02, length = 0.3,
                 height = 0.12, step = 0.5, divisions = 4, subdivisions = 0,
                 colors = ('black', 'white'), numbers = 'divisions',
                 labels = 'above', **kwargs):
        '''
        Create a stepped scale bar.

        Optional
        --------
        unit = str. Default 'km'.
            The distance unit. It is drawn at the right end of the bar, and it decides
            how the bar is measured on the map frame.

        decimals = int. Default 1.
            The decimals of the labels.

        pad = float or list. Default 0.02.
            The gap between the ticks and their labels, then between the bar and the
            unit.

        length = float. Default 0.3.
            The bar length, as a fraction of the map frame width.

        height = float. Default 0.12.
            The height of the tall cells, as a fraction of the bar length.

        step = float. Default 0.5.
            The height of the lowered cells, as a fraction of the bar height.

        divisions = int. Default 4.
            The number of divisions of the bar.

        subdivisions = int. Default 0.
            The cells the first division is split into, 0 keeps it undivided.

        colors = tuple of two str. Default ('black', 'white').
            The fill colors, the first one is used by the first cell.

        numbers = str. Default 'divisions'.
            The labels to show, one of 'divisions', 'ends' and 'none'.

        labels = str. Default 'above'.
            The side of the labels, one of 'above' and 'below'.

        **kwargs
            Other parameters of TextStyles, such as family, size and color.
        '''

        super().__init__(unit, decimals, pad, length, height, divisions,
                         subdivisions, colors, numbers, labels, **kwargs)

        self._step = step

        self._def_geom_style = {'main': dict(edgecolors = 'black',
                                             capstyle = 'projecting')}

    def build(self):

        '''生成阶梯折线与文本要素。'''
        mcrs, mloc, mpads, mlength, height, cells, ss = self._layout_()

        y0 = mloc[1]
        step = height * self._step

        points = [(mloc[0], y0), (mloc[0], y0 + height)]
        top = y0 + height
        for i, (s0, s1) in enumerate(cells):
            now = y0 + (height if i % 2 == 0 else step)
            if now != top:
                points.append((mloc[0] + mlength * s0, now))
            points.append((mloc[0] + mlength * s1, now))
            top = now
        points.append((mloc[0] + mlength, y0))

        main = LineCollection()
        main_paths = [mpath.Path(points, [1] + [2] * (len(points) - 1)),
                      mpath.Path([(mloc[0], y0),
                                  (mloc[0] + mlength, y0)], [1, 2])]
        main._paths = main_paths

        dis = self._distance_(mcrs, mloc, mlength)
        texts, u_text = self._texts_(mloc, mpads, mlength, height, ss, dis)

        scale_bar = {'main': main, 'unit': u_text, 'label': texts}

        return scale_bar

class ScaleBarDivision(_SegmentBar):
    '''A single baseline with marks, the first division subdivided.'''

    def __init__(self, unit = 'km', decimals = 1, pad = 0.02, length = 0.3,
                 height = 0.12, divisions = 4, subdivisions = 2,
                 colors = ('black', 'white'), numbers = 'divisions',
                 labels = 'above', marks = None, midpoint = False, **kwargs):
        '''
        Create a division scale bar.

        Optional
        --------
        unit = str. Default 'km'.
            The distance unit. It is drawn at the right end of the bar, and it decides
            how the bar is measured on the map frame.

        decimals = int. Default 1.
            The decimals of the labels.

        pad = float or list. Default 0.02.
            The gap between the ticks and their labels, then between the bar and the
            unit.

        length = float. Default 0.3.
            The bar length, as a fraction of the map frame width.

        height = float. Default 0.12.
            The mark height, as a fraction of the bar length.

        divisions = int. Default 4.
            The number of divisions of the bar.

        subdivisions = int. Default 2.
            The cells the first division is split into, 0 keeps it undivided. Only the
            first division is ever subdivided, as in most printed maps.

        colors = tuple of two str. Default ('black', 'white').
            The fill colors, the first one is used by the first cell.

        numbers = str. Default 'divisions'.
            The labels to show, one of 'divisions', 'ends' and 'none'.

        labels = str. Default 'above'.
            The side of the labels, one of 'above' and 'below'.

        marks = dict. Default {'division': 1.0, 'subdivision': 0.6}.
            The mark heights of the main divisions and of the subdivisions, as fractions
            of the bar height.

        midpoint = bool. Default False.
            Whether to draw one extra short mark at the middle of the first division.

        **kwargs
            Other parameters of TextStyles, such as family, size and color.
        '''

        marks = {'division': 1.0, 'subdivision': 0.6} if marks is None else marks
        super().__init__(unit, decimals, pad, length, height, divisions,
                         subdivisions, colors, numbers, labels, marks, **kwargs)

        self._midpoint = midpoint

        self._def_geom_style = {'main': dict(edgecolors = 'black',
                                             capstyle = 'projecting'),
                                'minor': dict(edgecolors = 'black',
                                              capstyle = 'projecting')}

    def build(self):

        '''生成底线、标记与文本要素。'''
        mcrs, mloc, mpads, mlength, height, cells, ss = self._layout_()

        y0 = mloc[1]
        main = LineCollection()
        main_paths = [mpath.Path([(mloc[0], y0), (mloc[0] + mlength, y0)],
                                 [1, 2])]

        minor = LineCollection()
        minor_paths = []

        h_div = height * self._marks.get('division', 1.0)
        for s, mark_height in self._mark_heights_(cells,
                                                  self._divisions, height):
            x = mloc[0] + mlength * s
            path = mpath.Path([(x, y0), (x, y0 + mark_height)], [1, 2])
            if mark_height == h_div:
                main_paths.append(path)
            else:
                minor_paths.append(path)

        if self._midpoint:
            x = mloc[0] + mlength / (2 * self._divisions)
            minor_paths.append(mpath.Path([(x, y0), (x, y0 + h_div * 0.6)],
                                          [1, 2]))

        main._paths = main_paths

        dis = self._distance_(mcrs, mloc, mlength)
        texts, u_text = self._texts_(mloc, mpads, mlength, height, ss, dis)

        scale_bar = {'main': main, 'unit': u_text, 'label': texts}

        if minor_paths:
            minor._paths = minor_paths
            scale_bar['minor'] = minor

        return scale_bar

class ScaleBarDoubleDivision(_SegmentBar):
    '''Two parallel lines, with the marks drawn between them.'''

    def __init__(self, unit = 'km', decimals = 1, pad = 0.02, length = 0.3,
                 height = 0.08, divisions = 4, subdivisions = 0,
                 colors = ('black', 'white'), numbers = 'divisions',
                 labels = 'above', marks = None, **kwargs):
        '''
        Create a double division scale bar.

        Optional
        --------
        unit = str. Default 'km'.
            The distance unit. It is drawn at the right end of the bar, and it decides
            how the bar is measured on the map frame.

        decimals = int. Default 1.
            The decimals of the labels.

        pad = float or list. Default 0.02.
            The gap between the ticks and their labels, then between the bar and the
            unit.

        length = float. Default 0.3.
            The bar length, as a fraction of the map frame width.

        height = float. Default 0.08.
            The gap between the two lines, as a fraction of the bar length.

        divisions = int. Default 4.
            The number of divisions of the bar.

        subdivisions = int. Default 0.
            The cells the first division is split into, 0 keeps it undivided.

        colors = tuple of two str. Default ('black', 'white').
            The fill colors, the first one is used by the first cell.

        numbers = str. Default 'divisions'.
            The labels to show, one of 'divisions', 'ends' and 'none'.

        labels = str. Default 'above'.
            The side of the labels, one of 'above' and 'below'.

        marks = dict. Default {'division': 1.0, 'subdivision': 0.5}.
            The mark heights of the main divisions and of the subdivisions, as fractions
            of the gap between the lines.

        **kwargs
            Other parameters of TextStyles, such as family, size and color.
        '''

        marks = {'division': 1.0, 'subdivision': 0.5} if marks is None else marks
        super().__init__(unit, decimals, pad, length, height, divisions,
                         subdivisions, colors, numbers, labels, marks, **kwargs)

        self._def_geom_style = {'main': dict(edgecolors = 'black',
                                             capstyle = 'projecting'),
                                'minor': dict(edgecolors = 'black',
                                              capstyle = 'projecting')}

    def build(self):

        '''生成双线、夹线标记与文本要素。'''
        mcrs, mloc, mpads, mlength, height, cells, ss = self._layout_()

        y0 = mloc[1]
        y1 = mloc[1] + height

        main = LineCollection()
        main_paths = [
            mpath.Path([(mloc[0], y0), (mloc[0] + mlength, y0)], [1, 2]),
            mpath.Path([(mloc[0], y1), (mloc[0] + mlength, y1)], [1, 2])]

        minor = LineCollection()
        minor_paths = []

        h_div = height * self._marks.get('division', 1.0)
        for s, mark_height in self._mark_heights_(cells,
                                                  self._divisions, height):
            x = mloc[0] + mlength * s
            path = mpath.Path([(x, y0), (x, y0 + mark_height)], [1, 2])
            if mark_height == h_div:
                main_paths.append(path)
            else:
                minor_paths.append(path)

        main._paths = main_paths

        dis = self._distance_(mcrs, mloc, mlength)
        texts, u_text = self._texts_(mloc, mpads, mlength, height, ss, dis)

        scale_bar = {'main': main, 'unit': u_text, 'label': texts}

        if minor_paths:
            minor._paths = minor_paths
            scale_bar['minor'] = minor

        return scale_bar

class CompassBase(MapAppearanceBase):
    '''Base class of a compass, holding the state every member shares.'''

    mtype = 'compass'

    def __init__(self, texts = ['N', 'W', 'S', 'E'], poly_size = 2.5, pad = 0.1,
        **kwargs):
        '''
        Create the shared state of a compass.

        Optional
        --------
        texts = str or list. Default ['N', 'W', 'S', 'E'].
            The direction labels. A member that draws one label uses the first item.

        poly_size = float. Default 2.5.
            The width of the arrow head, as a multiple of the text width.

        pad = float or list. Default 0.1.
            The gap between the text and the shape, then between the other texts.

        **kwargs
            Other parameters of TextStyles, such as family, size and color.
        '''

        super().__init__(**kwargs)

        ## 基类保留键不传给样式表
        kwargs.pop('map_frame', None)
        kwargs.pop('loc', None)

        self._text_style = TextStyles(**kwargs)
        self._texts = tools.keep_iterable(texts)
        self._poly_size = poly_size
        self._pads = tools.IterList(pad)

    def _get_text_patch_(self, text, fp, loc = (0, 0)):
        '''把文本转为可绘制的路径，横向中线对齐到竖直轴线。'''

        path = tph.TextPath(loc, text, prop = fp)

        ## 各图形都以 x = 0 为竖直轴线，字形按自身宽度居中才不会偏到一侧
        vertices = np.asarray(path.vertices)
        if len(vertices):
            vertices = vertices.copy()
            vertices[:, 0] -= (vertices[:, 0].max() + vertices[:, 0].min()) * 0.5

        patch = mpath.Path(vertices, path.codes)

        return patch

class CompassArrow(CompassBase):
    '''A two-tone north arrow, black on one side and white on the other.'''

    def __init__(self, texts = 'N', poly_size = 2.5, pad = 0.2, **kwargs):
        '''
        Create a two-tone north arrow.

        Optional
        --------
        texts = str or list. Default 'N'.
            The direction label. Only the first item is used when a list is given.

        poly_size = float. Default 2.5.
            The width of the arrow head, as a multiple of the text width.

        pad = float or list. Default 0.2.
            The gap between the text and the shape, then between the other texts.

        **kwargs
            Other parameters of TextStyles, such as family, size and color.
        '''

        super().__init__(texts, poly_size, pad, **kwargs)
        self._def_geom_style = {'base': dict(edgecolors = 'black', linewidths = 0.2,
                                             facecolors = ['black', 'black', 'white'])}

    def build(self):
        '''Build element paths. -> list[Path]'''

        t_paths, (p0, p1, p2, p3, p4) = self._get_style_points_()
        p_vertices0, p_codes0 = np.array([p0, p1, p2, p4]), np.array([1, 2, 2, 79])
        p_vertices1, p_codes1 = np.array([p0, p2, p3, p4]), np.array([1, 2, 2, 79])
        paths = build_paths(t_paths, [p_vertices0, p_vertices1], [p_codes0, p_codes1])
        norths = PolyCollection()
        norths._paths = paths

        return norths

    def _get_style_points_(self):

        # 文本
        '''计算指北针的文本路径与五个顶点。'''
        fp = self._text_style[0]['font']
        t_paths = [self._get_text_patch_(self._texts[0], fp)]

        # 图案
        t_xmin, t_ymin, t_xmax, t_ymax = get_paths_bounds(t_paths)

        xsize = (t_xmax - t_xmin) * self._poly_size
        ysize = xsize / 0.6
        pad = self._pads[0]

        corner = ((t_xmax + t_xmin) * 0.5, t_ymin - (t_ymax - t_ymin) * pad)

        # 按标准形状定义指北针4个顶点坐标
        p0 = corner
        p1 = [corner[0] - xsize * 0.5, corner[1] - ysize]
        p2 = [corner[0], corner[1] - ysize / 3 * 2]
        p3 = [corner[0] + xsize * 0.5, corner[1] - ysize]
        p4 = corner

        return t_paths, (p0, p1, p2, p3, p4)

class CompassStar(CompassBase):
    '''A four point star, every point black on one side and white on the other.'''

    def __init__(self, texts = 'N', poly_size = 2.5, pad = 0.2, **kwargs):
        '''
        Create a four point star.

        Optional
        --------
        texts = str or list. Default 'N'.
            The direction label. Only the first item is used when a list is given.

        poly_size = float. Default 2.5.
            The width of the arrow head, as a multiple of the text width.

        pad = float or list. Default 0.2.
            The gap between the text and the shape, then between the other texts.

        **kwargs
            Other parameters of TextStyles, such as family, size and color.
        '''

        super().__init__(texts, poly_size, pad, **kwargs)
        self._def_geom_style = {'base': dict(edgecolors = 'black', linewidths = 0.2,
                                             facecolors = ['black', 'black', 'white'])}

    def build(self):
        '''Build element paths. -> list[Path]'''

        t_paths, (p0, p1, p2, p3, p4, p5, p6, p7) = self._get_style_points_()

        p_vertices0 = np.array([p0, p1, p4, p5, p0, p2, p3, p6, p7, p2])
        p_codes0 = np.array([1, 2, 2, 2, 79, 1, 2, 2, 2, 79])
        p_vertices1 = np.array([p0, p7, p3, p4, p0, p2, p6, p5, p1, p2])
        p_codes1 = np.array([1, 2, 2, 2, 79, 1, 2, 2, 2, 79])

        paths = build_paths(t_paths, [p_vertices0, p_vertices1], [p_codes0, p_codes1])
        norths = PolyCollection()
        norths._paths = paths

        return norths

    def _get_style_points_(self):

        # 文本
        '''计算指北针的文本路径与八个顶点。'''
        fp = self._text_style[0]['font']
        t_paths = [self._get_text_patch_(self._texts[0], fp)]

        # 图案
        t_xmin, t_ymin, t_xmax, t_ymax = get_paths_bounds(t_paths)

        xsize = (t_xmax - t_xmin) * self._poly_size * 2
        ysize = xsize * 1.0
        pad = self._pads[0]

        corner = ((t_xmax + t_xmin) * 0.5, t_ymin - (t_ymax - t_ymin) * pad)

        p0 = corner
        p1 = [p0[0] + xsize * 1 / 12, p0[1] - ysize * 5 / 12]
        p2 = [p0[0] + xsize * 6 / 12, p0[1] - ysize * 6 / 12]
        p3 = [p0[0] + xsize * 1 / 12, p0[1] - ysize * 7 / 12]
        p4 = [p0[0], p0[1] - ysize]

        p5 = [p0[0] - xsize * 1 / 12, p0[1] - ysize * 7 / 12]
        p6 = [p0[0] - xsize * 6 / 12, p0[1] - ysize * 6 / 12]
        p7 = [p0[0] - xsize * 1 / 12, p0[1] - ysize * 5 / 12]

        return t_paths, (p0, p1, p2, p3, p4, p5, p6, p7)

class CompassRose(CompassBase):
    '''An eight point rose, labelled north, west, south and east.'''

    def __init__(self, texts = ['N', 'W', 'S', 'E'], poly_size = 2.5, pad = 0.2,
        **kwargs):
        '''
        Create an eight point rose.

        Optional
        --------
        texts = list of four str. Default ['N', 'W', 'S', 'E'].
            The four labels, in the order north, west, south and east.

        poly_size = float. Default 2.5.
            The width of the arrow head, as a multiple of the text width.

        pad = float or list. Default 0.2.
            The gap between the text and the shape, then between the other texts.

        **kwargs
            Other parameters of TextStyles, such as family, size and color.
        '''

        texts = tools.resize_items(texts, 4)
        super().__init__(texts, poly_size, pad, **kwargs)
        self._def_geom_style = {'base': dict(edgecolors = 'black', linewidths = 0.2,
                                             facecolors = ['black'] * 4 + ['black',
                                                                           'white'])}

    def build(self):
        '''Build element paths. -> list[Path]'''

        t_paths, (p0, p1, p2, p3, p4, p5, p6, p7, p8, p9, p10, p11, p12, p13, p14,
            p15) = self._get_style_points_()

        p_vertices0 = np.array([p0, p1, p9, p8, p0, p2, p3, p11, p10, p2,
                                p4, p5, p13, p12, p4, p6, p7, p15, p14, p6])
        p_codes0 = np.array([1, 2, 2, 2, 79] * 4)
        p_vertices1 = np.array([p0, p15, p7, p8, p0, p14, p13, p5, p6, p14,
                                p12, p11, p3, p4, p12, p10, p9, p1, p2, p10])
        p_codes1 = np.array([1, 2, 2, 2, 79] * 4)

        paths = build_paths(t_paths, [p_vertices0, p_vertices1], [p_codes0, p_codes1])

        norths = PolyCollection()
        norths._paths = paths

        return norths

    def _get_style_points_(self):

        # 文本
        '''计算四方位文本路径与十六个顶点。'''
        t_paths = [self._get_text_patch_(text, self._text_style[i]['font'])
                   for i, text in enumerate(self._texts)]

        # 图案
        t_xmin, t_ymin, t_xmax, t_ymax = get_paths_bounds(t_paths[:1])

        xsize = (t_xmax - t_xmin) * self._poly_size * 2
        ysize = xsize * 1.0

        corner = ((t_xmax + t_xmin) * 0.5, t_ymin - (t_ymax - t_ymin) * self._pads[0])

        p0 = corner
        p1 = [p0[0] + xsize * 1 / 12, p0[1] - ysize * 4 / 12]
        p2 = [p0[0] + xsize * 3 / 12, p0[1] - ysize * 3 / 12]
        p3 = [p0[0] + xsize * 2 / 12, p0[1] - ysize * 5 / 12]

        p4 = [p0[0] + xsize * 6 / 12, p0[1] - ysize * 6 / 12]
        p5 = [p0[0] + xsize * 2 / 12, p0[1] - ysize * 7 / 12]
        p6 = [p0[0] + xsize * 3 / 12, p0[1] - ysize * 9 / 12]
        p7 = [p0[0] + xsize * 1 / 12, p0[1] - ysize * 8 / 12]

        p8 = [p0[0], p0[1] - ysize]
        p9 = [p0[0] - xsize * 1 / 12, p0[1] - ysize * 8 / 12]
        p10 = [p0[0] - xsize * 3 / 12, p0[1] - ysize * 9 / 12]
        p11 = [p0[0] - xsize * 2 / 12, p0[1] - ysize * 7 / 12]

        p12 = [p0[0] - xsize * 6 / 12, p0[1] - ysize * 6 / 12]
        p13 = [p0[0] - xsize * 2 / 12, p0[1] - ysize * 5 / 12]
        p14 = [p0[0] - xsize * 3 / 12, p0[1] - ysize * 3 / 12]
        p15 = [p0[0] - xsize * 1 / 12, p0[1] - ysize * 4 / 12]

        left_xmax = [p12[0] - (t_xmax - t_xmin) * self._pads[0], p12[1]]
        pt1 = t_paths[1:2]
        pt1_bounds = get_paths_bounds(pt1)
        con1 = [left_xmax[0] - (pt1_bounds[2] - pt1_bounds[0]),
                left_xmax[1] - (pt1_bounds[3] - pt1_bounds[1]) * 0.5]
        pt1 = move_paths_to(pt1, con1)

        buttom_ymax = [p8[0], p8[1] - (t_ymax - t_ymin) * self._pads[1]]
        pt2 = t_paths[2:3]
        pt2_bounds = get_paths_bounds(pt2)
        con2 = [buttom_ymax[0] - (pt2_bounds[2] - pt2_bounds[0]) * 0.5,
                buttom_ymax[1] - (pt2_bounds[3] - pt2_bounds[1])]
        pt2 = move_paths_to(pt2, con2)

        right_xmin = [p4[0] + (t_xmax - t_xmin) * self._pads[2], p4[1]]
        pt3 = t_paths[3:4]
        pt3_bounds = get_paths_bounds(pt3)
        con3 = [right_xmin[0], right_xmin[1] - (pt3_bounds[3] - pt3_bounds[1]) * 0.5]

        pt3 = move_paths_to(pt3, con3)

        return t_paths, (p0, p1, p2, p3, p4, p5, p6, p7,
                         p8, p9, p10, p11, p12, p13, p14, p15)

class CompassCross(CompassBase):
    '''Four arrowheads pointing outward, with a white cross left in the middle.'''

    def __init__(self, texts = 'N', poly_size = 2.5, pad = 0.2, **kwargs):
        '''
        Create a cross of four arrowheads.

        Optional
        --------
        texts = str or list. Default 'N'.
            The direction label. Only the first item is used when a list is given.

        poly_size = float. Default 2.5.
            The width of the arrow head, as a multiple of the text width.

        pad = float or list. Default 0.2.
            The gap between the text and the shape, then between the other texts.

        **kwargs
            Other parameters of TextStyles, such as family, size and color.
        '''

        super().__init__(texts, poly_size, pad, **kwargs)
        self._def_geom_style = {'base': dict(edgecolors = 'black', linewidths = 0.2,
                                             facecolors = 'black')}

    def build(self):
        '''Build element paths. -> list[Path]'''

        t_paths, (c, y0, ysize, w, gap, half) = self._get_style_points_()

        e_arm = np.array([[half, y0], [gap, y0 + w], [gap, y0 - w], [half, y0]])
        w_arm = np.array([[-half, y0], [-gap, y0 + w], [-gap, y0 - w], [-half, y0]])
        n_arm = np.array([[0, c], [w, c - ysize * 0.42], [-w, c - ysize * 0.42],
                          [0, c]])
        s_arm = np.array([[0, c - ysize], [w, c - ysize * 0.58],
                          [-w, c - ysize * 0.58], [0, c - ysize]])

        p_codes = np.array([1, 2, 2, 79])
        paths = build_paths(t_paths, [e_arm, w_arm, n_arm, s_arm], [p_codes] * 4)

        norths = PolyCollection()
        norths._paths = paths

        return norths

    def _get_style_points_(self):

        # 文本
        '''计算指北针的文本路径与四向箭头的参数。'''
        fp = self._text_style[0]['font']
        t_paths = [self._get_text_patch_(self._texts[0], fp)]

        # 图案
        t_xmin, t_ymin, t_xmax, t_ymax = get_paths_bounds(t_paths)

        xsize = (t_xmax - t_xmin) * self._poly_size
        ysize = xsize * 1.5
        pad = self._pads[0]

        corner = ((t_xmax + t_xmin) * 0.5, t_ymin - (t_ymax - t_ymin) * pad)

        c = corner[1]
        y0 = c - ysize * 0.5
        w = xsize * 0.16
        gap = xsize * 0.06
        half = xsize * 0.5

        return t_paths, (c, y0, ysize, w, gap, half)

class CompassNeedle(CompassBase):
    '''A magnetic needle, with a cross bar at its waist.'''

    def __init__(self, texts = 'N', poly_size = 2.5, pad = 0.2, **kwargs):
        '''
        Create a magnetic needle.

        Optional
        --------
        texts = str or list. Default 'N'.
            The direction label. Only the first item is used when a list is given.

        poly_size = float. Default 2.5.
            The width of the arrow head, as a multiple of the text width.

        pad = float or list. Default 0.2.
            The gap between the text and the shape, then between the other texts.

        **kwargs
            Other parameters of TextStyles, such as family, size and color.
        '''

        super().__init__(texts, poly_size, pad, **kwargs)
        self._def_geom_style = {'base': dict(edgecolors = 'black', linewidths = 0.2,
                                             facecolors = ['black', 'black', 'white',
                                                           'black'])}

    def build(self):
        '''Build element paths. -> list[Path]'''

        t_paths, (c, y0, ysize, w, bw, bh) = self._get_style_points_()

        north = np.array([[0, c], [w, y0], [-w, y0], [0, c]])
        south = np.array([[0, c - ysize], [w, y0], [-w, y0], [0, c - ysize]])
        bar = np.array([[-bw, y0 + bh * 0.5], [bw, y0 + bh * 0.5],
                        [bw, y0 - bh * 0.5], [-bw, y0 - bh * 0.5],
                        [-bw, y0 + bh * 0.5]])

        p_codes = [np.array([1, 2, 2, 79]), np.array([1, 2, 2, 79]),
                   np.array([1, 2, 2, 2, 79])]
        paths = build_paths(t_paths, [north, south, bar], p_codes)

        norths = PolyCollection()
        norths._paths = paths

        return norths

    def _get_style_points_(self):

        # 文本
        '''计算指北针的文本路径与磁针参数。'''
        fp = self._text_style[0]['font']
        t_paths = [self._get_text_patch_(self._texts[0], fp)]

        # 图案
        t_xmin, t_ymin, t_xmax, t_ymax = get_paths_bounds(t_paths)

        xsize = (t_xmax - t_xmin) * self._poly_size
        ysize = xsize * 1.62
        pad = self._pads[0]

        corner = ((t_xmax + t_xmin) * 0.5, t_ymin - (t_ymax - t_ymin) * pad)

        c = corner[1]
        y0 = c - ysize * 0.5
        w = xsize * 0.075
        bw = xsize * 0.34
        bh = ysize * 0.045

        return t_paths, (c, y0, ysize, w, bw, bh)

class CompassBullseye(CompassBase):
    '''Two concentric rings around a solid arrow.'''

    def __init__(self, texts = 'N', poly_size = 2.5, pad = 0.2, rings = (1.0, 0.72),
        **kwargs):
        '''
        Create a bullseye compass.

        Optional
        --------
        texts = str or list. Default 'N'.
            The direction label. Only the first item is used when a list is given.

        poly_size = float. Default 2.5.
            The width of the arrow head, as a multiple of the text width.

        pad = float or list. Default 0.2.
            The gap between the text and the shape, then between the other texts.

        rings = tuple of two float. Default (1.0, 0.72).
            The radii of the two rings, as multiples of the outer radius.

        **kwargs
            Other parameters of TextStyles, such as family, size and color.
        '''

        super().__init__(texts, poly_size, pad, **kwargs)

        self._rings = tools.resize_items(rings, 2)
        self._def_geom_style = {'base': dict(edgecolors = ['none', 'black', 'black',
                                                           'none'],
                                             linewidths = [0.2, 1.8, 1.1, 0.2],
                                             facecolors = ['black', 'none', 'none',
                                                           'black'])}

    def build(self):
        '''Build element paths. -> list[Path]'''

        t_paths, (cx, cy, R) = self._get_style_points_()

        outer = mpath.Path.circle((cx, cy), R * self._rings[0])
        inner = mpath.Path.circle((cx, cy), R * self._rings[1])
        arrow = np.array([[cx, cy + R * 0.56], [cx - R * 0.17, cy - R * 0.44],
                          [cx + R * 0.17, cy - R * 0.44], [cx, cy + R * 0.56]])

        p_codes = [outer.codes, inner.codes, np.array([1, 2, 2, 79])]
        paths = build_paths(t_paths, [outer.vertices, inner.vertices, arrow], p_codes)

        norths = PolyCollection()
        norths._paths = paths

        return norths

    def _get_style_points_(self):

        # 文本
        '''计算指北针的文本路径与同心环参数。'''
        fp = self._text_style[0]['font']
        t_paths = [self._get_text_patch_(self._texts[0], fp)]

        # 图案
        t_xmin, t_ymin, t_xmax, t_ymax = get_paths_bounds(t_paths)

        xsize = (t_xmax - t_xmin) * self._poly_size
        pad = self._pads[0]

        corner = ((t_xmax + t_xmin) * 0.5, t_ymin - (t_ymax - t_ymin) * pad)

        cx = corner[0]
        R = xsize * 0.62
        cy = corner[1] - R

        return t_paths, (cx, cy, R)

class CompassDial(CompassBase):
    '''A rim of inward ticks around a solid arrow.'''

    def __init__(self, texts = 'N', poly_size = 2.5, pad = 0.2, ticks = 12,
        tick_size = 0.18, **kwargs):
        '''
        Create a dial compass.

        Optional
        --------
        texts = str or list. Default 'N'.
            The direction label. Only the first item is used when a list is given.

        poly_size = float. Default 2.5.
            The width of the arrow head, as a multiple of the text width.

        pad = float or list. Default 0.2.
            The gap between the text and the shape, then between the other texts.

        ticks = int. Default 12.
            The number of ticks on the rim. It has to be a multiple of 4, so the four
            cardinal ticks are always drawn.

        tick_size = float. Default 0.18.
            The length of a tick, as a fraction of the radius. The cardinal ticks are a
            third longer.

        **kwargs
            Other parameters of TextStyles, such as family, size and color.

        Note
        --------
        The rim and the arrow form the group 'base', the ticks the group 'mark'.
        A tick can therefore be styled apart from the dial.
        '''

        super().__init__(texts, poly_size, pad, **kwargs)

        if ticks % 4:
            raise error.ParameterError(f'ticks needs a multiple of 4, got {ticks}.')

        self._ticks = ticks
        self._tick_size = tick_size
        self._def_geom_style = {'base': dict(edgecolors = ['none', 'black', 'black'],
                                            linewidths = [0.2, 1.0, 0.2],
                                            facecolors = ['black', 'none', 'black']),
                                'mark': dict(edgecolors = 'black', linewidths = 1.2)}

    def build(self):
        '''Build two element groups. -> dict'''

        t_paths, (cx, cy, R) = self._get_style_points_()

        rim = mpath.Path.circle((cx, cy), R)
        arrow = np.array([[cx, cy + R * 0.54], [cx - R * 0.16, cy - R * 0.42],
                          [cx + R * 0.16, cy - R * 0.42], [cx, cy + R * 0.54]])
        ticks = self._tick_paths_(cx, cy, R)

        ## 两组共用一次归零，分开调用会让刻线与主体错位
        verts = [rim.vertices, arrow] + [tick.vertices for tick in ticks]
        codes = [rim.codes, np.array([1, 2, 2, 79])] + [tick.codes for tick in ticks]
        paths = build_paths(t_paths, verts, codes)

        n_base = len(t_paths) + 2

        base = PolyCollection()
        base._paths = paths[:n_base]

        mark = LineCollection()
        mark._paths = paths[n_base:]

        dial = {'base': base, 'mark': mark}

        return dial

    def _tick_paths_(self, cx, cy, R):

        '''计算刻度盘的刻线路径。'''
        len_tick = R * self._tick_size
        n_main = self._ticks // 4

        ticks = []
        for k in range(self._ticks):
            angle = np.pi * 0.5 - k * 2 * np.pi / self._ticks
            size = len_tick * (1.35 if k % n_main == 0 else 1.0)
            x0, y0 = cx + np.cos(angle) * R, cy + np.sin(angle) * R
            x1, y1 = (cx + np.cos(angle) * (R - size),
                      cy + np.sin(angle) * (R - size))
            ticks.append(mpath.Path([(x0, y0), (x1, y1)], [1, 2]))

        return ticks

    def _get_style_points_(self):

        # 文本
        '''计算指北针的文本路径与刻度盘参数。'''
        fp = self._text_style[0]['font']
        t_paths = [self._get_text_patch_(self._texts[0], fp)]

        # 图案
        t_xmin, t_ymin, t_xmax, t_ymax = get_paths_bounds(t_paths)

        xsize = (t_xmax - t_xmin) * self._poly_size
        pad = self._pads[0]

        corner = ((t_xmax + t_xmin) * 0.5, t_ymin - (t_ymax - t_ymin) * pad)

        cx = corner[0]
        R = xsize * 0.60
        cy = corner[1] - R

        return t_paths, (cx, cy, R)

class CompassChevron(CompassBase):
    '''A dart shaped arrow, with a V notch cut into its base.'''

    def __init__(self, texts = 'N', poly_size = 2.5, pad = 0.2, **kwargs):
        '''
        Create a chevron arrow.

        Optional
        --------
        texts = str or list. Default 'N'.
            The direction label. Only the first item is used when a list is given.

        poly_size = float. Default 2.5.
            The width of the arrow head, as a multiple of the text width.

        pad = float or list. Default 0.2.
            The gap between the text and the shape, then between the other texts.

        **kwargs
            Other parameters of TextStyles, such as family, size and color.
        '''

        super().__init__(texts, poly_size, pad, **kwargs)
        self._def_geom_style = {'base': dict(edgecolors = 'black', linewidths = 0.2,
                                             facecolors = 'black')}

    def build(self):
        '''Build element paths. -> list[Path]'''

        t_paths, (c, yL, half, nw, ny) = self._get_style_points_()

        p_vertices = np.array([[0, c], [half, yL], [nw, yL], [0, ny], [-nw, yL],
                               [-half, yL], [0, c]])
        p_codes = np.array([1, 2, 2, 2, 2, 2, 79])

        paths = build_paths(t_paths, [p_vertices], [p_codes])

        norths = PolyCollection()
        norths._paths = paths

        return norths

    def _get_style_points_(self):

        # 文本
        '''计算指北针的文本路径与燕尾镖参数。'''
        fp = self._text_style[0]['font']
        t_paths = [self._get_text_patch_(self._texts[0], fp)]

        # 图案
        t_xmin, t_ymin, t_xmax, t_ymax = get_paths_bounds(t_paths)

        xsize = (t_xmax - t_xmin) * self._poly_size
        ysize = xsize * 1.32
        pad = self._pads[0]

        corner = ((t_xmax + t_xmin) * 0.5, t_ymin - (t_ymax - t_ymin) * pad)

        c = corner[1]
        yL = c - ysize
        half = xsize * 0.5
        nw = xsize * 0.28
        ny = yL + ysize * 0.5

        return t_paths, (c, yL, half, nw, ny)

class MapAppearance:
    '''
    Wrap a map appearance (compass, scale bar or custom) onto a map frame.

    Parameters
    ----------
    map_app: str, type or object.
        A registered appearance name (see MAP_APPS), an appearance class, or an
        appearance instance.

    map_frame: gma MapFrame.
        The map frame to attach this appearance to.

    Optional
    --------
    loc = tuple of float. Default (0, 0).
        Relative position (0 ~ 1) of the lower left corner within the map frame axes.

    size = float or None. Default None.
        The size of the map appearance, given as a fraction of the map frame width.
        Default(None) keep the size defined by the appearance itself.

    app_kwargs = dict or None. Default None.
        The parameters of the appearance constructor. They are ignored when map_app is
        an appearance instance, and the keywords below take precedence over them.

    **kwargs
        Other parameters passed to the appearance constructor.
    '''

    def __init__(self, map_app, map_frame, loc = (0, 0), size = None,
        app_kwargs = None, **kwargs):

        self._mf = map_frame
        self._loc = tools.resize_items(loc, 2)

        if app_kwargs:
            kwargs = {**app_kwargs, **kwargs}

        if isinstance(map_app, str):
            app_cls = MAP_APPS.get(map_app)
            if app_cls is None:
                raise error.ParameterError(f'Unknown map appearance: {map_app!r}. '
                    f'Available names: {sorted(MAP_APPS)}. ' 'Pass one of them, an '
                    'appearance class or an instance.')
            kwargs['map_frame'] = map_frame
            self._ma = app_cls(**kwargs)
        elif isinstance(map_app, type):
            # 直接传入外观类：就地实例化，避免导入期固化 env 配置
            kwargs['map_frame'] = map_frame
            self._ma = map_app(**kwargs)
        else:
            # 复用外部实例时先浅拷贝，避免多张地图共享同一份 _mf、_loc、_size
            self._ma = copy.copy(map_app)

        ### 覆盖关联地图框架参数；未指定 size 时沿用外观自身的尺寸
        self._size = getattr(self._ma, '_size',
            0.1) if size is None else tools.resize_items(size, 1)[0]

        self._ma._mf = self._mf
        self._ma._loc = self._loc
        self._ma._size = self._size

        self.name = self._ma.__class__.__name__
        self.mtype = getattr(self._ma, 'mtype', 'custom')
        self._def_geom_style = getattr(self._ma, '_def_geom_style', {})
        self._def_text_style = getattr(self._ma, '_def_text_style', {})

        self._appearance = None
        self._sub_axes = []

    def _get_bounds_(self, items):

        '''合并文本与集合的边界。'''
        xs, ys = [], []
        for _, texts in items['texts'].items():
            for text in texts:
                xs.append(text.x)
                ys.append(text.y)

        for _, colls in items['colls'].items():
            for coll in colls:
                xmin, ymin, xmax, ymax = get_paths_bounds(coll._paths)
                xs += [xmin, xmax]
                ys += [ymin, ymax]

        return min(xs), min(ys), max(xs), max(ys)

    def _set_poly_in_sub_axes_(self, items):
        '''创建一个刚好可以覆盖要素的子图。-> ax'''

        expand = env.Carto.get('autoscale', {}).get('expand', 0)

        ##### 相对于要素
        xmin, ymin, xmax, ymax = self._get_bounds_(items) # 要素范围

        ##### 扩展后范围
        pad1 = (xmax - xmin) * expand # 扩展地图要素的倍数
        xmin1, xmax1 = xmin - pad1, xmax + pad1
        ymin1, ymax1 = ymin - pad1, ymax + pad1

        ##### 扩展后缩放
        size = (xmax1 - xmin1) / (xmax - xmin) * self._size

        ##### （扩展后）相对于地图（子图和底图单位是一致的）
        xmin0, xmax0 = self._mf.ax.get_xlim() # 地图范围
        ymin0, ymax0 = self._mf.ax.get_ylim() # 地图范围

        xsize = size
        unit_y0 = (ymax0 - ymin0) / (xmax0 - xmin0)
        ysize = xsize * (ymax - ymin) / (xmax - xmin) / unit_y0

        ax = self._mf._inset_axes_(bounds = [self._loc[0], self._loc[1], xsize, ysize])

        ax.set_xlim(xmin1, xmax1)
        ax.set_ylim(ymin1, ymax1)

        return ax

    def _build_(self):
        '''整理绘图要素为文本/几何。-> dict'''
        items = self._ma.build()
        ### 划分为 文本 / 几何集合
        res = {'texts': {}, 'colls': {}}
        def _group_list_(items_list, group = 'base'):
            '''把外观要素按组分为文本与集合。'''
            txs, colls = [], []
            for item in tools.keep_iterable(items_list):
                if isinstance(item, clt.Collection):
                    colls.append(item)
                elif isinstance(item, PlotText):
                    txs.append(item)
            if txs:
                res['texts'][group] = txs

            if colls:
                res['colls'][group] = colls

        if isinstance(items, dict):
            for group, it in items.items():
                _group_list_(it, group)
        else:
            _group_list_(items, 'base')

        return res

    def plot(self, **kwargs):
        '''
        Plot the map appearance on the map frame.

        Optional
        --------
        **kwargs
            text_prop_{group}: dict.
                Text properties for the matplotlib.text.Text. {group} is in
                self._items['texts'] keys. e.g., text_prop_unit = {'fontsize': 10,
                'color': 'red'}

            coll_prop_{group}: dict.
                Collection properties for matplotlib.collections.Collection. {group} is
                in self._items['colls'] keys. e.g., coll_prop_main = {'facecolors':
                'blue', 'edgecolors': 'black'}

        Return: ---------- dict.
            {'texts':[matplotlib.text.Text],
            'colls':[matplotlib.collections.Collection], ...}
        '''

        items = self._build_()
        ax = self._set_poly_in_sub_axes_(items)

        ### 画文本
        for group, txs in items['texts'].items():
            def_text_style = self._def_text_style.get(group, {}).copy()
            set_text_style = kwargs.get(f'text_prop_{group}', {})
            def_text_style.update(set_text_style)
            for tx in txs:
                lt = ax.annotate(tx.s, (tx.x, tx.y), **def_text_style)
                tx.text = lt

        ### 画几何
        for group, colls in items['colls'].items():
            def_geom_style = self._def_geom_style.get(group, {}).copy()
            set_geom_style = kwargs.get(f'coll_prop_{group}', {})
            def_geom_style.update(set_geom_style)

            for coll in colls:
                coll.set(**def_geom_style)
                ax.add_collection(coll)

        self._sub_axes.append(ax)
        self._items = items

        return items

    def __str__(self):
        return f'<{self.__class__.__name__}:{self.mtype}-{self.name}>'

    def __repr__(self):
        return self.__str__()

## 地图外观名表：add_appearance 可按名字、类或实例取用
@const
class Composs:

    '''
    Catalog of the built-in compass appearances. Every member is an appearance class, so
    give the member itself (not an instance) to MapFrame.add_appearance, or pass the
    extra parameters through app_kwargs of that method. Main entry:
    from gma.carto import inres.

    Each member documents the whole parameter set it takes, with the defaults of that
    member.

    Members -------- Arrow: CompassArrow.
        A single north arrow in two tones, black on one side and white on the other,
        labelled 'N'. It is the default compass of a map frame.

        Bullseye: CompassBullseye.
        Two concentric rings around a solid arrow.

        Chevron: CompassChevron.
        A dart shaped arrow with a V notch cut into its base.

        Cross: CompassCross.
        Four arrowheads pointing outward, kept apart from the centre by a gap.

        Dial: CompassDial.
        A thin rim with inward ticks and a solid arrow, the ticks are their own group.

        Needle: CompassNeedle.
        A magnetic needle, black in the north half, with a cross bar at its waist.

        Rose: CompassRose.
        An eight point rose labelled 'N', 'W', 'S' and 'E', four arms black and four
        white.

        Star: CompassStar.
        A four point star, labelled 'N'. Every point is black on one side of its axis
        and white on the other.
    '''

    Arrow = CompassArrow
    Bullseye = CompassBullseye
    Chevron = CompassChevron
    Cross = CompassCross
    Dial = CompassDial
    Needle = CompassNeedle
    Rose = CompassRose
    Star = CompassStar


@const
class ScaleBar:

    '''
    Catalog of the built-in scale bar appearances. Every member is an appearance class,
    so give the member itself (not an instance) to MapFrame.add_appearance, or pass the
    extra parameters through app_kwargs of that method. Main entry:
    from gma.carto import inres.

    Each member documents the whole parameter set it takes, with the defaults of that
    member.

    Members -------- Ticks: ScaleBarTicks.
        A scale line with two main ticks on the ends and one minor tick in between.

        Alternating: ScaleBarAlternating.
        Alternating blocks in the colors pair, the first division split into cells.

        DoubleAlternating: ScaleBarDoubleAlternating.
        Two rows of alternating blocks, the lower row in reverse colors.

        Hollow: ScaleBarHollow.
        A white block with a black outline, divided at the main divisions.

        Stepped: ScaleBarStepped.
        One folded line whose top edge steps between the full and half height.

        Division: ScaleBarDivision.
        A single baseline with marks, the first division split into short marks.

        DoubleDivision: ScaleBarDoubleDivision.
        Two parallel lines, with the marks drawn between them.
    '''

    Alternating = ScaleBarAlternating
    Division = ScaleBarDivision
    DoubleAlternating = ScaleBarDoubleAlternating
    DoubleDivision = ScaleBarDoubleDivision
    Hollow = ScaleBarHollow
    Stepped = ScaleBarStepped
    Ticks = ScaleBarTicks


## 外观登记表：名字 -> 外观类；名字统一取外观类名，由两个名表派生，避免两处维护
MAP_APPS = {app.__name__: app
            for apps in (Composs, ScaleBar)
            for app in (getattr(apps, nm) for nm in dir(apps) if not nm.startswith('_'))
            if isinstance(app, type)}

def register_appearance(*appearances, overwrite = False):
    '''
    Register appearance classes, so MapFrame.add_appearance finds them by class name.

    Use it for your own compass or scale bar: subclass MapAppearanceBase, give the class
    a name, then register it. The class name is the key, the same rule as the built-in
    catalogs.

    Parameters
    ----------
    *appearances: type.
        The appearance classes. Each one needs a build method, see MapAppearanceBase.

    Optional
    --------
    overwrite = bool. Default False.
        Whether a class may take a name that is already registered. Default(False)
        raises, so a typo in a class name does not silently shadow a built-in style.

    Returns
    --------
    tuple of str. The registered names.
    '''
    names = []
    for app in appearances:
        if not isinstance(app, type):
            raise error.ParameterError(f'An appearance needs to be a class, got '
                                       f'{app!r}.')

        if not callable(getattr(app, 'build', None)):
            raise error.ParameterError(f'Appearance {app.__name__!r} needs a build '
                                       'method.')

        name = app.__name__
        if name in MAP_APPS and MAP_APPS[name] is not app and not overwrite:
            raise error.ParameterError(f'Appearance name {name!r} is taken by '
                                       f'{MAP_APPS[name]!r}, pass overwrite = True to '
                                       'take it over.')

        MAP_APPS[name] = app
        names.append(name)

    res = tuple(names)

    return res
