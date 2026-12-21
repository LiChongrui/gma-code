# -*- coding: utf-8 -*-
'''矢量绘制：要素整理、投影与图例标注。'''

from . import (Layer, Feature, Geometry, np, pd, plt, ptc, mpath, error, create_ext,
    tools, env,
               warnings)

from . import classed
from .styles import GeometryStyles, HandleStyles, TextStyles
from .utils import polygon_list_to_points, line_list_to_points, point_list_to_points

VECTOR_STYPE_NAME = ["features", "labels"]
VECTOR_DATA_NAME = ['polygons', 'lines', 'points',
                    'polygon_keys', 'line_keys', 'point_keys']

### 色带图例的落位：legend 轴内的相对起点
CLASS_BAR_LOC = {'upper right': (0.80, 0.55), 'lower right': (0.80, 0.06),
                 'upper left': (0.06, 0.55), 'lower left': (0.06, 0.06)}


class PlotVectorBase:

    '''矢量绘制基类：要素整理、投影与图例标注。'''
    def __init__(self, map_frame, **kwargs):

        self._mf = map_frame
        self.geom_colls = []
        self.legends = []
        self.labels = []
        self._size_cache = {}

    def _gen_opt_info_(self, items):

        '''把要素按多边形、线、点分组整理。'''
        features = []
        polygons, lines, points = [], [], []

        for ft in items:
            if ft.geom.is_empty():
                continue
            features.append(ft)
            geom_base = ft.geom.to_geom_base()
            polygons.append(geom_base.get('Polygon', np.nan))
            lines.append(geom_base.get('LineString', np.nan))
            points.append(geom_base.get('Point', np.nan))

        opt = pd.DataFrame({'features': features, 'labels': '',
                            'polygons': polygons, 'lines': lines, 'points': points},
                           columns = VECTOR_STYPE_NAME + VECTOR_DATA_NAME,
                           dtype = 'object')

        return opt

    def _gen_plot_item_(self, item):

        '''按地图范围裁剪并投影要素。'''
        ly_crs = item.crs
        if ly_crs == '':
            raise error.SpatRefError(
                'The item to be plotted has no coordinate reference '
                'system. ' 'It cannot be projected onto '
                'the map frame without a crs. ' 'Set the crs of the item '
                'before plotting.')

        mf_crs = self._mf.crs
        if ly_crs == mf_crs:  # 坐标系相同
            ly_ext = create_ext(*item.bounds, ly_crs)
            mf_ext = self._mf._frame

            if mf_ext.contains(ly_ext):
                pass
            else:
                item = item.intersection(mf_ext)
        elif ly_crs.central_longitude == mf_crs.central_longitude:
            item = item.intersection(self._mf._world)
            item = item.to_crs(mf_crs)
        else:
            ly_ext = create_ext(*item.bounds, ly_crs)
            mf_bou = self._mf._world.intersection(ly_ext)

            # self.test_bou = mf_bou

            item = item.intersection(mf_bou)
            item = item.to_crs(mf_crs)

        return item

    def _default_colors_(self, facecolors, edgecolors):

        '''按几何类型补齐未指定的默认面/线色。-> (facecolors, edgecolors)'''
        if facecolors is not None and edgecolors is not None:
            return facecolors, edgecolors

        vector_env = env.Carto.get('vector', {})
        gtypes = [
            tp for tp in ['polygons', 'lines', 'points'] if self.info[tp].notna().any()]

        ## 纯线图层才用线的默认色：面的浅灰描边画线几乎看不见
        if gtypes == ['lines']:
            if facecolors is None:
                facecolors = vector_env.get('default.line.facecolors', 'none')
            if edgecolors is None:
                edgecolors = vector_env.get('default.line.edgecolors', '#5F7FA6')

            return facecolors, edgecolors

        if facecolors is None:
            facecolors = vector_env.get('default.polygon.facecolors', '#BED2FF')
        if edgecolors is None:
            edgecolors = vector_env.get('default.polygon.edgecolors', '#B2B2B2')

        return facecolors, edgecolors

    def _get_legend_items_(self, labels):

        '''生成图例句柄与标签。'''
        gtypes = ['polygon', 'line', 'point']

        handles, texts = [], []
        style = getattr(self, '_geom_style', None)
        if style is None:
            return handles, texts

        ### 标签序列按要素位置索引，供各样式组取用
        sel_texts = pd.Series(labels, index = self.info.index)

        legend_style = HandleStyles(style)

        for gtype in gtypes:

            key = f'{gtype}_keys'
            if self.info[key].isna().all():
                continue

            ## 样式表包含的所有 handles
            st_handles = getattr(legend_style, f'{gtype}s')()

            ## 匹配样式表和 label
            for (k), data in self.info.groupby(key):

                sel_all_handles = st_handles[k]
                l = len(sel_all_handles)

                ##### 如果长度不一样，需要统一一下
                sel_labels = sel_texts.loc[data.index[:l]].to_list()
                sel_handles = sel_all_handles[:len(sel_labels)]

                texts += sel_labels
                handles += sel_handles

        self._legend_style = legend_style

        return handles, texts

    def _class_colors_(self, field, method = None, k = None, cmap = None):

        '''按字段分级配色，返回逐要素颜色并记录分级信息。-> list of str'''
        classed_env = env.Carto.get('vector', {})
        method = classed_env.get('classed.method', 'quantile'
            ) if method is None else method
        k = classed_env.get('classed.k', 5) if k is None else k
        cmap = classed_env.get('classed.cmap', 'YlOrRd') if cmap is None else cmap

        try:
            values = [ft[field] for ft in self.info['features']]
        except Exception:
            fields = list(self.info['features'][0].fields.keys())
            raise error.FieldError(f"Field '{field}' is not available for "
                f"classification. " f"Available fields: {fields}.")

        breaks = classed.breaks_(values, method,
            k) if str(method).lower() != 'unique' else None

        if breaks is None:
            ### 分类字段：类别即级数，k 不参与
            levels, idx = classed.groups_(values)
            limit = classed_env.get('classed.max_levels', 12)
            if len(levels) > limit:
                warnings.warn(f"Field '{field}' has {len(levels)} classes, more than "
                    f"{limit}. " "The legend may be long.")
            colors = classed.colors_(len(levels), cmap, True)
            info = {'field': field, 'method': 'unique', 'breaks': None, 'cmap': cmap,
                    'levels': levels, 'labels': list(levels), 'colors': colors}
        else:
            idx = classed.classes_(values, breaks)
            colors = classed.colors_(len(breaks) - 1, cmap)
            info = {'field': field, 'method': method, 'breaks': breaks, 'cmap': cmap,
                    'labels': classed.labels_(breaks), 'colors': colors}

        self._class_info = info

        got = ['none' if c < 0 else colors[c] for c in idx]

        ### 纯线图层走线色通道，其余面/点走面色通道
        pure_line = (self.info['lines'].notna().any()
                     and not self.info['polygons'].notna().any()
                     and not self.info['points'].notna().any())
        color_key = 'feature_edgecolors' if pure_line else 'feature_facecolors'
        self.info.loc[:, color_key] = got

        return got

    def _class_handles_(self):

        '''按分级信息生成图例句柄与区间标签。-> (handles, texts)'''
        info = getattr(self, '_class_info', None)
        if not info:
            return [], []

        ### 取样式表首行的统一描边/线宽/标记，用于图例句柄
        style = getattr(self, '_geom_style', None)
        rows = None if style is None else style.info

        def first(name, default):
            if rows is None or name not in rows:
                return default
            return rows[name].iloc[0]

        has_polygon = self.info['polygons'].notna().any()
        has_point = self.info['points'].notna().any()

        handles = []
        for color in info['colors']:
            if has_polygon:
                handle = ptc.Patch(facecolor = color,
                                   edgecolor = first('edgecolors', '#B2B2B2'),
                                   linewidth = first('linewidths', 1.0))
            elif has_point:
                handle = plt.Line2D([], [], marker = first('pointmarkers', 'o'),
                                    markersize = first('pointsizes', 5.0),
                                    linestyle = 'none', color = 'none',
                                    markerfacecolor = color,
                                    markeredgecolor = first('edgecolors', '#B2B2B2'))
            else:
                handle = plt.Line2D([], [], color = color,
                                    linewidth = first('linewidths', 1.0),
                                    linestyle = first('linestyles', 'solid'))
            handles.append(handle)

        return handles, list(info['labels'])

    def _remove_labels_(self):
        '''移除标注。'''
        for labels in self.labels:
            for label in labels:
                label.remove()
        self.labels = []

    def _remove_legends_(self):
        '''移除图例。'''
        if self.legends:
            for ax, legend in self.legends:
                ax.remove()
        self.legends = []

    def _remove_geoms_(self):
        '''移除全部几何集合，保留标注与图例。'''
        for coll in self.geom_colls:
            coll.remove()
        self.geom_colls = []

    def _remove_(self):
        '''移除本图层的几何、标注与图例。'''
        self._remove_geoms_()
        self._remove_labels_()
        self._remove_legends_()

    def _get_vertices_codes_from_geoms_list(self, geoms_list, fun):
        '''批量取几何的顶点与路径编码。'''
        vertices, codes = [], []
        for geoms in geoms_list:
            points, nodes = fun(geoms, 2, True)
            vertices.append(points)
            codes.append(nodes)
        return vertices, codes

    def _sum_geoms_(self, polygons, lines, points):
        '''按面积与长度合并同一要素的几何。'''
        polygons, lines, points = [
            x if isinstance(x, list) else [] for x in (polygons, lines, points)]

        geoms = polygons + lines + points

        if len(geoms) < 2:
            return geoms

        stats = [geom.calculate_area() for geom in polygons]
        stats += [geom.calculate_length() for geom in lines]
        stats += [0] * len(points)

        return [geoms[i] for i in np.argsort(stats)[::-1]]

    def _get_renderer_(self):
        '''取画布渲染器，用于计算标注包围盒。-> renderer or None'''
        fig = self._mf.ax.figure

        getter = getattr(fig.canvas, 'get_renderer', None)
        if getter is not None:
            return getter()

        fig.canvas.draw()

        return getattr(fig.canvas, 'renderer', None)

    def _offset_scales_(self, textcoords, ax):
        '''按 textcoords 换算「像素偏移 → 文本坐标偏移」的系数。-> (sx, sy)'''
        dpi = ax.figure.dpi

        if textcoords in ('offset points', 'axes points', 'figure points'):
            return 72 / dpi, 72 / dpi

        if textcoords in ('axes fraction', 'figure fraction'):
            bb = ax.get_window_extent()
            return 1 / bb.width, 1 / bb.height

        if textcoords in ('offset pixels', 'axes pixels', 'figure pixels'):
            return 1, 1

        ### 'data' 及默认：按当前视窗换算
        bb = ax.get_window_extent()
        xmin, xmax = ax.get_xlim()
        ymin, ymax = ax.get_ylim()

        return (xmax - xmin) / bb.width, (ymax - ymin) / bb.height

    def _label_offsets_(self, fontsize, radii):
        '''候选标注偏移（像素）：先原位置，再按半径逐圈绕开。-> list of tuple'''
        dirs = ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1))

        offsets = [(0, 0)]
        for r in tools.keep_iterable(radii):
            offsets += [(dx * r * fontsize, dy * r * fontsize) for dx, dy in dirs]

        return offsets

    def _rects_add_(self, cells, rect, cell):
        '''把矩形登记到它覆盖的所有格子里。'''
        for cx in range(int(rect[0] // cell), int(rect[2] // cell) + 1):
            for cy in range(int(rect[1] // cell), int(rect[3] // cell) + 1):
                cells.setdefault((cx, cy), []).append(rect)

    def _rects_hit_(self, cells, rect, cell):
        '''判断矩形与已占位矩形是否相交（只查覆盖的格子）。-> bool'''
        for cx in range(int(rect[0] // cell), int(rect[2] // cell) + 1):
            for cy in range(int(rect[1] // cell), int(rect[3] // cell) + 1):
                for occ in cells.get((cx, cy), ()):
                    if (rect[0] < occ[2] and occ[0] < rect[2]
                        and rect[1] < occ[3] and occ[1] < rect[3]):
                        return True

        return False

    def _text_size_(self, text, renderer):
        '''标注的显示尺寸（像素）：单行走字宽缓存，其余实测。-> (w, h)'''
        s = text.get_text()

        ### 多行、数学排版与旋转文本用实测，字形排版太复杂不值得解析
        if ('\n' in s) or ('$' in s) or (text.get_rotation() % 360):
            bbox = text.get_window_extent(renderer)
            return bbox.width, bbox.height

        key = (s, text.get_fontsize(), str(text.get_fontweight()),
               str(text.get_fontfamily()), text.get_fontstyle())
        size = self._size_cache.get(key)
        if size is None:
            w, h, _ = renderer.get_text_width_height_descent(s,
                text.get_fontproperties(), False)

            ### 布局高度取字体行高（约等于字号像素），字形实测只作下限
            size = self._size_cache[key] = (w,
                max(h, self._line_height_(text, renderer)))

        return size

    def _line_height_(self, text, renderer):
        '''单行文本的行高（像素），取字号换算值。-> float'''
        try:
            return renderer.points_to_pixels(text.get_fontsize())
        except AttributeError:
            return text.get_fontsize() * text.get_figure().dpi / 72

    def _label_frame_(self, ax):
        '''显示坐标下的图框依据：矩形给四边，非矩形给路径 -> (x0, y0, x1, y1, path).'''
        pts = self._mf._frame.to_points(node = True)

        fverts, fcodes = [], []
        for key in ('polygon', 'line'):
            if key in pts and len(pts[key][0]):
                fverts, fcodes = pts[key]
                break

        ### 与轴窗取交，兜住 autoscale 不刷新 _frame 的情形
        ab = ax.bbox
        if not len(fverts):
            return ab.x0, ab.y0, ab.x1, ab.y1, None

        xy = ax.transData.transform(np.asarray(fverts, dtype = float))
        x0, y0 = xy.min(axis = 0)
        x1, y1 = xy.max(axis = 0)

        x0, y0 = max(x0, ab.x0), max(y0, ab.y0)
        x1, y1 = min(x1, ab.x1), min(y1, ab.y1)

        ### 顶点全落在外接矩形的四条边上：图框就是矩形，四边比较即可
        atol = 1e-6
        on_edge = (np.isclose(xy[:, 0], xy[:, 0].min(), atol = atol) |
            np.isclose(xy[:, 0], xy[:, 0].max(), atol = atol)
                   | np.isclose(xy[:, 1], xy[:, 1].min(),
            atol = atol) | np.isclose(xy[:, 1], xy[:, 1].max(), atol = atol))
        path = None if on_edge.all() else mpath.Path(xy, fcodes)

        return x0, y0, x1, y1, path

    def _place_text_(self, texts, textcoords, cells, renderer, padding = 0.0,
                     cell = 64.0, radii = (1.0, 2.0)):
        '''按候选偏移放置一组标注，冲突者跳过。-> list of Text'''
        if renderer is None:
            return texts

        ax = self._mf.ax

        ### 偏移系数与候选偏移只跟字号、半径有关，同批标注只需算一次
        sx, sy = self._offset_scales_(textcoords, ax)
        offsets = {}

        ### 图框约束：地图框与轴窗的公共区域。图框非矩形时（斜带投影）再用路径判四角
        bx0, by0, bx1, by1, fpath = self._label_frame_(ax)

        keep = []
        for text in texts:
            w, h = self._text_size_(text, renderer)
            ### 字形排版随亚像素位置微调，包围盒留出 padding 余量再判交叠
            w, h = w + padding * 2, h + padding * 2

            anchor = ax.transData.transform(text.xy)
            base = text.get_position()
            fontsize = text.get_fontsize() * ax.figure.dpi / 72

            cands = offsets.get(fontsize)
            if cands is None:
                cands = offsets[fontsize] = self._label_offsets_(fontsize, radii)

            for dx, dy in cands:
                cx = anchor[0] + base[0] / sx + dx
                cy = anchor[1] + base[1] / sy + dy

                rect = (cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2)

                if rect[0] < bx0 or rect[1] < by0 or rect[2] > bx1 or rect[3] > by1:
                    continue

                ### 斜带投影的图框是曲边四边形，外接矩形在四角会放行框外位置，再判一次四角
                if fpath is not None and not fpath.contains_points(
                        ((rect[0], rect[1]), (rect[0], rect[3]),
                         (rect[2], rect[1]), (rect[2], rect[3]))).all():
                    continue

                if self._rects_hit_(cells, rect, cell):
                    continue

                text.set_position((base[0] + dx * sx, base[1] + dy * sy))
                self._rects_add_(cells, rect, cell)
                keep.append(text)
                break
            else:
                text.remove()

        return keep

    def _line_midpoint_(self, geom):
        '''取最长路径的弧长中点与切线角度。-> ((x, y), rotation)'''
        verts, codes = geom.to_points(2, True).get('line', [[], []])
        pts = np.asarray(verts, dtype = float)

        if len(pts) < 2:
            return geom.centroid().to_points()[0][0], 0.0

        ### 按 MOVETO 切分路径，取最长的一段
        starts = np.flatnonzero(np.asarray(codes) == 1)
        starts = starts if starts.size else np.array([0])
        parts = [pts[s:(starts[i + 1] if i + 1 < len(starts) else len(pts))]
                 for i, s in enumerate(starts)]
        parts = [p for p in parts if len(p) >= 2]
        if not parts:
            return geom.centroid().to_points()[0][0], 0.0

        part = max(parts, key = lambda p: np.hypot(*np.diff(p, axis = 0).T).sum())
        seg_lens = np.hypot(*np.diff(part, axis = 0).T)
        acc = np.concatenate([[0.0], np.cumsum(seg_lens)])

        i = int(np.searchsorted(acc, acc[-1] / 2, side = 'right') - 1)
        i = min(max(i, 0), len(seg_lens) - 1)

        ratio = 0.0 if seg_lens[i] == 0 else (acc[-1] / 2 - acc[i]) / seg_lens[i]
        xy = part[i] + (part[i + 1] - part[i]) * ratio

        dx, dy = part[i + 1][0] - part[i][0], part[i + 1][1] - part[i][1]
        rotation = float(np.rad2deg(np.arctan2(dy, dx)))
        if rotation > 90:
            rotation -= 180
        elif rotation < -90:
            rotation += 180

        return (float(xy[0]), float(xy[1])), rotation

    def _anchor_(self, geom, along = False):
        '''取标注锚点：面取面内点，线可沿线取中点，其余取质心。-> ((x, y), rotation)'''
        if geom.is_empty():
            return None, None

        gtype = geom.gtype
        if 'Polygon' in gtype:
            pos = geom.point_on_surface()
            if not pos.is_empty():
                return pos.to_points()[0][0], None

            return geom.centroid().to_points()[0][0], None

        if along and 'LineString' in gtype:
            return self._line_midpoint_(geom)

        return geom.centroid().to_points()[0][0], None

    def _get_priority_(self, priority, geoms_list):
        '''标注优先级：显式给出时按值取用，否则按面积。-> list of float'''
        if priority is None:
            return [geoms[0].calculate_area() if geoms else 0 for geoms in geoms_list]

        if isinstance(priority, str):
            if priority not in self.info.columns:
                raise error.FieldError(f'Unknown priority field: {priority!r}. '
                    f'Available fields: ' f'{sorted(self.info.columns)}. '
                    'Pass a field name, a sequence ' 'of numbers or None.')
            values = self.info[priority].to_list()
        else:
            values = list(priority)
            if len(values) != len(geoms_list):
                raise error.ParameterError(f'The priority has {len(values)} items, '
                    f'but {len(geoms_list)} ' f'features were plotted.')

        try:
            return [float(v) for v in values]
        except (TypeError, ValueError):
            raise error.ParameterError('The priority must be numeric. '
                'Pass a numeric field, a ' 'sequence of numbers or None.')

    def _add_text_(self, label, anchors, select, pl_kwargs):
        '''为选中要素添加标注。'''
        txs = []
        for sid in tools.keep_iterable(select):
            if sid >= len(anchors):
                continue
            xy, rotation = anchors[sid]
            if xy is None:
                continue

            pars = pl_kwargs
            if rotation is not None and 'rotation' not in pl_kwargs:
                pars = dict(pl_kwargs, rotation = rotation)

            txs.append(self._mf.ax.annotate(label, xy, **pars))

        return txs

    def __str__(self):
        return f'<{self.__class__.__name__}:{self.name}>'

    def __repr__(self):
        return self.__str__()

class PlotVector(PlotVectorBase):
    '''An object for plotting vector.'''

    def __init__(self, vector, map_frame, **kwargs):
        '''
        Add a vector to the map frame.
        Parameters
        ----------
        vector: Layer, Feature or Geometry A vector object to be added to the map frame.

        map_frame: MapFrame A map frame to plot on.

        Examples
        --------
        >>> from gma import gio, sample_data
        >>> from gma.carto.plot import MapFrame
        >>> ly = gio.open_vector(sample_data.path('counties'))
        >>> mf = MapFrame(bounds = [93.9, 39.4, 94.1, 39.6])
        >>> pv = mf.add_vector(ly, field = 'NAME',
        ...                    method = 'unique')
        >>> lg = pv.add_legend(title = 'County')
        >>> print(pv, len(lg.get_texts()))
        <PlotVector:vec_counties> 6
        >>> mf.ax.figure.savefig('vector.png', dpi = 300, bbox_inches = 'tight')
        >>> mf = MapFrame(bounds = [93.9, 39.4, 94.1, 39.6])
        >>> pv = mf.add_vector(ly)
        >>> tx = pv.add_labels(fields = 'NAME')
        >>> print(len(tx), tx[0][0].get_text())
        6 County 1
        >>> mf.ax.figure.savefig('labels.png', dpi = 300, bbox_inches = 'tight')
        '''

        super().__init__(map_frame, **kwargs)

        if isinstance(vector, Layer):
            self.name = vector.name
            self._vector = self._gen_plot_item_(vector)
            self.bounds = self._vector.bounds
        else:
            if isinstance(vector, Feature):
                feature = vector.copy()
                geom = self._gen_plot_item_(feature.geom)
                self.name = f'Feature-{geom.gtype}'
                feature.set_geom(geom)
            elif isinstance(vector, Geometry):
                geom = self._gen_plot_item_(vector)
                self.name = f'Geometry-{geom.gtype}'
                feature = Feature(geom)
            else:
                raise error.LayerError(f'Only a gma Layer, Feature or Geometry can be '
                    f'plotted as a vector layer. ' f'Got {type(vector).__name__}. '
                    'Pass one of them, or convert '
                    'the data into a gma Geometry first.')
            self._vector = [feature]
            self.bounds = geom.bounds
        self.info = self._gen_opt_info_(self._vector)

    def _get_labels_(self, labels = None, fields = None, connector = ''):

        '''取要素标注文本（只取值，不写回 info）。-> list of str'''
        if labels is not None:
            ## 短于要素数时补空串（不循环复制），与文档「shortfall assigned as null」一致
            labels = tools.keep_iterable(labels)
            return labels[:len(self.info)] + [''] * max(0, len(self.info) - len(labels))

        if fields is None:
            return self.info['labels'].to_list()

        fields = tools.keep_iterable(fields)

        labels = []
        for ft in self.info['features']:
            ft_labels = [ft[f] for f in fields]
            labels.append(connector.join(ft_labels))

        return labels

    def plot(self, style = None, **kwargs):
        '''
        Add a map vector(Layer/Feature/Geometry) to this map frame.

        Optional
        --------
        style = None or styles.GeometryStyles. Default None.
            Plotting Styles. For more, see: ~styles.GeometryStyles

        **kwargs
            Other plotting parameters when style = None. For more, see:
                matplotlib.collections.PolyCollection/LineCollection/PointCollection.

        Returns
        --------
        list of PolyCollection/LineCollection/PointCollection
        '''
        self._remove_geoms_()

        ### 生成 style（可以先检查参数配置）
        if not style:
            style = GeometryStyles(**kwargs)

        if style._ax is None:
            style._ax = self._mf.ax

        #### 面 / 线 / 点
        for tp, fun in zip(['polygons', 'lines', 'points'],
                           [polygon_list_to_points, line_list_to_points,
                            point_list_to_points]):
            opt = self.info.query(f'{tp}.notna()')

            if not opt.empty:
                colls = getattr(style, f'build_{tp}')()
                l_coll = len(colls)

                for pid, coll in colls.items():
                    i = int(pid)
                    sel = opt.iloc[i::l_coll]
                    if sel.empty:
                        break

                    vertices, codes = self._get_vertices_codes_from_geoms_list(sel[tp],
                        fun)
                    set_fun = getattr(coll, f'set_{tp}')
                    set_fun(vertices, codes)

                    ### 逐要素色在样式表按行去重后会错位，绘制后按要素写回
                    self._set_feature_colors_(coll, sel, tp)

                    self._mf.ax.add_collection(coll)
                    self.info.loc[sel.index, f'{tp[:-1]}_keys'] = pid
                    self.geom_colls.append(coll)

        self._geom_style = style

        return self.geom_colls

    def _set_feature_colors_(self, coll, sel, tp):

        '''把逐要素面/线色写回集合。'''
        column, setter = {'polygons': ('feature_facecolors', 'facecolor'),
                          'lines': ('feature_edgecolors', 'color'),
                          'points': ('feature_facecolors', 'facecolor')}[tp]

        if column in sel.columns and not sel[column].isna().any():
            getattr(coll, f'set_{setter}')(sel[column].to_list())

    def _class_bar_(self, title = None, bbox = None, linewidth = 0.6, **kwargs):

        '''按分级断点画阶梯色带图例。-> matplotlib.axes.Axes'''
        info = getattr(self, '_class_info', None)
        if not info or info.get('breaks') is None:
            raise error.LayerError('A color bar needs a classified layer with numeric '
                'breaks. ' "Pass 'field' and a numeric " "'method' to add_vector first."
                )

        legend_ax = self._mf._inset_axes_()

        ### 落位完全由调用方给定，未指定时取右下角
        loc = kwargs.pop('loc', None) or 'upper right'

        width, height = (0.12, 0.4) if bbox is None else bbox
        x, y = CLASS_BAR_LOC.get(loc, CLASS_BAR_LOC['upper right'])
        bar_ax = legend_ax.inset_axes([x, y, width, height])

        breaks = np.asarray(info['breaks'], dtype = float)
        for i, color in enumerate(info['colors']):
            bar_ax.add_patch(
                ptc.Rectangle((0.0, breaks[i]), 1.0, breaks[i + 1] - breaks[i],
                              facecolor = color, edgecolor = 'none'))

        bar_ax.set_xlim(0.0, 1.0)
        bar_ax.set_ylim(breaks[0], breaks[-1])
        bar_ax.set_xticks([])
        bar_ax.set_yticks(breaks)
        bar_ax.yaxis.set_ticks_position('right')
        bar_ax.tick_params(axis = 'y', length = 2.0, pad = 2.0, **kwargs)
        bar_ax.set_title(self.name if title is None else title, pad = 4.0)

        ### 色带只画自己那几条边，底图从透空处透出来
        bar_ax.patch.set_alpha(0.0)
        for spine in bar_ax.spines.values():
            spine.set_linewidth(linewidth)

        self.legends.append([legend_ax, bar_ax])

        return bar_ax

    def add_legend(self, labels = None, fields = None, connector = '', title = None,
                   kind = None, bbox = None, **kwargs):
        '''
        Place a legend of the vector on the map frame.

        Optional
        --------
        labels = str, list or None. Default None.
            Manually set the feature labels. The number should be the same as the number
            of layer features. Otherwise, the shortfall will be assigned as null.
            Default(None) no labels.

        fields = list, str or None. Default None.
            Layer field used to configure the label. If 'fields' is configured, 'label'
            will be disabled. Default(None) no labels.

        connector = str. Default ''.
            If 'fields' configures more than one field, the fields are connected with
            this symbol.

        title = str or None. Default None.
            Legend Name. Default(None) vector's name.

        kind = str or None. Default None.
            'items' draws one entry per handle, the default. 'bar' draws a continuous
            color bar stacked by the class colors, which needs a classified layer with
            numeric breaks.

        bbox = tuple or None. Default None.
            Only for kind='bar': (width, height) of the bar, relative to the legend
            axes. Default(None) take (0.12, 0.4).

        **kwargs
            Other parameters passed to matplotlib.legend.Legend, or to the bar axes for
            kind='bar'.

        Returns
        --------
        matplotlib.legend.Legend, or matplotlib.axes.Axes for kind='bar'.

        Note
        ----------
        When the layer is colored by classes (see the 'field' parameter of add_vector)
        and no label is given, the legend lists the class intervals instead of one item
        per feature. For a categorical field (method='unique') it lists the class names
        instead.
        '''

        if str(kind).lower() in ('bar', 'colorbar'):
            return self._class_bar_(title, bbox, **kwargs)

        labs = self._get_labels_(labels, fields, connector)

        ## 未给标签且图层是按字段分级的，图例直接出区间
        if not any(labs) and getattr(self, '_class_info', None):
            handles, texts = self._class_handles_()
        else:
            handles, texts = self._get_legend_items_(labs)

        legend_ax = self._mf._inset_axes_()

        base_pars = env.Carto.get('legend', {}).copy()
        base_pars['title'] = self.name if title is None else title

        base_pars.update(kwargs)

        legend = legend_ax.legend(handles, texts, **base_pars)
        self.legends.append([legend_ax, legend])

        return legend

    def add_labels(self, labels = None, fields = None, connector = '', selects = 0,
        family = None, color = None, weight = None, size = None, avoid = True,
                   priority = None, along = False, **kwargs):

        '''
        Add label of the vector to the map frame.

        Optional
        --------
        labels = str, list or None. Default None.
            Manually set the labels. The number should be the same as the number of
            plotted items. Otherwise, the shortfall will be assigned as null.
            Default(None) no labels.

        fields = list, str or None. Default None.
            Field used to configure the label. If 'fields' is configured, 'labels' will
            be disabled. Default(None) no labels.

        connector = str. Default ''.
            If 'FieldName' configures more than one field, the fields are connected with
            this symbol.

        selects = list or int. Default 0.
            If there are multiple geometries in an feature. Then label in these
            geometry.(Sorted by area in descending order.)

        family = str, list or None. Default None.
            The font of the label. If it is a list, assign a different font to each
            label. Default(None) matplotlib.pyplot.rcParams['font.family']

        color = str, list, tuple or None. Default None.
            The label color. If it is a list, assign a different color to each label. If
            None, a random color will be generated. Default(None)
            matplotlib.pyplot.rcParams['text.color']

        weight = str, list, tuple or None. Default None.
            A numeric value in the range 0-1000 or one of 'ultralight', 'light',
            'normal', 'regular', 'book', 'medium', 'roman', 'semibold', 'demibold',
            'demi', 'bold', 'heavy', 'extra bold', 'black'. Default(None)
            matplotlib.pyplot.rcParams['font.weight']

        size = float or list. Default None.
            The font size of the label. If it is a list, assign a different font size to
            each label. Default(None) matplotlib.pyplot.rcParams['font.size']

        avoid = bool. Default True.
            Whether to keep labels from overlapping each other. If True, each label is
            tried at the anchor point first and then at a few offsets around it (see
            'label.avoid.radii' in env), and is dropped when no candidate is free.
            Labels are placed by priority in descending order. Default(True) keep labels
            from overlapping; set it to False to place every label at its anchor without
            any check.

        priority = str, list or None. Default None.
            The order in which labels are placed and which of several coincident labels
            survives, given as a field name of the plotted layer or a sequence of
            numbers (one per feature). Larger values are placed first and win a
            conflict. Default(None) use the area of the geometry, so polygons are placed
            before lines and points.

        along = bool. Default False.
            Whether to anchor the label of a line at the middle of its arc and rotate it
            along the line, instead of using the centroid. Polygons and points are not
            affected. Default(False) anchor at the centroid.

        **kwargs
            Other parameters passed to matplotlib.text.Text.

        Returns
        --------
        list of matplotlib.text.Text.
        '''
        # self._remove_labels_()

        labels = self._get_labels_(labels, fields, connector)
        self.info['labels'] = labels

        ## 无任何文本时不创建空标注对象
        if not any(labels):
            return self.labels

        selects = tools.IterList(selects)

        base_pars = env.Carto.get('label', {}).copy()
        base_pars.pop('avoid.radii', None)  # 仅用于避让，不参与文本样式
        padding = base_pars.pop('avoid.padding', 0.0)  # 同上
        dedupe = base_pars.pop('avoid.dedupe', 0.0)  # 同上
        cell = base_pars.pop('avoid.cell', 64.0)  # 同上
        radii = env.Carto.get('label', {}).get('avoid.radii', (1.0, 2.0))
        base_pars.update(kwargs)

        style = TextStyles(family = family, color = color, weight = weight, size = size,
                           **base_pars)

        self._label_style = style

        ### 等比例轴要到绘制时才收紧轴框，先落实一次，确保像素换算与出图一致
        self._mf._sync_aspect_()

        polygons = self.info['polygons'].to_list()
        lines = self.info['lines'].to_list()
        points = self.info['points'].to_list()

        geoms_list = [
            self._sum_geoms_(polygons[i], lines[i], points[i]) for i in range(
            len(labels))]

        ### 锚点：面取面内点、线可沿线取中点
        anchors = [
            [self._anchor_(geom, along) for geom in geoms] for geoms in geoms_list]

        ### 按优先级降序决定放置顺序，同时决定重合标注里谁留下
        priority = self._get_priority_(priority, geoms_list)
        order = sorted(range(len(labels)), key = lambda i: priority[i], reverse = True)

        ### 重合锚点去重：同一像素格内只留优先级最高的一条
        taken = set()
        kept = []
        for i in order:
            drawn = [xy for xy, _ in anchors[i] if xy is not None]
            if not drawn:
                continue

            if dedupe > 0:
                px, py = self._mf.ax.transData.transform(drawn[0])
                key = (int(px // dedupe), int(py // dedupe))
                if key in taken:
                    continue
                taken.add(key)

            kept.append(i)

        ### 先按优先级顺序放好全部标注
        placed = [[] for _ in range(len(labels))]
        for i in kept:
            placed[i] = self._add_text_(labels[i], anchors[i], selects[i], style[i])
        self.labels.extend(placed)

        ### 再按优先级降序做避让（尺寸由字体度量解析得出，无需先绘制一次）
        if avoid:
            renderer = self._get_renderer_()
            cells = {}
            for i in kept:
                self.labels[i] = self._place_text_(self.labels[i],
                    base_pars.get('textcoords'), cells, renderer, padding, cell, radii)

        # self._mf._autoscale_()

        return self.labels

