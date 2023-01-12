# -*- coding: utf-8 -*-
from .layer import *
from .adjust import *
from .appearance import *

class Utils:
    
    def __init__(self, Axes = None, BaseMapProj = 'WGS84', Extent = None, **kwargs):
        '''初始化子图'''
        self.Axes = INITAxes(Axes, **kwargs)
        self.PlotX = []
        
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
        
        LONLines, LATLines = CreateGridFLines(LONRange, LATRange, TargetProj = self.BaseMapProj)

        ## 调整网格范围
        self.LONLines = LONLines.Intersection(self.FrameFeature)
        self.LATLines = LATLines.Intersection(self.FrameFeature)

        return self.LONLines, self.LATLines
    
    
    def _GetTickLOCP(self, TickLength, LabelTickPad):
        '''获取刻度位置点'''
        if self.LONLines is None:
            LONPoints = []
        else:
            LONPoints = self.LONLines.Points
            if self.LONLines.GeometryCount == 0:
                LONPoints = [LONPoints]
            
        if self.LATLines is None:
            LATPoints = []
        else:
            LATPoints = self.LATLines.Points
            if self.LATLines.GeometryCount == 0:
                LATPoints = [LATPoints] 
    
        Bottom, Top = GetSTENPoints(LONPoints)
        Left, Right = GetSTENPoints(LATPoints)
        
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
        
    def AddLayer(self, GMALayer, FID = None, FaceColor = '#BED2FF', EdgeColor = '#B2B2B2',
                 Hatch = None, LineStyle = None, LineWidth = 0.5, LineColor = '#B2B2B2',
                 PointColor = '#BED2FF', PointSize = None, PointMarker = None, Labels = None,
                 FieldName = None, Connector = '', Zorder = None, **kwargs):
       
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
                       LineWidth, Labels, FieldName, Connector, Zorder)
            
        elif 'line' in LType:
            
            PlotL = PlotLLine(GMALayer, self.Axes, FID, self.BaseMapProj, 
                              ExtentFeature = self.WorldFeature)
            PlotL.Plot(LineColor, LineStyle, LineWidth, Labels, FieldName, 
                       Connector, Zorder)
        else:
            PlotL = PlotLPoint(GMALayer, self.Axes, FID, self.BaseMapProj, 
                               ExtentFeature = self.WorldFeature)
            PlotL.Plot(PointColor, PointSize, PointMarker, Labels, FieldName, Connector, Zorder)
            
        self.PlotX.append(PlotL)
        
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
        
        if ShowLON is True and LONLines is not None:
            XGrid = PlotFLine(self.LONLines, self.Axes)
            XGrid.Plot(LineColor, LineStyle, LineWidth, Zorder = 100)  
            
        if ShowLAT is True and LATLines is not None:
            YGrid = PlotFLine(self.LATLines, self.Axes)
            YGrid.Plot(LineColor, LineStyle, LineWidth, Zorder = 100)
            
        self.Axes.autoscale()
        
        return [LONLines, LATLines]
    
    def SetBackground(self, Color = '#BEE8FF'):
        '''Set background color.'''
        
        PlotL = PlotFPolygon(self.FrameFeature, self.Axes)
        PlotL.Plot(Color, None, None, None, 0, Zorder = -10)   
        
        return PlotL
    
    def SetFrame(self, FrameColor = 'black', FrameWidth = 0.6, ShowFrame = True, ShowLeft = True, ShowBottom = True,
                 ShowRight = True, ShowTop = True, TickColor = 'black', TickLength = 0.01, TickWidth = 0.4,
                 LabelTickPad = 0.005, Precision = 0, Uint = 'D', UseWESN = True, LabelFont = None,
                 LabelFontSize = 5, LabelFontPROP = {}, LabelColor = 'black'):
        
        '''设置地图框'''
        
        # 初始化参数
        FrameColor, _, FrameWidth = GetLinePROP(FrameColor, None, FrameWidth)
        TickColor, _, TickWidth = GetLinePROP(TickColor, None, TickWidth)

        TickLength = ValueType(TickLength, 'prnumber')
        LabelTickPad = ValueType(LabelTickPad, 'prnumber')
        Precision = ValueType(Precision, 'uint')
        
        FontPROP = GetFontPROP(LabelFont, LabelFontSize, LabelFontPROP)
        LabelColor = GetColor(LabelColor)

        
        # 步骤一：添加地图框
        Frame = PlotFLine(self.FrameFeature.Reproject(self.ProjWKT), self.Axes)
        Frame.Plot(LineColor = FrameColor, LineWidth = FrameWidth, Zorder = 100)
        
        MapBoundary = self.FrameFeature.Boundary
        TickLength = (MapBoundary[2] - MapBoundary[0]) * TickLength
        LabelTickPad = (MapBoundary[2] - MapBoundary[0]) * LabelTickPad

        # 生成 刻度和标签位置
        TickLOCP = self._GetTickLOCP(TickLength, LabelTickPad)
        
        # 步骤二：添加刻度和标注
        ## 0 配置可见性
        Visible = []
        if ShowLeft:
            Visible.append('Left')
        if ShowBottom:
            Visible.append('Bottom')
        if ShowRight:
            Visible.append('Right')
        if ShowTop:
            Visible.append('Top')
        
        TickLOCP = TickLOCP.loc[TickLOCP['Location'].isin(Visible)]

        if TickLOCP.empty:
            self.Axes.autoscale()
            return Frame

        ## 1 将刻度点坐标转到 WGS 84 用于标注
        TLabel = Miscellaneous(TickLOCP.loc[:,['LON0', 'LAT0']], self.ProjWKT).TRANCoordinate('WGS84')
        TickLOCP.loc[:, ['LabelLON', 'LabelLAT']] = TLabel

        ## 2 配置度分秒
        TLATLOC = TickLOCP['Location'].isin(['Left', 'Right'])
        TickValuesLAT = TickLOCP.loc[TLATLOC, 'LabelLAT'].values
        TickLOCP.loc[TLATLOC, 'Label'] = [FormatGridLabel(V, Uint, Precision) for V in TickValuesLAT]

        TLONLOC = TickLOCP['Location'].isin(['Bottom', 'Top'])
        TickValuesLON = TickLOCP.loc[TLONLOC, 'LabelLON'].values
        
        TickLOCP.loc[TLONLOC, 'Label'] = [FormatGridLabel(V, Uint, Precision) for V in TickValuesLON]

        ## 3 配置格式
        if UseWESN is True:
            for i, D in TickLOCP.iterrows():
                Label = D['Label']
                if D['Location'] in ['Bottom', 'Top']:
                    if Label[:1] == '-':
                        TickLOCP.loc[i, 'Label'] = Label[1:] + ' W'
                    elif Label[:1] == '+':
                        TickLOCP.loc[i, 'Label'] = Label[1:] + ' E'
                else:
                    if Label[:1] == '-':
                        TickLOCP.loc[i, 'Label'] = Label[1:] + ' S'
                    elif Label[:1] == '+':
                        TickLOCP.loc[i, 'Label'] = Label[1:] + ' N'
        else:
           TickLOCP['Label'] = TickLOCP['Label'].apply(lambda x: x[1:] if '+' == x[:1] else x)
        
        # 4 确定文本标注方向
        HAVE = TickLOCP['Angle'].apply(HorVerAdjust)
        TickLOCP[['Horizontal','Vertical']] = HAVE.to_list()
        
        # 根据格式配置，调整标注到新格式
        for i, D in TickLOCP.iterrows():
            # 添加刻度
            self.Axes.plot([D['LON0'],D['LON1']], [D['LAT0'],D['LAT1']], lw = TickWidth, c = TickColor)
               
            # 添加文本
            self.Axes.text(D['LON2'],D['LAT2'], D['Label'],
                           font = FontPROP,
                           color = LabelColor, 
                           ha = D['Horizontal'], va = D['Vertical'])

        self.Axes.autoscale()
        
        return TickLOCP
    
    def AddCompass(self, LOC = (0.85, 0.85), Width = 0.05, Font = None, FontSize = None, FontPROP = {}, Color = 'black'):
        '''添加指北针'''
        if isinstance(LOC, str):
            LOC = (0.85, 0.85)
        elif isinstance(LOC, Iterable) is False:
            LOC = (0.85, 0.85) 

        LOC = GetLOC(LOC)
        
        Width = ValueType(Width, 'prnumber')
        
        if FontSize is None:
            FontSize = Width * 150
            
        Left, Bottom, Right, Top = self.FrameFeature.Boundary
        WID = (Right - Left)
        HEI = (Top - Bottom)
        
        Center = (Left + WID * LOC[0], Bottom + HEI * LOC[1])
        Width = Width * WID

        Style = CreateCompass(Center, Width, Font, FontSize, FontPROP, Color)
        
        Polygon, Text = Style.GMACompass1()
        
        self.Axes.add_patch(Polygon)
        self.Axes.add_artist(Text)
        
        return Polygon, Text
        
        
    
