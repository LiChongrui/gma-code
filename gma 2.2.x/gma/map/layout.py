# -*- coding: utf-8 -*-

from . import utils, cltbase, tools, adjust
from .vector import PlotLayer, PlotFeature
from .raster import PlotDataSet
from .base import (SpatRef, pd, np, error, inset_axes, CoordinateTransformation)
from .appearance import CreateCompass, CreateScaleBar

class Utils:
    
    def __init__(self, Axes = None, BaseMapProj = 'WGS84', Extent = None, 
                 ExtextProj = None, **kwargs):
        '''初始化子图'''

        # 绘图坐标系
        self.BaseMapProj = SpatRef(BaseMapProj)
        
        # 初始化子图
        self.Axes = utils.init_axes(Axes, **kwargs)
        
        # 为边界参数指定的坐标系
        if Extent is None:
            self.WorldFeature = self.BaseMapProj.GetUseFeatureInWGS84()
            self.FrameFeature = self.BaseMapProj.GetUseFeature()    
        else:
            if ExtextProj is None:
                extext_proj = SpatRef(4326) # self.BaseMapProj
            else:
                extext_proj = SpatRef(ExtextProj)
                
            plot_fts = tools.create_frame_extent(Extent, extext_proj, self.BaseMapProj)
            self.FrameFeature, self.WorldFeature = plot_fts

        # 绘图项信息
        self.PlotX = []
        self.GridLines = [None, None]

    def _add_sub_ax_(self, **kwargs):

        if 'bbox_transform' not in kwargs:
            kwargs['bbox_transform'] = self.Axes.transAxes

        if 'width' not in kwargs:
            kwargs['width'] = "100%"

        if 'height' not in kwargs:
            kwargs['height'] = "100%"

        if 'bbox_to_anchor' not in kwargs:
            kwargs['bbox_to_anchor'] = (0, 0, 1, 1)
            
        sub_ax = inset_axes(self.Axes, **kwargs)
        sub_ax.set_aspect(self.Axes.get_aspect())
        sub_ax.axis('off')

        return sub_ax

    def _get_legend_al_(self, plot_lg, labels):
        '''获取图例项，并用 ALabels 更新原有的 Labels !'''
        # 合并所有所需 PlotX
        lengend_df = pd.concat([lg.OptInfo for lg in plot_lg], ignore_index = True).astype('O')
        lengend_df.loc[lengend_df['GeomTypes'] == "Line",
                      ['FaceColors', 'Hatchs', 'PointSizes', 'PointMarkers']] = ''

        from . import cltbase
        lengend_df.drop_duplicates(cltbase.GEOM_STYLE_NAMES, inplace = True)
        
        pa = cltbase.PlotArtist(lengend_df)
        artists = pa.get_artist()
        
        if labels is not None:
            labels = utils.get_items(labels, len(lengend_df))
        else:
            labels = lengend_df['Labels']
       
        return artists, labels    
    
    def _create_grid_lines_(self, lon_range = (-180, 180, 15), lat_range = (-90, 90, 15)):
        '''生成经纬网网格。'''
        
        lon_lines, lat_lines = tools.create_grid_lines(lon_range, lat_range, self.BaseMapProj)

        ## 调整网格范围
        try:
            lon_lines = lon_lines.Intersection(self.FrameFeature)
            lat_lines = lat_lines.Intersection(self.FrameFeature)
        except:
            lon_lines = None
            lat_lines = None 

        return lon_lines, lat_lines
    
    def _get_tick_locp_(self, tick_length, label_tick_pad):
        '''获取刻度位置点'''
        lon_pft, lat_pft = self.GridLines

        def _get_points_(pft):
            if pft is None:
                points = []
            else:
                points = pft.GMAFeature._ele_geom_points
            return points
        
        lon_points = _get_points_(lon_pft)
        lat_points = _get_points_(lat_pft)
    
        bottom, top = adjust.get_st_en_points(lon_points)
        left, right = adjust.get_st_en_points(lat_points)

        columns = ['Location', 'LON0', 'LAT0', 'LON1', 'LAT1', 'LON2', 'LAT2', 'Angle']
        tick_info = []
        for p in left:
            tick_info.append(['Left'] + adjust.get_ticks_and_lloc(p, tick_length, label_tick_pad))
        for p in right:
            tick_info.append(['Right'] + adjust.get_ticks_and_lloc(p, tick_length, label_tick_pad))
        for p in bottom:
            tick_info.append(['Bottom'] + adjust.get_ticks_and_lloc(p, tick_length, label_tick_pad))
        for p in top:
            tick_info.append(['Top'] + adjust.get_ticks_and_lloc(p, tick_length, label_tick_pad))
        tick_locp = pd.DataFrame(tick_info, columns = columns)
        return tick_locp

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
            only_pro = kwargs.pop('OnlyForPreview')
        else:
            only_pro = False

        plot_l = PlotLayer(GMALayer, self.BaseMapProj, self.WorldFeature, self.Axes, 
                           OnlyForPreview = only_pro)
        
        plot_l.Plot(FaceColor = FaceColor, Hatch = Hatch, LineColor = LineColor,
                   LineStyle = LineStyle, LineWidth = LineWidth, PointSize = PointSize, 
                   PointMarker = PointMarker, Label = Labels, FieldName = FieldName,
                   Connector = Connector, Zorder = Zorder, **kwargs)

        self.PlotX.append(plot_l)
        
        cltbase.auto_scale(self.Axes)  

        return plot_l
     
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
        if PlotID is None:
            plot_lg = self.PlotX
        else:
            plot_lg, errors = [], []
            id_plot_x = list(range(len(self.PlotX)))
            for item in utils.tools.keep_iterable(PlotID):
                if item in self.PlotX:
                    plot_item = item
                elif item in id_plot_x:
                    plot_item = self.PlotX[item]
                else:
                    errors.append(plot_item)
                    continue
                plot_lg.append(plot_item)
            if errors:
                raise error.PlotError(errors = errors, all_sels = self.PlotX)

        if plot_lg == []:
            return None
        
        artist, labels = self._get_legend_al_(plot_lg, Labels)
        
        lgp, tgp = utils.get_legend_properties(LabelFont, LabelFontSize, LabelFontPROP,
                                       LabelColor, TitleFont, TitleFontSize, 
                                       TitleFontPROP, TitleColor, TitleAlignment, TitleSEQ,
                                       VerticalInterval, HorizontalInterval,
                                       HandleLength, HandleHeight, HandleTextPad,
                                       MarkerFirst, NColumns)        
        
        tfp, titlecolor, title_alignment, title_seq = tgp

        sub_ax = self._add_sub_ax_()
        
        kwargs['loc'] = utils.get_loc(LOC)
        kwargs['title'] = str(LegendName)
        if 'frameon' not in kwargs:
            kwargs['frameon'] = False
        kwargs.update(lgp)
        legend = sub_ax.legend(artist, labels, **kwargs)

        legend.get_title().set(fontproperties = tfp, color = titlecolor)
        legend._legend_box.align = title_alignment
        legend._legend_box.sep = title_seq
        
        return legend
        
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

        lon_lines, lat_lines = self._create_grid_lines_(LONRange, LATRange)
        x_grid = y_grid = None
        
        if ShowLON is True and lon_lines is not None:
            x_grid = PlotFeature(lon_lines, self.BaseMapProj, None, self.Axes)
            x_grid.Plot(LineColor = LineColor, LineStyle = LineStyle, 
                        LineWidth = LineWidth, Zorder = 50, **kwargs)
               
        if ShowLAT is True and lat_lines is not None:
            y_grid = PlotFeature(lat_lines, self.BaseMapProj, None, self.Axes)
            y_grid.Plot(LineColor = LineColor, LineStyle = LineStyle, 
                        LineWidth = LineWidth, Zorder = 50, **kwargs)  
            
        cltbase.auto_scale(self.Axes) 
        self.GridLines = [x_grid, y_grid]
        
        return self.GridLines
    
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
        framecolor, _, framewidth = utils.get_line_prop(FrameColor, None, FrameWidth)
        tickcolor, _, tickwidth = utils.get_line_prop(TickColor, None, TickWidth)

        font_prop = utils.get_font_prop(LabelFont, LabelFontSize, LabelFontPROP)
        labelcolor = utils.get_color(LabelColor)

        # 步骤一：添加地图框
        plt_ft = PlotFeature(self.FrameFeature, self.BaseMapProj, None, self.Axes)
        plot_frame = plt_ft.Plot(FaceColor = 'none', LineColor = framecolor, 
                                 LineWidth = framewidth, Zorder = 100)
        
        map_bou = self.FrameFeature.Boundary
        tick_length = (map_bou[2] - map_bou[0]) * TickLength
        label_tick_pad = (map_bou[2] - map_bou[0]) * LabelTickPad

        # 生成 刻度和标签位置
        tick_locp = self._get_tick_locp_(tick_length, label_tick_pad)
        if tick_locp.empty:
            cltbase.auto_scale(self.Axes) 
            return tick_locp
         
        # 步骤二：添加刻度和标注
        ## 1 将刻度点坐标转到 WGS 84 用于标注
        tran = CoordinateTransformation(self.BaseMapProj, 'WGS84')
        t_xy_label = np.array(tran.TransformPoints(tick_locp[['LON0', 'LAT0']].values))[:, :2]
        tick_locp.loc[:, ['LabelLON', 'LabelLAT']] = t_xy_label

        ## 2 配置度分秒
        t_lat_loc = tick_locp['Location'].isin(['Left', 'Right'])
        tick_values_lat = tick_locp.loc[t_lat_loc, 'LabelLAT'].values
        tick_locp.loc[t_lat_loc, 'Label'] = [adjust.format_grid_label(V, Uint, Precision) 
                                             for V in tick_values_lat]

        t_lon_loc = tick_locp['Location'].isin(['Bottom', 'Top'])
        tick_values_lon = tick_locp.loc[t_lon_loc, 'LabelLON'].values
        
        tick_locp.loc[t_lon_loc, 'Label'] = [adjust.format_grid_label(V, Uint, Precision) 
                                             for V in tick_values_lon]

        ## 3 配置格式
        if UseWESN is True:
            new_labels = []
            for i, d in tick_locp.iterrows():
                label = d['Label']

                if d['Location'] in ['Bottom', 'Top']:
                    label = label[1:] + 'W' if label[:1] == '-' else label if label == '0°' else label[1:] + 'E'
                else:
                    label = label[1:] + 'S' if label[:1] == '-' else label if label == '0°' else label[1:] + 'N'
                    
                new_labels.append(label)
            
            tick_locp['Label'] = new_labels
        else:
           tick_locp['Label'] = tick_locp['Label'].apply(lambda x: x[1:] if '+' == x[:1] else x)
        
        # 4 确定文本标注方向
        have = tick_locp['Angle'].apply(adjust.hor_ver_adjust)
        tick_locp.loc[:, ['Horizontal','Vertical']] = have.to_list()

        # 步骤三：绘制刻度并添加文本
        
        ## 0 配置可见性
        visible = []
        if ShowLeft:
            visible.append('Left')
        if ShowBottom:
            visible.append('Bottom')
        if ShowRight:
            visible.append('Right')
        if ShowTop:
            visible.append('Top')
        
        tick_locp['Visible'] = False
        tick_locp.loc[tick_locp['Location'].isin(visible), 'Visible'] = True
        
        frame_info = {}
        for i, d in tick_locp.iterrows():
            if d['Visible'] is False:
                tc = lc = 'none'
            else:
                tc = tickcolor
                lc = labelcolor

            tk = self.Axes.plot([d['LON0'], d['LON1']], [d['LAT0'], d['LAT1']], 
                                lw = tickwidth, c = tc)

            tx = self.Axes.text(d['LON2'], d['LAT2'], d['Label'],
                                font = font_prop, color = lc, 
                                ha = d['Horizontal'], va = d['Vertical'])
            
            loc = d['Location']
            if loc not in frame_info:
                frame_info[loc] = []
            frame_info[loc].append(tk + [tx])
        
        frame = plot_frame.Collection[0]
        cltbase.auto_scale(self.Axes) 
        
        return frame, frame_info
    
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
        loc = utils.get_loc(LOC)
        if FontSize is None:
            FontSize = Width * 150

        left, bottom, right, top = self.FrameFeature.Boundary
        wid = (right - left)
        hei = (top - bottom)
        
        corner = (left + wid * loc[0], bottom + hei * loc[1])
        width = Width * wid
        
        create = CreateCompass(corner, width, Font, FontSize, FontPROP, Color)
        styles = [s for s in dir(create) if 'GMA' in s]

        ## 获取指北针形状和字体
        if Style in styles:
            compasses, texts = getattr(create, Style)()
        else:
            raise error.PlotError(errors = Style, ll_sels = styles)
        

        sub_ax = self._add_sub_ax_()

        for compass in compasses:
            self.Axes.add_collection(compass)

        for text in texts:    
            self.Axes.add_artist(text)

        cltbase.auto_scale(self.Axes) 
        
        return compasses, texts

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
        loc = utils.get_loc(LOC)

        left, bottom, right, top = self.FrameFeature.Boundary
        wid = (right - left)
        hei = (top - bottom)
        
        corner = (left + wid * loc[0], bottom + hei * loc[1])
        width = Width * wid

        create = CreateScaleBar(corner, width, self.BaseMapProj, BarUnit, Precision,
                                Font, FontSize, FontPROP, Color)
        
        styles = [s for s in dir(create) if 'GMA' in s]

        ## 获取指北针形状和字体
        if Style in styles:
            bars, texts = getattr(create, Style)(SpindleWidth, ScaleHeight, SubSCAScaling)
        else:
            raise error.PlotError(errors = Style, ll_sels = styles)         
        
        for bar in bars:
            self.Axes.add_collection(bar)
        for text in texts:    
            self.Axes.add_artist(text)

        cltbase.auto_scale(self.Axes) 
        
        return bars, texts
    
    def AddDataSetDiscrete(self, GMADataSet, Bands = None, CMap = None, ForcedZoom = True, UseDataRange = None,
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
            only_pro = kwargs.pop('OnlyForPreview')
        else:
            only_pro = False
            
        plot_ds = PlotDataSet(GMADataSet, self.BaseMapProj, self.WorldFeature, self.Axes, Bands, 
                              ForcedZoom, OnlyForPreview = only_pro, **kwargs)

        im = plot_ds.plot_discrete(CMap, UseDataRange, Zorder, **kwargs)

        cltbase.auto_scale(self.Axes)

        return plot_ds
    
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
            only_pro = kwargs.pop('OnlyForPreview')
        else:
            only_pro = False

        plot_ds = PlotDataSet(GMADataSet, self.BaseMapProj, self.WorldFeature, self.Axes, Bands, 
                              ForcedZoom, OnlyForPreview = only_pro, **kwargs)
        
        im = plot_ds.plot_classify(CMap, Remap, Method, Labels, Zorder,**kwargs)

        self.PlotX.append(plot_ds)

        cltbase.auto_scale(self.Axes)

        return plot_ds
    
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

        if 'OnlyForPreview' in kwargs:
            only_pro = kwargs.pop('OnlyForPreview')
        else:
            only_pro = False
        
        plot_f = PlotFeature(GMAFeature, self.BaseMapProj, self.WorldFeature, self.Axes, 
                             OnlyForPreview = only_pro)

        plot_f.Plot(FaceColor = FaceColor, Hatch = Hatch, LineColor = LineColor,
                   LineStyle = LineStyle, LineWidth = LineWidth, PointSize = PointSize, 
                   PointMarker = PointMarker, Label = Label, FieldName = FieldName,
                   Connector = Connector, Zorder = Zorder, **kwargs)

        self.PlotX.append(plot_f)
        
        cltbase.auto_scale(self.Axes)  

        return plot_f
     
    def __str__(self):  
        return f'<{self.__class__.__name__}:{self.BaseMapProj.Name}>'
    
    def __repr__(self):
        return f'<{self.__class__.__name__}:{self.BaseMapProj.Name}>'   
        
 