# -*- coding: utf-8 -*-
from . import (plt, mk, clt, axes, mpath, mtransforms, ptc, axes, np, 
               error, cor, to_numeric_array, base_geom_to_points)

def polygon_list_to_points(geoms, ndim = 2, node = False):
    '''获取基本多边形列表的所有点'''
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
    '''获取基本线列表的所有点'''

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
    '''获取基本点列表的所有点'''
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

    name = 'geo_axes'
    
    def __init__(self, *args, **kwargs):
        # 调用父类初始化
        super().__init__(*args, **kwargs)

import matplotlib.projections as proj
proj.register_projection(GeoAxes)

def to_bytes_io(ax, format = 'png', transparent = True, bbox_inches = 'tight', **kwargs):

    from io import BytesIO
    import matplotlib.pyplot as plt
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

    import base64
    fig_data = bio.getvalue()
    encoded = base64.b64encode(fig_data).decode('ascii')

    return encoded

def get_coll_bounds(coll):
    '''获取集合的边界'''

    xs, ys = [], []
    for path in coll._paths:
        verts = path.vertices
        x_verts = verts[:, 0]
        y_verts = verts[:, 1]
        xs += [x_verts.min(), x_verts.max()]
        ys += [y_verts.min(), y_verts.max()]

    if xs and ys:
        xmin, xmax = min(xs), max(xs)
        ymin, ymax = min(ys), max(ys)
        return xmin, ymin, xmax, ymax

def colortable_to_cmap(color_table):
    '''从色彩映射表生成调色板！'''

    if color_table: ## 将色彩色彩映射表转换为 matplolib 色带
        colors = np.array(list(color_table.values())) / 255
        cmap = cor.ListedColormap(colors)
    else:
        cmap = None
        
    return cmap

def to_hex_list(colors):

    if colors is None:
        return [plt.rcParams['patch.facecolor']]

    colors = cor.to_rgba_array(colors)
    colors = [cor.to_hex(c, True) for c in colors]

    if not colors:
        colors = ['#00000000']

    return colors

mk.MarkerStyle.__str__ = lambda self:self.get_marker()
mk.MarkerStyle.__repr__ = lambda self:self.get_marker()

def to_marker_obj(marker):

    if isinstance(marker, mk.MarkerStyle):
        marker_obj = marker
    elif marker is None:
        marker_obj = mk.MarkerStyle(plt.rcParams['scatter.marker'])
    else:
        marker_obj = mk.MarkerStyle(marker)
    
    return marker_obj

def to_linewidths(lw):
    return np.clip(to_numeric_array(lw), 0, np.inf).tolist()

###################### 增强 class，方便排序
class exPath(mpath.Path):
    def __init__(self, path):
        self._vertices = path._vertices
        self._codes = path._codes
        self._interpolation_steps = path._interpolation_steps
        self._readonly = path._readonly
        
    def _compare_(self, other, m = '<'):

        if isinstance(other, (mk.Path, self)):
            return eval(f'id(self) {m} id(other)')
        else:
            return False
            
    __lt__ = lambda self, x: self._compare_(x, '<')
    __le__ = lambda self, x: self._compare_(x, '<=')
    __gt__ = lambda self, x: self._compare_(x, '>')
    __ge__ = lambda self, x: self._compare_(x, '>=')

class TextBase:
    def __init__(self, x, y, s, **kwargs):
        self.x = x
        self.y = y
        self.s = s

def init_axes(ax = None, **kwargs):
    '''初始化绘图轴'''

    if ax is None:
        # par = {'font.sans-serif': 'Times New Roman',
        #        'axes.unicode_minus': False,
        #        }
        # plt.rcParams.update(par)
        if 'projection' not in kwargs:
            kwargs['projection'] = 'geo_axes'
        ax = plt.subplot(**kwargs)

    elif isinstance(ax, axes._axes.Axes) is False:
        raise error.PlotError('Please enter the matplotlib subplot.')
    
    ax.tick_params(top = True, right = True, labeltop = True, labelright = True)
    ax.set_aspect('equal')
    ax.set_axis_off()
 
    return ax


class CollectionBase:

    @property
    def bounds(self):
        paths = self._paths

        if not paths:
            return None
        
        vmins, vmaxs = [], [] 
        for path in paths:
            vertices = path.vertices
            if len(vertices) == 0:
                continue

            vmins.append(vertices.min(axis = 0))
            vmaxs.append(vertices.max(axis = 0))  

        xmin, ymin = np.min(vmins, axis = 0)
        xmax, ymax = np.max(vmaxs, axis = 0)

        return xmin, ymin, xmax, ymax
   
## 用以绘制点的集合
class PointCollection(clt.PathCollection, CollectionBase):
 
    def __init__(self, paths = None, points = [[]], sizes = None, marker = None, ax = None, **kwargs):
        '''生成点 Collection '''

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
    def __init__(self, vertices = [], codes = None, **kwargs):

        super().__init__([], **kwargs)
        self.set_lines(vertices, codes)

    def set_lines(self, vertices, codes = None):

        if len(vertices) == 0:
            return

        if codes is not None:
            paths = [ptc.Path(vert, code) for vert, code in zip(vertices, codes) if len(vert) != 0]
        else:
            paths = [ptc.Path(vert) for vert in vertices]
            
        self._paths = paths

## 用以绘制多边形的集合
class PolyCollection(clt.PolyCollection, CollectionBase):

    def __init__(self, vertices = [], codes = None, **kwargs):
        ''''''
        super().__init__([], **kwargs)
        self.set_polygons(vertices, codes)
        
    def set_polygons(self, vertices, codes = None):

        if len(vertices) == 0:
            return
        
        if codes is not None:
            paths = [ptc.Path(vert, code) for vert, code in zip(vertices, codes) if len(vert) != 0]
        else:
            paths = [ptc.Path(vert) for vert in vertices]
            
        self._paths = paths

def drop_duplicates(df):

    keep = []
    for n in df.columns:
        keep.append(df[n].duplicated())
    sel_index = np.all(keep, axis = 0)
    df = df.loc[~sel_index].reindex()

    return df

