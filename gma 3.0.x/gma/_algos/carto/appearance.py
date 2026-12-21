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

class ScaleBarBase:

    '''比例尺基类：按地图范围换算长度与单位。'''
    def __init__(self, unit = 'km', pad = 0.1, size = 0.2, **kwargs):

        self._mf = kwargs.pop('map_frame', None)
        self._loc = [0, 0]
        self._unit = unit
        self._pad = pad
        self._size = size

        self.mtype = 'scale bar'

        self._def_geom_style = {'main': {}, 'sub': {}}
        self._def_text_style = {'unit': {}, 'label': {}}

    def _get_par_in_mf_(self):

        '''换算比例尺的位置、刻度间距与长度。'''
        if self._mf is None:
            mcrs = 'WGS84'
            mloc0, mloc1 = self._loc

            mpads = tools.IterList(self._pad)
            mlength = self._size * (1 - (mpads[1]))

        else:
            xmin0, xmax0 = self._mf.ax.get_xlim() # 地图范围
            ymin0, ymax0 = self._mf.ax.get_ylim() # 地图范围
            # xmin0, ymin0, xmax0, ymax0 = self._mf.bounds

            mloc0 = (xmax0 - xmin0) * self._loc[0] + xmin0
            mloc1 = (ymax0 - ymin0) * self._loc[1] + ymin0

            xsize = xmax0 - xmin0
            length = self._size * xsize

            pads = tools.keep_iterable(self._pad)
            mlength = length * (1 - (pads[-1]))

            mpads = tools.IterList([length * pad for pad in pads])
            mcrs = self._mf.crs

        return mcrs, (mloc0, mloc1), mpads, mlength

class ScaleBarNormal1(ScaleBarBase):
    '''GMA ScaleBar 1.'''

    def __init__(self, unit = 'km', decimals = 1, pad = 0.02, length = 0.3,
        spindle = 0.5,
                 scale_height = 0.12, minor_ticks = {'position': [0.25, 0.75], 'hight'
                                                     : 0.08},
                 **kwargs):

        super().__init__(unit, pad, length, **kwargs)

        self._scale_height = scale_height
        self._spindle = tools.keep_iterable(spindle)
        self._decimals = decimals
        self._minor_ticks = minor_ticks

        self._def_text_style = {'unit': dict(ha = 'left', va = 'bottom'),
                                'label': dict(ha = 'center', va = 'bottom')}

        self._def_geom_style = {'main'
            : dict(edgecolors = 'black', capstyle = 'projecting'),
                                'minor': dict(edgecolors = 'black',
                                              capstyle = 'projecting')}

    def build(self):

        '''生成比例尺的线集合与文本要素。'''
        scale_bar = {}

        mcrs, mloc, mpads, mlength = self._get_par_in_mf_()
        height = mlength * self._scale_height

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
        minor_height = self._minor_ticks.get('hight',
            self._scale_height * 0.5) * mlength

        minor = LineCollection()
        minor_paths = []
        minor._paths = minor_paths

        for pos in minor_pos:
            if pos in spindle or pos <= 0 or pos >= 1:
                continue

            m_p0 = [mloc[0] + mlength * pos, mloc[1]]
            m_p1 = [mloc[0] + mlength * pos, mloc[1] + minor_height]

            bar_vertices_m = [m_p0, m_p1]
            bar_codes_m = [1, 2]
            minor_paths.append(mpath.Path(bar_vertices_m, bar_codes_m))

        scale_bar['minor'] = minor
        scale_bar['unit'] = u_text
        scale_bar['main'] = main
        scale_bar['label'] = texts

        return scale_bar

class CompassBase:

    '''指北针基类：方位文本与图形参数。'''

    ## 尺寸系数：占图框宽度的比例，可被子类或外部覆盖
    _size = 0.3

    def __init__(self, texts = ['N', 'W', 'S', 'E'], poly_size = 2.5, pad = 0.1,
        **kwargs):
        kwargs.pop('map_frame', None)
        self._text_style = TextStyles(**kwargs)
        self._texts = tools.keep_iterable(texts)
        self._poly_size = poly_size
        self._pads = tools.IterList(pad)
        self.mtype = 'compass'

    def _get_text_patch_(self, text, fp, loc = (0, 0)):
        '''把文本转为可绘制的路径。'''
        path = tph.TextPath(loc, text, prop = fp)
        return mpath.Path(path.vertices, path.codes)

class CompassNormal1(CompassBase):
    '''GMA Compass 1.'''

    def __init__(self, texts = 'N', poly_size = 2.5, pad = 0.2, **kwargs):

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

class CompassNormal2(CompassBase):
    '''GMA Compass 2.'''

    def __init__(self, texts = 'N', poly_size = 2.5, pad = 0.2, **kwargs):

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

class CompassNormal3(CompassBase):
    '''GMA Compass 3.'''

    def __init__(self, texts = ['N', 'W', 'S', 'E'], poly_size = 2.5, pad = 0.2,
        **kwargs):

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

    **kwargs
        Other parameters passed to the appearance constructor.
    '''

    def __init__(self, map_app, map_frame, loc = (0, 0), size = None, **kwargs):

        self._mf = map_frame
        self._loc = tools.resize_items(loc, 2)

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
    give the member itself (not an instance) to MapFrame.add_appearance. Main entry:
    from gma.carto import inres.

    Members -------- Normal1: CompassNormal1.
        A single north arrow labelled 'N'. It is the default compass of a map frame.

    Normal2: CompassNormal2.
        Two crossed arrows: the north half is filled black and the other half white.

    Normal3: CompassNormal3.
        A four-armed star rose labelled 'N', 'W', 'S' and 'E', one lacquer black, one
        white per arm.

    Optional
    --------
    texts = str or list. Default 'N'.
        The direction text painted above the arrows. Normal1 and Normal2 keep the first
        item only, Normal3 takes four items.

    poly_size = float. Default 2.5.
        Width of the arrow head, as a multiple of the text width.

    pad = float. Default 0.2.
        The gap between the text and the arrow head.

    **kwargs
        Other parameters passed to TextStyles, such as family, size and color.
    '''

    Normal1 = CompassNormal1
    Normal2 = CompassNormal2
    Normal3 = CompassNormal3


@const
class ScaleBar:

    '''
    Catalog of the built-in scale bar appearances. Every member is an appearance class,
    so give the member itself (not an instance) to MapFrame.add_appearance. Main entry:
    from gma.carto import inres.

    Members -------- Normal1: ScaleBarNormal1.
        A three step bar: two main ticks on the ends, one minor tick in the middle, the
        distances are measured on the map frame so the labels follow the bounds.

    Optional
    --------
    unit = str. Default 'km'.
        The distance unit of the bar. It is drawn at the right end of the bar, and it
        also decides how the bar length is measured on the map frame.

    decimals = int. Default 1.
        The decimals of the tick labels.

    pad = float or list. Default 0.02.
        The gap between the ticks and their labels, then between the bar and the unit.

    length = float. Default 0.3.
        The bar length, as a fraction of the map frame width.

    spindle = float or list. Default 0.5.
        The positions of the main ticks, as fractions of the bar length. The two ends
        are always ticked, so 0.5 makes a three step bar.

    scale_height = float. Default 0.12.
        The tick height, as a fraction of the bar length.

    minor_ticks = dict. Default {'position': [0.25, 0.75], 'hight': 0.08}.
        The positions and the height of the minor ticks. Height is again a fraction of
        the bar length.

    **kwargs
        Other parameters passed to TextStyles, such as family, size and color.
    '''

    Normal1 = ScaleBarNormal1


## 外观登记表：名字 -> 外观类；名字统一取外观类名，由两个名表派生，避免两处维护
MAP_APPS = {app.__name__: app
            for apps in (Composs, ScaleBar)
            for app in (getattr(apps, nm) for nm in dir(apps) if not nm.startswith('_'))
            if isinstance(app, type)}
