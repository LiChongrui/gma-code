# -*- coding: utf-8 -*-

import matplotlib.colors as cor
import matplotlib.pyplot as plt
import matplotlib.patches as ptc
import matplotlib.markers as mk 

from ...relation.initialize import *

def GetColor(Color):
    '''获取颜色'''
    try:
        Color = cor.to_rgba(Color)
    except:
        Color = None    
        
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
    return Hatch

def GetLineStyle(LineStyle):
    '''获取线样式'''
    try:
        LineStyle = ptc.Patch(linestyle = LineStyle).get_linestyle()
    except:
        LineStyle = None
    
    return LineStyle

def GetLineWidth(LineWidth):
    '''获取线宽'''
    try:
        LineWidth = ValueType(LineWidth, 'pnumber')
    except:
        LineWidth = None
    
    return LineWidth

def GetPointSize(PointSize):
    '''获取点大小'''
    try:
        PointSize = ValueType(PointSize, 'pnumber')
    except:
        PointSize = None
    
    return PointSize

    
def PlotOptions(FaceColor = None, EdgeColor = None, Hatch = None, LineStyle = None, LineWidth = None):
    '''格式化绘图参数'''
    FaceColor = GetColor(FaceColor)
    
    EdgeColor = GetColor(EdgeColor)

    Hatch = GetHatch(Hatch)
    
    LineStyle = GetLineStyle(LineStyle)
            
    LineWidth = GetLineWidth(LineWidth)

    return FaceColor, EdgeColor, Hatch, LineStyle, LineWidth


def GetColorFromCMap(Name = "Spectral", Min = 0.0, Max = 1.0, N = 100, Alpha = 1):
    CMap = plt.get_cmap(Name)
    Color = CMap(np.linspace(Min, Max, N), alpha = Alpha).tolist()
    return Color

def GetPOptions(i, FaceColor = None, EdgeColor = None, Hatch = None, LineStyle = None, LineWidth = None):
    '''获取参数'''
    if isinstance(i, int) is False:
        i = 0
    
    def GetColori(Color):
        if isinstance(Color, (list, tuple, np.ndarray)):
            L = len(Color)
            ii = min([i, L - 1])
            if L in [3, 4]:
                if sum([isinstance(f, (int, float)) for f in Color]) == L:
                    C = Color
                else:
                    C = Color[ii]
            else:
                C = Color[ii]
        elif isinstance(Color, str):
            C = Color
        else:
            C = None
        return C
    
    FC = GetColori(FaceColor)
    EC = GetColori(EdgeColor)
   
    if isinstance(Hatch, (list, tuple, np.ndarray)):
        ii = min([i, len(Hatch) - 1])
        H = Hatch[ii]
    elif isinstance(Hatch, str):
        H = Hatch
    else:
        H = None
        
    if isinstance(LineStyle, (list, tuple, np.ndarray)):
        L = len(LineStyle)
        ii = min([i, L - 1])
        if L == 2:
            if isinstance(LineStyle[0], (int, float)) and isinstance(LineStyle[1], (list, tuple, np.ndarray)):
                if len(LineStyle[1]) == 3:
                    LS = LineStyle
                else:
                    LS = LineStyle[ii]
            else:
                LS = LineStyle[ii]
        else:
            LS = LineStyle[ii]
    elif isinstance(LineStyle, str):
        LS = LineStyle
    else:
        LS = None        
        
    if isinstance(LineWidth, (list, tuple, np.ndarray)):
        ii = min([i, len(LineWidth) - 1])
        LW = LineWidth[ii]
    elif isinstance(LineWidth, (int, float)):
        LW = LineWidth
    else:
        LW = None            
    
    return PlotOptions(FC, EC, H, LS, LW)
