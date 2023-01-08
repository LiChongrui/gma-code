# -*- coding: utf-8 -*-
from .layer import *

class Utils:
    
    def __init__(self, Axes = None, BaseMapProj = 'WGS84', Extent = None, **kwargs):
        '''初始化子图'''
        self.Axes = INITAxes(Axes, **kwargs)
        self.PlotX = []
        self.LLefts, self.LBottoms, self.LRights, self.LTops = [], [], [], []
        
        # 绘图坐标系
        if isinstance(BaseMapProj, SpatRef):
            self.BaseMapProj = BaseMapProj
        else: 
            self.BaseMapProj = SpatRef(BaseMapProj)
        self.ProjWKT = self.BaseMapProj.Proj
        
        # 为边界参数指定的坐标系
        if Extent is not None:
            self.FrameFeature, self.WorldFeature = CreateFrameExtent(Extent = Extent,
                                                                     TargetProj = self.BaseMapProj)

        else:
            self.WorldFeature = self.BaseMapProj.GetUseFeatureInWGS84()
            self.FrameFeature = self.BaseMapProj.GetUseFTInWGS84ByCentral().Reproject(self.ProjWKT)
            
            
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

            Items = Items.append(TempD)
        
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
        
        XLineFeatrue, YLineFeatrue = CreateGridFLines(LONRange, LATRange)

        ## 调整网格范围
        XLineFeatrue = XLineFeatrue.Intersection(self.WorldFeature)
        YLineFeatrue = YLineFeatrue.Intersection(self.WorldFeature)

        return XLineFeatrue.Reproject(self.ProjWKT), YLineFeatrue.Reproject(self.ProjWKT)
    
            
class MapFrame(Utils):
    
    def __init__(self, Axes = None, BaseMapProj = None, Extent = None, **kwargs):
        '''初始化子图'''
        super().__init__(Axes, BaseMapProj, Extent, **kwargs)
        
    def AddLayer(self, GMALayer, FID = None, FaceColor = '#BED2FF', 
                 EdgeColor = '#B2B2B2', Hatch = None, LineStyle = None, LineWidth = 0.5,
                 PointSize = None, PointMarker = None, Labels = None, FieldName = None, 
                 Connector = '', **kwargs):
       
        '''添加一个图层'''
        if isinstance(GMALayer, Layer):
            pass
        else:
            raise TypeError('Please enter the gma layer.') 
            
        LType = GMALayer.GeomType.lower()

        if 'polygon' in LType:
            PlotL = PlotLPolygon(GMALayer, self.Axes, FID, self.BaseMapProj,
                                 ExtentFeature = self.WorldFeature)
            PlotL.Plot(FaceColor, EdgeColor, Hatch, LineStyle, 
                       LineWidth, Labels, FieldName, Connector)
            
        elif 'line' in LType:
            
            PlotL = PlotLLine(GMALayer, self.Axes, FID, self.BaseMapProj, 
                              ExtentFeature = self.WorldFeature)
            PlotL.Plot(EdgeColor, LineStyle, LineWidth, Labels, FieldName, 
                       Connector)
        else:
            PlotL = PlotLPoint(GMALayer, self.Axes, FID, self.BaseMapProj, 
                               ExtentFeature = self.WorldFeature)
            PlotL.Plot(FaceColor, PointSize, PointMarker, Labels, FieldName, Connector)
            
        self.PlotX.append(PlotL)
        
        self.LLefts.append(PlotL.Left)
        self.LBottoms.append(PlotL.Bottom)
        self.LRights.append(PlotL.Right)
        self.LTops.append(PlotL.Top)
        
        SetExtent(self.Axes)  

        return PlotL
     
    def AddLegend(self, LegendName = 'Lenged', LOC = 'best', Labels = None, 
                  LabelFont = None, LabelFontSize = 7, LabelFontPROP = {},
                  LabelColor = 'black', 
                  TitleFont = None, TitleFontSize = 9, TitleFontPROP = {},
                  TitleColor = 'black', TitleLignment = 'center', TitleSEQ = 7, 
                  VerticalInterval = None, HorizontalInterval = None,
                  HandleLength = 3, HandleHeight = 2, HandleTextPad = 0.8,
                  MarkerFirst = True, NColumns = 1, PlotID = None):
        '''添加图例'''
        if PlotID is None:
            self.PLengendID = list(range(len(self.PlotX)))
        elif isinstance(PlotID, Iterable):
            self.PLengendID = list(set(range(len(self.PlotX))) & set(PlotID))


        LGP, TGP = GetLegendProperties(LabelFont, LabelFontSize, LabelFontPROP,
                                       LabelColor, TitleFont, TitleFontSize, 
                                       TitleFontPROP, TitleColor, TitleLignment, TitleSEQ,
                                       VerticalInterval, HorizontalInterval,
                                       HandleLength, HandleHeight, HandleTextPad,
                                       MarkerFirst, NColumns)        
        
        TFP, TitleColor, TitleLignment, TitleSEQ = TGP
        
        Artist, Labels = self._GetLegendAL(Labels)
        
        Legend = self.Axes.legend(Artist, Labels, 
                                  loc = GetLOC(LOC),
                                  title = LegendName,
                                  frameon = False,
                                  **LGP)

        Legend.get_title().set(fontproperties = TFP, color = TitleColor)
        Legend._legend_box.align = TitleLignment
        Legend._legend_box.sep = TitleSEQ
              
        return Legend
    
    def AddGridLines(self, LONRange = (-180, 180, 15), LATRange = (-90, 90, 15), LONVisible = True,
                     LATVisible = True, LineColor = 'gray', LineStyle = (0, (6, 6)), LineWidth = 0.3):
        '''添加经纬网''' 

        XLineFeatrue, YLineFeatrue = self._CreateGridLines(LONRange, LATRange)
        
        if LONVisible is True:
            XGrid = PlotFLine(XLineFeatrue, self.Axes)
            XGrid.Plot(LineColor, LineStyle, LineWidth, Zorder = 100)  
            
        if LATVisible is True:
            YGrid = PlotFLine(YLineFeatrue, self.Axes)
            YGrid.Plot(LineColor, LineStyle, LineWidth, Zorder = 100)

        self.Axes.set_axis_off() 
        
        return [XLineFeatrue, YLineFeatrue]
    
    def SetFrame(self, LabelsVisible = [True, True, True, True], 
                 TicksVisible = [True, True, True, True],
                 LineColor = 'gray', LineStyle = None, LineWidth = 1):
        '''设置地图框'''
        # if Extent is None:
        #     Extent = [np.min(self.LLefts), np.min(self.LRights),
        #               np.min(self.LBottoms), np.min(self.LTops)]
            
        # if Proj is None:
        #     Proj = self.BaseMapProj
            
        
        # self.WorldFeature = CreateFrameExtent(Extent = Extent, UsedProj = 'WGS84')    
              
        
        # FrameFeature = self.BaseMapProj.GetOriginalBoundary().Reproject(self.ProjWKT)
        Frame = PlotFLine(self.FrameFeature, self.Axes)
        Frame.Plot(LineColor, LineStyle, LineWidth, Zorder = 100)    
        
        self.Axes.set_axis_off() 
        self.Axes.autoscale()
        
        return Frame
    
    
    
