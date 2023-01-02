# -*- coding: utf-8 -*-
from .plotlayer import *

class Utils:
    
    def __init__(self, Axes = None, BaseMapProj = None, **kwargs):
        '''初始化子图'''
        self.Axes = INITAxes(Axes, **kwargs)
        self.PlotX = []
        self.LLefts, self.LBottoms, self.LRights, self.LTops = [], [], [], []
        # 绘图坐标系
        self.BaseMapProj = BaseMapProj
        
    def _GetArtistLabelsPOptions(self):
        '''获取全部图例绘制项'''
        if self.PlotX == []:
            return [[], [], []] * 3

        ArtistPolygon, LabelsPolygon, POptionsPolygon = [], [], []
        ArtistLine, LabelsLine, POptionsLine = [], [], []
        ArtistPoint, LabelsPoint, POptionsPoint = [], [], []

        for SubLayer in self.PlotX:
            ART = SubLayer.Artist
            if ART == []:
                continue
            else:
                GType = SubLayer.GMALayer.GeomType.lower()
                if 'polygon' in GType:
                    ArtistPolygon = ArtistPolygon + ART
                    LabelsPolygon = LabelsPolygon + SubLayer.Labels
                    POptionsPolygon = POptionsPolygon + SubLayer.POptions
                elif 'line' in GType:
                    ArtistLine = ArtistLine + ART
                    LabelsLine = LabelsLine + SubLayer.Labels
                    POptionsLine =POptionsLine + SubLayer.POptions  
                else:
                    ArtistPoint = ArtistPoint + ART
                    LabelsPoint = LabelsPoint + SubLayer.Labels
                    POptionsPoint = POptionsPoint + SubLayer.POptions  
                    
        Artists = [ArtistPolygon, ArtistLine, ArtistPoint]
        Labels = [LabelsPolygon, LabelsLine, LabelsPoint]
        POptions = [POptionsPolygon, POptionsLine, POptionsPoint]
                
        return Artists, Labels, POptions
    
    def _GetNonDuplicateAL(self):
        '''获取不重复的图例标注图例绘制项'''
        Artists, Labels, POptions = self._GetArtistLabelsPOptions()
        
        if Artists == [[], [], []]:
            return [], []
        else:
            ARTs, LLBs = [], []
            for i in range(len(Artists)):
                ART = Artists[i]
                LAB = Labels[i]
                POP = POptions[i]
           
                POP = [str(P) for P in POP]
                _, IDX, Inverse = np.unique(POP, return_index = True, return_inverse = True)
                
                ARTs = ARTs + [ART[i] for i in IDX]
                
                for i in range(len(IDX)):
                    LL = [LAB[i] for i, Bool in enumerate(Inverse == i)
                          if Bool if LAB[i] != '']
                    LL = sorted(set(LL),key = LL.index)
                    
                    if len(LL) > 2:
                        LL = LL[:2] + ['...']

                    LLBs.append('/'.join(LL))            
                
        return ARTs, LLBs
    
    def _GetLegendAL(self, ALabels):
        '''获取图例标注图例绘制项'''
        Artist, Labels = self._GetNonDuplicateAL()
        
        if Artist == [] or ALabels is None:
            pass
        else:
            NUM = len(Artist)
            if isinstance(ALabels, str):
                Labels = [ALabels] * NUM
            elif isinstance(ALabels, Iterable):
                ALabels = list(ALabels)
                if len(ALabels) < NUM:
                    Labels = ALabels + [''] * (NUM - len(ALabels))
                else:
                    Labels = ALabels[:NUM]  
            else:
                Labels = [str(ALabels)] * NUM
 
        return Artist, Labels


class Plots(Utils):
    
    def __init__(self, Axes = None, **kwargs):
        '''初始化子图'''
        super().__init__(Axes, **kwargs)
        
    def AddLayer(self, GMALayer, Boundary = None, FID = None, FaceColor = '#BED2FF', 
                 EdgeColor = '#B2B2B2', Hatch = None, LineStyle = None, LineWidth = 0.5,
                 Size = None, Marker = None, Labels = None, FieldName = None, 
                 Connector = '', **kwargs):
       
        '''添加一个图层'''
        if isinstance(GMALayer, Layer):
            pass
        elif isinstance(GMALayer, ogr.Layer):
            GMALayer = Layer(GMALayer)
        else:
            raise TypeError('Please enter the gma layer.') 
            
        LType = GMALayer.GeomType.lower()

        if 'polygon' in LType:
            PlotL = PlotLPolygon(GMALayer, self.Axes, Boundary, FID, self.BaseMapProj)
            PlotL.Plot(FaceColor, EdgeColor, Hatch, LineStyle, 
                       LineWidth, Labels, FieldName, Connector, **kwargs)
            
        elif 'line' in LType:
            
            PlotL = PlotLLine(GMALayer, self.Axes, Boundary, FID, self.BaseMapProj)
            PlotL.Plot(EdgeColor, LineStyle, LineWidth, Labels, FieldName, 
                       Connector, **kwargs)
        else:
            PlotL = PlotLPoint(GMALayer, self.Axes, Boundary, FID, self.BaseMapProj)
            PlotL.Plot(FaceColor, Size, Marker, Labels, FieldName, Connector, **kwargs)
            
        if len(self.PlotX) == 0:
            
            if PlotL.AxisProj is not None: 
                self.BaseMapProj = PlotL.AxisProj
            elif PlotL.BaseMapProj is not None:
                self.BaseMapProj = PlotL.BaseMapProj
            else:
                self.BaseMapProj = PlotL.LayerProj

        self.PlotX.append(PlotL)
        
        self.LLefts.append(PlotL.Left)
        self.LBottoms.append(PlotL.Bottom)
        self.LRights.append(PlotL.Right)
        self.LTops.append(PlotL.Top)
        
        SetExtent(self.Axes)  

        return PlotL
     
    def AddLegend(self, LegendName = 'Lenged', LOC = 'best', Labels = None, 
                  LabelFont = None, LabelFontSize = 7, LabelFontPROP = {},
                  LabelColor = 'black', 
                  TitleFont = None, TitleFontSize = 9, TitleFontPROP = {},
                  TitleColor = 'black', TitleLignment = 'center', TitleSEQ = 7, 
                  VerticalInterval = None, HorizontalInterval = None,
                  HandleLength = 3, HandleHeight = 2, HandleTextPad = 0.8,
                  MarkerFirst = True,
                  NColumns = 1):
        '''添加图例'''
        LGP, TGP = GetLegendProperties(LabelFont, LabelFontSize, LabelFontPROP,
                                       LabelColor, TitleFont, TitleFontSize, 
                                       TitleFontPROP, TitleColor, TitleLignment, TitleSEQ,
                                       VerticalInterval, HorizontalInterval,
                                       HandleLength, HandleHeight, HandleTextPad,
                                       MarkerFirst, NColumns)        
        
        TFP, TitleColor, TitleLignment, TitleSEQ = TGP
        
        Artist, Labels = self._GetLegendAL(Labels)
        
        Legend = self.Axes.legend(Artist, Labels, 
                                  loc = GetLOC(LOC),
                                  title = LegendName,
                                  frameon = False,
                                  **LGP)

        Legend.get_title().set(fontproperties = TFP, color = TitleColor)
        Legend._legend_box.align = TitleLignment
        Legend._legend_box.sep = TitleSEQ
              
        return Legend
    
    def AddGridLines(self, XRange = (-180, 180, 15), YRange = (-90, 90, 15), 
                     LineColor = 'gray', LineStyle = (0, (6, 6)), LineWidth = 0.5):
        '''添加经纬网''' 
        # 生成网格点
        RUS = 1000
        
        XLine = np.linspace([-179.99, 0], [179.99, 0], RUS)
        YLine = np.linspace([0, -89], [0, 89], RUS)
        
        XLOC = np.arange(XRange[0], (XRange[1] + (XRange[1] -  XRange[0]) % XRange[2]), XRange[2])
        YLOC = np.arange(YRange[0], (YRange[1] + (YRange[1] -  YRange[0]) % YRange[2]), YRange[2])
        
        XPoints = []
        for x in XLOC:
            YL = YLine.copy()
            YL[:, 0] = x
            XPoints.append(YL)
            
        YPoints = []
        for y in YLOC:
            XL = XLine.copy()
            XL[:, 1] = y
            YPoints.append(XL)
        
        FeatureDefn = ogr.FeatureDefn()
        FeatureDefn.SetGeomType(ogr.wkbMultiLineString)
    
        def PlotGridLines(GridPoints):
            Lines = ogr.Feature(FeatureDefn)
            ML = ogr.Geometry(ogr.wkbMultiLineString)
            for Points in GridPoints:
                GEOM = CreateLine(Points)
                ML.AddGeometry(GEOM) 
                
            Lines.SetGeometry(ML)
            GridF = Feature(Lines)
            GridF.Projection = 'WGS84'
            GridF = GridF.Reproject(self.BaseMapProj)

            # 绘制 XY 网格
            GP = PlotFLine(GridF, self.Axes)
            GP.Plot(LineColor, LineStyle, LineWidth)            
            
            return GP
        
        XLines = PlotGridLines(XPoints)
        YLines = PlotGridLines(YPoints)
        
        self.Axes.set_xlim(self.LLefts[0], self.LRights[0])
        self.Axes.set_ylim(self.LBottoms[0], self.LTops[0])
        
        self.Axes.set_axis_off() 
        
        return [XLines, YLines]