# -*- coding: utf-8 -*-

import matplotlib.colors as cor
import matplotlib.pyplot as plt
import matplotlib.patches as ptc
import matplotlib.markers as mk 
import matplotlib.font_manager as fmg
import matplotlib.collections as clt
import matplotlib.lines as lines
# import matplotlib.container as ctn
import matplotlib.cbook as cbook
import matplotlib.markers as mmarkers
import matplotlib.transforms as mtransforms

from ..algos.core.check import ValueType
from ..algos.core.iplib import np, Iterable, pd, re

OptInfoNames = ['Labels', 'Artists', 'PlotFs', 'MatTexts', 'GeomTypes', 'FaceColors',
                'EdgeColors', 'Hatchs', 'LineStyles', 'LineWidths', 'PointColors',
                'PointSizes', 'PointMarkers']

def GetZorder(Zorder):
    '''获取图层序号'''
    if isinstance(Zorder, int):
        pass
    else:
        Zorder = None
    
    return Zorder

#######################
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
    else:
        Marker = None    
        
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

    LineStyle = str(LineStyle)
    if LineStyle in lines.lineStyles:
        LineStyle = LineStyle
    else:
        Pattern = r'\((\d+\.\d+|\d+), \((\d+\.\d+|\d+), (\d+\.\d+|\d+)\)\)'
        Result = re.match(Pattern, LineStyle)
        if Result:
            LineStyle = (float(Result.group(1)), 
                         (float(Result.group(2)), float(Result.group(3))))
        else:    
            LineStyle = '-'
 
    return LineStyle

def GetLineWidth(LineWidth):
    '''获取线宽'''
    try:
        LineWidth = ValueType(LineWidth, 'preal')
    except:
        LineWidth = 0
    
    return LineWidth

def GetPointSize(PointSize):
    '''获取点大小'''
    try:
        PointSize = ValueType(PointSize, 'preal')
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
    if isinstance(Offset, Iterable):
        Len = len(Offset)
        if Len == 0:
            Offset = (0, 0) 
        elif Len == 1:
            Offset = (Offset[0], Offset[0]) 
        else:
            Offset = Offset[:2]
    else:
        Offset = (Offset, Offset)
    

    if isinstance(Offset[0], (int, float)) is False:
        Offset[0] = 0
        
    if isinstance(Offset[1], (int, float)) is False:
        Offset[1] = 0
            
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
    PAR = {'font.sans-serif': 'Times New Roman',
           'axes.unicode_minus': False,
           }
    plt.rcParams.update(PAR)
    
    if Axes is None:
        plt.figure(figsize = (6.4, 6.4), dpi = 300)
        Axes = plt.subplot(**kwargs)  

    elif 'Axes' not in str(Axes) and isinstance(Axes, str) is False:
        raise TypeError('Please enter the matplotlib subplot.')
          
    Axes.tick_params(top = True, right = True, labeltop = True, labelright = True)
    Axes.set_aspect('equal')
    Axes.ticklabel_format(style = 'plain')
    Axes.set_axis_off()   
        
    return Axes
    
