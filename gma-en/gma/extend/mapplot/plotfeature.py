# -*- coding: utf-8 -*-
import matplotlib.collections as clt

from functools import partial

from ...algorithm.core.dataio import *
from ...algorithm.spmis.meatran import *
from ...algorithm.spmis.poly import CreatePolygon, CreateLine
from .utils import *
from .tools import *

def GetPOSFUN(Position = 'Gravity'):
    '''标注位置的方法'''
    if Position == 'Gravity':
        FUN = CenterOfGravity
    elif Position == 'Geometric':
        FUN = partial(np.mean, axis = 0)
    else:
        raise ValueError(f'Unsupported method "{Position}"! Please choose from "Gravity", "Geometric"!')
        
    return FUN


def SetExtent(Axes, Extext = None):
    '''设置视图范围'''
    Axes.autoscale()


class PlotFUtils:
    '''通用要素绘制'''
    def __init__(self, GMAFeature, Axes = None, **kwargs):
            
        if isinstance(GMAFeature, Feature):
            self.PlotFeature = GMAFeature
        else:
            raise TypeError('Please enter the gma Feature.')

        self.Axes = INITAxes(Axes, **kwargs)

        self.FeatureProj = GMAFeature.Projection
        self._INITProjection()
        
        self.ELECollection = []
        
        for ELE in self.PlotFeature._ELEGeometry():

            T = np.array(ELE)[:, :2]

            if T.shape[-1] == 2:
                self.ELECollection.append(T)
         
        self.Artist = ''
        self.Label = ''
        
    def _INITProjection(self):  
        '''统一 Axis 和数据的坐标系'''
        try:
            self.BaseMapProj = self.Axes.projection.to_wkt()
        except:
            self.BaseMapProj = None
    
        try:      
            self.FeatureProj = CreateWKTProj(self.FeatureProj)
        except:
            self.FeatureProj = None

        if self.BaseMapProj is not None and self.FeatureProj is not None:
            self.PlotFeature = self.PlotFeature.Reproject(self.BaseMapProj)
               
    def _PopP(self, **kwargs):
        '''删除重复参数'''
        for k in ['facecolor', 'edgecolor', 'hatch', 'linestyle', 'linewidth', 'ls', 'lw', 'ec', 'fc']:
            if k in kwargs:
                kwargs.pop(k)
        return kwargs
          
    def _COMBLabel(self, FieldName, Connector = ''):
        '''组合标注'''
        Fields = self.PlotFeature.Fields
        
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
    
    def _GetLimit(self, CALFUN = 'Area', Select = [0]):
        '''获取标注几何体的 ID'''
    
        if isinstance(Select, Iterable):
            Select = [s for s in Select if isinstance(s, int)]
        elif isinstance(Select, int):
            Select = [Select]
        else:
            Select = [0]
  
        Select = list(set(range(len(self.ELECollection))) & set(Select))

        if CALFUN == 'Area':
            FUN = Shoelace
        else:
            FUN = LinearDistance
        
        if Select == []:
            Select = [0]
            
        CalValue = []
        for ELE in self.ELECollection:
            CalValue.append(FUN(ELE))
            
        IDLOC = np.argsort(CalValue)[::-1]
    
        LabelID = IDLOC[Select]
    
        return LabelID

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
        
    def Plot(self, FaceColor = None, EdgeColor = None, Hatch = None, LineStyle = None, LineWidth = None, 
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

        return Collection

    def AddLabel(self, Label = None, FieldName = None, Connector = '', Position = 'Gravity', 
                 Select = 0, Color = 'black', Font = None,  FontSize = 9, FontPROP = {}, **kwargs): 
        '''标注'''
        PROP = GetFontPROP(Font, FontSize, FontPROP)
        Color = GetColor(Color)
        FUN = GetPOSFUN(Position)
        Label = self._GetLabel(Label, FieldName, Connector)

        Text = []
        
        Limit = self._GetLimit('Area', Select)
        
        for i in Limit:
            ELE = self.ELECollection[i]

            X, Y = FUN(ELE)

            T = self.Axes.text(X, Y, Label, 
                               ha = 'center',
                               va = 'center',
                               clip_on = True,
                               font = PROP, 
                               color = Color)
            Text.append(T)
        
        return Text  
    
class PlotFLine(PlotFUtils):
    '''绘制线'''
    def __init__(self, GMAFeature, Axes = None, **kwargs):
        
        PlotFUtils.__init__(self, GMAFeature, Axes,  **kwargs)
        

    def Plot(self, EdgeColor = None, LineStyle = None, LineWidth = None,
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
        
        return Collection
    
    def AddLabel(self, Label = None, FieldName = None, Connector = '', Position = 'Geometric', 
                 Select = 0, Color = 'black', Font = None,  FontSize = 9, FontPROP = {}, **kwargs): 
        '''标注'''
        PROP = GetFontPROP(Font, FontSize, FontPROP)
        Color = GetColor(Color)

        FUN = GetPOSFUN(Position)
        Label = self._GetLabel(Label, FieldName, Connector)
        CALFUN = Shoelace

        Limit = self._GetLimit('Distance', Select)

        Text = []
        for i in Limit:
            ELE = self.ELECollection[i]
            X, Y = FUN(ELE)
            
            T = self.Axes.text(X, Y, Label, 
                               ha = 'center',
                               va = 'center',
                               clip_on = True,
                               font = PROP, 
                               color = Color)

            Text.append(T)
            
        return Text
    
class PlotFPoint(PlotFUtils):
    '''绘制点'''
    def __init__(self, GMAFeature, Axes = None, **kwargs):
        
        PlotFUtils.__init__(self, GMAFeature, Axes, **kwargs)    
    
    def Plot(self, Color = None, Size = None, Marker = None, Label = None, 
             FieldName = None, Connector = '', **kwargs):
        '''绘制点'''
        for k in ['c', 's', 'marker']:
            if k in kwargs:
                kwargs.pop(k)

        Color = [GetColor(Color)]
        Size = GetPointSize(Size)
        Marker = GetMarker(Marker)
 
        Collection = self.Axes.scatter(*np.array(self.PlotFeature.Points2D)[:, :2].T, 
                                       c = Color,
                                       s = Size, 
                                       marker = Marker,
                                       **kwargs)
        
        # 更新标注和绘图集
        self.Label = self._GetLabel(Label, FieldName, Connector)
        self.Artist = Collection  
        
        return Collection   
    
    def AddLabel(self, Label = None, FieldName = None, Connector = '', Color = 'black', 
                          Font = None,  FontSize = 9, FontPROP = {}, **kwargs): 
        '''标注图层'''
        PROP = GetFontPROP(Font, FontSize, FontPROP)
        Color = GetColor(Color)

        Label = self._GetLabel(Label, FieldName, Connector)

        Text = []
        for i, ELE in enumerate(self.ELECollection):

            for (X, Y) in ELE:

                T = self.Axes.text(X, Y, Label,
                                   ha = 'center',
                                   va = 'center', 
                                   clip_on = True,
                                   font = PROP, 
                                   color = Color)

                Text.append(T)  

        return Text    