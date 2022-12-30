# -*- coding: utf-8 -*-
import matplotlib.collections as clt

from functools import partial

from ...algorithm.core.dataio import *
from ...algorithm.spmis.meatran import *
from ...algorithm.core.gcreate import CreatePolygon
from .utils import *

def GetPOSFUN(Position = 'Gravity'):
    '''标注位置的方法'''
    if Position == 'Gravity':
        FUN = CenterOfGravity
    elif Position == 'Geometric':
        FUN = partial(np.mean, axis = 0)
    else:
        raise ValueError(f'Unsupported method "{Position}"! Please choose from "Gravity", "Geometric"!')
        
    return FUN

class PlotFUtils:
    '''通用要素绘制'''
    def __init__(self, GMAFeature, Axes = None, **kwargs):
            
        if isinstance(GMAFeature, Feature):
            self.GMAFeature = GMAFeature
        elif isinstance(GMAFeature, ogr.Feature):
            self.GMAFeature = Feature(GMAFeature)
        else:
            raise TypeError('Please enter the gma Feature.')

        self.ELECollection = self._ELECollections()
        
        self.Left, self.Bottom, self.Right, self.Top = self._GetBoundary()
        
        self.Axes = INITAxes(Axes, **kwargs)
        
        self.Artist = ''
        self.Label = ''
        
    def _ELECollections(self):
        '''解包多要素集合'''
        P = self.GMAFeature.Points

        if isinstance(P[0], list) is False:
            P = [[P]]
        elif isinstance(P[0][0], list) is False:
            P = [P]
 
        while isinstance(P[0], list):
            if isinstance(P[0][0], list):
                if isinstance(P[0][0][0], list) is False:
                    break
            P = sum(P, [])
        
        return P
    
    def _PopP(self, **kwargs):
        '''删除重复参数'''
        for k in ['facecolor', 'edgecolor', 'hatch', 'linestyle', 'linewidth', 'ls', 'lw', 'ec', 'fc']:
            if k in kwargs:
                kwargs.pop(k)
        return kwargs
    
    def _GetBoundary(self):
        '''获取要素边界'''
        self.Points2D = sum(self.ELECollection, [])
        if len(self.Points2D) == 1:
            Left = self.Points2D[0][0] - 10
            Bottom = self.Points2D[0][1] - 10
            Right = self.Points2D[0][0] + 10
            Top = self.Points2D[0][1] + 10
        else:
            XMIN, YMIN = np.min(self.Points2D, axis = 0)
            XMAX, YMAX = np.max(self.Points2D, axis = 0)
            
            Left, Right = XMIN - (XMAX - XMIN) * 0.05, XMAX + (XMAX - XMIN) * 0.05
            Bottom, Top = YMIN - (YMAX - YMIN) * 0.05, YMAX + (YMAX - YMIN) * 0.05
     
        return Left, Bottom, Right, Top
    
    def _SetLIM(self, ADBoundary):
        '''自动调整显示范围'''
        if ADBoundary == True:
            self.Axes.set_xlim(self.Left, self.Right)
            self.Axes.set_ylim(self.Bottom, self.Top)   
            
    def _COMBLabel(self, FieldName, Connector = ''):
        '''组合标注'''
        Fields = self.GMAFeature.Fields
        
        if isinstance(FieldName, str):
            FieldName = [FieldName] 
        elif isinstance(FieldName, Iterable):
            pass
        else:
            FieldName = [str(FieldName)]
        
        for F in FieldName:
            if F not in Fields:
                raise ValueError(f'Field name "{F}" does not exist!')
                
        Label = str(Connector).join([str(Fields[F]) for F in FieldName])
        
        return Label
            
    def _GetLabel(self, Label, FieldName, Connector = ''):
        '''获取标注'''
        
        if Label is None and FieldName is None:
            self.Label = self.Label
        elif Label is not None:
            self.Label = str(Label)
        else:
            self.Label = self._COMBLabel(FieldName, Connector)
            
        return self.Label 
    
    def AddLegend(self, LegendName = 'Lenged', LOC = 'best', Labels = None, 
                  FieldName = None, Connector = '',
                  LabelFont = None, LabelFontSize = 9, LabelFontPROP = {},
                  LabelColor = 'black', 
                  TitleFont = None, TitleFontSize = 12, TitleFontPROP = {},
                  TitleColor = 'black', TitleLignment = 'center', TitleSEQ = 7, 
                  MarkerFirst = True,
                  NColumns = 1):
        '''绘制图例'''
        LGP, TGP = GetLegendProperties(LabelFont, LabelFontSize, LabelFontPROP,
                                       LabelColor, TitleFont, TitleFontSize, 
                                       TitleFontPROP, TitleColor, TitleLignment, TitleSEQ,
                                       MarkerFirst = MarkerFirst, 
                                       NColumns = NColumns)        
        
        TFP, TitleColor, TitleLignment, TitleSEQ = TGP
        
        self.Label = self._GetLabel(Labels, FieldName, Connector)

        Legend = self.Axes.legend([self.Artist], [self.Label], 
                                  loc = GetLOC(LOC),
                                  title = LegendName,
                                  frameon = False,
                                  **LGP)

        Legend.get_title().set(fontproperties = TFP, color = TitleColor)
        Legend._legend_box.align = TitleLignment
        Legend._legend_box.sep = TitleSEQ
        
        return Legend

class PlotFPolygon(PlotFUtils):
    '''绘制多边形'''
    def __init__(self, GMAFeature, Axes = None, **kwargs):
        
        PlotFUtils.__init__(self, GMAFeature, Axes, **kwargs)
        
    def Plot(self, FaceColor = None, EdgeColor = None, Hatch = None, 
             LineStyle = None, LineWidth = None, ADBoundary = True, 
             Label = None, FieldName = None, Connector = '', **kwargs):
        '''绘图'''
        kwargs = self._PopP(**kwargs)

        FaceColor, EdgeColor, Hatch, LineStyle, LineWidth = PlotOptions(FaceColor, EdgeColor, Hatch, LineStyle, LineWidth)
        
        Collection = clt.PolyCollection(self.ELECollection, 
                                        facecolor = FaceColor, 
                                        edgecolor = EdgeColor, 
                                        hatch = Hatch,
                                        linestyle = LineStyle,
                                        linewidth = LineWidth,
                                        **kwargs)  
        
        self.Axes.add_collection(Collection)
        
        # 更新标注和绘图集
        self.Label = self._GetLabel(Label, FieldName, Connector)
        self.Artist = Collection

        self._SetLIM(ADBoundary)   

        return Collection

    def AddLabel(self, Label = None, FieldName = None, Connector = '', Position = 'Gravity', 
                 Limit = 0.001, **kwargs): 
        '''标注图层'''
        FUN = GetPOSFUN(Position)
        Label = self._GetLabel(Label, FieldName, Connector)
        CALFUN = Shoelace

        Text = []
        for ELE in self.ELECollection:
            ELE = np.array(ELE)[:, :2]
            if ELE[0] == []:
                continue
            LIMV = CALFUN(ELE)
            if LIMV < Limit:
                continue
            
            X, Y = FUN(ELE)
            
            T = self.Axes.text(X, Y, Label, family = 'simsun', 
                               ha = 'center',
                               va = 'center', 
                               **kwargs)
            Text.append(T)
            
        return Text  
    
class PlotFLine(PlotFUtils):
    '''绘制多边形'''
    def __init__(self, GMAFeature, Axes = None, **kwargs):
        
        PlotFUtils.__init__(self, GMAFeature, Axes, **kwargs)
        

    def Plot(self, EdgeColor = None, LineStyle = None, LineWidth = None, ADBoundary = True,
             Label = None, FieldName = None, Connector = '', **kwargs):
        '''绘制线'''
        kwargs = self._PopP(**kwargs)
        
        EdgeColor = GetColor(EdgeColor)
        LineWidth = GetLineWidth(LineWidth)
        LineStyle = GetLineStyle(LineStyle)

        Collection = clt.LineCollection(self.ELECollection, 
                                        edgecolor = EdgeColor, 
                                        linestyle = LineStyle,
                                        linewidth = LineWidth,
                                        **kwargs)  
        
        self.Axes.add_collection(Collection)
        
        # 更新标注和绘图集
        self.Label = self._GetLabel(Label, FieldName, Connector)
        self.Artist = Collection
     
        self._SetLIM(ADBoundary)  
        
        return Collection
    
    def AddLabel(self, Label = None, FieldName = None, Connector = '', Position = 'Gravity', 
                 Limit = 0.001, **kwargs): 
        '''标注图层'''
        FUN = GetPOSFUN(Position)
        Label = self._GetLabel(Label, FieldName, Connector)
        CALFUN = Shoelace

        Text = []
        for ELE in self.ELECollection:
            ELE = np.array(ELE)[:, :2]
            if ELE[0] == []:
                continue
            LIMV = CALFUN(ELE)
            if LIMV < Limit:
                continue
            
            X, Y = FUN(ELE)
            
            T = self.Axes.text(X, Y, Label, family = 'simsun', 
                               ha = 'center',
                               va = 'center',
                               **kwargs)
            Text.append(T)
            
        return Text
    
class PlotFPoint(PlotFUtils):
    '''绘制点'''
    def __init__(self, GMAFeature, Axes = None, **kwargs):
        
        PlotFUtils.__init__(self, GMAFeature, Axes, **kwargs)    
    
    def Plot(self, Color = None, Size = None, Marker = None, ADBoundary = True,
             Label = None, FieldName = None, Connector = '', **kwargs):
        '''绘制点'''
        for k in ['c', 's', 'marker']:
            if k in kwargs:
                kwargs.pop(k)

        Color = [GetColor(Color)]
        Size = GetPointSize(Size)
        Marker = GetMarker(Marker)
            
        Collection = self.Axes.scatter(*np.array(self.Points2D).T, 
                                       c = Color,
                                       s = Size, 
                                       marker = Marker,
                                       **kwargs)
        
        # 更新标注和绘图集
        self.Label = self._GetLabel(Label, FieldName, Connector)
        self.Artist = Collection
        
        self._SetLIM(ADBoundary)   
        
        return Collection   
    
    def AddLabel(self, Label = None, FieldName = None, Connector = '', **kwargs): 
        '''标注图层'''

        Label = self._GetLabel(Label, FieldName, Connector)

        Text = []
        for i, ELE in enumerate(self.ELECollection):
            if ELE[0] == []:
                continue
            
            for (X, Y) in ELE:

                T = self.Axes.text(X, Y, Label, family = 'simsun', 
                                   ha = 'center',
                                   va = 'center', 
                                   **kwargs)
                Text.append(T)
            
        return Text    