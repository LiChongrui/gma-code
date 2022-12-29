# -*- coding: utf-8 -*-
import matplotlib.collections as clt

from functools import partial

from ...algorithm.core.dataio import *
from ...algorithm.spmis.meatran import *
from ...algorithm.core.gcreate import CreatePolygon
from .utils import *

class PlotFeature:
    '''绘制矢量要素'''
    def __init__(self, GMAFeature, Axes = None, **kwargs):
            
        if isinstance(GMAFeature, Feature):
            self.GMAFeature = GMAFeature
        elif isinstance(GMAFeature, ogr.Feature):
            self.GMAFeature = Feature(GMAFeature)
        else:
            raise TypeError('Please enter the gma Feature.')

        self.ELECollection = self._ELECollections()
        
        self.Left, self.Bottom, self.Right, self.Top = self._GetBoundary()
        
        if Axes is None:
            ## 根据图层范围自动调整长宽比
            X = self.Right - self.Left
            Y = self.Top - self.Bottom
            if X > Y:
                Width = 10
                Height = Y / X * Width
            else:
                Height = 10
                Width = X / Y * Height
            Fig = plt.figure(figsize = (Width, Height), dpi = 200)
            Axes = plt.subplot(1, 1, 1, **kwargs) 
            # plt.axis('equal')
            plt.axis('scaled')
        elif issubclass(plt.Subplot, type(Axes)) is False:
            raise TypeError('Please enter the matplotlib subplot.')

        self.Axes = Axes

    def _GetLabel(self, FieldName, Connector = ''):
        '''获取标注'''
        
        Fields = self.GMAFeature.Fields
        
        if isinstance(FieldName, (tuple, list, set)):
            pass
        else:
            FieldName = [str(FieldName)]
        
        for F in FieldName:
            if F not in Fields:
                raise ValueError(f'Field name "{F}" does not exist!')
                
        Label = str(Connector).join([str(Fields[F]) for F in FieldName])
        
        return Label
          
    def _ELECollections(self):
        '''解包多要素集合'''
        P = self.GMAFeature.Points
        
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
    
    def Polygon(self, FaceColor = None, EdgeColor = None, Hatch = None, LineStyle = None, LineWidth = None, ADBoundary = True, **kwargs):
        '''绘制多边形'''
        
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
        
        self._SetLIM(ADBoundary)   
        
        return Collection

    
    def Line(self, EdgeColor = None, LineStyle = None, LineWidth = None, ADBoundary = True, **kwargs):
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
            
        self._SetLIM(ADBoundary)  
        
        return Collection
        
    def Point(self, Color = None, Size = None, Marker = None, ADBoundary = True, **kwargs):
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
        
        self._SetLIM(ADBoundary)   
        
        return Collection

    def Label(self, Label = None, FieldName = None, Connector = '', LOC = 'Gravity', 
              AreaLimit = 0.001, **kwargs):
        
        '''标注图层'''
        if Label is None and FieldName is None:
            LS = '' 
        elif Label is not None:
            LS = str(Label)
        else:
            LS = self._GetLabel(FieldName, Connector)
            
        for ELE in self.ELECollection:
            ELE = np.array(ELE)[:, :2]
            if ELE[0] == []:
                continue
            Area = Shoelace(ELE)
            if Area < AreaLimit:
                continue
            
            X, Y = CenterOfGravity(ELE)

            self.Axes.text(X, Y , LS, family = 'simsun', 
                           ha = 'center',
                           va = 'center',
                           **kwargs)
            
        return self.Axes  

class PlotLayer: 
    '''绘制矢量图层'''
    
    def __init__(self, GMALayer, Axes = None, Boundary = None, FID = None, **kwargs):
        
        if isinstance(GMALayer, Layer):
            self.GMALayer = GMALayer
        elif isinstance(GMALayer, ogr.Layer):
            self.GMALayer = Layer(GMALayer)
        else:
            raise TypeError('Please enter the gma layer.')
            
        BBox = self.GMALayer.Boundary
        self.XLIM = [BBox[0] - (BBox[2] - BBox[0]) * 0.05,
                     BBox[2] + (BBox[2] - BBox[0]) * 0.05]
        self.YLIM = [BBox[1] - (BBox[3] - BBox[1]) * 0.05,
                     BBox[3] + (BBox[3] - BBox[1]) * 0.05]
    
        if Boundary is None:
            self.Left, self.Right = self.XLIM
            self.Bottom, self.Top = self.YLIM   
        else:
            self.Left, self.Bottom, self.Right, self.Top = INITBoundary(Boundary)

        self.BFeature = self._CreateBGeom()
        
        if Axes is None:
            ## 根据图层范围自动调整长宽比
            X = self.Right - self.Left
            Y = self.Top - self.Bottom
            if X > Y:
                Width = 6.4
                Height = Y / X * Width
            else:
                Height = 6.4
                Width = X / Y * Height
     
            Fig = plt.figure(dpi = 300)
            Axes = plt.subplot(1, 1, 1, **kwargs) 
            # plt.axis('equal')
            # plt.axis('scaled')

        elif issubclass(plt.Subplot, type(Axes)) is False:
            raise TypeError('Please enter the matplotlib subplot.')

        self.Axes = Axes
        
        self.Artist = []
        self.Labels = []
        self.LegendLabels = []
        self.POptions = []
        
        # 记录需要绘制
        if FID is None:
            self.FID = np.arange(self.GMALayer.FeatureCount)
        else:
            FID = ToNumericArray(FID)
            self.FID = np.unique(FID[np.where((FID >= 0)&(FID <= self.GMALayer.FeatureCount - 1), 
                                    True, False)])

        self.DrawFeatureInfo = list(self._FeatureIterator())
 
    def _CreateBGeom(self):
        '''创建一个视图范围内的几何体'''
        Points = [[self.Left, self.Top], 
                  [self.Left, self.Bottom],
                  [self.Right, self.Bottom],
                  [self.Right, self.Top]]
        
        self.BPolygon = CreatePolygon(Points)
    
    def _FeatureIterator(self):
        '''要素迭代器'''
        for FID in self.FID:
            FU = self.GMALayer.GetFeature(FID)
            if FU._Geometry.Intersects(self.BPolygon):
                # FEA = ogr.Feature(ogr.FeatureDefn())
                # FEA.SetGeometry(FU._Geometry.Intersection(self.BPolygon))
                yield FID, FU #, Feature(FEA)
                
    def _SetLIM(self):
        '''更新轴范围'''
        self.Axes.set_xlim(*self.XLIM)
        self.Axes.set_ylim(*self.YLIM)


    def DrawPolygon(self, FaceColor = None, EdgeColor = None, Hatch = None, LineStyle = None, LineWidth = None, **kwargs):
        '''绘制图层'''
        self.POptions = [GetPOptions(i, FaceColor, EdgeColor, Hatch, LineStyle, LineWidth) 
                        for i in range(len(self.DrawFeatureInfo))]
     
        for i, (FID, FU) in enumerate(self.DrawFeatureInfo):
            
            FC, EC, H, LS, LW = self.POptions[i]

            gmp = PlotFeature(FU, self.Axes)
            
            ART = gmp.Polygon(FaceColor = FC, EdgeColor = EC, Hatch = H, LineStyle = LS, 
                              LineWidth = LW, ADBoundary = False, **kwargs)
            
            self.Artist.append(ART)
            
        self._SetLIM() 
        
        return self.Axes
    
    def GetLabelFromField(self, FieldName, Connector = ''):
        '''从字段中获取标注'''
        FN = self.GMALayer.FieldsInfo['Field Name'].to_list()
        
        if isinstance(FieldName, (tuple, list, set)):
            pass
        else:
            FieldName = [str(FieldName)]
        
        for F in FieldName:
            if F not in FN:
                raise ValueError(f'Field name "{F}" does not exist!')     
                
        LS = []

        for FID, FU in self.DrawFeatureInfo:
            Fields = FU.Fields
            Label = str(Connector).join([str(Fields[F]) for F in FieldName])
            LS.append(Label)    
            
        return LS

    def _GetLabelList(self, Labels, FieldName, Connector = ''):
        '''获取标注列表'''
        NUM = len(self.Artist)
        if Labels is None and FieldName is None:
            LS = [''] * NUM
        elif Labels is not None:
            if isinstance(Labels, Iterable):
                LS = list(Labels)
                if len(LS) < NUM:
                    LS = LS + [''] * (NUM - len(LS))
                else:
                    LS = LS[:NUM]  
            else:
                LS = [str(Labels)] * len(self.Artist)
        else:
            LS = self.GetLabelFromField(FieldName, Connector)
            
        return LS
    
    def _GetArtistLabel(self):
        '''获取非重复图例'''
        
        if self.POptions == []:
            return [], [], []

        POptions = [str(P) for P in self.POptions]
        _, IDX = np.unique(POptions, return_index=True)
        IDX = sorted(IDX)
        
        ART = [self.Artist[i] for i in IDX]
        
        if self.LegendLabels == []:
            LLB = [''] * len(ART)
        else:
            LX = len(self.LegendLabels)
            LLB = [self.LegendLabels[i] if i < LX else self.LegendLabels[-1] for i in IDX]
            
        if self.Labels == []:
            LLL = [''] * len(ART)
        else:
            LL = len(self.Labels)
            LLL = [self.Labels[i] if i < LL else self.Labels[-1] for i in IDX]

        return ART, LLB, LLL

    def AddLegend(self, LegendName = 'Lenged', LOC = 'best', Labels = None, 
                  FieldName = None, Connector = '',
                  LabelFont = None, LabelFontSize = None, LabelFontPROP = {},
                  LabelColor = 'black', 
                  TitleFont = None, TitleFontSize = None, TitleFontPROP = {},
                  TitleColor = 'black', TitleLignment = 'center', TitleSEQ = 7, 
                  VerticalInterval = None, HorizontalInterval = None,
                  HandleLength = None, HandleHeight = None, HandleTextPad = None,
                  MarkerFirst = True,
                  NColumns = 2):
        '''绘制图例'''
        LGP = GetLegendProperties(LabelFont, LabelFontSize, LabelFontPROP,
                                  LabelColor, VerticalInterval, HorizontalInterval,   
                                  HandleLength, HandleHeight, HandleTextPad,
                                  MarkerFirst , NColumns)
        
        if isinstance(TitleFontPROP, dict) is False:
            TitleFontPROP = {}
        TitleFontPROP['family'] = TitleFont
        TitleFontPROP['size'] = TitleFontSize
        TFP = GetFontProperties(**TitleFontPROP)
        TitleColor = GetColor(TitleColor)
        if TitleLignment not in ['left', 'right', 'center']:
            TitleLignment = 'right'
        TitleSEQ = ValueType(TitleSEQ, 'rnumber') 
        
        self.LegendLabels = self._GetLabelList(Labels, FieldName, Connector)
   
        Artist, LegendLabels, _ = self._GetArtistLabel()

        Legend = self.Axes.legend(Artist, LegendLabels, 
                                  loc = GetLOC(LOC),
                                  title = LegendName,
                                  frameon = False,
                                  **LGP)

        Legend.get_title().set(fontproperties = TFP, color = TitleColor)
        Legend._legend_box.align = TitleLignment
        Legend._legend_box.sep = TitleSEQ
        
        return Legend

    def AddLabel(self, FieldName, Connector = '', AreaLimit = 1, **kwargs):
        '''标注图层'''
        self.Labels = self.GetLabelFromField(FieldName, Connector)

        for i, (FID, FU) in enumerate(self.DrawFeatureInfo):
            
            gmp = PlotFeature(FU, self.Axes)
            gmp.Label(Label = self.Labels[i], Connector = Connector, 
                      AreaLimit = AreaLimit, **kwargs)

        self._SetLIM() 
            
        return self.Axes   
            

class Plots:
    
    def __init__(self, Axes = None, **kwargs):
        '''初始化子图'''
        self.Axes = INITAxes(Axes = None, **kwargs)
        self.PlotX = []
        
    def AddLayer(self, GMALayer, Boundary = None, FID = None, FaceColor = None, 
                 EdgeColor = None, Hatch = None, LineStyle = None, LineWidth = None):
        '''添加一个图层'''
        PlotL = PlotLayer(GMALayer, Axes = self.Axes, 
                          Boundary = Boundary, FID = FID)
        
        PlotL.DrawPolygon(FaceColor, EdgeColor, Hatch, LineStyle, LineWidth)
        
        self.PlotX.append(PlotL)
        
        return PlotL
    
    def _GetArtistLabels(self):
        '''获取图例项'''
        Artist, Labels = [], []
        if self.PlotX == []:
            Artist, LegendLabels = [], []
        
        for SubLayer in self.PlotX:
            ART, _, LLL  = SubLayer._GetArtistLabel()    
            Artist = Artist + ART
            Labels = Labels + LLL

        return Artist, Labels
    
    def AddLegend(self, LegendName = 'Lenged', LOC = 'best', Labels = None, 
                  LabelFont = None, LabelFontSize = None, LabelFontPROP = {},
                  LabelColor = 'black', 
                  TitleFont = None, TitleFontSize = None, TitleFontPROP = {},
                  TitleColor = 'black', TitleLignment = 'center', TitleSEQ = 7, 
                  VerticalInterval = None, HorizontalInterval = None,
                  HandleLength = None, HandleHeight = None, HandleTextPad = None,
                  MarkerFirst = True,
                  NColumns = 2):
        '''添加图例'''

        LGP = GetLegendProperties(LabelFont, LabelFontSize, LabelFontPROP,
                                  LabelColor, VerticalInterval, HorizontalInterval,   
                                  HandleLength, HandleHeight, HandleTextPad,
                                  MarkerFirst , NColumns)
        print(LGP)
        
        if isinstance(TitleFontPROP, dict) is False:
            TitleFontPROP = {}
        TitleFontPROP['family'] = TitleFont
        TitleFontPROP['size'] = TitleFontSize
        TFP = GetFontProperties(**TitleFontPROP)
        TitleColor = GetColor(TitleColor)
        if TitleLignment not in ['left', 'right', 'center']:
            TitleLignment = 'right'
        TitleSEQ = ValueType(TitleSEQ, 'rnumber') 
        
        Artist, Labels = self._GetArtistLabels()
        
        Legend = self.Axes.legend(Artist, Labels, 
                                  loc = GetLOC(LOC),
                                  title = LegendName,
                                  frameon = False,
                                  **LGP)

        Legend.get_title().set(fontproperties = TFP, color = TitleColor)
        Legend._legend_box.align = TitleLignment
        Legend._legend_box.sep = TitleSEQ
        
        return Legend        
    
    
    