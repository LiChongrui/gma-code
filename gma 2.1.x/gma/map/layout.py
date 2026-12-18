# -*- coding: utf-8 -*-

from . import utils, cltbase, tools, adjust
from .layer import PlotLayer
from .feature import PlotFeature
from .dataset import PlotDataSet
from .base import (SpatRef, Feature, Iterable, pd, inset_axes, ValueType, 
                   Miscellaneous)
from .appearance import CreateCompass, CreateScaleBar

class Utils:
    
    def __init__(self, Axes = None, BaseMapProj = 'WGS84', Extent = None, 
                 ExtextProj = None, **kwargs):
        '''初始化子图'''

        # 绘图坐标系
        self.BaseMapProj = SpatRef(BaseMapProj)
        
        # 初始化子图
        self.Axes = utils.INITAxes(Axes, **kwargs)
        
        # 为边界参数指定的坐标系
        if Extent is None:
            self.WorldFeature = self.BaseMapProj.GetUseFeatureInWGS84()
            self.FrameFeature = self.BaseMapProj.GetUseFeature()    
        else:
            if ExtextProj is None:
                ExtextProj = SpatRef(4326) # self.BaseMapProj
            else:
                ExtextProj = SpatRef(ExtextProj)
                
            PlotFt = tools.CreateFrameExtent(Extent = Extent, ExtentProj = ExtextProj,
                                             TargetProj = self.BaseMapProj)
            self.FrameFeature, self.WorldFeature = PlotFt

        # 绘图项信息
        self.PlotX = []
        self.GridLines = [None, None]

    def _GetLegendAL(self, PlotLG, Labels):
        '''获取图例项，并用 ALabels 更新原有的 Labels !'''
        # 合并所有所需 PlotX
        LengendDF = pd.concat([LG.OptInfo for LG in PlotLG], ignore_index = True).astype('O')
        LengendDF.loc[LengendDF['GeomTypes'] == "Line",
                      ['FaceColors', 'Hatchs', 'PointSizes', 'PointMarkers']] = ''

        from . import cltbase
        LengendDF.drop_duplicates(cltbase.GeomStyleNames, inplace = True)
        
        PlotArt = cltbase.PlotArtist(LengendDF)
        Artists = PlotArt._Artist()
        
        if Labels is not None:
            Labels = utils.GetItems(Labels, len(LengendDF))
        else:
            Labels = LengendDF['Labels']
       
        return Artists, Labels    
    
    def _CreateGridLines(self, LONRange = (-180, 180, 15), LATRange = (-90, 90, 15)):
        '''生成经纬网网格。'''
        
        LONLines, LATLines = tools.CreateGridFLines(LONRange, LATRange, self.BaseMapProj)

        ## 调整网格范围
        try:
            LONLines = LONLines.Intersection(self.FrameFeature)
            LATLines = LATLines.Intersection(self.FrameFeature)
        except:
            LONLines = None
            LATLines = None 

        return LONLines, LATLines
    
    def _GetTickLOCP(self, TickLength, LabelTickPad):
        '''获取刻度位置点'''
        LONPFT = self.GridLines[0]
        LATPFT = self.GridLines[1]
 
        if LONPFT is None:
            LONPoints = []
        else:
            LONLines = LONPFT.PlotFeature
            LONPoints = LONLines.GeomPoints
            if LONLines.GeometryCount == 0:
                LONPoints = [LONPoints]
                
        if LATPFT is None:
            LATPoints = []
        else:
            LATLines = self.GridLines[1].PlotFeature
            LATPoints = LATLines.GeomPoints
            if LATLines.GeometryCount == 0:
                LATPoints = [LATPoints] 
    
        Bottom, Top = adjust.GetSTENPoints(LONPoints)
        Left, Right = adjust.GetSTENPoints(LATPoints)

        Columns = ['Location', 'LON0', 'LAT0', 'LON1', 'LAT1', 'LON2', 'LAT2', 'Angle']
        TickLOCP = pd.DataFrame(columns = Columns)
        i = 0
        for p in Left:
            TickLOCP.loc[i, Columns] = ['Left'] + adjust.GetTicksAndLLOC(p, TickLength, 
                                                                        LabelTickPad)
            i += 1
        for p in Right:
            TickLOCP.loc[i, Columns] = ['Right'] + adjust.GetTicksAndLLOC(p, TickLength, 
                                                                         LabelTickPad)
            i += 1
        for p in Bottom:
            TickLOCP.loc[i, Columns] = ['Bottom'] + adjust.GetTicksAndLLOC(p, TickLength, 
                                                                          LabelTickPad)
            i += 1
        for p in Top:
            TickLOCP.loc[i, Columns] = ['Top'] + adjust.GetTicksAndLLOC(p, TickLength, LabelTickPad)
            i += 1

        return TickLOCP

class MapFrame(Utils):
    '''
    Like ArcGIS, create a layout to draw a map.
    
    **Optional
    ----------
    Axes = None or matplotlib.~.AxesSubplot. Default None.
        A matplotlib subplot. If None, a default Axes will be created. 

    BaseMapProj = str, int or a class of SpatRef/SpatialReference. Default 'WGS84'.
        Base map coordinate system. All data that added to this frame will be reprojected
        to this coordinate system. Can be EPSG, WKT, Proj4 and other types of coordinate
        characters or SpatRef/SpatialReference class.

    Extent = list or None. Default None.
        Plot [left, bottom, right, top] extent(In WGS84). All data that added to this map
        frame will be clipped to this extent. Default(None) is the maximum extent supported
        by the base map coordinate system.

    '''
    
    def __init__(self, Axes = None, BaseMapProj = 'WGS84', Extent = None, ExtextProj = 'WGS84',
                 **kwargs):
        '''
        Initialize a map frame for plotting a map!

        '''

        super().__init__(Axes, BaseMapProj, Extent, ExtextProj, **kwargs)
        

    def AddLayer(self, GMALayer, FaceColor = '#BED2FF', LineColor = '#B2B2B2', Hatch = None,
                 LineStyle = None, LineWidth = 0.1, PointSize = 0.5, PointMarker = None,
                 Labels = None, FieldName = None, Connector = '', AutoSimplify = False, 
                 Zorder = None, **kwargs):
       
        '''
        Add a layer to the map frame.

        Parameters
        ----------
        GMALayer: A gma Layer.
            A vector layer opened by io.ReadVector.

        **Optional
        ----------
        FaceColor = str, tuplt, list or None. Default '#BED2FF'.
            The polygon fill color. For 'Polygon' or 'Point' layers. If None, a random color will
            be generated. If it is a list, assign a different color to each feature. For more,
            see matplotlib.

        Hatch = str, list or None. Default None.
            Filling style. May be {'/', '\\', '|', '-', '+', 'x', 'o', 'O', '.', '*'} or a
            combination thereof. Only for 'Polygon' layers. Default(None) no filling style.
            If it is a list, assign a different hatch to each feature. For more, see matplotlib.
        
        LineColor = str, tuplt, list or None. Default '#B2B2B2'.
            The edge or line color. If None, a random color will
            be generated. If it is a list, assign a different color to each feature.
            For more, see matplotlib.

        LineStyle = str, list, tuple, or None. Default None.
            Line style. May be {'-', '--', '-.', ':', '', (offset, on-off-seq), ...}.If it is a list,
            assign a different line style to each feature. Default(None) no line style.
            For more, see matplotlib.

        LineWidth = float or list. Default 0.5.
            Line width. In font-size units. If it is a list, assign a different line width to each feature. 
        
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
            
        AutoSimplify = bool. Default False.
            Whether to automatically simplify geometry. Simplifying geometry can accelerate plotting speed.         
            
        Zorder = int or None. Default None.
            The layer order. Used to control the order of the layers. Default(None) depends on the
            matplotlib setting.

        **kwargs:
            Other parameters passed to matplotlib.collections.LineCollection, matplotlib.collections.PolyCollection
            or matplotlib.collections.PathCollection.

        Returns
        ----------
        gma.map.layer.PlotLayer.

        '''
        if 'OnlyForPreview' in kwargs:
            kwargs.pop('OnlyForPreview')
            kw = {'OnlyForPreview':True}
        else:
            kw = {}

        PlotL = PlotLayer(GMALayer, self.Axes, self.BaseMapProj, self.WorldFeature, AutoSimplify,
                          **kw)

        PlotL.Plot(FaceColor = FaceColor, Hatch = Hatch, LineColor = LineColor,
                   LineStyle = LineStyle, LineWidth = LineWidth, PointSize = PointSize, 
                   PointMarker = PointMarker, Label = Labels, FieldName = FieldName, 
                Connector = Connector, Zorder = Zorder, **kwargs)

        self.PlotX.append(PlotL)
        
        cltbase.SetExtent(self.Axes)  

        return PlotL
     
    def AddLegend(self, LegendName = 'Lenged', LOC = 'best', Labels = None, 
                  LabelFont = None, LabelFontSize = 7, LabelFontPROP = {},
                  LabelColor = 'black', 
                  TitleFont = None, TitleFontSize = 9, TitleFontPROP = {},
                  TitleColor = 'black', TitleAlignment = 'center', TitleSEQ = 7, 
                  VerticalInterval = None, HorizontalInterval = None,
                  HandleLength = 3, HandleHeight = 2, HandleTextPad = 0.8,
                  MarkerFirst = True, NColumns = 1, PlotID = None, **kwargs):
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
            Sequential list of Layers/DataSets added in order of precedence. Default(None) adds
            legends to all Layers/DataSets.
            
            Note: Duplicate styles will only keep the first one.

        **kwargs:
            Other parameters passed to matplotlib.legend.Legend.

        Returns
        ----------
        matplotlib.Figure.legend.


        '''
        #### 确定需要绘制的 Plot
        def GetPlotLG(PlotID):
            PlotLG = []
            for ID in sorted(set(PlotID), key = PlotID.index):
                if isinstance(ID, int):
                    if ID < len(self.PlotX):
                        PlotLG.append(self.PlotX[ID])
                else:
                    if ID in self.PlotX:
                        PlotLG.append(ID)
            return PlotLG
        
        if PlotID is None:
            PlotLG = self.PlotX
        elif isinstance(PlotID, Iterable):
            PlotLG = GetPlotLG(PlotID)
        else:
            PlotLG = GetPlotLG([PlotID])
        
        if PlotLG == []:
            return None
        
        LGP, TGP = utils.GetLegendProperties(LabelFont, LabelFontSize, LabelFontPROP,
                                       LabelColor, TitleFont, TitleFontSize, 
                                       TitleFontPROP, TitleColor, TitleAlignment, TitleSEQ,
                                       VerticalInterval, HorizontalInterval,
                                       HandleLength, HandleHeight, HandleTextPad,
                                       MarkerFirst, NColumns)        
        
        TFP, TitleColor, TitleAlignment, TitleSEQ = TGP

        Artist, Labels = self._GetLegendAL(PlotLG, Labels)
        
        LegendAX = inset_axes(self.Axes, width = "100%", height = "100%", 
                              bbox_to_anchor = (0, 0, 1, 1), 
                              bbox_transform = self.Axes.transAxes)
        
        LegendAX.axis('off')

        kwargs['loc'] = utils.GetLOC(LOC)
        kwargs['title'] = LegendName
        kwargs['frameon'] = False
        kwargs.update(LGP)
        Legend = LegendAX.legend(Artist, Labels, **kwargs)

        Legend.get_title().set(fontproperties = TFP, color = TitleColor)
        Legend._legend_box.align = TitleAlignment
        Legend._legend_box.sep = TitleSEQ
        
        return Legend
        
    def AddGridLines(self, LONRange = (-180, 180, 15), LATRange = (-90, 90, 15), ShowLON = True,
                     ShowLAT = True, LineColor = 'gray', LineStyle = (0, (6, 6)), LineWidth = 0.3, **kwargs):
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
        
        LineColor = str, tuplt or None. Default 'gray'.
            Grid line color. If None, a random color will be generated. For more, see matplotlib.

        LineStyle = str or tuple. Default (0, (6, 6)).
            Grid line style. May be {'-', '--', '-.', ':', '', (offset, on-off-seq), ...} or a tuple.
            For more, see matplotlib.
    
        LineWidth = float. Default 0.3.
            Grid line width. In font-size units. 

        **kwargs:
            Other parameters passed to matplotlib.collections.LineCollection.

        Returns
        ----------
        A list of longitude and latitude grids.
        
        ''' 

        LONLines, LATLines = self._CreateGridLines(LONRange, LATRange)
        XGrid = YGrid = None
        
        if ShowLON is True and LONLines is not None:
            XGrid = PlotFeature(LONLines, self.Axes)
            XGrid.Plot(LineColor = LineColor, LineStyle = LineStyle, 
                       LineWidth = LineWidth, Zorder = 50, **kwargs)  
            
        if ShowLAT is True and LATLines is not None:
            YGrid = PlotFeature(LATLines, self.Axes)
            YGrid.Plot(LineColor = LineColor, LineStyle = LineStyle, 
                       LineWidth = LineWidth, Zorder = 50, **kwargs)  
            
        cltbase.SetExtent(self.Axes)
        
        self.GridLines = [XGrid, YGrid]
        
        return self.GridLines
    
    # def SetBackground(self, Color = '#BEE8FF'):
    #     '''
    #     Set background color.

    #     **Optional
    #     ----------
    #     Color = str, tuplt or None. Default '#BEE8FF'.
    #         Background color. If None, a random color will be generated. For more, see matplotlib.        
        
    #     Returns
    #     ----------
    #     gma.map.layer.PlotFPolygon
        
    #     '''
        
    #     PlotL = PlotFeature(self.FrameFeature, self.Axes)
    #     PlotL.Plot(FaceColor = Color, LineWidth = 0, Zorder = -1)
    #     XMin, YMin, XMax, YMax = self.FrameFeature.Boundary
    #     self.Axes.set(xlim = (XMin, XMax), ylim = (YMin, YMax))

    #     return PlotL
    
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
        
        LabelFont = str or None. Default None.
            The font of the label. Default(None) depends on the matplotlib setting.
        
        LabelFontSize = float. Default 5.
            The font size of the label. For more, see matplotlib.font_manager.FontProperties.

        LabelFontPROP = dict. Default {}.
            The other font properties of the label. For more, see matplotlib.font_manager.FontProperties.

        LabelColor = str, tuple or None. Default 'black'.
            The label color. If None, a random color will be generated. For more, see matplotlib.

        Returns
        ----------
        A frame of matplotlib.collections.PolyCollection and a dict of ticks(matplotlib.lines.Line2D)
        and labels(matplotlib.text.Text).   
        
        '''
        
        # 初始化参数
        FrameColor, _, FrameWidth = utils.GetLinePROP(FrameColor, None, FrameWidth)
        TickColor, _, TickWidth = utils.GetLinePROP(TickColor, None, TickWidth)

        TickLength = ValueType(TickLength, 'ureal')
        LabelTickPad = ValueType(LabelTickPad, 'ureal')
        Precision = ValueType(Precision, 'uint')
        
        FontPROP = utils.GetFontPROP(LabelFont, LabelFontSize, LabelFontPROP)
        LabelColor = utils.GetColor(LabelColor)

        # 步骤一：添加地图框
        Frame = PlotFeature(self.FrameFeature, self.Axes)
        plotFrame = Frame.Plot(FaceColor = 'none', LineColor = FrameColor, 
                               LineWidth = FrameWidth, Zorder = 100)
        
        MapBoundary = self.FrameFeature.Boundary
        TickLength = (MapBoundary[2] - MapBoundary[0]) * TickLength
        LabelTickPad = (MapBoundary[2] - MapBoundary[0]) * LabelTickPad

        # 生成 刻度和标签位置
        TickLOCP = self._GetTickLOCP(TickLength, LabelTickPad)
        if TickLOCP.empty:
            cltbase.SetExtent(self.Axes) 
            return TickLOCP
            
        # 步骤二：添加刻度和标注
        ## 1 将刻度点坐标转到 WGS 84 用于标注
        TLabel = Miscellaneous(TickLOCP.loc[:,['LON0', 'LAT0']], 
                               self.BaseMapProj).TRANCoordinate('WGS84')
        TickLOCP.loc[:, ['LabelLON', 'LabelLAT']] = TLabel

        ## 2 配置度分秒
        TLATLOC = TickLOCP['Location'].isin(['Left', 'Right'])
        TickValuesLAT = TickLOCP.loc[TLATLOC, 'LabelLAT'].values
        TickLOCP.loc[TLATLOC, 'Label'] = [adjust.FormatGridLabel(V, Uint, Precision) 
                                          for V in TickValuesLAT]

        TLONLOC = TickLOCP['Location'].isin(['Bottom', 'Top'])
        TickValuesLON = TickLOCP.loc[TLONLOC, 'LabelLON'].values
        
        TickLOCP.loc[TLONLOC, 'Label'] = [adjust.FormatGridLabel(V, Uint, Precision) 
                                          for V in TickValuesLON]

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
        HAVE = TickLOCP['Angle'].apply(adjust.HorVerAdjust)
        TickLOCP.loc[:, ['Horizontal','Vertical']] = HAVE.to_list()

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
        
        frameInfo = {}
        for i, D in TickLOCP.iterrows():
            if D['Visible'] is False:
                TC = LC = 'none'
            else:
                TC = TickColor
                LC = LabelColor

            tk = self.Axes.plot([D['LON0'],D['LON1']], [D['LAT0'], D['LAT1']], 
                                lw = TickWidth, c = TC)

            tx = self.Axes.text(D['LON2'], D['LAT2'], D['Label'],
                                font = FontPROP, color = LC, 
                                ha = D['Horizontal'], va = D['Vertical'])
            
            loc = D['Location']
            if loc not in frameInfo:
                frameInfo[loc] = []
            frameInfo[loc].append(tk + [tx])
        
        frame = plotFrame.Collection[0]
        cltbase.SetExtent(self.Axes) 
        
        return frame, frameInfo
    
    def AddCompass(self, LOC = (0.8, 0.8), Width = 0.05, Font = None, FontSize = None, FontPROP = {}, Color = 'black', Style = 'GMACompass1'):
        '''
        Adds a compass.

        **Optional
        ----------
        LOC = tuple. Default (0.8, 0.8).
            The location of the compass. Relative to the map frame.

        Width = float. Default 0.05.
            Compass width. It is a multiple of the length of the X-axis relative to the map frame.

        Font = str or None. Default None.
            The font of the 'N'. Default(None) depends on the matplotlib setting.
        
        FontSize = float or None. Default None.
            The font size of the 'N'. Default(None) automatically scales according to the size of the compass.

        FontPROP = dict. Default {}.
            The other font properties of the 'N'. For more, see matplotlib.font_manager.FontProperties.

        Color = str, tuple or None. Default 'black'.
            The color of compass. If None, a random color will be generated. For more, see matplotlib.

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

        LOC = utils.GetLOC(LOC)
        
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

        cltbase.SetExtent(self.Axes) 
        
        return Compasses, Texts

    def AddScaleBar(self, LOC = (0.1, 0.1), Width = 0.2, BarUnit = 'km', Precision = 0, Font = None, FontSize = None, FontPROP = {},
                    Color = 'black', SpindleWidth = 0.5, ScaleHeight = 0.05, SubSCAScaling = 0.5, Style = 'GMAScaleBar1'):
        '''
        Adds a scale bar.

        **Optional
        ----------
        LOC = tuple. Default (0.1, 0.1).
            The location of the compass. Relative to the map frame.
        
        Width = float. Default 0.2.
            Scale bar width. It is a multiple of the length of the X-axis relative to the map frame.

        BarUnit = str. Default 'km'.
            Scale bar unit. May be 'km' or 'm'. For more, see gma.algos.unit.constants.Length(Not all support).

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

        LOC = utils.GetLOC(LOC)
        
        Width = ValueType(Width, 'preal')
        
        if FontSize is None:
            FontSize = Width * 30
            
        Left, Bottom, Right, Top = self.FrameFeature.Boundary
        WID = (Right - Left)
        HEI = (Top - Bottom)
        
        Corner = (Left + WID * LOC[0], Bottom + HEI * LOC[1])
        Width = Width * WID

        Create = CreateScaleBar(Corner, Width, self.BaseMapProj, BarUnit, Precision,
                                Font, FontSize, FontPROP, Color)
        
        Styles = [s for s in dir(Create) if 'GMA' in s]

        ## 获取指北针形状和字体
        if Style in Styles:
            Bars, Texts = getattr(Create, Style)(SpindleWidth, ScaleHeight, SubSCAScaling)
        else:
            raise TypeError(f'Style {Style} is not supported. Please select one from {Styles}!')         
        
        for Bar in Bars:
            self.Axes.add_collection(Bar)
        for Text in Texts:    
            self.Axes.add_artist(Text)

        cltbase.SetExtent(self.Axes) 
        
        return Bars, Texts

    def AddDataSetDiscrete(self, GMADataSet, Bands = None, CMap = None, ForcedZoom = True, Stretch = None,
                   StretchPROP = {}, Correction = None, CorrectionPROP = {}, UseDataRange = True,
                   Zorder = None, **kwargs):
        '''
        Add a discrete dataset to the map frame.

        Parameters
        ----------
        GMADataSet: A gma DataSet.
            A raster DataSet opened by io.ReadRaster.

        **Optional
        ----------
        Bands = int, list or None. Default None.
            The band ID to be plotted. For multi-band data, only 1, 3 (RGB), and 4 (RGBA) bands are
            supported for selection. Duplicate bands will only keep one. Default is the first four bands.

        CMap = str, list, matplotlib.color.Colormap or None. Default None.
            Color map. For more, see matplotlib.color.Colormap.
            
            *Note:
                1. If CMap is a list, the list must be in the format (R, G, B),(R, G, B, A) or HEX colors!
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

        **kwargs:
            Other parameters passed to matplotlib.image.AxesImage.

        Returns
        ----------
        gma.map.dataset.PlotDataSet.


        '''
        if 'OnlyForPreview' in kwargs:
            kwargs.pop('OnlyForPreview')
            kw = {'OnlyForPreview':True}
        else:
            kw = {}
            
        PlotD = PlotDataSet(GMADataSet, self.Axes, Bands, self.BaseMapProj, self.WorldFeature,
                            ForcedZoom, **kw)

        IM = PlotD.Discrete(CMap, Stretch, StretchPROP, Correction, CorrectionPROP,
                            UseDataRange, Zorder, **kwargs)
        
        # IM.set_clip_path(ptc.Polygon(self.FrameFeature.Points2D))
        # self.PlotX.append(PlotD)
        
        cltbase.SetExtent(self.Axes) 

        return PlotD
    
    def AddDataSetClassify(self, GMADataSet, Bands = None, CMap = None, ForcedZoom = True,
                           Remap = None, Method = 'Range', Labels = None, Zorder = None,
                           **kwargs):

        '''
        Add a classify dataset to the map frame.

        Parameters
        ----------
        GMADataSet: A gma DataSet.
            A raster DataSet opened by io.ReadRaster.

        **Optional
        ----------
        Bands = int or None. Default None.
            The band ID to be plotted. For multi-band data, only 1 bands are supported for selection.
            Duplicate bands will only keep one. Default is the first one band.

        CMap = str, list, matplotlib.color.Colormap or None. Default None.
            Color map. For more, see matplotlib.color.Colormap.
            
            *Note:
                1. If CMap is a list, the list must be in the format (R, G, B),(R, G, B, A) or HEX colors!
                    Otherwise, create your own matplotlib cmap!
                2. If the input dataset has a color table, do not configure CMap, otherwise the dataset
                    color table will be ignored. Color priority: CMap > ColorTable.

        ForcedZoom = bool. Default True.
            Whether to perform forced scaling.
        
        Remap: list.
            Remap object. Used to remap an input value or range definition to a new value. 
            The format is
            
                1.[[mapping1, value1], [mapping2, value2],...].
                
                2. [mapping1, mapping2, ...]
            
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

        **kwargs:
            Other parameters passed to matplotlib.image.AxesImage.

        Returns
        ----------
        gma.map.dataset.PlotDataSet.

        '''
        
        if 'OnlyForPreview' in kwargs:
            kwargs.pop('OnlyForPreview')
            kw = {'OnlyForPreview':True}
        else:
            kw = {}

        PlotD = PlotDataSet(GMADataSet, self.Axes, Bands, self.BaseMapProj, self.WorldFeature,
                            ForcedZoom, **kw)

        IM = PlotD.Classify(CMap, Remap, Method, Labels, Zorder, **kwargs)
        
        self.PlotX.append(PlotD)

        cltbase.SetExtent(self.Axes) 

        return PlotD
    
    def AddFeature(self, GMAFeature, FaceColor = '#BED2FF', LineColor = '#B2B2B2',
                   Hatch = None, LineStyle = None, LineWidth = 0.5, PointSize = 0.5, 
                   PointMarker = None, Label = None,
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

        LineColor = str, tuplt, list or None. Default '#B2B2B2'.
            The line color. Only for 'Line' layers. If None, a random color will be generated. 
            For more, see matplotlib.

        Hatch = str or None. Default None.
            Filling style. May be {'/', '\\', '|', '-', '+', 'x', 'o', 'O', '.', '*'} or a
            combination thereof. Only for 'Polygon' layers. Default(None) no filling style.
            For more, see matplotlib.

        LineStyle = str, list, tuple, or None. Default None.
            Line style. May be {'-', '--', '-.', ':', '', (offset, on-off-seq), ...}. Default(None) no line style.
            For more, see matplotlib.

        LineWidth = float. Default 0.5.
            Line width. In font-size units.
        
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

        **kwargs:
            Other parameters passed to matplotlib.collections.LineCollection, matplotlib.collections.PolyCollection
            or matplotlib.collections.PathCollection.

        Returns
        ----------
        gma.map.feature.PlotFeature.
        
        '''
        if not isinstance(GMAFeature, Feature):
            raise TypeError('Please enter the gma feature.')
            
        if 'OnlyForPreview' in kwargs:
            kwargs.pop('OnlyForPreview')
        else:
            # 裁剪
            GMAFeature = GMAFeature.Intersection(self.WorldFeature)        
            
            # 重投影
            if self.BaseMapProj != GMAFeature.SpatRef:
                GMAFeature = GMAFeature.Reproject(self.BaseMapProj)

        PlotF = PlotFeature(GMAFeature, self.Axes)
        
        PlotF.Plot(FaceColor = FaceColor, Hatch = Hatch, LineColor = LineColor,
                   LineStyle = LineStyle, LineWidth = LineWidth, PointSize = PointSize, 
                   PointMarker = PointMarker, Label = Label, FieldName = FieldName, 
                   Connector = Connector, Zorder = Zorder, **kwargs)

        self.PlotX.append(PlotF)
        
        cltbase.SetExtent(self.Axes)  

        return PlotF        
    
    def __str__(self):  
        return f'<MapFrame:{self.BaseMapProj.Name}>'
    
    def __repr__(self):
        return f'<MapFrame:{self.BaseMapProj.Name}>'   
        
 