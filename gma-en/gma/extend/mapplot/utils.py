# -*- coding: utf-8 -*-

import matplotlib.colors as cor
import matplotlib.pyplot as plt

from ...relation.initialize import *

def PlotOptions(FaceColor = None, EdgeColor = None, Hatch = None, LineStyle = None, LineWidth = None, **kwargs):
    '''格式化绘图参数'''
    try:
        FaceColor = cor.to_rgba(FaceColor)
    except:
        FaceColor = None
        
    try:
        EdgeColor = cor.to_rgba(EdgeColor)
    except:
        EdgeColor = None
    
    if Hatch is not None:
        Hatch = str(Hatch)
    
    LineStyles = ['-', '--', '-.', ':', '', None, ' ']
    if LineStyle not in LineStyles:
        try:
            Offset = LineStyle[0]
            OnOffSeq = LineStyle[1]
            LineStyle = (ValueType(Offset, 'pnumber'),
                         (ValueType(OnOffSeq[0], 'pnumber'),
                          ValueType(OnOffSeq[1], 'pnumber'),
                          ValueType(OnOffSeq[2], 'pnumber')))  
        except:
            LineStyle = None
            
    try:
        LineWidth = ValueType(LineWidth, 'pnumber')
    except:
        LineWidth = None

    return FaceColor, EdgeColor, Hatch, LineStyle, LineWidth


def GetColorFromCMap(Name = "Spectral", Min = 0.0, Max = 1.0, N = 100, Alpha = 1):
    CMap = plt.get_cmap(Name)
    Color = CMap(np.linspace(Min, Max, N), alpha = Alpha).tolist()
    return Color

def GetPOptions(i, FaceColor = None, EdgeColor = None, Hatch = None, LineStyle = None, LineWidth = None):
    '''获取参数'''
    if isinstance(i, int) is False:
        i = 0
        
    if isinstance(FaceColor, (list, tuple, np.ndarray)):
        L = len(FaceColor)
        ii = min([i, L - 1])
        if L in [3, 4]:
            if sum([isinstance(f, (int, float)) for f in FaceColor]) == L:
                FC = FaceColor
            else:
                FC = FaceColor[ii]
        else:
            FC = FaceColor[ii]
            
    elif isinstance(FaceColor, str):
        FC = FaceColor
    else:
        FC = None
        
    if isinstance(EdgeColor, (list, tuple, np.ndarray)):
        L = len(EdgeColor)
        ii = min([i, L - 1])
        if L in [3, 4]:
            if sum([isinstance(f, (int, float)) for f in EdgeColor]) == L:
                EC = EdgeColor
            else:
                EC = EdgeColor[ii]
        else:        
            EC = EdgeColor[ii]
    elif isinstance(EdgeColor, str):
        EC = EdgeColor
    else:
        EC = None    
    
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
    
    return FC, EC, H, LS, LW
