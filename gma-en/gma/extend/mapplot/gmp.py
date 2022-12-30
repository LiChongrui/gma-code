# -*- coding: utf-8 -*-
from .plotlayer import *


class Plots:
    
    def __init__(self, Axes = None, **kwargs):
        '''初始化子图'''
        self.Axes = INITAxes(Axes = None, **kwargs)
        self.PlotX = []
        self.XLIM, self.YLIM = [], [] 
        
    def AddLayer(self, GMALayer, Boundary = None, FID = None, FaceColor = '#BED2FF', 
                 EdgeColor = '#B2B2B2', Hatch = None, LineStyle = None, LineWidth = 0.5,
                 Size = None, Marker = None, Labels = None, FieldName = None, 
                 Connector = '', **kwargs):
       
        '''添加一个图层'''
        if isinstance(GMALayer, Layer):
            pass
        elif isinstance(GMALayer, ogr.Layer):
            GMALayer = Layer(GMALayer)
        else:
            raise TypeError('Please enter the gma layer.') 
            
        LType = GMALayer.GeomType.lower()

        if 'polygon' in LType:
            PlotL = PlotLPolygon(GMALayer, self.Axes, Boundary, FID)
            PlotL.Plot(FaceColor, EdgeColor, Hatch, LineStyle, 
                       LineWidth, Labels, FieldName, Connector, **kwargs)
        elif 'line' in LType:
            PlotL = PlotLLine(GMALayer, self.Axes, Boundary, FID)
            PlotL.Plot(EdgeColor, LineStyle, LineWidth, Labels, FieldName, 
                       Connector, **kwargs)
        else:
            PlotL = PlotLPoint(GMALayer, self.Axes, Boundary, FID)
            PlotL.Plot(FaceColor, Size, Marker, Labels, FieldName, Connector, **kwargs)            

        self.PlotX.append(PlotL)
        self.XLIM.append(PlotL.XLIM)
        self.YLIM.append(PlotL.YLIM)
        self._SetLIM()

        return PlotL
    
    def _SetLIM(self):
        '''自动设置视图范围'''
        XLIM, YLIM = np.array(self.XLIM), np.array(self.YLIM)  
        self.Axes.set_xlim(XLIM[:, 0].min(), XLIM[:, 1].max())
        self.Axes.set_ylim(YLIM[:, 0].min(), YLIM[:, 1].max())
        
    def _GetArtistLabelsPOptions(self):
        '''获取全部图例绘制项'''
        if self.PlotX == []:
            return [[], [], []] * 3

        ArtistPolygon, LabelsPolygon, POptionsPolygon = [], [], []
        ArtistLine, LabelsLine, POptionsLine = [], [], []
        ArtistPoint, LabelsPoint, POptionsPoint = [], [], []

        for SubLayer in self.PlotX:
            ART = SubLayer.Artist
            if ART == []:
                continue
            else:
                GType = SubLayer.GMALayer.GeomType.lower()
                if 'polygon' in GType:
                    ArtistPolygon = ArtistPolygon + ART
                    LabelsPolygon = LabelsPolygon + SubLayer.Labels
                    POptionsPolygon = POptionsPolygon + SubLayer.POptions
                elif 'line' in GType:
                    ArtistLine = ArtistLine + ART
                    LabelsLine = LabelsLine + SubLayer.Labels
                    POptionsLine =POptionsLine + SubLayer.POptions  
                else:
                    ArtistPoint = ArtistPoint + ART
                    LabelsPoint = LabelsPoint + SubLayer.Labels
                    POptionsPoint = POptionsPoint + SubLayer.POptions  
                    
        Artists = [ArtistPolygon, ArtistLine, ArtistPoint]
        Labels = [LabelsPolygon, LabelsLine, LabelsPoint]
        POptions = [POptionsPolygon, POptionsLine, POptionsPoint]
                
        return Artists, Labels, POptions
    
    def _GetNonDuplicateAL(self):
        '''获取不重复的图例标注图例绘制项'''
        Artists, Labels, POptions = self._GetArtistLabelsPOptions()
        
        if Artists == [[], [], []]:
            return [], []
        else:
            ARTs, LLBs = [], []
            for i in range(len(Artists)):
                ART = Artists[i]
                LAB = Labels[i]
                POP = POptions[i]
           
                POP = [str(P) for P in POP]
                _, IDX, Inverse = np.unique(POP, return_index = True, return_inverse = True)
                
                ARTs = ARTs + [ART[i] for i in IDX]
                
                for i in range(len(IDX)):
                    LL = [LAB[i] for i, Bool in enumerate(Inverse == i)
                          if Bool if LAB[i] != '']
                    LL = sorted(set(LL),key = LL.index)
                    
                    if len(LL) > 3:
                        LL = LL[:3] + ['...']

                    LLBs.append('/'.join(LL))            
                
        return ARTs, LLBs
    
    def _GetLegendAL(self, ALabels):
        '''获取图例标注图例绘制项'''
        Artist, Labels = self._GetNonDuplicateAL()
        
        if Artist == [] or ALabels is None:
            pass
        else:
            NUM = len(Artist)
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
 
        return Artist, Labels
    
    def AddLegend(self, LegendName = 'Lenged', LOC = 'best', Labels = None, 
                  LabelFont = None, LabelFontSize = 7, LabelFontPROP = {},
                  LabelColor = 'black', 
                  TitleFont = None, TitleFontSize = 9, TitleFontPROP = {},
                  TitleColor = 'black', TitleLignment = 'center', TitleSEQ = 7, 
                  VerticalInterval = None, HorizontalInterval = None,
                  HandleLength = 3, HandleHeight = 2, HandleTextPad = 0.8,
                  MarkerFirst = True,
                  NColumns = 1):
        '''添加图例'''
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
