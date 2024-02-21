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
    
def GenPath(ELECollection, UseCode = 2):
    '''生成 matplotlib Path'''
    Verts = np.concatenate(ELECollection)
    
    PsLen = np.array([len(Ps) for Ps in ELECollection])
    GeomPLen = np.cumsum(PsLen)
    
    if UseCode == 2:
        ALLCodes = np.full(len(Verts), 2)
        ALLCodes[GeomPLen - 1] = 79
        ALLCodes[GeomPLen - PsLen] = 1
    elif UseCode == 1:
        ALLCodes = np.full(len(Verts), 2)
        ALLCodes[GeomPLen - PsLen] = 1
    else:       
        ALLCodes = np.full(len(Verts), 1)
        ALLCodes[GeomPLen - PsLen] = 1
        
    Path = ptc.Path(Verts, ALLCodes)

    return Path
    
def GenPolygonPathCollection(ELECollection, **kwargs):
    '''生成多边形 Collection '''
    Verts = np.concatenate(ELECollection)
    
    PsLen = np.array([len(Ps) for Ps in ELECollection])
    GeomPLen = np.cumsum(PsLen)

    ALLCodes = np.full(len(Verts), 2)
    ALLCodes[GeomPLen - 1] = 79
    ALLCodes[GeomPLen - PsLen] = 1
         
    Collection = clt.PolyCollection([], **kwargs) 
    Collection.set_verts_and_codes([Verts], [ALLCodes])
    
    return Collection

def GenLinePathCollection(ELECollection, **kwargs):
    '''生成线 Collection '''
    # Path = GenPath(ELECollection, UseCode = 1)
    Collection = clt.LineCollection(ELECollection, **kwargs) 
    return Collection

def GenPointPathCollection(ELECollection, ax, s=None, c=None, marker=None, cmap=None, 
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
    c, colors, edgecolors = \
        ax._parse_scatter_color_args(
            c, edgecolors, kwargs, x.size,
            get_next_color_func = ax._get_patches_for_fill.get_next_color)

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

    if isinstance(marker, mmarkers.MarkerStyle):
        marker_obj = marker
    else:
        marker_obj = mmarkers.MarkerStyle(marker)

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
                lw if lw is not None else mpl.rcParams['lines.linewidth']
                for lw in linewidths]
            
    offsets = np.ma.column_stack([x, y])
    collection = clt.PathCollection(
        (path,), scales,
        facecolors=colors,
        edgecolors=edgecolors,
        linewidths=linewidths,
        offsets=offsets,
        offset_transform = kwargs.pop('transform', ax.transData),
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

class PlotFUtils:
    '''通用要素绘制'''
    def __init__(self, GMAFeature, Axes = None, **kwargs):
            
        if isinstance(GMAFeature, Feature):
            self.PlotFeature = GMAFeature
        else:
            raise TypeError('Please enter the gma Feature.')
            
        self.GeomType = GMAFeature.GeomType
        self.Axes = INITAxes(Axes, **kwargs)
        self.ELECollection = self.PlotFeature._ELEGeometry
        
        self.OptInfo = pd.DataFrame('', index = [0], columns = OptInfoNames,
                                    dtype = 'object'
                                    )
          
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
        
    def Plot(self, FaceColor = None, LineColor = None, Hatch = None, LineStyle = None, LineWidth = None, 
             Label = None, FieldName = None, Connector = '', Zorder = None, **kwargs):
        '''绘图'''
        Zorder = GetZorder(Zorder)
        PolygonPROP = GetPolygonPROP(FaceColor, LineColor, Hatch, LineStyle, LineWidth)
        
        self.Collection = GenPolygonPathCollection(self.ELECollection, 
                                                    facecolor = PolygonPROP[0],
                                                    edgecolor = PolygonPROP[1],
                                                    hatch = PolygonPROP[2],
                                                    linestyle = PolygonPROP[3],
                                                    linewidth = PolygonPROP[4],
                                                    zorder = Zorder)
        
        # 更新标注和绘图集
        self.OptInfo.loc[0, ['FaceColors',
                              'EdgeColors',
                              'Hatchs', 
                              'LineStyles',
                              'LineWidths']] = PolygonPROP
        
        self.OptInfo.at[0, 'Labels'] = self._GetLabel(Label, FieldName, Connector)
        self.OptInfo.at[0, 'Artists'] = self.Collection
        self.OptInfo.at[0, 'GeomTypes'] = 'Polygon'
        self.OptInfo.at[0, 'PlotFs'] = self

        self.Axes.add_collection(self.Collection)
        
        return self.Collection

    def AddLabel(self, Label = None, FieldName = None, Connector = '', Position = 'Gravity', 
                 Select = 0, Color = 'black', Font = None,  FontSize = 9, FontPROP = {}, Zorder = None,
                 **kwargs):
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
            
        self.OptInfo.at[0, 'MatTexts'] = Text
        
        return Text  
    
class PlotFLine(PlotFUtils):
    '''绘制线'''
    def __init__(self, GMAFeature, Axes = None, **kwargs):
        
        super().__init__(GMAFeature, Axes,  **kwargs)
        
    def Plot(self, LineColor = None, LineStyle = None, LineWidth = None,
             Label = None, FieldName = None, Connector = '', Zorder = None, **kwargs):
        
        Zorder = GetZorder(Zorder)
        
        PolygonPROP = GetLinePROP(LineColor, LineStyle, LineWidth)

        self.Collection = GenLinePathCollection(self.ELECollection, 
                                                edgecolor = PolygonPROP[0],
                                                linestyle = PolygonPROP[1],
                                                linewidth = PolygonPROP[2],
                                                zorder = Zorder)
        
        # 更新标注和绘图集
        self.OptInfo.loc[0, ['EdgeColors',
                             'LineStyles',
                             'LineWidths']] = PolygonPROP        
        
        self.OptInfo.at[0, 'Labels'] = self._GetLabel(Label, FieldName, Connector)
        self.OptInfo.at[0, 'Artists'] = self.Collection
        self.OptInfo.at[0, 'GeomTypes'] = 'Line'
        self.OptInfo.at[0, 'PlotFs'] = self

        self.Axes.add_collection(self.Collection)
        
        return self.Collection

    def AddLabel(self, Label = None, FieldName = None, Connector = '', Position = 'Geometric', 
                 Select = 0, Color = 'black', Font = None,  FontSize = 9, FontPROP = {}, Zorder = None, 
                 **kwargs):   
        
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
        
        self.OptInfo.at[0, 'MatTexts'] = Text
        
        return Text
    
class PlotFPoint(PlotFUtils):
    '''绘制点'''
    def __init__(self, GMAFeature, Axes = None, **kwargs):
        
        super().__init__(GMAFeature, Axes, **kwargs)

    def Plot(self, Color = None, Size = None, Marker = None, Label = None, FieldName = None, 
             Connector = '', Zorder = None, LineColor = None, LineStyle = None, LineWidth = None, 
             **kwargs):
        
        '''绘制点'''
        Zorder = GetZorder(Zorder)

        PolygonPROP = GetPointPROP(Color, Size, Marker)
        PolygonPROPli = GetLinePROP(LineColor, LineStyle, LineWidth)
        
        self.Collection = GenPointPathCollection(self.ELECollection, self.Axes,
                                                 color = PolygonPROP[0],
                                                 s = PolygonPROP[1], 
                                                 marker = PolygonPROP[2],
                                                 edgecolor = PolygonPROPli[0],
                                                 linestyle = PolygonPROPli[1],
                                                 linewidth = PolygonPROPli[2],
                                                 zorder = Zorder)           

        # 更新标注和绘图集
        self.OptInfo.loc[0, ['EdgeColors',
                             'LineStyles',
                             'LineWidths']] = PolygonPROP
        
        self.OptInfo.at[0, 'Labels'] = self._GetLabel(Label, FieldName, Connector)
        self.OptInfo.at[0, 'Artists'] = self.Collection
        self.OptInfo.at[0, 'GeomTypes'] = 'Point'
        self.OptInfo.at[0, 'PlotFs'] = self
        
        self.Axes.add_collection(self.Collection)
        
        return self.Collection   
    
    def AddLabel(self, Label = None, FieldName = None, Connector = '', Color = 'black', 
                 Font = None, FontSize = 9, FontPROP = {}, Offset = (0, 10), Zorder = None,
                 **kwargs): 
        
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
                
                T = self.Axes.annotate(Label, 
                                       xy = (X, Y),
                                       textcoords = 'offset pixels',
                                       xytext = Offset,
                                       font = PROP,
                                       color = Color,
                                       zorder = Zorder
                                       )
                Text.append(T) 
            
        self.OptInfo.at[0, 'MatTexts'] = Text

        return Text    
