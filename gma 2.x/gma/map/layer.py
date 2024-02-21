# -*- coding: utf-8 -*-

from .feature import *
from ..algos.dataio.veds import Layer
from ..algos.core.check import ValueType
from .exspat import SpatRef
from ..algos.core.iplib import gdal

class PlotLUtils:
    '''通用图层绘制'''
    
    def __init__(self, GMALayer, Axes = None, BaseMapProj = 'WGS84', ExtentFeature = None, 
                 AutoSimplify = True, **kwargs):
         
        if isinstance(GMALayer, Layer):
            self.GMALayer = GMALayer
        else:
            raise TypeError('Please enter a gma layer.')
   
        self.GeomType = self.GMALayer.GeomType
        
        # 绘图坐标系
        self.BaseMapProj = SpatRef(BaseMapProj)
            
        self.Axes = INITAxes(Axes, **kwargs)
        
        # 生成世界边界
        if isinstance(ExtentFeature, Feature):
            self.WorldFeature = ExtentFeature.Reproject(self.BaseMapProj)
        else:
            self.WorldFeature = self.BaseMapProj.GetUseFeature()
            
        # 生成绘图 Layer    
        self._GenPlotLayer(AutoSimplify) 

        self.DrawFeatureCount = self.GMALayer.FeatureCount
        
        self.OptInfo = pd.DataFrame('', index = range(self.DrawFeatureCount),
                                    columns = OptInfoNames, dtype = 'object',
                                    )

    def _GenPlotLayer(self, AutoSimplify):
        '''生成绘图图层'''

        ## 1.简化
        if AutoSimplify != False:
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
            SQLExpr = f'''
                        SELECT 
                             CASE 
                                WHEN ST_NPoints(geom) > 20 THEN ST_Simplify(geom, {TO})
                                ELSE geom
                             END AS geom, *     
                        FROM "{self.GMALayer.Name}" 
                        '''
            self.GMALayer = self.GMALayer.SQLQuery(SQLExpr)
            
        ## 2.重投影
        self.GMALayer = self.GMALayer.Reproject(self.BaseMapProj)
        
        ## 3.裁剪(裁剪更慢，所以放后面)
        self.GMALayer = self.GMALayer.Clip(self.WorldFeature.ToLayer())

        ## 4.清理 NULL 要素
        # self.GMALayer = self.GMALayer.SelectWhere('geom IS NOT NULL')
        
    def _GetLables(self, Labels = None, FieldName = None, Connector = ''):
        '''生成标注'''

        if FieldName is not None:
            if isinstance(FieldName, (tuple, list, set, pd.Index)):
                FieldName = list(FieldName)
            else:
                FieldName = [str(FieldName)]
            
            FN = self.GMALayer.FieldsInfo['Field Name'].to_list()
            if (set(FieldName) <= set(FN)) == False:
                raise ValueError(f'Field "{list(set(FieldName)-set(FN))}" does not exist!')
                
            AT = self.GMALayer.AttributeTable[FieldName].astype(str)
            
            Labels = eval('+'.join([f'AT["{fn}"]' for fn in FieldName]).replace('+', 
                                                                                '+"{str(Connector)}"+'))
        elif Labels is None:
            Labels = [''] * self.DrawFeatureCount 
        else:
            if isinstance(Labels, Iterable) and isinstance(Labels, str) == False:
                Labels = list(Labels)
                if len(Labels) < self.DrawFeatureCount:
                    Labels = Labels + [''] * (self.DrawFeatureCount - len(Labels))
                else:
                    Labels = Labels[:self.DrawFeatureCount]                    
            else:
                Labels = [str(Labels)] * self.DrawFeatureCount
        
        return Labels

class PlotLayer(PlotLUtils):
    
    def __init__(self, GMALayer, Axes = None, BaseMapProj = 'WGS84', ExtentFeature = None, 
                 AutoSimplify = True, **kwargs):

        super().__init__(GMALayer, Axes, BaseMapProj, ExtentFeature, AutoSimplify, **kwargs)
        
    def Plot(self, FaceColor = '#BED2FF', Hatch = None, LineColor = '#B2B2B2',
             LineStyle = None, LineWidth = 0.5,  PointColor = '#BED2FF', 
             PointSize = 0.5, PointMarker = None, Labels = None,
             FieldName = None, Connector = '', Zorder = None, **kwargs):
        '''绘制矢量图层'''
        
        Zorder = GetZorder(Zorder)
        Labels = self._GetLables(Labels, FieldName, Connector) 
        
        PlotOpt = []
        for i, FT in enumerate(self.GMALayer):
            LType = FT.GeomType.lower()
            ELECollection = FT._ELEGeometry
            
            FC, EC, H, LS, LW = iGetPolygonPROP(i, FaceColor, LineColor, Hatch, LineStyle, LineWidth)
            
            if 'polygon' in LType:
                PlotF = PlotFPolygon(FT, self.Axes)
                Collection = PlotF.Plot(FaceColor = FC, LineColor = EC, Hatch = H, LineStyle = LS, LineWidth = LW, 
                                          Label = Labels[i], Zorder = Zorder, **kwargs)
            elif 'line' in LType:
                PlotF = PlotFLine(FT, self.Axes)
                Collection = PlotF.Plot(LineColor = EC, LineStyle = LS, LineWidth = LW,
                                        Label = Labels[i], Zorder = Zorder, **kwargs)                
            else:
                C, S, M = iGetPointPROP(i, PointColor, PointSize, PointMarker)
                PlotF = PlotFPoint(FT, self.Axes)
                Collection = PlotF.Plot(Color = C, Size = S, Marker = M, Label = Labels[i], 
                                        LineColor = EC, LineStyle = LS, LineWidth = LW,
                                        Zorder = Zorder, **kwargs)
            PlotOpt.append(PlotF.OptInfo)
            # self.Axes.add_collection(Collection)
            
        # 记录 Labels
        self.OptInfo = pd.concat(PlotOpt, ignore_index = True)
        self.OptInfo['Labels'] = Labels   

        return self.OptInfo
    
    def AddLabel(self, Labels = None, FieldName = None, Connector = '', Position = 'Gravity',                  
                 Select = 0, Offset = (0, 10), Color = 'black', Font = None, FontSize = 9,
                 FontPROP = {}, Zorder = None):
        '''
        Label the polygon layer.

        **Optional
        ----------
        Labels = str or None. Default None.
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

        Offset = float, tuple or list. Default (0, 10).
            Pixel offset in (X, Y) from the center of the point. If a list of (X, Y) tuples is provided, 
            a different offset is applied for each point. If it is a single value, then X = Y.

        Color = str, list, tuple or None. Default 'black'.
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
        
        # 是否重新更新标注
        if ((Labels is None) & (FieldName is None)) == False:
            self.OptInfo['Labels'] = self._GetLables(Labels, FieldName, Connector)
        
        Texts = []

        for i, (PlotF, Label) in self.OptInfo[['PlotFs', 'Labels']].iterrows():
            iFontP = iGetFontPROP(i, Font, FontSize, FontPROP)
            iOffset = iGetOffset(i, Offset)
            T = PlotF.AddLabel(Label = Label, Connector = Connector, Color = iGetColor(i, Color),
                               Position = Position, Select = Select, FontPROP = iFontP, 
                               Zorder = Zorder, Offset = iOffset)
            Texts.append(T)
            
        self.OptInfo['MatTexts'] = Texts

        SetExtent(self.Axes)  
            
        return Texts
