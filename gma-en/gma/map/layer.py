# -*- coding: utf-8 -*-

from .feature import *

class PlotLUtils:
    '''通用图层绘制'''
    
    def __init__(self, GMALayer, Axes = None, FID = None, BaseMapProj = None, ExtentFeature = None, **kwargs):
        
        if isinstance(GMALayer, Layer):
            self.GMALayer = GMALayer
        else:
            raise TypeError('Please enter the gma layer.')
        self.GeomType = GMALayer.GeomType
            
        self.Axes = INITAxes(Axes, **kwargs)
        self.BaseMapProj = BaseMapProj
        
        self._INITProjInfo()
            
        # 记录需要绘制
        if FID is None:
            self.FID = np.arange(self.GMALayer.FeatureCount)
        else:
            FID = ToNumericArray(FID)
            self.FID = np.unique(FID[np.where((FID >= 0)&(FID <= self.GMALayer.FeatureCount - 1), 
                                    True, False)])
        
        if isinstance(ExtentFeature, Feature):
            self.WorldFeature = ExtentFeature
        else:
            self.WorldFeature = self.BaseMapProj.GetUseFeatureInWGS84()  

        self.Left, self.Bottom, self.Right, self.Top = self.LayerProj.AeraOfUse
        
        self.DrawFeatureInfo = list(self._FeatureIterator())    
            
        # 统一 Axis 和数据
    
        self.DrawFeatureCount = len(self.DrawFeatureInfo)
        
        self.Artist = [] 
        self.Labels = [''] * self.DrawFeatureCount
        self.POptions = []
        self.Texts = []

    def _INITProjInfo(self):  
        '''统一 Axis 和数据的坐标系'''
        if isinstance(self.BaseMapProj, SpatRef):
            pass
        else:
            try:
                self.BaseMapProj = SpatRef(self.Axes.projection.to_wkt())
            except:
                try:
                    self.BaseMapProj = SpatRef(self.BaseMapProj)
                except:
                    self.BaseMapProj = None 

        try:
            self.LayerProj = SpatRef(self.GMALayer.Projection)
        except:
            self.LayerProj = None 
            
        if self.LayerProj is None:
            if self.BaseMapProj is None:
                self.LayerProj = SpatRef('WGS84')
                self.BaseMapProj = SpatRef('WGS84')
            else:
                self.LayerProj = self.BaseMapProj      
        else:
            if self.BaseMapProj is None:
                self.BaseMapProj = self.LayerProj

    def _FeatureIterator(self):
        '''要素迭代器'''

        for FID in self.FID:
            FUOld = self.GMALayer.GetFeature(FID)
            try:
                FU = FUOld.Intersection(self.WorldFeature)
                FU = FU.Reproject(self.BaseMapProj.Export())
                yield [FID, FU]
            except:
                continue

    def GetLabelFromField(self, FieldName, Connector = ''):
        '''从字段中获取标注'''
        FN = self.GMALayer.FieldsInfo['Field Name'].to_list()
        
        if isinstance(FieldName, (tuple, list, set)):
            pass
        else:
            FieldName = [str(FieldName)]
        
        for F in FieldName:
            if F not in FN:
                raise ValueError(f'Field name "{F}" does not exist!')     
                
        LS = []

        for FID, FU in self.DrawFeatureInfo:
            Fields = FU.Fields
            Label = str(Connector).join([str(Fields[F]) for F in FieldName])
            LS.append(Label)    
            
        return LS

    def _GetLabelList(self, Labels, FieldName, Connector = ''):
        '''获取标注列表'''
        NUM = len(self.Artist)
        if Labels is None and FieldName is None:
            LS = self.Labels
        elif Labels is not None:
            if isinstance(Labels, str):
                LS = [Labels] * NUM
            elif isinstance(Labels, Iterable):
                LS = list(Labels)
                if len(LS) < NUM:
                    LS = LS + [''] * (NUM - len(LS))
                else:
                    LS = LS[:NUM]  
            else:
                LS = [str(Labels)] * NUM
        else:
            LS = self.GetLabelFromField(FieldName, Connector)
            
        return LS
    
class PlotLPolygon(PlotLUtils):
    '''绘制多边形图层'''
    def __init__(self, GMALayer, Axes = None, FID = None, BaseMapProj = None, **kwargs):

        super().__init__(GMALayer, Axes, FID, BaseMapProj, **kwargs)
        
    
    def Plot(self, FaceColor = '#BED2FF', EdgeColor = '#B2B2B2', Hatch = None,
             LineStyle = None, LineWidth = 0.5, Labels = None, FieldName = None, 
             Connector = '', Zorder = None):
        '''绘制'''

        for i, (FID, FU) in enumerate(self.DrawFeatureInfo):
            
            FC, EC, H, LS, LW = GetPOptions(i, FaceColor, EdgeColor, Hatch, LineStyle, LineWidth) 

            PlotF = PlotFPolygon(FU, self.Axes)
            
            ART = PlotF.Plot(FaceColor = FC, EdgeColor = EC, Hatch = H, LineStyle = LS, 
                             LineWidth = LW, Zorder = Zorder)
          
            self.POptions.append([FC, EC, H, LS, LW])
            self.Artist.append(ART)
        
        self.Labels = self._GetLabelList(Labels, FieldName, Connector)
        
        SetExtent(self.Axes)  
        
        return self.Artist

    def AddLabel(self, Labels = None, FieldName = None, Connector = '', Select = 0, Color = 'black', 
                    Font = None,  FontSize = 9, FontPROP = {}, Zorder = None):
        '''标注图层'''
        self.Labels = self._GetLabelList(Labels, FieldName, Connector)

        for i, (FID, FU) in enumerate(self.DrawFeatureInfo):
            iFontP = iGetFontPROP(i, Font, FontSize, FontPROP)
            PlotF = PlotFPolygon(FU, self.Axes)
            T = PlotF.AddLabel(Label = self.Labels[i], Connector = Connector, Color = iGetColor(i, Color),
                             Select = Select, FontPROP = iFontP, Zorder = Zorder)
            self.Texts.append(T)

        SetExtent(self.Axes)  
            
        return self.Texts
    
class PlotLLine(PlotLUtils):
    '''绘制多边形图层'''
    def __init__(self, GMALayer, Axes = None, FID = None, BaseMapProj = None, **kwargs):
        
        super().__init__(GMALayer, Axes, FID, BaseMapProj, **kwargs)
        
    def Plot(self, LineColor = '#B2B2B2', LineStyle = None, LineWidth = 0.5, Labels = None, 
             FieldName = None, Connector = '', Zorder = None):
        
        '''绘制'''
   
        for i, (FID, FU) in enumerate(self.DrawFeatureInfo):
            
            FC, EC, H, LS, LW = GetPOptions(i, None, LineColor, None, LineStyle, LineWidth) 

            PlotF = PlotFLine(FU, self.Axes)
            
            ART = PlotF.Plot(LineColor = EC, LineStyle = LS, LineWidth = LW, Zorder = Zorder)

            self.POptions.append([FC, EC, H, LS, LW])  
            self.Artist.append(ART)
        
        self.Labels = self._GetLabelList(Labels, FieldName, Connector)
        
        SetExtent(self.Axes)  
        
        return self.Artist
    
    def AddLabel(self, Labels = None, FieldName = None, Connector = '', Limit = [0, 1], Color = None,
                 Font = None, FontSize = 9, FontPROP = {}, Zorder = None):
        '''标注图层'''
        self.Labels = self._GetLabelList(Labels, FieldName, Connector)

        for i, (FID, FU) in enumerate(self.DrawFeatureInfo):
            iFontP = iGetFontPROP(i, Font, FontSize, FontPROP)
            PlotF = PlotFLine(FU, self.Axes)
            T = PlotF.AddLabel(Label = self.Labels[i], Connector = Connector, FontPROP = iFontP, 
                                         Color = iGetColor(i, Color), Zorder = Zorder)
            self.Texts.append(T)

        SetExtent(self.Axes)  
            
        return self.Texts
    
class PlotLPoint(PlotLUtils):
    '''绘制点图层'''
    def __init__(self, GMALayer, Axes = None, FID = None, BaseMapProj = None, **kwargs):
        
        super().__init__(GMALayer, Axes, FID, BaseMapProj, **kwargs)
    
    def Plot(self, Color = None, Size = None, Marker = None, Labels = None,
             FieldName = None, Connector = '', Zorder = None):
        '''绘制点'''
            
        for i, (FID, FU) in enumerate(self.DrawFeatureInfo):
            
            C, S, M = GetPointOptions(i, Color, Size, Marker)

            PlotF = PlotFPoint(FU, self.Axes)

            ART = PlotF.Plot(Color = C, Size = S, Marker = M, Zorder = Zorder)

            self.POptions.append([C, S, M])  
            self.Artist.append(ART)
        
        self.Labels = self._GetLabelList(Labels, FieldName, Connector)
        
        SetExtent(self.Axes)  
        
        return self.Artist 

    def AddLabel(self, Labels = None, FieldName = None, Connector = '', Font = None,  FontSize = 9,
                 FontPROP = {}, Color = None, Zorder = None):
        '''标注图层'''
        self.Labels = self._GetLabelList(Labels, FieldName, Connector)

        for i, (FID, FU) in enumerate(self.DrawFeatureInfo):
            iFontP = iGetFontPROP(i, Font, FontSize, FontPROP)
            PlotF = PlotFPoint(FU, self.Axes)
            T = PlotF.AddLabel(Label = self.Labels[i], Connector = Connector, Color = iGetColor(i, Color), 
                               FontPROP = iFontP, Zorder = Zorder)
            self.Texts.append(T)	
        SetExtent(self.Axes)  
            
        return self.Texts
    
