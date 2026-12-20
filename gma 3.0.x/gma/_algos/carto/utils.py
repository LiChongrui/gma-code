# -*- coding: utf-8 -*-
"""绘图基础件：坐标轴、路径与集合底座。"""

from . import (base64, BytesIO, plt, mk, clt, axes, proj, mtransforms, ptc, np,
               error, cor, to_numeric_array, base_geom_to_points)


def polygon_list_to_points(geoms, ndim = 2, node = False):
    '''取多边形列表的所有顶点。'''
    points = []
    for geom in geoms:
        for sub_geom in geom:
            pts = base_geom_to_points(sub_geom, ndim)
            points.append(pts)

    if node:
        ps_len = np.array([len(ps) for ps in points])
        geom_p_len = np.cumsum(ps_len)
        ps_len_sum = ps_len.sum()

        codes = np.full(ps_len_sum, 2)
        codes[geom_p_len - 1] = 79
        codes[geom_p_len - ps_len] = 1 

        points = np.concatenate(points)
        return points, codes
    else:
        return points
    
def line_list_to_points(geoms, ndim = 2, node = False):
    '''取线列表的所有顶点。'''

    points = []
    for geom in geoms:
        pts = base_geom_to_points(geom, ndim)
        points.append(pts)

    if node:
        ps_len = np.array([len(ps) for ps in points])
        geom_p_len = np.cumsum(ps_len)
        ps_len_sum = ps_len.sum()

        codes = np.full(ps_len_sum, 2)
        codes[geom_p_len - ps_len] = 1

        points = np.concatenate(points)
        return points, codes
    else:
        return points

def point_list_to_points(geoms, ndim = 2, node = False):
    '''取点列表的所有顶点。'''
    points = []
    for geom in geoms:
        pts = base_geom_to_points(geom, ndim)
        points.append(pts)

    if node:
        ps_len = np.array([len(ps) for ps in points])
        ps_len_sum = ps_len.sum()
        codes = np.full(ps_len_sum, 1)
        points = np.concatenate(points)
        return points, codes
    else:
        return points
    
class GeoAxes(axes.Axes):

    '''地理投影的坐标轴。'''
    name = 'geo_axes'
    
    def __init__(self, *args, **kwargs):
        # 调用父类初始化
        super().__init__(*args, **kwargs)

proj.register_projection(GeoAxes)

def to_bytes_io(ax, format = 'png', transparent = True, bbox_inches = 'tight', **kwargs):

    '''把图保存为 base64 编码的字节流。'''
    bio = BytesIO()

    # 明确锁定 ax 所属的 figure，避免保存与关闭指向不同的对象
    fig = ax.get_figure()
    interactive = plt.isinteractive()
    plt.ioff()

    kwargs['format'] = format
    kwargs['transparent'] = transparent
    kwargs['bbox_inches'] = bbox_inches

    try:
        fig.savefig(bio, **kwargs)
    finally:
        # 仅恢复调用前的交互模式，避免无条件开启 plt.ion()
        if interactive:
            plt.ion()
        plt.close(fig)

    fig_data = bio.getvalue()
    encoded = base64.b64encode(fig_data).decode('ascii')

    return encoded

def get_paths_bounds(paths):
    '''取路径集合的顶点边界。'''

    vmins, vmaxs = [], []
    for path in paths:
        vertices = path.vertices
        if len(vertices) == 0:
            continue
        vmins.append(vertices.min(axis = 0))
        vmaxs.append(vertices.max(axis = 0))

    if not vmins:
        return None

    xmin, ymin = np.min(vmins, axis = 0)
    xmax, ymax = np.max(vmaxs, axis = 0)

    return xmin, ymin, xmax, ymax

def get_coll_bounds(coll):
    '''取集合的总边界。'''

    return get_paths_bounds(coll._paths)

def colortable_to_cmap(color_table):
    '''从色彩映射表生成调色板！'''

    if color_table: ## 将色彩色彩映射表转换为 matplolib 色带
        colors = np.array(list(color_table.values())) / 255
        cmap = cor.ListedColormap(colors)
    else:
        cmap = None
        
    return cmap

def to_hex_list(colors):

    '''把颜色统一转为十六进制列表。'''
    if colors is None:
        return [plt.rcParams['patch.facecolor']]

    colors = cor.to_rgba_array(colors)
    colors = [cor.to_hex(c, True) for c in colors]

    if not colors:
        colors = ['#00000000']

    return colors

class PlotMarkerStyle(mk.MarkerStyle):
    '''标记样式：str 与 repr 返回标记名，便于样式表分组与图例标签。'''

    def __str__(self):
        return self.get_marker()

    __repr__ = __str__

def to_marker_obj(marker):

    '''把标记名转为带标记名的 MarkerStyle。'''
    if isinstance(marker, PlotMarkerStyle):
        return marker

    if marker is None:
        marker = plt.rcParams['scatter.marker']

    if isinstance(marker, mk.MarkerStyle):
        ## 就地增强传入的标记样式，避免改动 matplotlib 的全局类
        marker.__class__ = PlotMarkerStyle
        return marker

    return PlotMarkerStyle(marker)

def to_linewidths(lw):
    '''把线宽统一为非负列表。'''
    return np.clip(to_numeric_array(lw), 0, np.inf).tolist()

###################### 增强 class，方便排序
## 备查：内部当前无调用，启用时需在文件头 import operator、并在依赖处补回 mpath
# class exPath(mpath.Path):
#     def __init__(self, path):
#         self._vertices = path._vertices
#         self._codes = path._codes
#         self._interpolation_steps = path._interpolation_steps
#         self._readonly = path._readonly
#         
#     def _compare_(self, other, op):
# 
#         if isinstance(other, (mk.Path, self)):
#             return op(id(self), id(other))
# 
#         return False
#             
#     __lt__ = lambda self, x: self._compare_(x, operator.lt)
#     __le__ = lambda self, x: self._compare_(x, operator.le)
#     __gt__ = lambda self, x: self._compare_(x, operator.gt)
#     __ge__ = lambda self, x: self._compare_(x, operator.ge)
#

class PlotText:
    '''文本要素：位置与内容。'''
    def __init__(self, x, y, s, **kwargs):
        self.x = x
        self.y = y
        self.s = s

def init_axes(ax = None, **kwargs):
    '''初始化绘图轴。'''

    if ax is None:
        # 字体与负号的全局设置曾在此统一改写，现交由调用方自行控制
        # par = {'font.sans-serif': 'Times New Roman',
        #        'axes.unicode_minus': False,
        #        }
        # plt.rcParams.update(par)
        if 'projection' not in kwargs:
            kwargs['projection'] = 'geo_axes'

        # 每个地图框独占一张画布，避免同进程的多个地图框共用同一张图
        fig = plt.figure(figsize = kwargs.pop('figsize', None))
        ax = fig.add_subplot(1, 1, 1, **kwargs)

    elif isinstance(ax, axes._axes.Axes) is False:
        raise error.PlotError(f'Only a matplotlib axes can be used to plot. '
                              f'Got {type(ax).__name__}. '
                              'Pass ax=None to create a new axes, or pass a matplotlib.axes.Axes.')

    ax.tick_params(top = True, right = True, labeltop = True, labelright = True)
    ax.set_aspect('equal')
    ax.set_axis_off()
 
    return ax


class CollectionBase:

    '''集合基类：统一取路径边界。'''
    @property
    def bounds(self):
        '''集合内所有路径的总边界。'''

        return get_paths_bounds(self._paths)
   
## 用以绘制点的集合
class PointCollection(clt.PathCollection, CollectionBase):
 
    '''点集合。'''
    def __init__(self, paths = None, points = [[]], sizes = None, marker = None, ax = None, **kwargs):
        '''初始化点集合。'''

        if paths is None: 
            marker_obj = to_marker_obj(marker)

            path = marker_obj.get_path().transformed(marker_obj.get_transform())   
            paths = (path,)
            
        if ax is not None:
            kwargs['offset_transform'] = kwargs.pop('transform', ax.transData)
        else:
            kwargs['offset_transform'] = None 

        if sizes is not None:
            sizes = to_numeric_array(sizes)

        super().__init__(paths, sizes, **kwargs)
        self.set_transform(mtransforms.IdentityTransform())
        self.set_points(points)

    def set_points(self, points, *args, **kwargs):

        '''设置点的偏移量。'''
        if len(points) == 0:
            return
        points = np.concatenate(points)

        if len(points) == 0:
            return
        if points.ndim >= 3:
            points = np.column_stack(points)

        self.set_offsets(points)

## 用以绘制线的集合
class LineCollection(clt.LineCollection, CollectionBase):
    '''线集合。'''
    def __init__(self, vertices = [], codes = None, **kwargs):
        '''初始化线集合。'''

        super().__init__([], **kwargs)
        self.set_lines(vertices, codes)

    def set_lines(self, vertices, codes = None):

        '''设置线的路径。'''
        if len(vertices) == 0:
            return

        if codes is not None:
            paths = [ptc.Path(vert, code) for vert, code in zip(vertices, codes) if len(vert) != 0]
        else:
            paths = [ptc.Path(vert) for vert in vertices]
            
        self._paths = paths

## 用以绘制多边形的集合
class PolyCollection(clt.PolyCollection, CollectionBase):

    '''多边形集合。'''
    def __init__(self, vertices = [], codes = None, **kwargs):
        '''初始化多边形集合。'''
        super().__init__([], **kwargs)
        self.set_polygons(vertices, codes)
        
    def set_polygons(self, vertices, codes = None):

        '''设置多边形的路径。'''
        if len(vertices) == 0:
            return
        
        if codes is not None:
            paths = [ptc.Path(vert, code) for vert, code in zip(vertices, codes) if len(vert) != 0]
        else:
            paths = [ptc.Path(vert) for vert in vertices]
            
        self._paths = paths

def drop_duplicates(df):

    '''按列去重并重建索引。'''
    keep = []
    for n in df.columns:
        keep.append(df[n].duplicated())
    sel_index = np.all(keep, axis = 0)
    df = df.loc[~sel_index].reindex()

    return df

