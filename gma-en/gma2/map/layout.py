# -*- coding: utf-8 -*-
from .layer import *
from .dataset import *
from .adjust import *
from .appearance import *
from .tools import *

class Utils:
    
    def __init__(self, Axes = None, BaseMapProj = 'WGS84', Extent = None, **kwargs):
        '''初始化子图'''

        # 绘图坐标系
        if isinstance(BaseMapProj, SpatRef):
            self.BaseMapProj = BaseMapProj
        else: 
            self.BaseMapProj = SpatRef(BaseMapProj)
        self.ProjWKT = self.BaseMapProj.Proj
        
        self.Axes = INITAxes(Axes, **kwargs)
        
        # 为边界参数指定的坐标系
        if Extent is not None:
            self.FrameFeature, self.WorldFeature = CreateFrameExtent(Extent = Extent,
                                                                     TargetProj = self.BaseMapProj)
        else:
            self.WorldFeature = self.BaseMapProj.GetUseFeatureInWGS84()
            self.FrameFeature = self.BaseMapProj.GetUseFeature()
            
        self.LONLines = None
        self.LATLines = None

        self.PlotX = []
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

            Items = pd.concat([Items, TempD])
        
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
        try:
            self.LONLines = LONLines.Intersection(self.FrameFeature)
            self.LATLines = LATLines.Intersection(self.FrameFeature)
        except:
            self.LONLines = LONLines # LONLines.Intersection(self.FrameFeature)
            self.LATLines = LATLines # LATLines.Intersection(self.FrameFeature)            

        return self.LONLines, self.LATLines
    
    
    def _GetTickLOCP(self, TickLength, LabelTickPad):
        '''获取刻度位置点'''
        if self.LONLines is None:
            LONPoints = []
        else:
            LONPoints = self.LONLines.GeomPoints
            if self.LONLines.GeometryCount == 0:
                LONPoints = [LONPoints]
            
        if self.LATLines is None:
            LATPoints = []
        else:
            LATPoints = self.LATLines.GeomPoints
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
    '''Like ArcGIS, create a layout to draw a map.'''
    
    def __init__(self, Axes = None, BaseMapProj = 'WGS84', Extent = None, **kwargs):
        '''
        Initialize a map frame for plotting a map!

        **Optional
        ----------
        Axes = None or matplotlib.~.AxesSubplot. Default None.
            A matplotlib subplot. If None, a default Axes will be created. 

        BaseMapProj = str, int or SpatRef. Default 'WGS84'.
            Base map coordinate system. All data that added to this frame will be reprojected
            to this coordinate system. Can be EPSG, WKT, Proj4, and other types of coordinate
            characters or SpatRef(gma spatial reference) class.

        Extent = list or None. Default None.
            Plot [left, bottom, right, top] extent(In WGS84). All data that added to this map
            frame will be clipped to this extent. Default(None) is the maximum extent supported
            by the base map coordinate system.

        '''

        super().__init__(Axes, BaseMapProj, Extent, **kwargs)
        
    def AddLayer(self, GMALayer, FID = None, FaceColor = '#BED2FF', EdgeColor = '#B2B2B2',
                 Hatch = None, LineStyle = None, LineWidth = 0.5, LineColor = '#B2B2B2',
                 PointColor = '#BED2FF', PointSize = 0.5, PointMarker = None, Labels = None,
                 FieldName = None, Connector = '', Zorder = None, **kwargs):
       
        '''
        Add a layer to the map frame.

        Parameters
        ----------
        GMALayer: gma.algorithm.core.dataio.Layer.
            A vector layer opened by gma.Open(.GetLayer).

        **Optional
        ----------
        FID = list or None. Default None.
            The feature ID of the vector to plot. Default(None) all feature.
            For more, see gma.~.Layer.

        FaceColor = str, tuplt, list or None. Default '#BED2FF'.
            The polygon fill color. Only for 'Polygon' layers. If None, a random color will
            be generated. If it is a list, assign a different color to each feature. For more,
            see matplotlib.
        
        EdgeColor = str, tuplt, list or None. Default '#B2B2B2'.
            The polygon edge color. Only for 'Polygon' layers. If None, a random color will
            be generated. If it is a list, assign a different color to each feature.
            For more, see matplotlib.

        Hatch = str, list or None. Default None.
            Filling style. May be {'/', '\\', '|', '-', '+', 'x', 'o', 'O', '.', '*'} or a
            combination thereof. Only for 'Polygon' layers. Default(None) no filling style.
            If it is a list, assign a different hatch to each feature. For more, see matplotlib.

        LineStyle = str, list, tuple, or None. Default None.
            Line style. May be {'-', '--', '-.', ':', '', (offset, on-off-seq), ...}.If it is a list,
            assign a different line style to each feature. Default(None) no line style.
            For more, see matplotlib.

        LineWidth = float or list. Default 0.5.
            Line width. In font-size units. If it is a list, assign a different line width to each feature. 
        
        LineColor = str, tuplt, list or None. Default '#B2B2B2'.
            The line color. Only for 'Line' layers. If None, a random color will be generated.If
            it is a list, assign a different color to each feature. For more, see matplotlib.

        PointColor = str, tuplt, list or None. Default '#BED2FF'.
            The point color. Only for 'Point' layers. If None, a random color will be generated.
            If it is a list, assign a different color to each feature. For more, see matplotlib.
        
        PointSize = float or list. Default 0.5.
            The point size. Only for 'Point' layers. If it is a list, assign a different size to each feature.
            Default(None) depends on the matplotlib setting.
            
        PointMarker = str, list or None. Default None.
            The point marker. Only for 'Point' layers. May be {'.', ',', 'o', 'v', '^', '<', '>', '1', '2',
            '3', '4', '8', 's', 'p', 'P', '*', 'h', 'H', '+', 'x', 'X', 'D', 'd', '|', '_', 0, 1, 2, 3, 4,
            5, 6, 7, 8, 9, 10, 11, 'None', ' ', '', '$...$', Path, ...}. Default(None) depends on the matplotlib
            setting.If it is a list, assign a different marker to each feature. For more, see matplotlib.

        Labels = list or None. Default None.
            Manually set the feature labels. The number should be the same as the number of layer features.
            Otherwise, the shortfall will be assigned as null. Default(None) no labels.
        
        FieldName = list, str or None. Default None.
            Layer field used to configure the label. If 'FieldName' is configured, 'Label' will be disabled.
            Default(None) no labels.
        
        Connector = str. Default ''.
            If 'FieldName' configures more than one field, the fields are connected with this symbol.
        
        Zorder = int or None. Default None.
            The layer order. Used to control the order of the layers. Default(None) depends on the
            matplotlib setting.

        Returns
        ----------
        gma.map.layer.PlotLPolygon/PlotLLine/PlotLPoint.


        '''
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
                  TitleColor = 'black', TitleAlignment = 'center', TitleSEQ = 7, 
                  VerticalInterval = None, HorizontalInterval = None,
                  HandleLength = 3, HandleHeight = 2, HandleTextPad = 0.8,
                  MarkerFirst = True, NColumns = 1, PlotID = None):
        '''
        Adds a legend to the layer(s).

        **Optional
        ----------
        LegendName = str. Default 'Lenged'.
            Legend Name.
        
        LOC = int, str or tuple. Default 'best'.
            Legend location. Default best position. For more, see matplotlib.legend.loc.

        Labels = list or None. Default None.
            The label of the legend item. The default (None) uses the layer labels. Otherwise,
            the layer labels are updated with these values.

        LabelFont = str, list or None. Default None.
            The font of the label. If it is a list, assign a different font to each label.
            Default(None) depends on the matplotlib setting.
        
        LabelFontSize = float or list. Default 7.
            The font size of the label. If it is a list, assign a different font size to each label.
            For more, see matplotlib.font_manager.FontProperties.

        LabelFontPROP = dict or list. Default {}.
            The other font properties of the label. If it is a list, assign a different properties to each label.
            For more, see matplotlib.font_manager.FontProperties.

        LabelColor = str, list, tuple or None. Default 'black'.
            The label color. If it is a list, assign a different color to each label. If None,
            a random color will be generated. For more, see matplotlib.
                  
        TitleFont = str or None. Default None.
            The font of the title. Default(None) depends on the matplotlib setting.

        TitleFontSize = float. Default 9.
            The font size of the title. For more, see matplotlib.font_manager.FontProperties.
        
        TitleFontPROP = dict. Default {},
            The other font properties of the label. For more, see matplotlib.font_manager.FontProperties.
        
        TitleColor =  str or tuple. Default 'black',
            The title color. If None, a random color will be generated. For more, see matplotlib.
        
        TitleAlignment = str. Default 'center'.
            The alignment of the legend title and the box of entries. May be 'center', 'left' or 'right'.
            The entries are aligned as a single block, so that markers always lined up.

        TitleSEQ = float. Default 7.
            Distance between legend content and title.
        
        VerticalInterval = float or None. Default None.
            The vertical space between the legend entries, in font-size units. Default(None) depends on
            the matplotlib setting.
            
        HorizontalInterval = float or None. Default None.
            The spacing between columns, in font-size units. Default(None) depends on the matplotlib setting.

        HandleLength = float. Default 3.
            The length of the legend handles, in font-size units.
            
        HandleHeight = float. Default 2.
            The height of the legend handles, in font-size units.
        
        HandleTextPad = float. Default 0.8.
            The pad between the legend handle and text, in font-size units.

        MarkerFirst = bool. Default True.
            If *True*, legend marker is placed to the left of the legend label.
            If *False*, legend marker is placed to the right of the legend label.
            
        NColumns = int. Default 1.
            The number of columns that the legend has.
            
        PlotID = list or None. Default True.
            Sequential list of layers/datasets added in order of precedence. Default(None) adds
            legends to all Layers/Datasets.
            
            Note: Duplicate styles will only keep the first one.

        Returns
        ----------
        matplotlib.Figure.legend.


        '''
        if PlotID is None:
            self.PLengendID = list(range(len(self.PlotX)))
        elif isinstance(PlotID, Iterable):
            self.PLengendID = list(set(range(len(self.PlotX))) & set(PlotID))
        if self.PLengendID == []:
            return None
        LGP, TGP = GetLegendProperties(LabelFont, LabelFontSize, LabelFontPROP,
                                       LabelColor, TitleFont, TitleFontSize, 
                                       TitleFontPROP, TitleColor, TitleAlignment, TitleSEQ,
                                       VerticalInterval, HorizontalInterval,
                                       HandleLength, HandleHeight, HandleTextPad,
                                       MarkerFirst, NColumns)        
        
        TFP, TitleColor, TitleLignment, TitleSEQ = TGP
        
        Artist, Labels = self._GetLegendAL(Labels)

        Legend = plt.legend(Artist, Labels,
                            loc = GetLOC(LOC),
                            title = LegendName,
                            frameon = False,
                            **LGP)
        

        Legend.get_title().set(fontproperties = TFP, color = TitleColor)
        Legend._legend_box.align = TitleAlignment
        Legend._legend_box.sep = TitleSEQ

        # Legend.set_in_layout(True)
              
        self.Axes.add_artist(Legend)
        self.Axes.set_in_layout(Legend)
        # SetExtent(self.Axes)

        # plt.tight_layout()
        
        return Legend
    
    def AddGridLines(self, LONRange = (-180, 180, 15), LATRange = (-90, 90, 15), ShowLON = True,
                     ShowLAT = True, LineColor = 'gray', LineStyle = (0, (6, 6)), LineWidth = 0.3):
        '''
        Add longitude and latitude grid.
        
        **Optional
        ----------
        LONRange = tuple. Default (-180, 180, 15).
            Starting longitude, ending longitude and interval.
        
        LATRange = tuple. Default (-90, 90, 15).
            Start latitude, end latitude and interval.

        ShowLON = bool. Default True.
            Whether to show the longitude grid.

        ShowLAT = bool. Default True.
            Whether to show the latitude grid.
        
        LineColor = str or tuple, tuplt or None. Default 'gray'.
            Grid line color. If None, a random color will be generated. For more, see matplotlib.

        LineStyle = str or tuple. Default (0, (6, 6)).
            Grid line style. May be {'-', '--', '-.', ':', '', (offset, on-off-seq), ...} or a tuple.
            For more, see matplotlib.
    
        LineWidth = float. Default 0.3.
            Grid line width. In font-size units. 

        Returns
        ----------
        A list of longitude and latitude grids.
        

        ''' 

        LONLines, LATLines = self._CreateGridLines(LONRange, LATRange)
        
        if ShowLON is True and LONLines is not None:
            XGrid = PlotFLine(self.LONLines, self.Axes)
            XGrid.Plot(LineColor, LineStyle, LineWidth, Zorder = 50)  
            
        if ShowLAT is True and LATLines is not None:
            YGrid = PlotFLine(self.LATLines, self.Axes)
            YGrid.Plot(LineColor, LineStyle, LineWidth, Zorder = 50)
            
        SetExtent(self.Axes) 
        
        return [LONLines, LATLines]
    
    def SetBackground(self, Color = '#BEE8FF'):
        '''
        Set background color.

        **Optional
        ----------
        Color = str, tuplt or None. Default '#BEE8FF'.
            Background color. If None, a random color will be generated. For more, see matplotlib.        
        
        Returns
        ----------
        gma.map.layer.PlotFPolygon
        
        '''
        
        PlotL = PlotFPolygon(self.FrameFeature, self.Axes)
        PlotL.Plot(Color, None, None, None, 0, Zorder = -1)
        XMin, YMin, XMax, YMax = self.FrameFeature.Boundary
        self.Axes.set(xlim = (XMin, XMax), ylim = (YMin, YMax))

        return PlotL
    
    def SetFrame(self, FrameColor = 'black', FrameWidth = 0.6, ShowLeft = True, ShowBottom = True,
                 ShowRight = True, ShowTop = True, TickColor = 'black', TickLength = 0.01, TickWidth = 0.4,
                 LabelTickPad = 0.005, Precision = 0, Uint = 'D', UseWESN = True, LabelFont = None,
                 LabelFontSize = 5, LabelFontPROP = {}, LabelColor = 'black'):
        '''
        Set map frame.

        **Optional
        ----------
        FrameColor = str, tuplt or None. Default 'black'.
            Frame color. If None, a random color will be generated. For more, see matplotlib.

        FrameWidth = float. Default 0.6.
            Frame width. In font-size units. 
    
        *Note: The following parameters will take effect only after the "AddGridLines".
            
        ShowLeft = bool. Default True.
            Whether to show the left ticks and labels.
            
        ShowBottom = bool. Default True.
            Whether to show the bottom ticks and labels.
        
        ShowRight = bool. Default True.
            Whether to show the right ticks and labels.
            
        ShowTop = bool. Default True.
            Whether to show the top ticks and labels.
            
        TickColor = str, tuplt or None. Default 'black'.
            Ticks color. If None, a random color will be generated. For more, see matplotlib.
        
        TickLength = float. Default 0.01.
            Ticks length. It is a multiple of the length of the X-axis relative to the map frame.
        
        TickWidth = float. Default 0.4.
            Ticks width. In font-size units. 
        
        LabelTickPad = float. Default 0.005.
            Spacing of label and tick. It is a multiple of the length of the X-axis relative to the map frame.
        
        Precision = int. Default 0.  
            The number of decimal places reserved when labeling the degrees of the latitude and longitude grid.

        Uint = str. Default 'D'.
            The unit of the tick value. May be 'D'(degree), 'DM'(degree minute), or 'DMS'(degree minute second).
        
        UseWESN = bool. Default True.
            Whether to use 'W', 'E', 'N', 'S' after longitude or latitude.
        
        LabelFont = str, None. Default None.
            The font of the label. Default(None) depends on the matplotlib setting.
        
        LabelFontSize = float. Default 5.
            The font size of the label. For more, see matplotlib.font_manager.FontProperties.

        LabelFontPROP = dict. Default {}.
            The other font properties of the label. For more, see matplotlib.font_manager.FontProperties.

        LabelColor = str, tuple or None. Default 'black'.
            The label color. If None, a random color will be generated. For more, see matplotlib.

        Returns
        ----------
        A DataFrame of plot info.            
        
        '''
        
        # 初始化参数
        FrameColor, _, FrameWidth = GetLinePROP(FrameColor, None, FrameWidth)
        TickColor, _, TickWidth = GetLinePROP(TickColor, None, TickWidth)

        TickLength = ValueType(TickLength, 'preal')
        LabelTickPad = ValueType(LabelTickPad, 'preal')
        Precision = ValueType(Precision, 'uint')
        
        FontPROP = GetFontPROP(LabelFont, LabelFontSize, LabelFontPROP)
        LabelColor = GetColor(LabelColor)

        
        # 步骤一：添加地图框
        Frame = PlotFPolygon(self.FrameFeature.Reproject(self.ProjWKT), self.Axes)
        Frame.Plot(FaceColor = 'none',
                   EdgeColor = FrameColor, LineWidth = FrameWidth, Zorder = 51)
        
        MapBoundary = self.FrameFeature.Boundary
        TickLength = (MapBoundary[2] - MapBoundary[0]) * TickLength
        LabelTickPad = (MapBoundary[2] - MapBoundary[0]) * LabelTickPad

        # 生成 刻度和标签位置
        TickLOCP = self._GetTickLOCP(TickLength, LabelTickPad)
        if TickLOCP.empty:
            SetExtent(self.Axes) 
            return TickLOCP
            
        # 步骤二：添加刻度和标注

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
                        TickLOCP.loc[i, 'Label'] = Label[1:] + 'W'
                    elif Label[:1] == '+':
                        TickLOCP.loc[i, 'Label'] = Label[1:] + 'E'
                else:
                    if Label[:1] == '-':
                        TickLOCP.loc[i, 'Label'] = Label[1:] + 'S'
                    elif Label[:1] == '+':
                        TickLOCP.loc[i, 'Label'] = Label[1:] + 'N'
        else:
           TickLOCP['Label'] = TickLOCP['Label'].apply(lambda x: x[1:] if '+' == x[:1] else x)
        
        # 4 确定文本标注方向
        HAVE = TickLOCP['Angle'].apply(HorVerAdjust)
        TickLOCP[['Horizontal','Vertical']] = HAVE.to_list()

        # 步骤三：绘制刻度并添加文本
        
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
        
        TickLOCP['Visible'] = False
        
        TickLOCP.loc[TickLOCP['Location'].isin(Visible), 'Visible'] = True
        
        for i, D in TickLOCP.iterrows():
            
            if D['Visible'] is False:
                TC = LC = 'none'
            else:
                TC = TickColor
                LC = LabelColor
            
            self.Axes.plot([D['LON0'],D['LON1']], [D['LAT0'],D['LAT1']], 
                           lw = TickWidth, 
                           c = TC)

            self.Axes.text(D['LON2'],D['LAT2'], D['Label'],
                           font = FontPROP,
                           color = LC, 
                           ha = D['Horizontal'], va = D['Vertical'])

        SetExtent(self.Axes) 
        
        return TickLOCP
    
    def AddCompass(self, LOC = (0.8, 0.8), Width = 0.05, Font = None, FontSize = None, FontPROP = {}, Color = 'black', Style = 'GMACompass1'):
        '''
        Adds a compass.

        **Optional
        ----------
        LOC = tuple. Default (0.8, 0.8).
            The location of the compass. Relative to the map frame.

        Width = float. Default 0.05.
            Compass width. It is a multiple of the length of the X-axis relative to the map frame.

        Font = str, None. Default None.
            The font of the 'N'. Default(None) depends on the matplotlib setting.
        
        FontSize = float or Nonr. Default None.
            The font size of the 'N'. Default(None) automatically scales according to the size of the compass.

        FontPROP = dict. Default {}.
            The other font properties of the 'N'. For more, see matplotlib.font_manager.FontProperties.

        Color = str, tuple or None. Default 'black'.
            The color of 'N'. If None, a random color will be generated. For more, see matplotlib.

        Style = str. Default 'GMACompass1'.
            The style of the compass. Currently only supported 'GMACompass1'.

        Returns
        ----------
        A list of compass shapes and texts.            
        

        '''
        if isinstance(LOC, str):
            LOC = (0.85, 0.85)
        elif isinstance(LOC, Iterable) is False:
            LOC = (0.85, 0.85) 

        LOC = GetLOC(LOC)
        
        Width = ValueType(Width, 'preal')
        
        if FontSize is None:
            FontSize = Width * 150
            
        Left, Bottom, Right, Top = self.FrameFeature.Boundary
        WID = (Right - Left)
        HEI = (Top - Bottom)
        
        Corner = (Left + WID * LOC[0], Bottom + HEI * LOC[1])
        Width = Width * WID

        Create = CreateCompass(Corner, Width, Font, FontSize, FontPROP, Color)
        Styles = [s for s in dir(Create) if 'GMA' in s]

        ## 获取指北针形状和字体
        if Style in Styles:
            Compasses, Texts = getattr(Create, Style)()
        else:
            raise TypeError(f'Style {Style} is not supported. Please select one from {Styles}!') 

        for Compass in Compasses:
            self.Axes.add_collection(Compass)
        for Text in Texts:    
            self.Axes.add_artist(Text)

        SetExtent(self.Axes) 
        
        return Compasses, Texts

    def AddScaleBar(self, LOC = (0.1, 0.1), Width = 0.2, BarUnit = 'km', Precision = 0, Font = None, FontSize = None, FontPROP = {},
                    Color = 'black', SpindleWidth = 0.5, ScaleHeight = 0.05, SubSCAScaling = 0.5, Style = 'ScaleBar1'):
        '''
        Adds a scale bar.

        **Optional
        ----------
        LOC = tuple. Default (0.1, 0.1).
            The location of the compass. Relative to the map frame.
        
        Width = float. Default 0.2.
            Scale bar width. It is a multiple of the length of the X-axis relative to the map frame.

        BarUnit = str. Default 'km'.
            Scale bar unit. May be 'km' or 'm'. For more, see gma.relation.constants.Length(Not all support).

        Precision = int. Default 0.  
            The number of decimal places reserved when labeling the scale bar label.

        Font = str, None. Default None.
            The font of the label. Default(None) depends on the matplotlib setting.
        
        FontSize = float or Nonr. Default None.
            The font size of the label. Default(None) automatically scales according to the size of the compass.

        FontPROP = dict. Default {}.
            The other font properties of the label. For more, see matplotlib.font_manager.FontProperties.

        Color = str, tuple or None. Default 'black'.
            The color of label. If None, a random color will be generated. For more, see matplotlib. 

        SpindleWidth = float. Default 0.5.
            Spindle width. In font-size units.
             
        ScaleHeight = float. Default 0.05.
            Scale height. It is a multiple of the length of the scale bar Width.

        SubSCAScaling = float. Default 0.5.
            The scaling value of the subscale relative to the main scale.

        Style = str. Default 'ScaleBar1'.
            The style of the compass. Currently only supported 'ScaleBar1'.

        Returns
        ----------
        A list of bar shapes and texts.

        '''
        if isinstance(LOC, str):
            LOC = (0.85, 0.85)
        elif isinstance(LOC, Iterable) is False:
            LOC = (0.85, 0.85) 

        LOC = GetLOC(LOC)
        
        Width = ValueType(Width, 'preal')
        
        if FontSize is None:
            FontSize = Width * 30
            
        Left, Bottom, Right, Top = self.FrameFeature.Boundary
        WID = (Right - Left)
        HEI = (Top - Bottom)
        
        Corner = (Left + WID * LOC[0], Bottom + HEI * LOC[1])
        Width = Width * WID

        Create = CreateScaleBar(Corner, Width, self.ProjWKT, BarUnit, Precision,
                                Font, FontSize, FontPROP, Color)
        
        ## 获取比例尺形状和字体
        Bars, Texts = Create.GMAScaleBar1(SpindleWidth, ScaleHeight, SubSCAScaling)
        for Bar in Bars:
            self.Axes.add_collection(Bar)
        for Text in Texts:    
            self.Axes.add_artist(Text)

        SetExtent(self.Axes) 
        
        return Bars, Texts

    def AddDataSetDiscrete(self, GMADataSet, Bands = None, CMap = None, ForcedZoom = True, Stretch = None,
                   StretchPROP = {}, Correction = None, CorrectionPROP = {}, UseDataRange = True,
                   Zorder = None):
        '''
        Add a discrete dataset to the map frame.

        Parameters
        ----------
        GMADataSet: gma.algorithm.core.dataio.DataSet.
            A raster DataSet opened by gma.Open.

        **Optional
        ----------
        Bands = int, list or None. Default None.
            The band ID to be plotted. For multi-band data, only 1, 3 (RGB), and 4 (RGBA) bands are
            supported for selection. Duplicate bands will only keep one. Default is the first four bands.

        CMap = str, list, matplotlib.color.Colormap or None. Default None.
            Color map. For more, see matplotlib.color.Colormap.
            
            *Note:
                1. If CMap is a list, the list must be in the format (R, G, B) or (R, G, B, A) (unlike matplotlib)!
                    Otherwise, create your own matplotlib cmap!
                2. If the input dataset has a color table, do not configure CMap, otherwise the dataset
                    color table will be ignored. Color priority: CMap > ColorTable.

        ForcedZoom = bool. Default True.
            Whether to perform forced scaling.
        
        Stretch = str or None. Default True.
            Data stretching method. The default is not stretched (None). Fore more, see gma.math.Stretch.

        StretchPROP = dict. Default {}.
            Data stretching parameters (Depends on Stretch method). Fore more, see gma.math.Stretch.

        Correction = str or None. Default True.
            Data correction method. The default is not corrected (None). Fore more, see gma.math.Correction.

        CorrectionPROP = dict. Default {}.
            Data correction parameters (Depends on Correction method). Fore more, see gma.math.Correction.

        UseDataRange = bool. Default True.
           Use the maximum and minimum values of the data set as the color range (True), or use the maximum and minimum
           values supported by the data type as the color range (False).         

        Zorder = int or None. Default None.
            The DataSet layar order. Used to control the order of the layers. Default(None) depends on the
            matplotlib setting.

        Returns
        ----------
        gma.map.dataset.PlotDataSet.


        '''
        
        PlotD = PlotDataSet(GMADataSet, self.Axes, Bands, self.ProjWKT, ExtentFeature = self.FrameFeature)

        IM = PlotD.Discrete(CMap, ForcedZoom, Stretch, StretchPROP, Correction, CorrectionPROP,
                            UseDataRange, Zorder)
        
        # IM.set_clip_path(ptc.Polygon(self.FrameFeature.Points2D))
        
        # self.PlotX.append(PlotD)

        return PlotD
    
    def AddDataSetClassify(self, GMADataSet, Bands = None, CMap = None, ForcedZoom = True, Remap = None,
                           Method = 'Range', Labels = None, Zorder = None):

        '''
        Add a classify dataset to the map frame.

        Parameters
        ----------
        GMADataSet: gma.algorithm.core.dataio.DataSet.
            A raster DataSet opened by gma.Open.

        **Optional
        ----------
        Bands = int, list or None. Default None.
            The band ID to be plotted. For multi-band data, only 1 bands are supported for selection.
            Duplicate bands will only keep one. Default is the first one band.

        CMap = str, list, matplotlib.color.Colormap or None. Default None.
            Color map. For more, see matplotlib.color.Colormap.
            
            *Note:
                1. If CMap is a list, the list must be in the format (R, G, B) or (R, G, B, A) (unlike matplotlib)!
                    Otherwise, create your own matplotlib cmap!
                2. If the input dataset has a color table, do not configure CMap, otherwise the dataset
                    color table will be ignored. Color priority: CMap > ColorTable.

        ForcedZoom = bool. Default True.
            Whether to perform forced scaling.
        
        Remap: list.
            Remap object. Used to remap an input value or range definition to a new value. 
            The format is [[mapping1, value1], [mapping2, value2],...].
            
            Note: Items containing NAN will be rejected directly.

        Method = str. Default 'Range'.
            Specifies how to reclassify the values of the input raster. May be: 'Range' or 'Unique'.
            
            'Range': The data in the range will be mapped.
                
            'Unique': Mapped strictly on a one-to-one basis.
            
            For example:
                Remap = [[1000, 1],
                         [2000, 2],
                         [3000, 3]]
                
                1. Method = 'Range'.
                    Data <= 1000: --> 1
                    1000 < Data <= 1000: --> 2
                    2000 < Data <= 3000: --> 3
                    Data > 3000: --> NoData
                
                2. Method = 'Unique'.
                    Data == 1000: --> 1
                    Data == 2000: --> 2   
                    Data == 3000: --> 3 
                    Other values: --> NoData

        Labels = list or None. Default None.
            Define labels for each range of values after reclassification, the number should be the same as
            the number of values after reclassification! The default is (None) empty labels.

        Zorder = int or None. Default None.
            The DataSet layar order. Used to control the order of the layers. Default(None) depends on the
            matplotlib setting.

        Returns
        ----------
        gma.map.dataset.PlotDataSet.


        '''
        
        PlotD = PlotDataSet(GMADataSet, self.Axes, Bands, self.ProjWKT, ExtentFeature = self.FrameFeature)

        IM = PlotD.Classify(CMap, ForcedZoom, Remap, Method, Labels, Zorder)

        ## 裁剪超出部分
        # IM.set_clip_path(ptc.Polygon(self.FrameFeature.Points2D))
        
        self.PlotX.append(PlotD)

        # SetExtent(self.Axes) 

        return PlotD
    
    def AddFeature(self, GMAFeature, FaceColor = '#BED2FF', EdgeColor = '#B2B2B2',
                   Hatch = None, LineStyle = None, LineWidth = 0.5, LineColor = '#B2B2B2',
                   PointColor = '#BED2FF', PointSize = 0.5, PointMarker = None, Label = None,
                   FieldName = None, Connector = '', Zorder = None, **kwargs):
        '''
        Add a feature to the map frame.

        Parameters
        ----------
        GMAFeature: gma.algorithm.core.dataio.Feature.
            A gma vector feature.

        **Optional
        ----------
        FaceColor = str, tuplt, list or None. Default '#BED2FF'.
            The polygon fill color. Only for 'Polygon' features. If None, a random color will
            be generated. For more, see matplotlib.
        
        EdgeColor = str, tuplt, list or None. Default '#B2B2B2'.
            The polygon edge color. Only for 'Polygon' features. If None, a random color will
            be generated. For more, see matplotlib.

        Hatch = str or None. Default None.
            Filling style. May be {'/', '\\', '|', '-', '+', 'x', 'o', 'O', '.', '*'} or a
            combination thereof. Only for 'Polygon' layers. Default(None) no filling style.
            For more, see matplotlib.

        LineStyle = str, list, tuple, or None. Default None.
            Line style. May be {'-', '--', '-.', ':', '', (offset, on-off-seq), ...}. Default(None) no line style.
            For more, see matplotlib.

        LineWidth = float. Default 0.5.
            Line width. In font-size units.
        
        LineColor = str, tuplt, list or None. Default '#B2B2B2'.
            The line color. Only for 'Line' layers. If None, a random color will be generated. 
            For more, see matplotlib.

        PointColor = str, tuplt, list or None. Default '#BED2FF'.
            The point color. Only for 'Point' features. If None, a random color will be generated.
            For more, see matplotlib.
        
        PointSize = float or None. Default 0.5.
            The point size. Only for 'Point' features. 
            
        PointMarker = str or None. Default None.
            The point marker. Only for 'Point' features. May be {'.', ',', 'o', 'v', '^', '<', '>', '1', '2',
            '3', '4', '8', 's', 'p', 'P', '*', 'h', 'H', '+', 'x', 'X', 'D', 'd', '|', '_', 0, 1, 2, 3, 4,
            5, 6, 7, 8, 9, 10, 11, 'None', ' ', '', '$...$', Path, ...}. Default(None) depends on the matplotlib
            setting. For more, see matplotlib.

        Label = str or None. Default None.
            Manually set the feature labels. Default(None) no labels.
        
        FieldName = list, str or None. Default None.
            Layer field used to configure the label. If 'FieldName' is configured, 'Label' will be disabled.
            Default(None) no labels.
        
        Connector = str. Default ''.
            If 'FieldName' configures more than one field, the fields are connected with this symbol.
        
        Zorder = int or None. Default None.
            The layer order. Used to control the order of the layers. Default(None) depends on the
            matplotlib setting.

        Returns
        ----------
        gma.map.feature.PlotFPolygon/PlotFLine/PlotFPoint.
        
        '''
        
        if isinstance(GMAFeature, Feature):
            pass
        else:
            raise TypeError('Please enter the gma feature.') 
  
        # 裁剪
        GMAFeature = GMAFeature.Intersection(self.WorldFeature)
        if GMAFeature is None:
            return
        
        # 重投影
        GMAFeature = GMAFeature.Reproject(self.ProjWKT)
            
        FType = GMAFeature.GeomType.lower() 
        
        if 'polygon' in FType:

            PlotF = PlotFPolygon(GMAFeature, self.Axes)
            PlotF.Plot(FaceColor, EdgeColor, Hatch, LineStyle, LineWidth, 
                      Label, FieldName, Connector, Zorder)
            
        elif 'line' in FType:
            
            PlotF = PlotFLine(GMAFeature, self.Axes)
            PlotF.Plot(LineColor, LineStyle, LineWidth,
                       Label, FieldName, Connector, Zorder)
        else:
            PlotF = PlotFPoint(GMAFeature, self.Axes)
            PlotF.Plot(PointColor, PointSize, PointMarker, Label, 
                       FieldName, Connector, Zorder)
            
        # self.PlotX.append(PlotL)
        
        SetExtent(self.Axes)  

        return PlotF        
        
        
    # def AddLine(self, Points, Proj = 'WGS84', LineColor = None, LineStyle = None, LineWidth = 0.5, Zorder = None):
    #     '''添加线段'''
    #     LineFeature = CreatePlotFeature(Points, Type = 'MultiLine', TargetProj = 'WGS84')
        
    #     # 裁剪
    #     LineFeature = LineFeature.Intersection(self.WorldFeature)
    #     if LineFeature is None:
    #         return
        
    #     # 重投影
    #     LineFeature = LineFeature.Reproject(self.ProjWKT)
        
    #     PlotF = PlotFLine(LineFeature, self.Axes)
        
    #     LineCollection = PlotF.Plot(LineColor = LineColor, 
    #                      LineStyle = LineStyle, 
    #                      LineWidth = LineWidth, 
    #                      Zorder = Zorder)

    #     return PlotF


