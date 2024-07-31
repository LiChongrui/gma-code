# -*- coding: utf-8 -*-

from . import utils
from .base import Feature, np, ValueType, Iterable, clt, ptc

GeomOptInfoNames = ['Labels', 'Features', 'Artists', 'GeomTypes', 'FaceColors', 
                    'EdgeColors', 'Hatchs', 'LineStyles', 'LineWidths', 'PointSizes', 
                    'PointMarkers']

TextOptInfoNames = ['Labels', 'LOCs', 'Offsets', 'FontPROPs', 'FontColors']
     
def GetVertsAndCodes(ELECollection, GeomType = 'Polygon'):
    '''生成顶点和标记'''
    Verts = np.concatenate(ELECollection)
    
    PsLen = np.array([len(Ps) for Ps in ELECollection])
    GeomPLen = np.cumsum(PsLen)
    
    if GeomType == 'Polygon':
        ALLCodes = np.full(len(Verts), 2)
        ALLCodes[GeomPLen - 1] = 79
        ALLCodes[GeomPLen - PsLen] = 1
    elif GeomType == 'Line':
        ALLCodes = np.full(len(Verts), 2)
        ALLCodes[GeomPLen - PsLen] = 1
    else:       
        ALLCodes = np.full(len(Verts), 1)
        ALLCodes[GeomPLen - PsLen] = 1

    return Verts, ALLCodes

def SetExtent(Axes, **kwargs):
    '''设置视图范围'''
    Axes.autoscale(**kwargs)

class FTOptInfo:
    '''要素参数'''
    def __init__(self, GMAFeature, FID = 0):
  
        if isinstance(GMAFeature, Feature):
            self.PlotFeature = GMAFeature
        else:
            raise TypeError('Please enter the gma Feature.')
            
        self.FID = ValueType(FID, 'int')
        self.LType = self.PlotFeature.GeomType.lower()
        
        self.GeomOptInfo = None
        self.TextOptInfo = None

    def __str__(self):  
        return f'<{self.__class__.__name__}:{self.PlotFeature.__str__()}>'
    
    def __repr__(self):
        return f'<{self.__class__.__name__}:{self.PlotFeature.__str__()}>'   
    
    def TextOpt(self, Label = None, FieldName = None, Connector = '', Position = 'Gravity',                  
                 Select = 0, Offset = (0, 0), FontColor = 'black', Font = None, FontSize = 9,
                 FontPROP = {}, **kwargs):
        
        '''文本参数'''
        # 1.生成字体参数
        FontPROP = utils.iGetFontPROP(self.FID, Font, FontSize, FontPROP)
        FontColor = utils.GetColor(FontColor)
        
        # 2.确定偏移量
        Offset = utils.iGetOffset(self.FID, Offset)

        # 3.生成标注
        if (self.GeomOptInfo is not None) & (Label is None) & (FieldName is None):
            Label = self.GeomOptInfo['Label']
        else:
            Label = self._GetLabel(Label, FieldName, Connector)
        
        # 4.标记几何体限制
        Select = utils.iGetElement(self.FID, Select)
        Select = Select if isinstance(Select, Iterable) else [Select]
        
        GeometryCount = self.PlotFeature.GeometryCount
        GeometryCount = 1 if GeometryCount <= 1 else GeometryCount
        Limit = list(set(Select) & set(range(GeometryCount)))
        
        # 5.几何中心计算方法
        FUN = 'Centroid' if Position == 'Gravity' else 'PointOnSurface'

        # 6.生成 Path
        LOCs = []
        if Limit:
            if (GeometryCount <= 1):
                LOCs = eval(f'self.PlotFeature._geom.{FUN}().GetPoints(2)')
            else:
                GeomAT = []
                for _, geom in self.PlotFeature._iter_geoms_():
                    if 'polygon' in self.LType:
                        GeomAT.append(geom.GetArea())
                    elif 'point' in self.LType:
                        GeomAT.append(0)
                    else:
                        GeomAT.append(geom.GetLength())
                Limit = np.argsort(GeomAT)[::-1][Limit]
                for i in Limit:
                    LOCs += eval(f'self.PlotFeature._geom.GetGeometryRef({i}).'
                                 f'{FUN}().GetPoints(2)') 
            
        self.TextOptInfo = dict(Label = Label, LOCs = LOCs, FontColor = FontColor, 
                                Offset = Offset, FontPROP = FontPROP)

        TextOptInfoList = [Label, LOCs, Offset, FontPROP, FontColor]
 
        return TextOptInfoList

    def GeomOpt(self, FaceColor = None, LineColor = None, Hatch = None, LineStyle = None, 
                LineWidth = None, Label = None, FieldName = None, PointSize = None,
                PointMarker = None, Connector = '', **kwargs):
        '''几何体参数'''
        # 1.生成参数表、绘制点 和 Artists
        FC, EC, H, LS, LW, PS, MK = utils.iGetGeomPROP(self.FID, FaceColor, LineColor, Hatch, LineStyle, 
                                                 LineWidth, PointSize, PointMarker)
        
        if 'polygon' in self.LType:
            GeomType = 'Polygon'
            Artist = clt.PolyCollection([[[0,0]]], facecolor = FC, edgecolor = EC,
                                        hatch = H, linestyle = LS, linewidth = LW, 
                                        **kwargs)
        elif 'point' in self.LType:
            GeomType = 'Point'
            Artist = utils.PointCollection([[[0,0]]], facecolors = FC, edgecolors = EC,
                                      hatch = H, linestyles = LS, linewidths = LW,
                                      s = PS, marker = MK, **kwargs)   
        else:
            GeomType = 'Line' 
            Artist = clt.LineCollection([[[0,0]]], edgecolor = EC, linestyle = LS, 
                                        linewidth = LW, **kwargs)
            
        # 2.生成标签
        Label = self._GetLabel(Label, FieldName, Connector)
        
        self.GeomOptInfo = dict(FaceColor = FC, LineColor = EC, Hatch = H, 
                                LineStyle = LS, LineWidth = LW, Label = Label, 
                                PointSize = PS, PointMarker = MK)
        
        GeomOptInfoList = [Label, self.PlotFeature, Artist, GeomType, 
                           FC, EC, H, LS, LW, PS, MK]
        
        return GeomOptInfoList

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
        Connector = str(Connector)        
        Label = Connector.join([str(Fields[F]) for F in FieldName])
        
        return Label
            
    def _GetLabel(self, Label, FieldName, Connector = ''):
        '''获取标注'''
        Label = utils.iGetElement(self.FID, Label)
        if Label is None and FieldName is None:
            Label = ''
        elif Label is not None:
            Label = str(Label)
        else:
            Label = self._COMBLabel(FieldName, Connector)
            
        return Label
    
class PlotGeom:
    '''绘制图形'''
    def __init__(self, OptInfo, Axes = None, **kwargs):
        self.Axes = utils.INITAxes(Axes)
        self.OptInfo = OptInfo
        self.Collection = []
        
    def _PolyCollection(self, Hatch, Data, **kwargs):
        '''添加多边形'''
        Col = clt.PolyCollection([], 
                                 facecolors = Data['FaceColors'].to_list(),
                                 edgecolors = Data['EdgeColors'].to_list(),
                                 hatch = Hatch,
                                 linestyles = Data['LineStyles'].to_list(),
                                 linewidths = Data['LineWidths'].to_list(),
                                 **kwargs
                                 )
        
        Paths = [ptc.Path(*GetVertsAndCodes(D._ele_geom_points, GeomType = 'Polygon'))
                     for D in Data['Features']]
        
        Col._paths = Paths
        
        self.Collection.append(Col)
        self.Axes.add_collection(Col)
        
    def _LineCollection(self, Data, **kwargs):
        '''添加线'''
        Col = clt.LineCollection([],
                                 edgecolors = Data['EdgeColors'].to_list(),
                                 linestyles = Data['LineStyles'].to_list(),
                                 linewidths = Data['LineWidths'].to_list(),
                                 **kwargs
                                 )
        
        Paths = [ptc.Path(*GetVertsAndCodes(D._ele_geom_points, GeomType = 'Line'))
                 for D in Data['Features']]        
        
        Col._paths = Paths
        
        self.Collection.append(Col)
        self.Axes.add_collection(Col)
  
    def _PointCollection(self, Marker, Hatch, Data, **kwargs):
        '''添加点'''
        
        Verts, FaceColors, PointSizes, LineStyles, LineWidths, EdgeColors = [],[],[],[],[],[]
        
        for i, D in Data.iterrows():
            VT = D['Features']._ele_geom_points
            L = len(VT)
            
            Verts += VT
            FaceColors += [D['FaceColors']] * L
            PointSizes += [D['PointSizes']] * L
            LineStyles += [D['LineStyles']] * L
            LineWidths += [D['LineWidths']] * L
            EdgeColors += [D['EdgeColors']] * L
    
        Col = utils.PointCollection(Verts, ax = self.Axes, 
                              s = PointSizes, 
                              facecolors = FaceColors,
                              edgecolors = EdgeColors,
                              marker = Marker,
                              hatch = Hatch, 
                              linewidths = LineWidths,
                              linestyles = LineStyles,
                              **kwargs)
        
        self.Collection.append(Col)
        self.Axes.add_collection(Col)
        
    def _Plot(self, **kwargs):
        '''绘制图形'''
        for GeomType, GData in self.OptInfo.groupby('GeomTypes'):
            if GeomType == 'Polygon':
                for Hatch, HData in GData.groupby('Hatchs'):
                    self._PolyCollection(Hatch, HData, **kwargs)
            elif GeomType == 'Line':
                self._LineCollection(GData, **kwargs)
            else:
                for (Marker, Hatch), MData in GData.groupby(['PointMarkers', 'Hatchs']):
                    self._PointCollection(Marker, Hatch, MData, **kwargs)
                    
        SetExtent(self.Axes)
        
class PlotText:
    '''绘制图形'''
    def __init__(self, OptInfo, Axes = None, **kwargs):
        self.Axes = utils.INITAxes(Axes)
        self.OptInfo = OptInfo
        self.Collection = []
           
    def _Label(self, **kwargs):
        '''绘制标注'''

        for i, D in self.OptInfo.iterrows():
            VT = D['LOCs']
            Label = D['Labels']
            PROP = D['FontPROPs']
            Color = D['FontColors']
            Offset = D['Offsets']
            
            Ts = [self.Axes.annotate(Label, xy = (X, Y),
                                     textcoords = 'offset pixels',
                                     xytext = Offset,
                                     font = PROP,
                                     color = Color,
                                     ha = 'center',
                                     va = 'center',
                                     **kwargs
                                     ) for X, Y in VT]

            self.Collection += Ts

        SetExtent(self.Axes)

        
