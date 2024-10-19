# -*- coding: utf-8 -*-

# from .feature import *
from . import utils, cltbase
from .base import Layer, SpatRef, Feature, np, pd

class PlotLUtils:
    '''通用图层绘制'''
    
    def __init__(self, GMALayer, Axes = None, BaseMapProj = 'WGS84', ExtentFeature = None, 
                 AutoSimplify = True, **kwargs):
         
        if isinstance(GMALayer, Layer):
            self.GMALayer = GMALayer
        else:
            raise TypeError('Please enter a gma layer.')
            
        self._plot_ly_name = self.GMALayer.Name
        
        # 绘图坐标系
        self.BaseMapProj = SpatRef(BaseMapProj)
            
        # 生成世界边界
        if isinstance(ExtentFeature, Feature):
            self.WorldFeature = ExtentFeature.Reproject('WGS84')
        else:
            self.WorldFeature = self.BaseMapProj.GetUseFeatureInWGS84()
            
        self.Axes = utils.INITAxes(Axes, **kwargs)
   
        # 生成绘图 Layer
        self._gen_plot_Layer_(AutoSimplify) 

    def __str__(self):  
        return f'<{self.__class__.__name__}:{self._plot_ly_name}>'
    
    def __repr__(self):
        return f'<{self.__class__.__name__}:{self._plot_ly_name}>'  

    def _gen_plot_Layer_(self, AutoSimplify):
        '''生成绘图图层'''
    
        ## 0.简化
        GeomType = self.GMALayer.GeomType.lower()
 
        if AutoSimplify and 'polygon' in GeomType:
    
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
          
class PlotLayer(PlotLUtils):
    
    def __init__(self, GMALayer, Axes = None, BaseMapProj = 'WGS84', ExtentFeature = None, 
                 AutoSimplify = True, **kwargs):

        super().__init__(GMALayer, Axes, BaseMapProj, ExtentFeature, AutoSimplify, **kwargs)
        
        self.GeomOptInfo = pd.DataFrame(columns = cltbase.GeomOptInfoNames, dtype = 'object')
        self.TextOptInfo = pd.DataFrame(columns = cltbase.TextOptInfoNames, dtype = 'object')
        self.FTOptInfos = []
        
    def Plot(self, FaceColor = '#BED2FF', Hatch = None, LineColor = '#B2B2B2',
             LineStyle = None, LineWidth = 0.5, PointSize = 0.5, PointMarker = None, 
             Label = None, FieldName = None, Connector = '', Zorder = None, 
             **kwargs):

        '''绘制矢量图层'''
        Zorder = utils.GetZorder(Zorder)
        
        self.FTOptInfos = [cltbase.FTOptInfo(FT, i) for i, FT in enumerate(self.GMALayer)
                           if not FT.IsEmpty()]
        
        PlotOpt = [FTOptI.GeomOpt(
                      FaceColor = FaceColor, Hatch = Hatch, LineColor = LineColor,
                      LineStyle = LineStyle, LineWidth = LineWidth,
                      PointSize = PointSize, PointMarker = PointMarker, Label = Label,
                      FieldName = FieldName, Connector = Connector, **kwargs
                      ) for FTOptI in self.FTOptInfos]

        self.GeomOptInfo = pd.DataFrame(PlotOpt, 
                                        columns = cltbase.GeomOptInfoNames,
                                        dtype = 'object'
                                        )
        
        PlotOI = cltbase.PlotGeom(self.GeomOptInfo, self.Axes)
        PlotOI._Plot(zorder = Zorder, **kwargs)

        return PlotOI
    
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
            
        Returns
        ----------
        A list of matplotlib.text.Text.

        '''
        
        Zorder = utils.GetZorder(Zorder)

        if self.FTOptInfos == []:
            self.FTOptInfos = [cltbase.FTOptInfo(FT, i) for i, FT in enumerate(self.GMALayer)]
 
        TextOpt = [FTOptI.TextOpt(
                      Label = Label, FieldName = FieldName, Connector = Connector, 
                      Position = Position, Select = Select, Offset = Offset, 
                      FontColor = FontColor, Font = Font, FontSize = FontSize,
                      FontPROP = FontPROP, **kwargs
                      ) for FTOptI in self.FTOptInfos]
        
        self.TextOptInfo = pd.DataFrame(TextOpt, 
                                        columns = cltbase.TextOptInfoNames,
                                        dtype = 'object'
                                        )
        
        self.GeomOptInfo['Labels'] = self.TextOptInfo['Labels']
        
        # 添加标注
        PlotOI = cltbase.PlotText(self.TextOptInfo, self.Axes)
        PlotOI._Label(zorder = Zorder)
        
        return PlotOI

