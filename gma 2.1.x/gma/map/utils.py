# -*- coding: utf-8 -*-

from .base import (ValueType, np, Iterable, mtransforms, cbook, axes,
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
            
    __lt__ = lambda self, x: exPath._compare_(self, x, '<')
    __le__ = lambda self, x: exPath._compare_(self, x, '<=')
    __gt__ = lambda self, x: exPath._compare_(self, x, '>')
    __ge__ = lambda self, x: exPath._compare_(self, x, '>=')

#######################
def GetColorsInHex(Color, SelNum = None, **kwargs):
    '''获取 16 进制颜色'''
    if Color is None:
        if 'alpha' in kwargs:
            Color = np.random.uniform(size = (SelNum, 3))
        else: 
            if SelNum is None:
                SelNum = 256     
            ColorsInMTL = np.random.uniform(size = (SelNum, 4))
            Colors = [cor.to_hex(c, keep_alpha = True) for c in ColorsInMTL]
            return Colors

    if isinstance(Color, str):
        if Color in cor.CSS4_COLORS:
            cmap = cor.ListedColormap(Color)
        elif Color in plt.colormaps():
            cmap = plt.get_cmap(Color)
        elif Color == 'none':   
            cmap = cor.ListedColormap([0,0,0,0])   
        else:
            cmap = cor.ListedColormap(Color)
    elif isinstance(Color, cor.Colormap):
        cmap = Color      
    else:
        cmap = cor.ListedColormap(Color)
        
    if SelNum is None:
        SelNum = cmap.N
    l = np.linspace(0, 1, SelNum) 
    
    if 'alpha' in kwargs:
        alphas = tools.keep_iterable(kwargs['alpha'])
        alphas = tools.resize_items(alphas, SelNum)
        ColorsInMTL = cmap(l, alpha = alphas)
    else:
        ColorsInMTL = cmap(l)
    
    Colors = [cor.to_hex(c, keep_alpha = True) for c in ColorsInMTL]
    
    return Colors

def GetPointMarkers(Marker, SelNum = 256):
    
    Items = [GetMarker(it) for it in tools.keep_iterable(Marker)] 
    Items = tools.resize_items(Items, SelNum)
 
    return Items

def GetHatchs(Hatch, SelNum = 256):
    
    Items = [GetHatch(it) for it in tools.keep_iterable(Hatch)] 
    Items = tools.resize_items(Items, SelNum)
    return Items

def GetLineStyles(LineStyle, SelNum = 256):
    
    if isinstance(LineStyle, Iterable):
        if len(LineStyle) == 2:
            if isinstance(LineStyle[1], Iterable) and not isinstance(LineStyle[0], Iterable): 
                LineStyle = [LineStyle]
                
    Items = [GetLineStyle(it) for it in tools.keep_iterable(LineStyle)] 
    Items = tools.resize_items(Items, SelNum)
    return Items

def GetLineWidths(LineWidth, SelNum = 256):
    
    Items = [GetLineWidth(it) for it in tools.keep_iterable(LineWidth)] 
    Items = tools.resize_items(Items, SelNum)
    return Items

def GetPointSizes(PointSize, SelNum = 256):
    
    Items = [GetPointSize(it) for it in tools.keep_iterable(PointSize)] 
    Items = tools.resize_items(Items, SelNum)
    return Items

def GetZorders(Zorder, SelNum = 256):
    
    Items = [GetZorder(it) for it in tools.keep_iterable(Zorder)] 
    Items = tools.resize_items(Items, SelNum)
    return Items

def GetItems(Item, SelNum = 256):
    Items = list(tools.keep_iterable(Item))
    Items = tools.resize_items(Items, SelNum)
    return Items

def GetGeomPROPs(FaceColor = '#BED2FF', LineColor = '#B2B2B2', Hatch = None,
                 LineStyle = None, LineWidth = 0.5, PointSize = 0.5, 
                 PointMarker = None, SelNum = 256, **kwargs):
    
    FaceColors = GetColorsInHex(FaceColor, SelNum, **kwargs)
    Hatchs = GetHatchs(Hatch, SelNum)
    LineColors = GetColorsInHex(LineColor, SelNum, **kwargs)
    LineStyles = GetLineStyles(LineStyle, SelNum)
    LineWidths = GetLineWidths(LineWidth, SelNum)
    PointSizes = GetPointSizes(PointSize, SelNum)
    PointMarkers = GetPointMarkers(PointMarker, SelNum)

    return FaceColors, LineColors, Hatchs, LineStyles, LineWidths, PointSizes, PointMarkers

def GetFontPROPs(Font = None, FontSize = None, FontPROP = {}, SelNum = 256, **kwargs):
    
    Font = tools.resize_items(tools.keep_iterable(Font), SelNum)
    FontSize = tools.resize_items(tools.keep_iterable(FontSize), SelNum)
    if isinstance(FontPROP, dict):
        FontPROP = [FontPROP]
    FontPROP = tools.resize_items(tools.keep_iterable(FontPROP), SelNum)
    
    FontPROPs = [GetFontPROP(f, fs, prop, **kwargs) for f, fs, prop in zip(Font, FontSize, FontPROP)]
    
    return FontPROPs 

def GetOffsets(Offset, SelNum = 256):
        
    Items = [GetOffset(it) for it in tools.keep_iterable(Offset)] 
    Items = tools.resize_items(Items, SelNum)

    return Items

def GetSelects(Select, SelNum = 256):
        
    Items = [np.atleast_1d(pd.to_numeric(it, errors = 'coerce')).flatten().astype(int).tolist()
             for it in tools.keep_iterable(Select)] 
    Items = tools.resize_items(Items, SelNum)

    return Items

def GetPositionFuns(Position, SelNum = 256):

    Items = ['centroid' if it == 'Gravity' else 'point_on_surface'
             for it in tools.keep_iterable(Position) ] 
    Items = tools.resize_items(Items, SelNum)

    return Items
    

def ResetGeomType(GeomType):
    GeomType = GeomType.lower()
    if 'polygon' in GeomType:
        GeomType = 'Polygon'
    elif 'point' in GeomType:
        GeomType = 'Point'
    elif 'surface' in GeomType:
        GeomType = 'Polygon'     
    else:
        GeomType = 'Line' 
        
    return GeomType

#######################        

def GetZorder(Zorder):
    '''获取图层序号'''
    if isinstance(Zorder, int):
        pass
    else:
        Zorder = None
    
    return Zorder

def GetColor(Color):
    '''获取颜色'''
    try:
        Color = cor.to_hex(Color, keep_alpha = True)
    except:
        Color = cor.to_hex(np.random.uniform(size = 4), keep_alpha = True)
        
    return Color

def GetMarker(Marker):
    '''获取标记'''
    if Marker in mk.MarkerStyle.markers:
        Marker = Marker
    elif isinstance(Marker, (mk.MarkerStyle, mk.Path)):
        Marker = exPath(Marker)
    elif isinstance(Marker, exPath):
        Marker = Marker
    else:
        Marker = plt.rcParams['scatter.marker']

    return Marker

def GetHatch(Hatch):
    '''获取填充图案'''
    if Hatch is not None:
        Hatch = str(Hatch)
    else:
        Hatch = ''
    
    return Hatch

def GetLineStyle(LineStyle):
    '''获取线样式'''
    
    if LineStyle is None:
        return '-'
    
    if LineStyle in lines.lineStyles:
        LineStyle = LineStyle
    elif isinstance(LineStyle, (str, Iterable)):
        pass
    else:
        LineStyle = str(LineStyle) 
    return LineStyle

def GetLineWidth(LineWidth):
    '''获取线宽'''
    if isinstance(LineWidth, (int, float)):
        pass
    else:
        try:
            LineWidth = float(LineWidth)
        except:
            LineWidth = 0 
    return LineWidth

def GetPointSize(PointSize):
    '''获取点大小'''
    if isinstance(PointSize, (int, float)):
        pass
    else:    
        try:
            PointSize = float(PointSize)
        except:
            PointSize = 0
    
    return PointSize

def GetLOC(LOC):
    '''获取位置'''
    LOC0 = ['best', 'upper right', 'upper left', 'lower left', 'lower right', 'right', 
           'center left', 'center right', 'lower center', 'upper center', 'center'] 
    LOC1 = [i for i in range(len(LOC0))]
    LOC2 = [str(i) for i in LOC1]

    RM =  f"'{LOC}' is not a valid value for LOC. Supported values are '{', '.join(LOC0 + LOC2)}' or (X,Y) location of the legend."
    
    if LOC in LOC1 + LOC2:
        LOC = int(LOC)
    elif LOC in LOC0:
        pass
    else:
        if isinstance(LOC, Iterable):
            if len(LOC) >= 2:
                try:
                    L0 = ValueType(LOC[0], 'real')
                    L1 = ValueType(LOC[1], 'real')
                    return (L0, L1)
                except:
                    raise ValueError(RM) from None
        raise ValueError(RM) from None
        
    return LOC

def GetColorFromCMap(Name = "Spectral", Min = 0.0, Max = 1.0, N = 100, Alpha = 1):
    CMap = plt.get_cmap(Name)
    Color = CMap(np.linspace(Min, Max, N), alpha = Alpha).tolist()
    return Color

def GetOffset(Offset):
    '''获取文本像素偏移量'''
    
    Offset = np.atleast_1d(pd.to_numeric(Offset, errors = 'coerce')).flatten()[:2]
    
    Offset[np.isnan(Offset)] = 0
    Size = np.size(Offset)
    if Size == 0:
        Offset = (0, 0) 
    elif Size == 1:
        Offset = (Offset[0], Offset[0]) 
    else:
        Offset = (Offset[0], Offset[1])
    return Offset

#### 获取第 i 个参数 ######################
def iGetOffset(i, Offset):
    '''获取i像素偏移'''
    
    if isinstance(Offset, str):
        OS = (0, 0)
    elif isinstance(Offset, Iterable):
        OLen = len(Offset)
        ii = i if i < OLen else OLen - 1
        if OLen == 2:
            if isinstance(Offset[0], Iterable) is False and isinstance(Offset[1], Iterable) is False:
                OS = GetOffset(Offset)
            else:
                OS = GetOffset(Offset[ii])
        elif OLen == 1:
            OS = GetOffset(Offset)
        else:
            OS = GetOffset(Offset[ii])            
    else:
        OS = (0, 0)   
    
    return OS
    
def iGetElement(i, Elements):
    '''获取i元素'''
    if isinstance(i, int) is False:
        i = 0
    elif i < 0:
        i = 0
        
    if isinstance(Elements, str):
        E = Elements
    elif isinstance(Elements, Iterable):
        ii = min([i, len(Elements) - 1])
        E = Elements[ii]
    else:
        E = Elements   
        
    return E

def iGetColor(i, Color):
    '''获取i颜色'''
    if isinstance(i, int) is False:
        i = 0
    elif i < 0:
        i = 0
    
    if isinstance(Color, str):
        C = Color
    elif isinstance(Color, Iterable):
        Color = list(Color)
        L = len(Color)
        ii = min([i, L - 1])
        if L in [3, 4]:
            if sum([isinstance(f, (int, float)) for f in Color]) == L:
                C = Color
            else:
                C = Color[ii]
        else:
            C = Color[ii]
    else:
        C = None
    return GetColor(C)

def iGetLineStyle(i, LineStyle):
    '''获取i线样式'''
    if isinstance(i, int) is False:
        i = 0
    elif i < 0:
        i = 0

    if isinstance(LineStyle, str):
        LS = LineStyle
    elif isinstance(LineStyle, tuple):
        LS = LineStyle
    elif isinstance(LineStyle, list):
        L = len(LineStyle)
        ii = min([i, L - 1])
        LS = LineStyle[ii]
    else:
        LS = None   

    return GetLineStyle(LS)

#### 获取第 i 组参数 ######################
def iGetGeomPROP(i, FaceColor = None, EdgeColor = None, Hatch = None, LineStyle = None, 
                    LineWidth = None, PointSize = None, PointMarker = None, **kwargs):

    FC = iGetColor(i, FaceColor)
    EC = iGetColor(i, EdgeColor)
    H = iGetElement(i, Hatch)
    LS = iGetLineStyle(i, LineStyle)            
    LW = iGetElement(i, LineWidth)
    
    Poly = GetPolygonPROP(FC, EC, H, LS, LW)
    
    PS = GetPointSize(iGetElement(i, PointSize))
    
    MK = GetMarker(iGetElement(i, PointMarker))
  
    return *Poly, PS, MK

def iGetPolygonPROP(i, FaceColor = None, EdgeColor = None, Hatch = None, LineStyle = None, LineWidth = None, **kwargs):
    '''获取第 i 个多边形参数'''
    FC = iGetColor(i, FaceColor)
    EC = iGetColor(i, EdgeColor)
    H = iGetElement(i, Hatch)
    LS = iGetLineStyle(i, LineStyle)            
    LW = iGetElement(i, LineWidth)    
        
    return GetPolygonPROP(FC, EC, H, LS, LW)

def iGetLinePROP(i, LineColor = None, LineStyle = None, LineWidth = None, **kwargs):
    '''获取第 i 个线参数'''
    LC = iGetColor(i, LineColor)
    LS = iGetLineStyle(i, LineStyle)            
    LW = iGetElement(i, LineWidth)    
 
    return GetLinePROP(LC, LS, LW)

def iGetPointPROP(i, Color = None, Size = None, Marker = None, **kwargs):
    '''获取第 i 个点参数'''
    C = GetColor(iGetColor(i, Color))
    
    S = GetPointSize(iGetElement(i, Size))
    
    M = GetMarker(iGetElement(i, Marker))

    return C, S, M

def iGetFontPROP(i, Font = None, FontSize = None, FontPROP = {}, **kwargs):
    '''获取第 i 个字体参数'''
    if isinstance(FontPROP, dict) is False:
        FontPROP = iGetElement(i, FontPROP)
    Font = iGetElement(i, Font)
    FontSize = iGetElement(i, FontSize)
    iFPT = GetFontPROP(Font, FontSize, FontPROP)
    return  iFPT

#### 获取参数 #################
def GetFontPROP(Font = None, FontSize = None, FontPROP = {}, **kwargs):
    '''获取字体参数'''
    if isinstance(FontPROP, fmg.FontProperties):
        return FontPROP

    if isinstance(FontPROP, dict) is False:
        FontPROP = {}
    FontPROP['family'] = Font
    FontPROP['size'] = FontSize
    try:
        FPT = fmg.FontProperties(**FontPROP)
    except:# Exception as E:
        print('There is an error in FontProperties! All FontProperties have been reset to their initial values.')
        FPT = fmg.FontProperties()
    return FPT  

def GetPolygonPROP(FaceColor = None, EdgeColor = None, Hatch = None, LineStyle = None, LineWidth = None, **kwargs):
    '''多边形参数'''
    FaceColor = GetColor(FaceColor)
    EdgeColor = GetColor(EdgeColor)
    Hatch = GetHatch(Hatch)
    LineStyle = GetLineStyle(LineStyle)    
    LineWidth = GetLineWidth(LineWidth)

    return FaceColor, EdgeColor, Hatch, LineStyle, LineWidth

def GetLinePROP(LineColor = None, LineStyle = None, LineWidth = None, **kwargs):
    '''线参数'''
    LineColor = GetColor(LineColor)
    LineStyle = GetLineStyle(LineStyle)        
    LineWidth = GetLineWidth(LineWidth)

    return LineColor, LineStyle, LineWidth

def GetPointPROP(PointColor = None, PointSize = None, PointMarker = None, **kwargs):
    '''点参数'''
    PointColor = GetColor(PointColor)
    PointSize = GetPointSize(PointSize)        
    PointMarker = GetMarker(PointMarker)

    return PointColor, PointSize, PointMarker

#####################################
def GetLegendProperties(LabelFont = None, LabelFontSize = None, LabelFontPROP = {},
                        LabelColor = 'black',
                        TitleFont = None, TitleFontSize = None, TitleFontPROP = {},
                        TitleColor = 'black', TitleAlignment = 'center', TitleSEQ = 7,  
                        VerticalInterval = None, HorizontalInterval = None,   
                        HandleLength = None, HandleHeight = None, HandleTextPad = None,
                        MarkerFirst = True, NColumns = 2, 
                        **kwargs):
    '''获取图例参数'''
    LegendProperties = {}
    
    LegendProperties['prop'] = GetFontPROP(LabelFont, LabelFontSize, LabelFontPROP)
    if isinstance(LabelColor, (list, tuple, set, np.ndarray)) is False:
        LabelColor = [LabelColor]
    LegendProperties['labelcolor'] = [GetColor(L) for L in LabelColor]
    
    if VerticalInterval is not None:
        LegendProperties['labelspacing'] = ValueType(VerticalInterval, 'real')
    if HorizontalInterval is not None:
        LegendProperties['columnspacing'] = ValueType(HorizontalInterval, 'real')
    if HandleLength is not None:
        LegendProperties['handlelength'] = ValueType(HandleLength, 'real')
    if HandleHeight is not None:    
        LegendProperties['handleheight'] = ValueType(HandleHeight, 'real')
    if HandleTextPad != None:    
        LegendProperties['handletextpad'] = ValueType(HandleTextPad, 'real')
    if MarkerFirst is not None:
        LegendProperties['markerfirst'] = ValueType(MarkerFirst, 'bool')
    if NColumns is not None:
        LegendProperties['ncol'] = ValueType(NColumns, 'pint') 
        
    TFP = GetFontPROP(TitleFont, TitleFontSize, TitleFontPROP)
    TitleColor = GetColor(TitleColor)
    if TitleAlignment not in ['left', 'right', 'center']:
        TitleAlignment = 'right'
    TitleSEQ = ValueType(TitleSEQ, 'real')     
        
    return LegendProperties, (TFP, TitleColor, TitleAlignment, TitleSEQ)

########################### 其他

def CreateArtists(Colors, Type = 'Polygon', **kwargs):
    '''生成空 Artists, 以供绘制图例'''
    if isinstance(Colors, str):
        Colors = [Colors]
    elif isinstance(Colors, Iterable):
        Colors = list(Colors)
    else:
        Colors = [str(Colors)]
        
    if Type == 'Polygon':
        DSCArtists = [clt.PolyCollection([[[0,0]]], facecolor = GetColor(c)) for c in Colors]
    elif Type == 'Line':
        DSCArtists = [clt.LineCollection([[[0,0]]], edgecolor = GetColor(c)) for c in Colors]
    else:
        DSCArtists = [clt.PathCollection([[[0,0]]], facecolor = GetColor(c)) for c in Colors]
        
    return DSCArtists


def INITAxes(Axes = None, **kwargs):
    '''初始化绘图轴'''

    if Axes is None:
        PAR = {'font.sans-serif': 'Times New Roman',
               'axes.unicode_minus': False,
               }
        plt.rcParams.update(PAR)
        plt.figure(figsize = (6.4, 6.4), dpi = 300)
        Axes = plt.subplot(**kwargs)

    elif isinstance(Axes, axes._axes.Axes) is False:
        raise TypeError('Please enter the matplotlib subplot.')
    
    Axes.tick_params(top = True, right = True, labeltop = True, labelright = True)
    Axes.set_aspect('equal')
    # Axes.ticklabel_format(style = 'plain')
    Axes.set_axis_off()        
 
    return Axes

## 用以绘制点的多边形集合  
def PointCollection(ELECollection, ax = None, s=None, c=None, marker=None, cmap=None, 
                    norm=None, vmin=None, vmax=None, alpha=None, linewidths=None, *,
                    edgecolors=None, plotnonfinite=False, **kwargs):
    
    '''生成点 Collection '''
    Points = np.concatenate(ELECollection)
    x, y = Points[:, 0], Points[:, 1]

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
        PSCO = ax._parse_scatter_color_args
        GNC = ax._get_patches_for_fill.get_next_color
        offset_transform = kwargs.pop('transform', ax.transData)
    else:
        PSCO = axes.Axes._parse_scatter_color_args
        GNC = axes._base._process_plot_var_args('coordinates').get_next_color
        offset_transform = None
        
    c, colors, edgecolors = PSCO(c, edgecolors, kwargs, x.size,
                                 get_next_color_func = GNC)        
        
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
    collection = clt.PathCollection(
        (path,), scales,
        facecolors=colors,
        edgecolors=edgecolors,
        linewidths=linewidths,
        offsets=offsets,
        offset_transform = offset_transform,
        alpha=alpha,
    )
    collection.set_transform(mtransforms.IdentityTransform())
    if colors is None:
        collection.set_array(c)
        collection.set_cmap(cmap)
        collection.set_norm(norm)
        collection._scale_norm(norm, vmin, vmax)
    collection._internal_update(kwargs)

    return collection