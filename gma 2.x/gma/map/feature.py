# -*- coding: utf-8 -*-


from ..algos.core.iplib import np, partial, Iterable
from ..algos.dataio.veds import Feature
from ..algos.spmis import meatran
from .utils import *

def GetPOSFUN(Position = 'Gravity'):
    '''标注位置的方法'''
    if Position == 'Gravity':
        FUN = meatran.CenterOfGravity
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
            
        self.GeomType = GMAFeature.GeomType

        self.Axes = INITAxes(Axes, **kwargs)
        
        self.ELECollection = []
        
        for ELE in self.PlotFeature._ELEGeometry():
            T = np.array(ELE)
            if T.ndim != 2:
                continue
            
            T = T[:, :2]

            if T.shape[-1] == 2:
                self.ELECollection.append(T)

        self.Artist = []
        self.Labels = []
        self.POptions = []
          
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
            self.Labels = ['']
        elif Label is not None:
            self.Labels = [str(Label)]
        else:
            self.Labels = [self._COMBLabel(FieldName, Connector)]
            
        return self.Labels[0]
    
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
            FUN = meatran.Shoelace
        else:
            FUN = meatran.LinearDistance
        
        if Select == []:
            Select = [0]
            
        CalValue = []
        for ELE in self.ELECollection:
            CalValue.append(FUN(ELE))

        IDLOC = np.argsort(CalValue)[::-1]
        if IDLOC.size != 0:
            LabelID = IDLOC[Select]
        else:
            LabelID = np.empty(0)
    
        return LabelID
    

class PlotFPolygon(PlotFUtils):
    '''绘制多边形'''
    def __init__(self, GMAFeature, Axes = None, **kwargs):
        
        super().__init__(GMAFeature, Axes, **kwargs)
        
    def Plot(self, FaceColor = None, EdgeColor = None, Hatch = None, LineStyle = None, LineWidth = None, 
             Label = None, FieldName = None, Connector = '', Zorder = None):
        '''绘图'''
        Zorder = GetZorder(Zorder)

        PolygonPROP = GetPolygonPROP(FaceColor, EdgeColor, Hatch, LineStyle, LineWidth)
        
        try: # 不保证完全正确，因此这里做一个尝试
            Codes = []
            for Points in self.ELECollection:
                Code = np.full(len(Points), 2)
                Code[0] = 1
                Code[-1] = 79
                Codes.append(Code)
            
            ALLCodes = np.concatenate(Codes)
            Verts =  np.concatenate(self.ELECollection)
            
            Path = ptc.Path(Verts, ALLCodes)
            Collection = ptc.PathPatch(Path,
                                       facecolor = PolygonPROP[0],
                                       edgecolor = PolygonPROP[1],
                                       hatch = PolygonPROP[2],
                                       linestyle = PolygonPROP[3],
                                       linewidth = PolygonPROP[4],
                                       zorder = Zorder)
            
            self.Axes.add_patch(Collection)
            
        except:
            Collection = clt.PolyCollection(self.ELECollection, 
                                            facecolor = PolygonPROP[0],
                                            edgecolor = PolygonPROP[1],
                                            hatch = PolygonPROP[2],
                                            linestyle = PolygonPROP[3],
                                            linewidth = PolygonPROP[4],
                                            zorder = Zorder)  

            self.Axes.add_collection(Collection)
        
        # 更新标注和绘图集
        self.Labels = self._GetLabel(Label, FieldName, Connector)
        self.Artist = [Collection]
        self.POptions = [list(PolygonPROP)]
        
        return Collection

    def AddLabel(self, Label = None, FieldName = None, Connector = '', Position = 'Gravity', 
                 Select = 0, Color = 'black', Font = None,  FontSize = 9, FontPROP = {}, Zorder = None): 
        '''标注'''
        Zorder = GetZorder(Zorder)
        PROP = GetFontPROP(Font, FontSize, FontPROP)
        Color = GetColor(Color)
        FUN = GetPOSFUN(Position)
      
        Label = self._GetLabel(Label, FieldName, Connector)
        
        Text = []
        
        Limit = self._GetLimit('Area', Select)
        
        for i in Limit:
            ELE = self.ELECollection[i]

            X, Y = FUN(ELE)
            if ~np.isfinite([X, Y]).any():
                continue

            T = self.Axes.text(X, Y, Label, 
                               ha = 'center',
                               va = 'center',
                               font = PROP, 
                               color = Color,
                               zorder = Zorder)
            Text.append(T)
        
        return Text  
    
class PlotFLine(PlotFUtils):
    '''绘制线'''
    def __init__(self, GMAFeature, Axes = None, **kwargs):
        
        super().__init__(GMAFeature, Axes,  **kwargs)
        

    def Plot(self, LineColor = None, LineStyle = None, LineWidth = None,
             Label = None, FieldName = None, Connector = '', Zorder = None):
        '''绘制线'''
        Zorder = GetZorder(Zorder)
        
        LineColor, LineStyle, LineWidth = GetLinePROP(LineColor, LineStyle, LineWidth)

        Collection = clt.LineCollection(self.ELECollection, 
                                        edgecolor = LineColor,
                                        linestyle = LineStyle,
                                        linewidth = LineWidth,
                                        zorder = Zorder)  
        
        self.Axes.add_collection(Collection)
        
        # 更新标注和绘图集
        self.Labels = self._GetLabel(Label, FieldName, Connector)
        self.Artist = [Collection]
        self.POptions = [[LineColor, LineStyle, LineWidth]]
        
        return Collection
    
    def AddLabel(self, Label = None, FieldName = None, Connector = '', Position = 'Geometric', 
                 Select = 0, Color = 'black', Font = None,  FontSize = 9, FontPROP = {}, Zorder = None): 
        '''标注'''
        Zorder = GetZorder(Zorder)
        PROP = GetFontPROP(Font, FontSize, FontPROP)
        Color = GetColor(Color)

        FUN = GetPOSFUN(Position)
        Label = self._GetLabel(Label, FieldName, Connector)
        CALFUN = meatran.Shoelace

        Limit = self._GetLimit('Distance', Select)

        Text = []
        for i in Limit:
            ELE = self.ELECollection[i]
            X, Y = FUN(ELE)
            
            if ~np.isfinite([X, Y]).any():
                continue
            
            T = self.Axes.text(X, Y, Label, 
                               ha = 'center',
                               va = 'center',
                               font = PROP, 
                               color = Color,
                               zorder = Zorder)

            Text.append(T)
            
        return Text
    
class PlotFPoint(PlotFUtils):
    '''绘制点'''
    def __init__(self, GMAFeature, Axes = None, **kwargs):
        
        super().__init__(GMAFeature, Axes, **kwargs)    
    
    def Plot(self, Color = None, Size = None, Marker = None, Label = None, 
             FieldName = None, Connector = '', Zorder = None):
        '''绘制点'''
        Zorder = GetZorder(Zorder)

        Color, Size, Marker = GetPointPROP(Color, Size, Marker)

        ELECollection = self.PlotFeature.Points2D

        if ELECollection in [[], [[]]]:
            return 
        Collection = self.Axes.scatter(*np.array(ELECollection)[:, :2].T, 
                                       color = Color,
                                       s = Size, 
                                       marker = Marker,
                                       zorder = Zorder)
        
        # 更新标注和绘图集
        self.Labels = self._GetLabel(Label, FieldName, Connector)
        self.Artist = [Collection]  
        self.POptions = [[Color, Size, Marker]]
        
        return Collection   
    
    def AddLabel(self, Label = None, FieldName = None, Connector = '', Color = 'black', 
                          Font = None, FontSize = 9, FontPROP = {}, Offset = (0, 10), Zorder = None): 
        '''标注图层'''
        Zorder = GetZorder(Zorder)
        PROP = GetFontPROP(Font, FontSize, FontPROP)

        Color = GetColor(Color)
        Offset = GetOffset(Offset)
        Label = self._GetLabel(Label, FieldName, Connector)

        Text = []
        for i, ELE in enumerate(self.ELECollection):

            for (X, Y) in ELE:
                if ~np.isfinite([X, Y]).any():
                    continue
                plt.annotate('Peak Point', xy = (1, 35),
             textcoords = 'offset pixels', xytext = (10, 10))
                
                T = self.Axes.annotate(Label, 
                                       xy = (X, Y),
                                       textcoords = 'offset pixels',
                                       xytext = Offset,
                                       font = PROP,
                                       color = Color,
                                       zorder = Zorder
                                       )
                Text.append(T)  

        return Text    
