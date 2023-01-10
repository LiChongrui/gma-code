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
        self.LONLines = LONLines.Intersection(self.WorldFeature).Reproject(self.ProjWKT)
        self.LATLines = LATLines.Intersection(self.WorldFeature).Reproject(self.ProjWKT)

        return self.LONLines, self.LATLines
    
    
    def _GetTickLOCP(self, TickLength, LabelTickPad):
        '''获取刻度位置点'''
        LONPoints = self.LONLines.Points
        LATPoints = self.LATLines.Points

        def _GetP(Points):
            '''获取端点'''
            ST, EN = [], []
            for p in Points:
                if len(p) > 2:
                    ST.append(p[:2])
                    EN.append(p[-2:][::-1])
            return ST, EN
        
        def GetTicksAndLLOC(Points, Length, TickPad):
            '''获取刻度和标注点'''
            P0 = Points[0]
            P_1 = Points[1]

            # 按照两点计算延长点
            A, B = P0[0] - P_1[0], P0[1] - P_1[1]
            C = (A ** 2 + B ** 2) ** 0.5

            ## 刻度点
            P1 = [Length * (A / C) + P0[0], Length * (B / C) + P0[1]]
            P2 = [TickPad * (A / C) + P1[0], TickPad * (B / C) + P1[1]]
            
            # 角度
            Angle = np.rad2deg(np.arcsin(abs(B) / C))

            if A < 0:
                if B >= 0: # 第四象限
                    Angle = 180 - Angle
                else: # 第三象限
                    Angle = Angle + 180
            else:
                if B <= 0: # 第二象限
                    Angle = 360 - Angle
                else: # 第一象限
                    pass               

            return [*P0, *P1, *P2, Angle]  
    
        Bottom, Top = _GetP(LONPoints)
        Left, Right = _GetP(LATPoints)
        
        Columns = ['Location', 'LON0', 'LAT0', 'LON1', 'LAT1', 'LON2', 'LAT2', 'Angle']
        TickLOCP = pd.DataFrame(columns = Columns)
        i = 0
        for p in Left:
            TickLOCP.loc[i, Columns] = ['Left'] + GetTicksAndLLOC(p, TickLength, LabelTickPad)
            i += 1
        for p in Right:
            TickLOCP.loc[i, Columns] = ['Right'] + GetTicksAndLLOC(p, TickLength, LabelTickPad)
            i += 1
        for p in Bottom:
            TickLOCP.loc[i, Columns] = ['Bottom'] + GetTicksAndLLOC(p, TickLength, LabelTickPad)
            i += 1
        for p in Top:
            TickLOCP.loc[i, Columns] = ['Top'] + GetTicksAndLLOC(p, TickLength, LabelTickPad)
            i += 1
        
        return TickLOCP
    
            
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

        LONLines, LATLines = self._CreateGridLines(LONRange, LATRange)
        
        if ShowLON is True:
            XGrid = PlotFLine(self.LONLines, self.Axes)
            XGrid.Plot(LineColor, LineStyle, LineWidth, Zorder = 100)  
            
        if ShowLAT is True:
            YGrid = PlotFLine(self.LATLines, self.Axes)
            YGrid.Plot(LineColor, LineStyle, LineWidth, Zorder = 100)
            
        self.Axes.autoscale()
        
        return [XGrid, YGrid]
    
    def SetFrame(self, ShowFrame = True, ShowLeft = True, ShowBottom = True, ShowRight = True, ShowTop = True, 
                 FrameColor = 'black', FrameWidth = 0.3, TickColor = 'black', TickLength = 0.01, TickWidth = 0.3,
                 LabelTickPad = 0.005,Precision = 2, Format = 'N',Uint = 'D', UseWESN = True,
                 LabelFont = None, LabelFontSize = 7, LabelFontPROP = {}, LabelColor = 'black'):
        
        '''设置地图框'''
        if self.LONLines is None:
            return 
        if self.LATLines is None:
            return
        
        MapBoundary = self.FrameFeature.Boundary
        TickLength = (MapBoundary[2] - MapBoundary[0]) * TickLength
        LabelTickPad = (MapBoundary[2] - MapBoundary[0]) * LabelTickPad

        # 生成 刻度和标签位置
        TickLOCP = self._GetTickLOCP(TickLength, LabelTickPad)
        
        # 预处理1：格式化标注
        
        ### 将刻度点坐标转到 WGS 84 用于标注
        TLabel = Miscellaneous(TickLOCP.loc[:,['LON0', 'LAT0']], self.ProjWKT).TRANCoordinate('WGS84')
        ### 记录一下经度网和纬度网的标注值
        TLATLOC = TickLOCP['Location'].isin(['Left', 'Right'])
        TickLOCP.loc[TLATLOC, 'Label'] = TLabel[TLATLOC][:,1].round(Precision)
        TLONLOC = TickLOCP['Location'].isin(['Bottom', 'Top'])
        TickLOCP.loc[TLONLOC, 'Label'] = TLabel[TLONLOC][:,0].round(Precision)
        
        
        def _CALHV(Angle):
            if (135 >= Angle >= 45):
                Horizontal = 'center'
                Vertical = 'bottom'
            elif (225 > Angle > 135):
                Horizontal = 'right'
                Vertical = 'center'   
            elif (315 >= Angle >= 225):
                Horizontal = 'center'
                Vertical = 'top'
            else:
                Horizontal = 'left'
                Vertical = 'center'  
            return [Horizontal, Vertical]        
        
        # 预处理2：确定文本标注方向
        HAVE = TickLOCP['Angle'].apply(_CALHV)
        TickLOCP[['Horizontal','Vertical']] = HAVE.to_list()

        # 处理重复
        # TickLOCP = TickLOCP.drop_duplicates(['Location', 'Label'])
        
        # 根据格式配置，调整标注到新格式
        for i, D in TickLOCP.iterrows():
            # 添加刻度
            self.Axes.plot([D['LON0'],D['LON1']], [D['LAT0'],D['LAT1']], lw = TickWidth, c = TickColor)
               
            # 添加文本
            self.Axes.text(D['LON2'],D['LAT2'], D['Label'],
                          fontsize = 5,
                          ha = D['Horizontal'], va = D['Vertical'])

        Frame = PlotFLine(self.FrameFeature.Reproject(self.ProjWKT), self.Axes)
        Frame.Plot(LineColor = FrameColor, LineWidth = FrameWidth, Zorder = 100)  
        
        self.Axes.autoscale()
        
        return Frame, TickLOCP
    
    
    
