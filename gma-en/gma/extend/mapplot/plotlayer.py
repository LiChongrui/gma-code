# -*- coding: utf-8 -*-

from .plotfeature import *

class PlotLUtils: 
    '''通用图层绘制'''
    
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
        
        self.Axes = INITAxes(Axes, **kwargs)
        
        # 记录需要绘制
        if FID is None:
            self.FID = np.arange(self.GMALayer.FeatureCount)
        else:
            FID = ToNumericArray(FID)
            self.FID = np.unique(FID[np.where((FID >= 0)&(FID <= self.GMALayer.FeatureCount - 1), 
                                    True, False)])

        self.DrawFeatureInfo = list(self._FeatureIterator())
        
        self.DrawFeatureCount = len(self.DrawFeatureInfo)
        
        self.Artist = [] 
        self.Labels = [''] * self.DrawFeatureCount
        self.POptions = []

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
            LS = self.Labels
        elif Labels is not None:
            if isinstance(Labels, str):
                LS = [Labels] * NUM
            elif isinstance(Labels, Iterable):
                LS = list(Labels)
                if len(LS) < NUM:
                    LS = LS + [''] * (NUM - len(LS))
                else:
                    LS = LS[:NUM]  
            else:
                LS = [str(Labels)] * NUM
        else:
            LS = self.GetLabelFromField(FieldName, Connector)
            
        return LS
    
    def _GetArtistLabel(self):
        '''获取非重复图例'''
        if self.POptions == []:
            return [], []

        POptions = [str(P) for P in self.POptions]

        _, IDX, Inverse = np.unique(POptions, return_index = True,return_inverse=True)
        
        ART = [self.Artist[i] for i in IDX]
        
        LLB = []
        for i in range(len(IDX)):
            LL = [self.Labels[i] for i, Bool in enumerate(Inverse == i) 
                  if Bool if self.Labels[i] != '']
            if len(LL) > 3:
                LL = LL[:3] + ['...']
            LLB.append('/'.join(LL))

        return ART, LLB

    def AddLegend(self, LegendName = 'Lenged', LOC = 'best', Labels = None, 
                  FieldName = None, Connector = '',
                  LabelFont = None, LabelFontSize = 9, LabelFontPROP = {},
                  LabelColor = 'black', 
                  TitleFont = None, TitleFontSize = 12, TitleFontPROP = {},
                  TitleColor = 'black', TitleLignment = 'center', TitleSEQ = 7, 
                  VerticalInterval = None, HorizontalInterval = None,
                  HandleLength = 3, HandleHeight = 2, HandleTextPad = 1,
                  MarkerFirst = True,
                  NColumns = 1):
        '''绘制图例'''
        LGP, TGP = GetLegendProperties(LabelFont, LabelFontSize, LabelFontPROP,
                                       LabelColor, TitleFont, TitleFontSize, 
                                       TitleFontPROP, TitleColor, TitleLignment, TitleSEQ,
                                       VerticalInterval, HorizontalInterval,
                                       HandleLength, HandleHeight, HandleTextPad,
                                       MarkerFirst, NColumns)        
        
        TFP, TitleColor, TitleLignment, TitleSEQ = TGP
        
        self.Labels = self._GetLabelList(Labels, FieldName, Connector)
   
        Artist, Labels = self._GetArtistLabel()

        Legend = self.Axes.legend(Artist, Labels, 
                                  loc = GetLOC(LOC),
                                  title = LegendName,
                                  frameon = False,
                                  **LGP)

        Legend.get_title().set(fontproperties = TFP, color = TitleColor)
        Legend._legend_box.align = TitleLignment
        Legend._legend_box.sep = TitleSEQ
        
        return Legend
    
class PlotLPolygon(PlotLUtils):
    '''绘制多边形图层'''
    def __init__(self, GMALayer, Axes = None, Boundary = None, FID = None, **kwargs):
        
        PlotLUtils.__init__(self, GMALayer, Axes, Boundary, FID, **kwargs)
    
    def Plot(self, FaceColor = '#BED2FF', EdgeColor = '#B2B2B2', Hatch = None,
             LineStyle = None, LineWidth = 0.5, Labels = None, FieldName = None, 
             Connector = '', **kwargs):
        '''绘制'''
        self.POptions = [GetPOptions(i, FaceColor, EdgeColor, Hatch, LineStyle, LineWidth) 
                        for i in range(len(self.DrawFeatureInfo))]
     
        for i, (FID, FU) in enumerate(self.DrawFeatureInfo):
            
            FC, EC, H, LS, LW = self.POptions[i]

            PlotF = PlotFPolygon(FU, self.Axes)
            
            ART = PlotF.Plot(FaceColor = FC, EdgeColor = EC, Hatch = H, LineStyle = LS, 
                             LineWidth = LW, ADBoundary = False, **kwargs)
            
            self.Artist.append(ART)
        
        self.Labels = self._GetLabelList(Labels, FieldName, Connector)
        
        self._SetLIM() 
        
        return self.Axes

    def AddLabel(self, FieldName, Connector = '', Limit = 1, **kwargs):
        '''标注图层'''
        self.Labels = self.GetLabelFromField(FieldName, Connector)

        for i, (FID, FU) in enumerate(self.DrawFeatureInfo):
            
            PlotF = PlotFPolygon(FU, self.Axes)
            PlotF.AddLabel(Label = self.Labels[i], Connector = Connector, 
                           Limit = Limit, **kwargs)

        self._SetLIM() 
            
        return self.Axes   
    
class PlotLLine(PlotLUtils):
    '''绘制多边形图层'''
    def __init__(self, GMALayer, Axes = None, Boundary = None, FID = None, **kwargs):
        
        PlotLUtils.__init__(self, GMALayer, Axes, Boundary, FID, **kwargs)
        
    def Plot(self, EdgeColor = '#B2B2B2', LineStyle = None, LineWidth = 0.5, 
             Labels = None, FieldName = None, Connector = '', **kwargs):
        
        '''绘制'''
        
        self.POptions = [GetPOptions(i, None, EdgeColor, None, LineStyle, LineWidth) 
                         for i in range(len(self.DrawFeatureInfo))]
     
        for i, (FID, FU) in enumerate(self.DrawFeatureInfo):
            
            FC, EC, H, LS, LW = self.POptions[i]

            PlotF = PlotFLine(FU, self.Axes)
            
            ART = PlotF.Plot(EdgeColor = EC, LineStyle = LS, LineWidth = LW, ADBoundary = False, **kwargs)
            
            self.Artist.append(ART)
        
        self.Labels = self._GetLabelList(Labels, FieldName, Connector)
        
        self._SetLIM() 
        
        return self.Axes
    
    def AddLabel(self, FieldName, Connector = '', Limit = 1, **kwargs):
        '''标注图层'''
        self.Labels = self.GetLabelFromField(FieldName, Connector)

        for i, (FID, FU) in enumerate(self.DrawFeatureInfo):
            
            PlotF = PlotFLine(FU, self.Axes)
            PlotF.AddLabel(Label = self.Labels[i], Connector = Connector, 
                           Limit = Limit, **kwargs)

        self._SetLIM() 
            
        return self.Axes  
    
class PlotLPoint(PlotLUtils):
    '''绘制多边形图层'''
    def __init__(self, GMALayer, Axes = None, Boundary = None, FID = None, **kwargs):
        
        PlotLUtils.__init__(self, GMALayer, Axes, Boundary, FID, **kwargs)
    
    def Plot(self, Color = None, Size = None, Marker = None, Labels = None,
             FieldName = None, Connector = '',**kwargs):
        '''绘制点'''
        self.POptions = [GetPointOptions(i, Color, Size, Marker)
                         for i in range(len(self.DrawFeatureInfo))]
     
        for i, (FID, FU) in enumerate(self.DrawFeatureInfo):
            
            EC, LS, LW = self.POptions[i]

            PlotF = PlotFPoint(FU, self.Axes)
            
            ART = PlotF.Plot(Color = EC, Size = LS, Marker = LW, ADBoundary = False, **kwargs)
            
            self.Artist.append(ART)
        
        self.Labels = self._GetLabelList(Labels, FieldName, Connector)
        
        self._SetLIM() 
        
        return self.Axes   

    def AddLabel(self, FieldName, Connector = '', **kwargs):
        '''标注图层'''
        self.Labels = self.GetLabelFromField(FieldName, Connector)

        for i, (FID, FU) in enumerate(self.DrawFeatureInfo):
            
            PlotF = PlotFPoint(FU, self.Axes)
            PlotF.AddLabel(Label = self.Labels[i], Connector = Connector, 
                           **kwargs)

        self._SetLIM() 
            
        return self.Axes  
    
    
    
    