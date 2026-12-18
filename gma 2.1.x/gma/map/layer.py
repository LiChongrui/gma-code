# -*- coding: utf-8 -*-

# from .feature import *
from . import utils, cltbase
from .base import Layer, SpatRef, Feature, np, pd, Iterable

class PlotLUtils:
    '''通用图层绘制'''
    
    def __init__(self, GMALayer, Axes = None, BaseMapProj = 'WGS84', ExtentFeature = None, 
                 AutoSimplify = True, **kwargs):
         
        if isinstance(GMALayer, Layer):
            self.GMALayer = GMALayer
        else:
            raise TypeError('Please enter a gma layer.')

        self._plot_item_type = utils.ResetGeomType(self.GMALayer.GeomType)
        
        # 绘图坐标系
        self.BaseMapProj = SpatRef(BaseMapProj)
            
        # 生成世界边界
        if isinstance(ExtentFeature, Feature):
            self.WorldFeature = ExtentFeature.Reproject('WGS84')
        else:
            self.WorldFeature = self.BaseMapProj.GetUseFeatureInWGS84()

        OnlyForPreview = kwargs.get('OnlyForPreview', False)

        # 生成绘图 Layer
        self._gen_plot_Layer_(AutoSimplify, OnlyForPreview) 
        
        # 设置 Feature
        self.OptInfo = pd.DataFrame(columns = cltbase.OptInfoNames, dtype = 'object')
        self._set_features_()
        self.SelNum = len(self.OptInfo)
 
        self.Axes = utils.INITAxes(Axes, **kwargs)

    def _set_features_(self):
        
        if self.OptInfo.empty is False:
            self.OptInfo = pd.DataFrame(columns = self.OptInfo.columns, dtype = 'object')
            
        FTOptInfos = [[FT, i, utils.ResetGeomType(FT.GeomType)] for i, FT in enumerate(self.GMALayer)
                      if not FT.IsEmpty()]   
        if FTOptInfos:
            self.OptInfo[['Features', 'SelID', 'GeomTypes']] = FTOptInfos
        
    def __str__(self):  
        return f'<{self.__class__.__name__}:{self.GMALayer.Name}>'
    
    def __repr__(self):
        return f'<{self.__class__.__name__}:{self.GMALayer.Name}>'  

    def _gen_plot_Layer_(self, AutoSimplify = False, OnlyForPreview = False):
        '''生成绘图图层'''

        ## 0.简化
        if AutoSimplify and 'polygon' in self._plot_item_type.lower():
    
            B0 = self.GMALayer.Boundary
            B1 = self.BaseMapProj.AeraOfUse
            
            FM = len(self.GMALayer) * 4
            if FM < 2500:
                FM = 2500
            elif FM >= 20000:
                FM = 20000

            TO = np.ma.masked_values(np.abs([B0[2] - B0[0], B0[3] - B0[1], 
                                             B1[2] - B1[0], B1[3] - B1[1]]), 
                                     0).min() / FM
            GeomCol = self.GMALayer._geom_col
            SQLExpr = f'''
                        SELECT 
                             CASE
                                WHEN ST_NPoints({GeomCol}) > 20 
                                    THEN ST_Simplify({GeomCol}, {TO})
                                ELSE {GeomCol}
                             END AS geom, *     
                        FROM "{self.GMALayer.Name}" 
                        '''
            self.GMALayer = self.GMALayer.SQLQuery(SQLExpr)

        if self.GMALayer.Projection == '':
            return
        
        if OnlyForPreview:
            return
        
        ## 裁剪和投影
        if self.BaseMapProj == self.GMALayer.SpatRef:
            LayerBou = self.GMALayer.Boundary
            WorldBou = self.WorldFeature.Reproject(self.BaseMapProj).Boundary
            if (LayerBou[0] < WorldBou[0]) or (LayerBou[1] < WorldBou[1]) \
                or (LayerBou[2] > WorldBou[2]) or (LayerBou[3] > WorldBou[3]):
                self.GMALayer = self.GMALayer.Clip(self.WorldFeature.ToLayer())
        elif self.BaseMapProj._central_longitude == self.GMALayer.SpatRef._central_longitude:
            self.GMALayer = self.GMALayer.Clip(self.WorldFeature.ToLayer())
            self.GMALayer = self.GMALayer.Reproject(self.BaseMapProj)
        else:
            GMALayerBOU = self.GMALayer.Extent()
            DataBOULY = self.WorldFeature.ToLayer().Clip(GMALayerBOU)
            self.GMALayer = self.GMALayer.Clip(DataBOULY)
            self.GMALayer = self.GMALayer.Reproject(self.BaseMapProj)
     
    def _get_labels_(self, Label = None, FieldName = None, Connector = ''):
        
        if Label is not None:
            Labels = utils.GetItems(Label, self.SelNum)
        elif FieldName is None:
            Labels = ''
        else:
            LayerFieldNames = self.GMALayer.FieldNames
            if isinstance(FieldName, str):
                if FieldName in LayerFieldNames:
                    FieldName = [FieldName]
                else:
                    raise ValueError(f'Fields "{FieldName}" is not exist!')
            elif isinstance(FieldName, Iterable):
                for fn in FieldName:
                    if fn not in LayerFieldNames:
                       raise ValueError(f'Fields "{fn}" is not exist!')
                FieldName = list(FieldName)
            else:
                raise ValueError(f'Fields "{FieldName}" are not all exist!')

            LayerAT = self.GMALayer.ToDataFrame().loc[self.OptInfo['SelID'].values]
            Labels = LayerAT[FieldName[0]].astype(str)
            for n in FieldName[1:]:
                Labels = Labels.str.cat(LayerAT[n].astype(str), sep = str(Connector))
   
        return Labels

    def _get_locs_(self, Position = 'Gravity', Select = 0):
        
        Selects = utils.GetSelects(Select, self.SelNum)
        Positions = utils.GetPositionFuns(Position, self.SelNum)

        LOCs = []
        for (i, ft), sel, pos in zip(self.OptInfo['Features'].items(),
                                     Selects, Positions):

            GeomCount = ft.GeometryCount
            if GeomCount > 1:
                
                cal_fun = 'area' if 'polygon' in ft.GeomType.lower() else 'length'
                cal_res = np.argsort([getattr(geom, cal_fun) for geom in ft._geom])[::-1]
                cal_res = cal_res[sel].tolist()
                
                loci = [getattr(ft._geom.get_sub_geom(si), pos)[0]
                        for si in cal_res]
            else:
                loci = [getattr(ft._geom, pos)[0]]
            
            LOCs.append(loci)
                
        return LOCs

class PlotLayer(PlotLUtils):
    
    def __init__(self, GMALayer, Axes = None, BaseMapProj = 'WGS84', ExtentFeature = None, 
                 AutoSimplify = True, **kwargs):

        super().__init__(GMALayer, Axes, BaseMapProj, ExtentFeature, AutoSimplify, **kwargs)
        
    
    def Plot(self, FaceColor = '#BED2FF', Hatch = None, LineColor = '#B2B2B2',
             LineStyle = None, LineWidth = 0.5, PointSize = 0.5, PointMarker = None, 
             Label = None, FieldName = None, Connector = '', Zorder = None, 
             **kwargs):

        '''绘制矢量图层'''
        Zorder = utils.GetZorder(Zorder)
 
        self.OptInfo['Labels'] = self._get_labels_(Label, FieldName, Connector)
        
        GeomPROPs = utils.GetGeomPROPs(FaceColor, LineColor, Hatch, LineStyle, LineWidth, PointSize, PointMarker, 
                                       self.SelNum, **kwargs)
        
        for i, n in enumerate(cltbase.GeomStyleNames):
            self.OptInfo[n] = GeomPROPs[i]
        
        self.PlotGeom = cltbase.PlotGeom(self.OptInfo, self.Axes)
        self.PlotGeom._Plot(zorder = Zorder, **kwargs)

        return self.PlotGeom

    def AddLabel(self, Label = None, FieldName = None, Connector = '', Position = 'Gravity',                  
                 Select = 0, Offset = (0, 0), FontColor = 'black', Font = None, FontSize = 9,
                 FontPROP = {}, Zorder = None, **kwargs):
        '''
        Label the polygon layer.

        **Optional
        ----------
        Label = str or None. Default None.
            Manually set the feature labels. The number should be the same as the number of layer features.
            Otherwise, the shortfall will be assigned as null. Default(None) no labels.
        
        FieldName = list, str or None. Default None.
            Layer field used to configure the label. If 'FieldName' is configured, 'Labels' will be disabled.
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
        A list of matplotlib.text.Text.

        '''
        
        Zorder = utils.GetZorder(Zorder)

        if Label is not None or FieldName is not None:
            self.OptInfo['Labels'] = self._get_labels_(Label, FieldName, Connector)
  
        ### 参数
        FontPROPs = utils.GetFontPROPs(Font, FontSize, FontPROP, SelNum = self.SelNum)
        FontColors = utils.GetColorsInHex(FontColor, SelNum = self.SelNum, **kwargs)
        Offsets = utils.GetOffsets(Offset, SelNum = self.SelNum)
        LOCs = self._get_locs_(Position, Select)
        
        self.OptInfo['FontPROPs'] = FontPROPs
        self.OptInfo['FontColors'] = FontColors
        self.OptInfo['Offsets'] = Offsets
        self.OptInfo['LOCs'] = LOCs

        # 添加标注
        self.PlotText = cltbase.PlotText(self.OptInfo, self.Axes)
        self.PlotText._Label(zorder = Zorder, **kwargs)
        
        return self.PlotText
    