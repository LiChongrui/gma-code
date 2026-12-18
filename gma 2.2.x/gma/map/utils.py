# -*- coding: utf-8 -*-

from .base import (np, is_iterable, mtransforms, cbook, axes, error,
                   lines, clt, fmg, mk, plt, cor, pd, tools, mpath)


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

#######################
def get_colors_in_hex(color, sel_num = None, **kwargs):
    '''获取 16 进制颜色'''
    if color is None:
        if 'alpha' in kwargs:
            color = np.random.uniform(size = (sel_num, 3))
        else: 
            if sel_num is None:
                sel_num = 256     
            colors_in_mtl = np.random.uniform(size = (sel_num, 4))
            colors = [cor.to_hex(c, keep_alpha = True) for c in colors_in_mtl]
            return colors

    if isinstance(color, str):
        if color in cor.CSS4_COLORS:
            cmap = cor.ListedColormap(color)
        elif color in plt.colormaps():
            cmap = plt.get_cmap(color)
        elif color == 'none':   
            cmap = cor.ListedColormap([0,0,0,0])   
        else:
            cmap = cor.ListedColormap(color)
    elif isinstance(color, cor.Colormap):
        cmap = color      
    else:
        cmap = cor.ListedColormap(color)
        
    if sel_num is None:
        sel_num = cmap.N
    l = np.linspace(0, 1, sel_num) 
    
    if 'alpha' in kwargs:
        alphas = tools.keep_iterable(kwargs['alpha'])
        alphas = tools.resize_items(alphas, sel_num)
        colors_in_mtl = cmap(l, alpha = alphas)
    else:
        colors_in_mtl = cmap(l)
    
    colors = [cor.to_hex(c, keep_alpha = True) for c in colors_in_mtl]
    
    return colors

def get_pointmarkers(marker, sel_num = 256):
    
    items = [get_marker(it) for it in tools.keep_iterable(marker)] 
    items = tools.resize_items(items, sel_num)
 
    return items

def get_hatchs(hatch, sel_num = 256):
    
    items = [get_hatch(it) for it in tools.keep_iterable(hatch)] 
    items = tools.resize_items(items, sel_num)
    return items

def get_linestyles(linestyle, sel_num = 256):
    
    if is_iterable(linestyle):
        if len(linestyle) == 2:
            if is_iterable(linestyle[1]) and not is_iterable(linestyle[0]): 
                linestyle = [linestyle]
                
    items = [get_linestyle(it) for it in tools.keep_iterable(linestyle)] 
    items = tools.resize_items(items, sel_num)
    return items

def get_linewidths(linewidth, sel_num = 256):
    
    items = [get_linewidth(it) for it in tools.keep_iterable(linewidth)] 
    items = tools.resize_items(items, sel_num)
    return items

def get_pointsizes(pointsize, sel_num = 256):
    
    items = [get_pointsize(it) for it in tools.keep_iterable(pointsize)] 
    items = tools.resize_items(items, sel_num)
    return items

def get_orders(zorder, sel_num = 256):
    
    items = [get_zorder(it) for it in tools.keep_iterable(zorder)] 
    items = tools.resize_items(items, sel_num)
    return items

def get_items(item, sel_num = 256):
    items = list(tools.keep_iterable(item))
    items = tools.resize_items(items, sel_num)
    return items

def get_geom_props(facecolor = '#BED2FF', linecolor = '#B2B2B2', hatch = None,
                   linestyle = None, linewidth = 0.5, pointsize = 0.5, 
                   pointmarker = None, sel_num = 256, **kwargs):
    
    facecolors = get_colors_in_hex(facecolor, sel_num, **kwargs)
    hatchs = get_hatchs(hatch, sel_num)
    linecolors = get_colors_in_hex(linecolor, sel_num, **kwargs)
    linestyles = get_linestyles(linestyle, sel_num)
    linewidths = get_linewidths(linewidth, sel_num)
    pointsizes = get_pointsizes(pointsize, sel_num)
    pointmarkers = get_pointmarkers(pointmarker, sel_num)

    return facecolors, linecolors, hatchs, linestyles, linewidths, pointsizes, pointmarkers

def get_font_props(font = None, fontsize = None, font_prop = {}, sel_num = 256, **kwargs):
    
    font = tools.resize_items(tools.keep_iterable(font), sel_num)
    fontsize = tools.resize_items(tools.keep_iterable(fontsize), sel_num)
    if isinstance(font_prop, dict):
        font_prop = [font_prop]
    font_prop = tools.resize_items(tools.keep_iterable(font_prop), sel_num)

    font_props = [get_font_prop(f, fs, prop, **kwargs) for f, fs, prop in zip(font, fontsize, font_prop)]
    
    return font_props 

def get_offsets(offset, sel_num = 256):
        
    items = [get_offset(it) for it in tools.keep_iterable(offset)] 
    items = tools.resize_items(items, sel_num)

    return items

def get_selects(select, sel_num = 256):
        
    items = [np.atleast_1d(pd.to_numeric(it, errors = 'coerce')).flatten().astype(int).tolist()
             for it in tools.keep_iterable(select)] 
    items = tools.resize_items(items, sel_num)

    return items

def get_position_funs(position, sel_num = 256):

    items = ['centroid' if it == 'Gravity' else 'point_on_surface'
             for it in tools.keep_iterable(position) ] 
    items = tools.resize_items(items, sel_num)

    return items

def reset_gtype(gtype):
    gtype = gtype.lower()
    if 'polygon' in gtype:
        gtype = 'Polygon'
    elif 'point' in gtype:
        gtype = 'Point'
    elif 'surface' in gtype:
        gtype = 'Polygon'     
    else:
        gtype = 'Line' 
        
    return gtype

#######################        

def get_zorder(zorder):
    '''获取图层序号'''
    zorder = zorder if isinstance(zorder, int) else None
    return zorder

def get_color(color):
    '''获取颜色'''
    try:
        color = cor.to_hex(color, keep_alpha = True)
    except:
        color = cor.to_hex(np.random.uniform(size = 4), keep_alpha = True)
        
    return color

def get_marker(marker):
    '''获取标记'''
    if marker in mk.MarkerStyle.markers:
        pass
    elif isinstance(marker, (mk.MarkerStyle, mk.Path)):
        marker = exPath(marker)
    elif isinstance(marker, exPath):
        marker = marker
    else:
        marker = plt.rcParams['scatter.marker']
    return marker

def get_hatch(hatch):
    '''获取填充图案'''
    hatch = str(hatch) if hatch is not None else ''

    return hatch

def get_linestyle(style):
    '''获取线样式'''
    
    if style is None:
        return '-'
    if style in lines.lineStyles:
        pass
    elif is_iterable(style):
        pass
    else:
        style = str(style) 
    return style

def get_linewidth(width):
    '''获取线宽'''
    if isinstance(width, (int, float)):
        pass
    else:
        try:
            width = float(width)
        except:
            width = 0 
    return width

def get_pointsize(size):
    '''获取点大小'''
    if isinstance(size, (int, float)):
        pass
    else:    
        try:
            size = float(size)
        except:
            size = 0
    
    return size

def get_loc(loc):
    '''获取位置'''
    loc0 = ['best', 'upper right', 'upper left', 'lower left', 'lower right', 'right', 
           'center left', 'center right', 'lower center', 'upper center', 'center'] 
    loc1 = [i for i in range(len(loc0))]
    loc2 = [str(i) for i in loc1]

    if loc in loc1 + loc2:
        loc= int(loc)
    elif loc in loc0:
        pass
    else:
        if is_iterable(loc):
            if len(loc) >= 2:
                return loc[:2]
        raise error.PlotError(f"'{loc}' is not a valid value."
                              f"Supported values are '{', '.join(loc0 + loc2)}' or (X,Y) location of the legend.")  

    return loc

def get_color_from_cmap(name = "Spectral", min = 0.0, max = 1.0, n = 100, alpha = 1):
    cmap = plt.get_cmap(name)
    color = cmap(np.linspace(min, max, n), alpha = alpha).tolist()
    return color

def get_offset(offset):
    '''获取文本像素偏移量'''
    offset = tools.resize_items(offset, 2)
    return offset

#### 获取第 i 个参数 ######################
def i_get_offset(i, offset):
    '''获取i像素偏移'''
    
    if isinstance(offset, str):
        offs = (0, 0)
    elif is_iterable(offset):
        ol = len(offset)
        ii = i if i < ol else ol - 1
        if ol == 2:
            if is_iterable(offset[0]) is False and is_iterable(offset[1]) is False:
                offs = get_offset(offset)
            else:
                offs = get_offset(offset[ii])
        elif ol == 1:
            offs = get_offset(offset)
        else:
            offs = get_offset(offset[ii])            
    else:
        offs = (0, 0)   
    
    return offs
    
def iGetElement(i, Elements):
    '''获取i元素'''
    if isinstance(i, int) is False:
        i = 0
    elif i < 0:
        i = 0
        
    if isinstance(Elements, str):
        E = Elements
    elif is_iterable(Elements):
        ii = min([i, len(Elements) - 1])
        E = Elements[ii]
    else:
        E = Elements   
        
    return E

def i_get_color(i, color):
    '''获取i颜色'''
    if isinstance(i, int) is False:
        i = 0
    elif i < 0:
        i = 0
    
    if isinstance(color, str):
        c = color
    elif is_iterable(color):
        color = list(color)
        l = len(color)
        ii = min([i, l - 1])
        if l in [3, 4]:
            if sum([isinstance(f, (int, float)) for f in color]) == l:
                c = color
            else:
                c = color[ii]
        else:
            c = color[ii]
    else:
        c = None
    return get_color(c)

#### 获取参数 #################
def get_font_prop(font = None, fontsize = None, font_prop = {}, **kwargs):
    '''获取字体参数'''
    if isinstance(font_prop, fmg.FontProperties):
        return font_prop

    if isinstance(font_prop, dict) is False:
        font_prop = {}
    font_prop['family'] = font
    font_prop['size'] = fontsize
    prop = fmg.FontProperties(**font_prop)
    return prop 

def get_line_prop(linecolor = None, linestyle = None, linewidth = None, **kwargs):
    '''线参数'''
    linecolor = get_color(linecolor)
    linestyle = get_linestyle(linestyle)        
    linewidth = get_linewidth(linewidth)

    return linecolor, linestyle, linewidth

#####################################
def get_legend_properties(LabelFont = None, LabelFontSize = None, LabelFontPROP = {},
                        LabelColor = 'black',
                        TitleFont = None, TitleFontSize = None, TitleFontPROP = {},
                        TitleColor = 'black', TitleAlignment = 'center', TitleSEQ = 7,  
                        VerticalInterval = None, HorizontalInterval = None,   
                        HandleLength = None, HandleHeight = None, HandleTextPad = None,
                        MarkerFirst = True, NColumns = 2, 
                        **kwargs):
    '''获取图例参数'''
    properties = {}
    
    properties['prop'] = get_font_prop(LabelFont, LabelFontSize, LabelFontPROP)
    properties['labelcolor'] = [get_color(c) for c in tools.keep_iterable(LabelColor)]
    
    if VerticalInterval is not None:
        properties['labelspacing'] = VerticalInterval
    if HorizontalInterval is not None:
        properties['columnspacing'] = HorizontalInterval
    if HandleLength is not None:
        properties['handlelength'] = HandleLength
    if HandleHeight is not None:    
        properties['handleheight'] = HandleHeight
    if HandleTextPad != None:    
        properties['handletextpad'] = HandleTextPad
    if MarkerFirst is not None:
        properties['markerfirst'] = MarkerFirst
    if NColumns is not None:
        properties['ncol'] = NColumns
        
    tfp = get_font_prop(TitleFont, TitleFontSize, TitleFontPROP)
    titlecolor = get_color(TitleColor)
    title_alignment = TitleAlignment
    title_seq = TitleSEQ

    return properties, (tfp, titlecolor, title_alignment, title_seq)

########################### 其他

def create_artists(colors, atype = 'Polygon', **kwargs):
    '''生成空 Artists, 以供绘制图例'''
    if isinstance(colors, str):
        colors = [colors]
    elif is_iterable(colors):
        colors = list(colors)
    else:
        colors = [str(colors)]
        
    if atype == 'Polygon':
        artists = [clt.PolyCollection([[[0,0]]], facecolor = get_color(c)) for c in colors]
    elif atype == 'Line':
        artists = [clt.LineCollection([[[0,0]]], edgecolor = get_color(c)) for c in colors]
    else:
        artists = [clt.PathCollection([[[0,0]]], facecolor = get_color(c)) for c in colors]
        
    return artists

def init_axes(ax = None, **kwargs):
    '''初始化绘图轴'''

    if ax is None:
        par = {'font.sans-serif': 'Times New Roman',
               'axes.unicode_minus': False,
               }
        plt.rcParams.update(par)
        plt.figure(figsize = (6.4, 6.4), dpi = 300)
        ax = plt.subplot(**kwargs)

    elif isinstance(ax, axes._axes.Axes) is False:
        raise error.PlotError('Please enter the matplotlib subplot.')
    
    ax.tick_params(top = True, right = True, labeltop = True, labelright = True)
    ax.set_aspect('equal')
    # Axes.ticklabel_format(style = 'plain')
    ax.set_axis_off()        
 
    return ax

## 用以绘制点的多边形集合  
class PointCollection(clt.PathCollection):
 
    def __init__(self, points, ax=None, s=None, c=None, marker=None, cmap=None, 
                 norm=None, vmin=None, vmax=None, alpha=None, linewidths=None, *,
                 edgecolors=None, plotnonfinite=False, **kwargs):
    
        '''生成点 Collection '''
        points = np.concatenate(points)
        x, y = points[:, 0], points[:, 1]

        if edgecolors is not None:
            kwargs.update({'edgecolors': edgecolors})
        if linewidths is not None:
            kwargs.update({'linewidths': linewidths})

        kwargs = cbook.normalize_kwargs(kwargs, clt.Collection)

        linewidths = kwargs.pop('linewidth', None)
        edgecolors = kwargs.pop('edgecolor', None)

        x = np.ma.ravel(x)
        y = np.ma.ravel(y)

        if s is None:
            s = (20 if plt.rcParams['_internal.classic_mode'] else
                plt.rcParams['lines.markersize'] ** 2.0)
        s = np.ma.ravel(s)

        orig_edgecolor = edgecolors
        if edgecolors is None:
            orig_edgecolor = kwargs.get('edgecolor', None)
        
        if ax is not None:
            psco = ax._parse_scatter_color_args
            gnc = ax._get_patches_for_fill.get_next_color
            offset_transform = kwargs.pop('transform', ax.transData)
        else:
            psco = axes.Axes._parse_scatter_color_args
            gnc = axes._base._process_plot_var_args('coordinates').get_next_color
            offset_transform = None
            
        c, colors, edgecolors = psco(c, edgecolors, kwargs, x.size,
                                    get_next_color_func = gnc)        
            
        if plotnonfinite and colors is None:
            c = np.ma.masked_invalid(c)
            x, y, s, edgecolors, linewidths = \
                cbook._combine_masks(x, y, s, edgecolors, linewidths)
        else:
            x, y, s, c, colors, edgecolors, linewidths = \
                cbook._combine_masks(
                    x, y, s, c, colors, edgecolors, linewidths)

        if (x.size in (3, 4)
                and np.ma.is_masked(edgecolors)
                and not np.ma.is_masked(orig_edgecolor)):
            edgecolors = edgecolors.data

        scales = s 

        if marker is None:
            marker = plt.rcParams['scatter.marker']

        if isinstance(marker, mk.MarkerStyle):
            marker_obj = marker
        else:
            marker_obj = mk.MarkerStyle(marker)

        path = marker_obj.get_path().transformed(
            marker_obj.get_transform())
        
        if not marker_obj.is_filled():

            if marker_obj.get_fillstyle() == 'none':
                edgecolors = colors
                colors = 'none'
            else:
                edgecolors = 'face'

            if linewidths is None:
                linewidths = plt.rcParams['lines.linewidth']
            elif np.iterable(linewidths):
                linewidths = [
                    lw if lw is not None else plt.rcParams['lines.linewidth']
                    for lw in linewidths]
                
        offsets = np.ma.column_stack([x, y])

        super().__init__((path,), scales,
                         facecolors=colors,
                         edgecolors=edgecolors,
                         linewidths=linewidths,
                         offsets=offsets,
                         offset_transform = offset_transform,
                         alpha=alpha,
                         )
        self.set_transform(mtransforms.IdentityTransform())
        if colors is None:
            self.set_array(c)
            self.set_cmap(cmap)
            self.set_norm(norm)
            self._scale_norm(norm, vmin, vmax)
        self._internal_update(kwargs)
