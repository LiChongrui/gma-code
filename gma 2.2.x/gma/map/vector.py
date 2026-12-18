# -*- coding: utf-8 -*-

# from .feature import *
from . import utils, cltbase
from .base import Layer, Feature, np, pd, error

class PlotVectorUtils:

    def __init__(self, BaseMapProj, WorldFeature, Axes, **kwargs):

        self.Axes = Axes
        # 绘图坐标系
        self.BaseMapProj = BaseMapProj
            
        # 生成世界边界
        self.WorldFeature = WorldFeature

    def _get_locs_(self, Position = 'Gravity', Select = 0):
        
        selects = utils.get_selects(Select, self.SelNum)
        positions = utils.get_position_funs(Position, self.SelNum)

        locs = []

        for ft, gtype, sel, pos in zip(self.OptInfo['Features'], self.OptInfo['GeomTypes'], selects, positions):   
            g_count = ft.GeometryCount
            if g_count > 1:
                cal_fun = 'area' if 'Polygon' not in gtype else 'length'
                cal_res = np.argsort([getattr(geom, cal_fun) for geom in ft._geom])[::-1]
                cal_res = cal_res[sel].tolist()
                
                loci = [getattr(ft._geom.get_sub_geom(si), pos)[0]
                        for si in cal_res]
            else:
                loci = [getattr(ft._geom, pos)[0]]

            locs.append(loci)
    
        return locs
    
    def _set_features_(self, plot_item):
        
        self.OptInfo = pd.DataFrame(columns = cltbase.OPT_INFO_NAMES, dtype = 'object')
            
        ft_opt_infos = [[ft, i, utils.reset_gtype(ft.GeomType)] for i, ft in enumerate(plot_item)
                        if not ft.IsEmpty()]
        if ft_opt_infos:
            self.OptInfo[['Features', 'SelID', 'GeomTypes']] = ft_opt_infos
        
        self.SelNum = len(self.OptInfo)

    def _gen_plot_item_(self, gma_item, only_for_preview = False):
        '''生成绘图图层'''
        if gma_item.Projection == '':
            return gma_item
        
        if only_for_preview:
            return gma_item
        
        if self.WorldFeature is None:
            return gma_item
        
        ## 裁剪和投影
        if self.BaseMapProj == gma_item.SpatRef:
            layer_w, layer_s, layer_e, layer_n = gma_item.Boundary
            world_w, world_s, world_e, world_n = self.WorldFeature.Reproject(self.BaseMapProj).Boundary
            if (layer_w < world_w) or (layer_s < world_s) or (layer_e > world_e) or (layer_n > world_n):
                gma_item = gma_item.Intersection(self.WorldFeature)

        elif self.BaseMapProj._central_longitude == gma_item.SpatRef._central_longitude:
            gma_item = gma_item.Intersection(self.WorldFeature)
            gma_item = gma_item.Reproject(self.BaseMapProj)
        else:
            ext = gma_item.Extent()
            bou = self.WorldFeature.ToLayer().Intersection(ext)
            bou0 = bou.GetFeature() if isinstance(gma_item, Feature) else bou
            gma_item = gma_item.Intersection(bou0)
            gma_item = gma_item.Reproject(self.BaseMapProj)
        
        return gma_item
    
    def _get_labels_(self, Label = None, FieldName = None, Connector = ''):
        
        if Label is not None:
            labels = utils.get_items(Label, self.SelNum)
        elif FieldName is None:
            labels = ''
        else:
            if getattr(self, 'GMALayer', None):
                sel_field_name = self.GMALayer._get_sel_fields_(FieldName)
                all_field_name = self.GMALayer.FieldNames
            else:
                sel_field_name = self.GMAFeature._get_sel_fields_(FieldName)
                all_field_name = self.GMAFeature._feature_defn.field_names

            ids = dict(zip(all_field_name, range(len(all_field_name))))

            sel_field_name_id = [ids[n] for n in sel_field_name]
            un_id = set(sel_field_name_id)

            conn = str(Connector)

            def fun(ft):
                fids = {i:str(ft[i]) for i in un_id}
                return conn.join([fids[i] for i in sel_field_name_id])
            
            labels = self.OptInfo['Features'].apply(fun)

        return labels
    
    def Plot(self, FaceColor = '#BED2FF', Hatch = None, LineColor = '#B2B2B2',
             LineStyle = None, LineWidth = 0.5, PointSize = 0.5, PointMarker = None, 
             Label = None, FieldName = None, Connector = '', Zorder = None, 
             **kwargs):

        '''绘制矢量图层'''
        zorder = utils.get_zorder(Zorder)
 
        self.OptInfo['Labels'] = self._get_labels_(Label, FieldName, Connector)
        
        geom_props = utils.get_geom_props(FaceColor, LineColor, Hatch, LineStyle, LineWidth, PointSize, PointMarker, 
                                          self.SelNum, **kwargs)
        
        for i, n in enumerate(cltbase.GEOM_STYLE_NAMES):
            self.OptInfo[n] = geom_props[i]
        
        self.PlotGeom = cltbase.PlotGeom(self.OptInfo, self.Axes)
        self.PlotGeom.plot(zorder = zorder, **kwargs)

        return self.PlotGeom

    def AddLabel(self, Label = None, FieldName = None, Connector = '', Position = 'Gravity',                  
                 Select = 0, Offset = (0, 0), FontColor = 'black', Font = None, FontSize = 9,
                 FontPROP = {}, Zorder = None, **kwargs):
        '''
        Add label of the layer or feature.

        **Optional
        ----------
        Label = str or None. Default None.
            Manually set the feature labels. The number should be the same as the number of plotted items.
            Otherwise, the shortfall will be assigned as null. Default(None) no labels.
        
        FieldName = list, str or None. Default None.
            Field used to configure the label. If 'FieldName' is configured, 'Labels' will be disabled.
            Default(None) no labels.
        
        Connector = str. Default ''.
            If 'FieldName' configures more than one field, the fields are connected with this symbol.
            
        Position = str. Default 'Gravity'.
            Label position. Defaults at the center of gravity of the geometry. Currently supports 
            'Gravity', 'Geometric'.

        Select = list or int. Default 0.
            If there are multiple geometries in an feature. Then label in these geometry.(Sorted by
            area in descending order.)

        Offset = float, tuple or list. Default (0, 0).
            Pixel offset in (X, Y) from the center of the point. If a list of (X, Y) tuples is provided, 
            a different offset is applied for each point. If it is a single value, then X = Y.

        FontColor = str, list, tuple or None. Default 'black'.
            The label color. If it is a list, assign a different color to each label. If None,
            a random color will be generated. For more, see matplotlib.

        Font = str, list or None. Default None.
            The font of the label. If it is a list, assign a different font to each label.
            Default(None) depends on the matplotlib setting.
        
        FontSize = float or list. Default 9.
            The font size of the label. If it is a list, assign a different font size to each label.
            For more, see matplotlib.font_manager.FontProperties.

        FontPROP = dict or list. Default {}.
            The other font properties of the label. If it is a list, assign a different properties to each label.
            For more, see matplotlib.font_manager.FontProperties.
             
        Zorder = int or None. Default None.
            The layer order. Used to control the order of the layers. Default(None) depends on the
            matplotlib setting.
    
        **kwargs:
            Other parameters passed to matplotlib.text.Text.
            
        Returns
        ----------
        gma.map.cltbase.PlotText.

        '''
        
        zorder = utils.get_zorder(Zorder)

        if Label is not None or FieldName is not None:
            self.OptInfo['Labels'] = self._get_labels_(Label, FieldName, Connector)
  
        ### 参数
        font_props = utils.get_font_props(Font, FontSize, FontPROP, sel_num = self.SelNum)
        font_colors = utils.get_colors_in_hex(FontColor, sel_num = self.SelNum, **kwargs)
        offsets = utils.get_offsets(Offset, sel_num = self.SelNum)
        locs = self._get_locs_(Position, Select)
        
        self.OptInfo['FontPROPs'] = font_props
        self.OptInfo['FontColors'] = font_colors
        self.OptInfo['Offsets'] = offsets
        self.OptInfo['LOCs'] = locs

        # 添加标注
        self.PlotText = cltbase.PlotText(self.OptInfo, self.Axes)
        self.PlotText.plot(zorder = zorder, **kwargs)
        
        return self.PlotText
    
    def __str__(self):  
        return f'<{self.__class__.__name__}:{self._plot_item_type}>'
    
    def __repr__(self):
        return f'<{self.__class__.__name__}:{self._plot_item_type}>'  
    
class PlotLayer(PlotVectorUtils):
    
    def __init__(self, GMALayer, BaseMapProj, WorldFeature, Axes,
                 OnlyForPreview = False, **kwargs):
         
        if isinstance(GMALayer, Layer):
            self.GMALayer = GMALayer
        else:
            raise error.PlotError('Please enter a gma layer.')
        
        super().__init__(BaseMapProj, WorldFeature, Axes, **kwargs)

        self._plot_item_type = utils.reset_gtype(self.GMALayer.GeomType)
        
        # 生成绘图 Layer
        self.GMALayer = self._gen_plot_item_(self.GMALayer, OnlyForPreview) 
        
        # 设置 Feature
        self._set_features_(self.GMALayer)
        
class PlotFeature(PlotVectorUtils):

    def __init__(self, GMAFeature, BaseMapProj, WorldFeature, Axes, 
                 OnlyForPreview = False, **kwargs):
        
        if isinstance(GMAFeature, Feature):
            self.GMAFeature = GMAFeature
        else:
            raise error.PlotError('Please enter the gma Feature.')
        
        super().__init__(BaseMapProj, WorldFeature, Axes, **kwargs)

        self._plot_item_type = utils.reset_gtype(self.GMAFeature.GeomType)
        
        self.GMAFeature = self._gen_plot_item_(self.GMAFeature, OnlyForPreview)

        self._set_features_([self.GMAFeature])


    
    