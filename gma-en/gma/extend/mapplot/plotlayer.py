# -*- coding: utf-8 -*-

from .plotfeature import *

class PlotLUtils:
    '''通用图层绘制'''
    
    def __init__(self, GMALayer, Axes = None, FID = None, BaseMapProj = None, **kwargs):
        
        if isinstance(GMALayer, Layer):
            self.GMALayer = GMALayer
        else:
            raise TypeError('Please enter the gma layer.')
            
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
        if isinstance(self.BaseMapProj, PlotSpat):
            pass
        else:
            try:
                self.BaseMapProj = PlotSpat(self.Axes.projection.to_wkt())
            except:
                try:
                    self.BaseMapProj = PlotSpat(self.BaseMapProj)
                except:
                    self.BaseMapProj = None 

        try:
            self.LayerProj = PlotSpat(self.GMALayer.Projection)
        except:
            self.LayerProj = None 
            
        if self.LayerProj is None:
            if self.BaseMapProj is None:
                self.LayerProj = PlotSpat('WGS84')
                self.BaseMapProj = PlotSpat('WGS84')
            else:
                self.LayerProj = self.BaseMapProj      
        else:
            if self.BaseMapProj is None:
                self.BaseMapProj = self.LayerProj

    def _FeatureIterator(self):
        '''要素迭代器'''
        
        for FID in self.FID:
            FUOld = self.GMALayer.GetFeature(FID)  
            FU = FUOld.Intersection(self.WorldFeature)

            FU = FU.Reproject(self.BaseMapProj.Export())
            
            if FU.Points2D != [[]]:
                yield [FID, FU] #, Feature(FEA)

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
    
    def _GetArtistLabel(self):
        '''获取非重复图例'''
        if self.POptions == []:
            return [], []

        POptions = [str(P) for P in self.POptions]

        _, IDX, Inverse = np.unique(POptions, return_index = True,return_inverse=True)
        
        ART = [self.Artist[i] for i in IDX]
        
        LLB = []
        for i in range(len(IDX)):
            LL = [self.Labels[i] for i, Bool in enumerate(Inverse == i) 
                  if Bool if self.Labels[i] != '']
            if len(LL) > 3:
                LL = LL[:3] + ['...']
            LLB.append('/'.join(LL))

        return ART, LLB

    def AddLegend(self, LegendName = 'Lenged', LOC = 'best', Labels = None, 
                  FieldName = None, Connector = '',
                  LabelFont = None, LabelFontSize = 9, LabelFontPROP = {},
                  LabelColor = 'black', 
                  TitleFont = None, TitleFontSize = 12, TitleFontPROP = {},
                  TitleColor = 'black', TitleLignment = 'center', TitleSEQ = 7, 
                  VerticalInterval = None, HorizontalInterval = None,
                  HandleLength = 3, HandleHeight = 2, HandleTextPad = 1,
                  MarkerFirst = True,
                  NColumns = 1):
        '''绘制图例'''
        LGP, TGP = GetLegendProperties(LabelFont, LabelFontSize, LabelFontPROP,
                                       LabelColor, TitleFont, TitleFontSize, 
                                       TitleFontPROP, TitleColor, TitleLignment, TitleSEQ,
                                       VerticalInterval, HorizontalInterval,
                                       HandleLength, HandleHeight, HandleTextPad,
                                       MarkerFirst, NColumns)        
        
        TFP, TitleColor, TitleLignment, TitleSEQ = TGP
        
        self.Labels = self._GetLabelList(Labels, FieldName, Connector)
   
        Artist, Labels = self._GetArtistLabel()

        Legend = self.Axes.legend(Artist, Labels, 
                                  loc = GetLOC(LOC),
                                  title = LegendName,
                                  frameon = False,
                                  **LGP)

        Legend.get_title().set(fontproperties = TFP, color = TitleColor)
        Legend._legend_box.align = TitleLignment
        Legend._legend_box.sep = TitleSEQ
        
        return Legend
    
class PlotLPolygon(PlotLUtils):
    '''绘制多边形图层'''
    def __init__(self, GMALayer, Axes = None, FID = None, BaseMapProj = None, **kwargs):

        PlotLUtils.__init__(self, GMALayer, Axes, FID, BaseMapProj, **kwargs)
    
    def Plot(self, FaceColor = '#BED2FF', EdgeColor = '#B2B2B2', Hatch = None,
             LineStyle = None, LineWidth = 0.5, Labels = None, FieldName = None, 
             Connector = '', **kwargs):
        '''绘制'''

        for i, (FID, FU) in enumerate(self.DrawFeatureInfo):
            
            FC, EC, H, LS, LW = GetPOptions(i, FaceColor, EdgeColor, Hatch, LineStyle, LineWidth) 

            PlotF = PlotFPolygon(FU, self.Axes)
            
            ART = PlotF.Plot(FaceColor = FC, EdgeColor = EC, Hatch = H, LineStyle = LS, 
                             LineWidth = LW, **kwargs)
          
            self.POptions.append([FC, EC, H, LS, LW])
            self.Artist.append(ART)
        
        self.Labels = self._GetLabelList(Labels, FieldName, Connector)
        
        SetExtent(self.Axes)  
        
        return self.Artist

    def AddLabel(self, FieldName, Connector = '', Select = 0, Color = 'black', 
                    Font = None,  FontSize = 9, FontPROP = {}, **kwargs):
        '''标注图层'''
        self.Labels = self.GetLabelFromField(FieldName, Connector)

        for i, (FID, FU) in enumerate(self.DrawFeatureInfo):
            iFontP = iGetFontPROP(i, Font, FontSize, FontPROP)
            PlotF = PlotFPolygon(FU, self.Axes)
            T = PlotF.AddLabel(Label = self.Labels[i], Connector = Connector, Color = iGetColor(i, Color),
                             Select = Select, FontPROP = iFontP, **kwargs)
            self.Texts.append(T)

        SetExtent(self.Axes)  
            
        return self.Texts
    
class PlotLLine(PlotLUtils):
    '''绘制多边形图层'''
    def __init__(self, GMALayer, Axes = None, FID = None, BaseMapProj = None, **kwargs):
        
        PlotLUtils.__init__(self, GMALayer, Axes, FID, BaseMapProj, **kwargs)
        
    def Plot(self, LineColor = '#B2B2B2', LineStyle = None, LineWidth = 0.5, 
             Labels = None, FieldName = None, Connector = '', **kwargs):
        
        '''绘制'''
   
        for i, (FID, FU) in enumerate(self.DrawFeatureInfo):
            
            FC, EC, H, LS, LW = GetPOptions(i, None, LineColor, None, LineStyle, LineWidth) 

            PlotF = PlotFLine(FU, self.Axes)
            
            ART = PlotF.Plot(LineColor = EC, LineStyle = LS, LineWidth = LW, **kwargs)

            self.POptions.append([FC, EC, H, LS, LW])  
            self.Artist.append(ART)
        
        self.Labels = self._GetLabelList(Labels, FieldName, Connector)
        
        SetExtent(self.Axes)  
        
        return self.Artist
    
    def AddLabel(self, FieldName, Connector = '', Limit = [0, 1], Color = None,
                           Font = None, FontSize = 9, FontPROP = {}, **kwargs):
        '''标注图层'''
        self.Labels = self.GetLabelFromField(FieldName, Connector)

        for i, (FID, FU) in enumerate(self.DrawFeatureInfo):
            iFontP = iGetFontPROP(i, Font, FontSize, FontPROP)
            PlotF = PlotFLine(FU, self.Axes)
            T = PlotF.AddLabel(Label = self.Labels[i], Connector = Connector, FontPROP = iFontP, 
                                         Color = iGetColor(i, Color), **kwargs)
            self.Texts.append(T)

        SetExtent(self.Axes)  
            
        return self.Texts
    
class PlotLPoint(PlotLUtils):
    '''绘制点图层'''
    def __init__(self, GMALayer, Axes = None, FID = None, BaseMapProj = None, **kwargs):
        
        PlotLUtils.__init__(self, GMALayer, Axes, FID, BaseMapProj, **kwargs)
    
    def Plot(self, Color = None, Size = None, Marker = None, Labels = None,
             FieldName = None, Connector = '',**kwargs):
        '''绘制点'''
            
        for i, (FID, FU) in enumerate(self.DrawFeatureInfo):
            
            C, S, M = GetPointOptions(i, Color, Size, Marker)

            PlotF = PlotFPoint(FU, self.Axes)

            ART = PlotF.Plot(Color = C, Size = S, Marker = M, **kwargs)

            self.POptions.append([C, S, M])  
            self.Artist.append(ART)
        
        self.Labels = self._GetLabelList(Labels, FieldName, Connector)
        
        SetExtent(self.Axes)  
        
        return self.Artist 

    def AddLabel(self, FieldName, Connector = '', Font = None,  FontSize = 9, FontPROP = {}, Color = None, **kwargs):
        '''标注图层'''
        self.Labels = self.GetLabelFromField(FieldName, Connector)

        for i, (FID, FU) in enumerate(self.DrawFeatureInfo):
            iFontP = iGetFontPROP(i, Font, FontSize, FontPROP)
            PlotF = PlotFPoint(FU, self.Axes)
            T = PlotF.AddLabel(Label = self.Labels[i], Connector = Connector, Color = iGetColor(i, Color), 
                                         FontPROP = iFontP, **kwargs)
            self.Texts.append(T)	
        SetExtent(self.Axes)  
            
        return self.Texts
    