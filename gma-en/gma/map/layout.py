# -*- coding: utf-8 -*-
from .layer import *

class Utils:
    
    def __init__(self, Axes = None, BaseMapProj = 'WGS84', Extent = None, **kwargs):
        '''初始化子图'''
        self.Axes = INITAxes(Axes, **kwargs)
        self.PlotX = []
        self.LLefts, self.LBottoms, self.LRights, self.LTops = [], [], [], []
        
        # 绘图坐标系
        if isinstance(BaseMapProj, SpatRef):
            self.BaseMapProj = BaseMapProj
        else: 
            self.BaseMapProj = SpatRef(BaseMapProj)
        self.ProjWKT = self.BaseMapProj.Proj
        
        # 为边界参数指定的坐标系
        if Extent is not None:
            self.FrameFeature, self.WorldFeature = CreateFrameExtent(Extent = Extent,
                                                                     TargetProj = self.BaseMapProj)
        else:
            self.WorldFeature = self.BaseMapProj.GetUseFeatureInWGS84()
            self.FrameFeature = self.BaseMapProj.GetUseFeature()
            
        self.LONLines = None
        self.LATLines = None
            
            
        self.PLengendID = []

    def _GetNonDuplicateAL(self):
        '''获取非重复图例项'''
        if self.PLengendID == []:
            return [[[], [], []]] * 3
        
        Items = pd.DataFrame(columns = ['GType', 'Artist', 'Labels', 'POptions'])
        for ID in self.PLengendID:
            PlotL = self.PlotX[ID]

            TempD = pd.DataFrame()
            
            TempD['Artist'] = PlotL.Artist
            TempD['Labels'] = PlotL.Labels
            TempD['POptions'] = [str(P) for P in PlotL.POptions]
            TempD['GType'] = PlotL.GeomType

            Items = Items.append(TempD)
        
        NonDupItems = Items.drop_duplicates(['GType', 'POptions'])

        Artists = NonDupItems['Artist'].to_list()
        Labels = NonDupItems['Labels'].to_list()
                
        return Artists, Labels
    
    def _GetLegendAL(self, ALabels):
        '''获取图例项，并用 ALabels 更新原有的 Labels !'''
        Artists, Labels = self._GetNonDuplicateAL()
        
        if Artists == [] or ALabels is None:
            pass
        else:
            NUM = len(Artists)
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
 
        return Artists, Labels
    
    
    def _CreateGridLines(self, LONRange = (-180, 180, 15), LATRange = (-90, 90, 15)):
        '''生成经纬网网格。'''
        
        LONLines, LATLines = CreateGridFLines(LONRange, LATRange)

        ## 调整网格范围
        LONLines = LONLines.Intersection(self.WorldFeature).Reproject(self.ProjWKT)
        LATLines = LATLines.Intersection(self.WorldFeature).Reproject(self.ProjWKT)

        return LONLines, LATLines
    
    
    def _GetEndPoint(self, TickLength):
        '''获取端点'''
        LONPoints = self.LONLines.Points
        LATPoints = self.LATLines.Points

        def _GetP(Points):
            '''获取四个方向的端点'''
            ST, EN = [], []
            for p in Points:
                if len(p) > 2:
                    ST.append(p[:2])
                    EN.append(p[-2:][::-1])
            return ST, EN
        
        def GetTicksAndLLOC(Points, Length):
            '''获取刻度和标注点'''
            P0 = Points[0]
            P_1 = Points[1]

            # 按照两点计算延长点
            A, B = P0[0] - P_1[0], P0[1] - P_1[1]
            C = (A ** 2 + B ** 2) ** 0.5

            ## 刻度点
            P1 = [Length * (A / C) + P0[0], Length * (B / C) + P0[1]]
            ## 标注点
            P2 = [Length * (A / C) * 0.05 + P1[0], Length * (B / C) * 0.05 + P1[1]]

            return P0, P1, P2            
    
        Bottom, Top = _GetP(LONPoints)
        Left, Right = _GetP(LATPoints)

        # 计算 延长点、标注点坐标'''
        Left3P = np.array([GetTicksAndLLOC(p, TickLength) for p in Left])
        Right3P = np.array([GetTicksAndLLOC(p, TickLength) for p in Right])
        Bottom3P = np.array([GetTicksAndLLOC(p, TickLength) for p in Bottom])
        Top3P = np.array([GetTicksAndLLOC(p, TickLength) for p in Top])
        
        return Left3P, Right3P, Bottom3P, Top3P
    
            
class MapFrame(Utils):
    
    def __init__(self, Axes = None, BaseMapProj = 'WGS84', Extent = None, **kwargs):
        '''初始化子图'''
        super().__init__(Axes, BaseMapProj, Extent, **kwargs)
        
    def AddLayer(self, GMALayer, FID = None, FaceColor = '#BED2FF', 
                 EdgeColor = '#B2B2B2', Hatch = None, LineStyle = None, LineWidth = 0.5,
                 PointSize = None, PointMarker = None, Labels = None, FieldName = None, 
                 Connector = '', **kwargs):
       
        '''添加一个图层'''
        if isinstance(GMALayer, Layer):
            pass
        else:
            raise TypeError('Please enter the gma layer.') 
            
        LType = GMALayer.GeomType.lower()

        if 'polygon' in LType:
            PlotL = PlotLPolygon(GMALayer, self.Axes, FID, self.BaseMapProj,
                                 ExtentFeature = self.WorldFeature)
            PlotL.Plot(FaceColor, EdgeColor, Hatch, LineStyle, 
                       LineWidth, Labels, FieldName, Connector)
            
        elif 'line' in LType:
            
            PlotL = PlotLLine(GMALayer, self.Axes, FID, self.BaseMapProj, 
                              ExtentFeature = self.WorldFeature)
            PlotL.Plot(EdgeColor, LineStyle, LineWidth, Labels, FieldName, 
                       Connector)
        else:
            PlotL = PlotLPoint(GMALayer, self.Axes, FID, self.BaseMapProj, 
                               ExtentFeature = self.WorldFeature)
            PlotL.Plot(FaceColor, PointSize, PointMarker, Labels, FieldName, Connector)
            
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
                  MarkerFirst = True, NColumns = 1, PlotID = None):
        '''添加图例'''
        if PlotID is None:
            self.PLengendID = list(range(len(self.PlotX)))
        elif isinstance(PlotID, Iterable):
            self.PLengendID = list(set(range(len(self.PlotX))) & set(PlotID))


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
              
        self.Axes.add_artist(Legend)
        
        return Legend
    
    def AddGridLines(self, LONRange = (-180, 180, 15), LATRange = (-90, 90, 15), ShowLON = True,
                     ShowLAT = True, LineColor = 'gray', LineStyle = (0, (6, 6)), LineWidth = 0.3):
        '''添加经纬网''' 

        self.LONLines, self.LATLines = self._CreateGridLines(LONRange, LATRange)
        
        if ShowLON is True:
            XGrid = PlotFLine(self.LONLines, self.Axes)
            XGrid.Plot(LineColor, LineStyle, LineWidth, Zorder = 100)  
            
        if ShowLAT is True:
            YGrid = PlotFLine(self.LATLines, self.Axes)
            YGrid.Plot(LineColor, LineStyle, LineWidth, Zorder = 100)

        return [self.LONLines, self.LATLines]
    
    def SetFrame(self, ShowFrame = True, ShowLeft = True, ShowBottom = True, ShowRight = True, ShowTop = True, 
                 FrameColor = 'black', FrameWidth = 0.3,
                 TickColor = 'black', TickLength = 0.01, TickWidth = 0.3, 
                 LabelFont = None, LabelFontSize = 7, LabelFontPROP = {}, LabelColor = 'black'):
        
        '''设置地图框'''
        if self.LONLines is None:
            return 
        if self.LATLines is None:
            return
        
        MapBoundary = self.FrameFeature.Boundary
        TickLength = (MapBoundary[2] - MapBoundary[0]) * TickLength

        # 生成 刻度集和标签位置集
        Left3P, Right3P, Bottom3P, Top3P = self._GetEndPoint(TickLength)
        
        # 生成刻度线
        TickFUN = partial(clt.LineCollection, edgecolor = TickColor, 
                          linewidth = TickWidth, zorder = 100)
        
        LeftTicks = TickFUN(Left3P[:,:2])  
        RightTicks = TickFUN(Right3P[:,:2]) 
        BottomTicks = TickFUN(Bottom3P[:,:2]) 
        TopTicks = TickFUN(Top3P[:,:2]) 
        
        self.Axes.add_collection(LeftTicks)
        self.Axes.add_collection(RightTicks)
        self.Axes.add_collection(BottomTicks)
        self.Axes.add_collection(TopTicks)
        
        # 生成位置和对应的标签
        TranFUN = partial(Miscellaneous, Projection=self.ProjWKT)
        LeftLabelsInfo = np.atleast_2d(TranFUN(Left3P[:,0]).TRANCoordinate('WGS84')).round(2)
        RightLabelsInfo = np.atleast_2d(TranFUN(Right3P[:,0]).TRANCoordinate('WGS84')).round(2)
        BottomLabelsInfo = np.atleast_2d(TranFUN(Bottom3P[:,0]).TRANCoordinate('WGS84')).round(2)
        TopLabelsInfo = np.atleast_2d(TranFUN(Top3P[:,0]).TRANCoordinate('WGS84')).round(2)
        
        # 添加标签
        for i in range(len(Left3P)):
            self.Axes.text(*Left3P[i,2], LeftLabelsInfo[i, 1], ha = 'right', va = 'center', fontsize = 5,
                            color = LabelColor, zorder = 100)
        for i in range(len(Right3P)):
            self.Axes.text(*Right3P[i,2], RightLabelsInfo[i, 1], ha = 'left', va = 'center', fontsize = 5,
                            color = LabelColor, zorder = 100)
        for i in range(len(Bottom3P)):
            self.Axes.text(*Bottom3P[i,2], BottomLabelsInfo[i, 0], ha = 'center', va = 'top', fontsize = 5,
                           color = LabelColor, zorder = 100)
        for i in range(len(Top3P)):
            self.Axes.text(*Top3P[i,2], TopLabelsInfo[i, 0], ha = 'center', va = 'bottom', fontsize = 5,
                            color = LabelColor, zorder = 100)
  

        Frame = PlotFLine(self.FrameFeature.Reproject(self.ProjWKT), self.Axes)
        Frame.Plot(LineColor = FrameColor, LineWidth = FrameWidth, Zorder = 100)  
        
        self.Axes.autoscale()
        
        return Frame
    
    
    
