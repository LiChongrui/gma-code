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
            
        self.Axes = INITAxes(Axes, **kwargs)
        
        # 绘图坐标系
        if isinstance(BaseMapProj, SpatRef):
            self.BaseMapProj = BaseMapProj
        else: 
            self.BaseMapProj = SpatRef(BaseMapProj)

        # 生成世界边界
        if isinstance(ExtentFeature, Feature):
            self.WorldFeature = ExtentFeature
        else:
            self.WorldFeature = self.BaseMapProj.GetUseFeatureInWGS84()
            
        # 生成绘图 Layer    
        
        self._GenPlotLayer(AutoSimplify) 

        self.DrawFeatureCount = self.GMALayer.FeatureCount
        # self.DrawFeatureInfo = list(self.GMALayer)

        self.Texts = []
        self.Labels = [''] * self.DrawFeatureCount
        self.POptions = []
        self.Artist = [] 
        
        self.PlotF = []
        
        
    def _GenPlotLayer(self, AutoSimplify):
        '''生成绘图图层'''
        
        TempFile = []
        
        ## 1. 裁剪矢量
        self.GMALayer = self.GMALayer.Clip(self.WorldFeature.ToLayer())
        TempFile.append(self.GMALayer._GDALDataSet.GetDescription())
        
        ## 2.裁剪矢量
        if AutoSimplify != False:
        
            SQLQuery = f'''
                        SELECT
                            ST_Simplify(geom, 
                                        MIN(ST_MaxX(geom) - ST_MinX(geom), 
                                            ST_MaxY(geom) - ST_MinY(geom))/400
                                        ),
                            *
                        FROM {self.GMALayer.Name}
                        '''
            self.GMALayer = self.GMALayer.SQLQuery(SQLQuery)
            TempFile.append(self.GMALayer._GDALDataSet.GetDescription())
            
        ## 3.重投影矢量  
        self.GMALayer = self.GMALayer.Reproject(self.BaseMapProj)
        TempFile.append(self.GMALayer._GDALDataSet.GetDescription())
        
        ## 4.清理 NULL 要素
        self.GMALayer = self.GMALayer.SelectWhere('geom IS NOT NULL')
        
        ## 5.清除临时文件
        for tf in TempFile:
            gdal.Unlink(tf)
        
    def _GetLabelFromField(self, FieldName, Connector = ''):
        '''从字段中获取标注'''
        
        FN = self.GMALayer.FieldsInfo['Field Name'].to_list()
        
        if isinstance(FieldName, (tuple, list, set, pd.Index)):
            FieldName = list(FieldName)
        else:
            FieldName = [str(FieldName)]
            
        if (set(FieldName) <= set(FN)) == False:
            raise ValueError(f'Field "{list(set(FieldName)-set(FN))}" does not exist!')   
     
        LS = []

        for FT in self.GMALayer:
            Fields = FT.Fields
            Label = str(Connector).join([str(Fields[F]) if Fields[F] is not None else ''
                                         for F in FieldName])
            LS.append(Label)    
            
        return LS            

    def _GetLabelList(self, Labels, FieldName, Connector = ''):
        '''获取标注列表'''
        if Labels is None and FieldName is None:
            LS = self.Labels
        elif Labels is not None:
            if isinstance(Labels, str):
                LS = [Labels] * self.DrawFeatureCount
            elif isinstance(Labels, Iterable):
                LS = list(Labels)
                if len(LS) < self.DrawFeatureCount:
                    LS = LS + [''] * (self.DrawFeatureCount - len(LS))
                else:
                    LS = LS[:self.DrawFeatureCount]  
            else:
                LS = [str(Labels)] * self.DrawFeatureCount
        else:
            LS = self._GetLabelFromField(FieldName, Connector)
            
        return LS

class PlotLayer(PlotLUtils):
    
    def __init__(self, GMALayer, Axes = None, BaseMapProj = 'WGS84', ExtentFeature = None, 
                 AutoSimplify = True, **kwargs):

        super().__init__(GMALayer, Axes, BaseMapProj, ExtentFeature, AutoSimplify, **kwargs)
        
        
    def Plot(self, FaceColor = '#BED2FF', Hatch = None, LineColor = '#B2B2B2',
             LineStyle = None, LineWidth = 0.5,  PointColor = '#BED2FF', 
             PointSize = 0.5, PointMarker = None, Labels = None,
             FieldName = None, Connector = '', Zorder = None, **kwargs):
        '''绘制矢量图层'''
        
        # 记录 Labels
        self.Labels = self._GetLabelList(Labels, FieldName, Connector)

        for i, FT in enumerate(self.GMALayer):
            if FT._OGRGeometryRef is None:
                print(i, FT)
            continue

            LType = FT.GeomType.lower()
 
            if 'polygon' in LType:

                FC, EC, H, LS, LW = iGetPolygonPROP(i, FaceColor, LineColor, Hatch, LineStyle, LineWidth)

                PlotF = PlotFPolygon(FT, self.Axes)
                ART = PlotF.Plot(FaceColor = FC, LineColor = EC, Hatch = H, LineStyle = LS, 
                                 LineWidth = LW, Zorder = Zorder) 
                self.POptions.append([FC, EC, H, LS, LW])    

            elif 'line' in LType:
                FC, EC, H, LS, LW = iGetPolygonPROP(i, FaceColor, LineColor, Hatch, LineStyle, LineWidth)
                
                PlotF = PlotFLine(FT, self.Axes)
                ART = PlotF.Plot(LineColor = EC, LineStyle = LS, LineWidth = LW, Zorder = Zorder)                
                self.POptions.append([FC, EC, H, LS, LW])  
                
            else:
                C, S, M = iGetPointPROP(i, PointColor, PointSize, PointMarker)
                PlotF = PlotFPoint(FT, self.Axes)
    
                ART = PlotF.Plot(Color = C, Size = S, Marker = M, Zorder = Zorder)
                
                self.POptions.append([C, S, M])    
                
            self.Artist.append(ART)
            self.PlotF.append(PlotF)
            
        SetExtent(self.Axes)  
        
        return self.Artist
    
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
   
        self.Labels = self._GetLabelList(Labels, FieldName, Connector)
        
        for i, PlotF in enumerate(self.PlotF):
            iFontP = iGetFontPROP(i, Font, FontSize, FontPROP)
            iOffset = iGetOffset(i, Offset)
            T = PlotF.AddLabel(Label = self.Labels[i], Connector = Connector, Color = iGetColor(i, Color),
                               Position = Position, Select = Select, FontPROP = iFontP, 
                               Zorder = Zorder, Offset = iOffset)
            self.Texts.append(T)

        SetExtent(self.Axes)  
            
        return self.Texts    
    
    
 