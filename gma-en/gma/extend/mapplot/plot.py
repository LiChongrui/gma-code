# -*- coding: utf-8 -*-

import matplotlib.patches as ptc

from functools import partial

import numpy as np

from ...algorithm.core.dataio import *
from ...algorithm.spmis.meatran import *
from ...algorithm.core.gcreate import CreatePolygon
from .utils import *

class PlotFeature:
    '''绘制矢量要素'''
    def __init__(self, GMAFeature, Axes, **kwargs):
            
        if isinstance(GMAFeature, Feature):
            self.GMAFeature = GMAFeature
        elif isinstance(GMAFeature, ogr.Feature):
            self.GMAFeature = Feature(GMAFeature)
        else:
            raise TypeError('Please enter the gma Feature.')
           
        if issubclass(plt.Subplot, type(Axes)) is False:
            raise TypeError('Please enter the matplotlib subplot.')
        else:
            self.Axes = Axes
        
        plt.axis('equal')
  
        self.ELECollection = self.ELECollections()
          
    def ELECollections(self):
        '''解包多要素集合'''
        P = self.GMAFeature.Points

        while isinstance(P[0], list):
            if isinstance(P[0][0], list):
                if isinstance(P[0][0][0], list) is False:
                    break
            P = sum(P, [])
        return P
            
    def DrawPolygon(self, FaceColor = None, EdgeColor = None, Hatch = None, LineStyle = None, LineWidth = None, ADBoundary = True, **kwargs):
        '''绘制多边形'''
        
        for k in ['facecolor', 'edgecolor', 'hatch', 'linestyle', 'linewidth']:
            if k in kwargs:
                kwargs.pop(k)

        XMIN, XMAX, YMIN, YMAX = [np.inf, -np.inf, np.inf, -np.inf]
        FaceColor, EdgeColor, Hatch, LineStyle, LineWidth = PlotOptions(FaceColor, EdgeColor, Hatch, LineStyle, LineWidth)

        for ELE in self.ELECollection:
            ELE = np.array(ELE)[:, :2]
            if len(ELE) < 3 or ELE[0] == []:
                continue
            
            XMIN, YMIN = np.concatenate([ELE, [[XMIN, YMIN]]], axis = 0).min(axis = 0)
            XMAX, YMAX = np.concatenate([ELE, [[XMAX, YMAX]]], axis = 0).max(axis = 0)
            
            Poly = ptc.Polygon(ELE, 
                               facecolor = FaceColor, 
                               edgecolor = EdgeColor, 
                               hatch = Hatch,
                               linestyle = LineStyle,
                               linewidth = LineWidth,
                               **kwargs)
            
            self.Axes.add_patch(Poly)
            
        if ADBoundary == True:
            self.Axes.set_xlim(XMIN - (XMAX - XMIN) * 0.05, XMAX + (XMAX - XMIN) * 0.05)
            self.Axes.set_ylim(YMIN - (YMAX - YMIN) * 0.05, YMAX + (YMAX - YMIN) * 0.05)  

    
    def Labeling(self, Label = None, FieldName = None, LOC = 'Gravity', AreaLimit = 0.001, **kwargs):
        '''标注图层'''
        if Label is None and FieldName is None:
            raise      
        elif Label is not None:
            LS = str(Label)
        else:
            FN = self.GMAFeature.Fields
        
            if FieldName not in FN:
                raise TypeError('Please enter the matplotlib subplot.')
                
            LS = FN[FieldName]
            
        for ELE in self.ELECollection:
            ELE = np.array(ELE)[:, :2]
            if ELE[0] == []:
                continue
            Area = Shoelace(ELE)
            if Area < AreaLimit:
                continue
            
            X, Y = CenterOfGravity(ELE)

            self.Axes.text(X, Y , LS, family = 'simsun', 
                           ha = 'center',
                           va = 'center',
                           **kwargs)

class PlotLayer: 
    '''绘制矢量图层'''
    
    def __init__(self, GMALayer, Axes = None, Boundary = None, **kwargs):
        
        if isinstance(GMALayer, Layer):
            self.GMALayer = GMALayer
        elif isinstance(GMALayer, ogr.Layer):
            self.GMALayer = Layer(GMALayer)
        else:
            raise TypeError('Please enter the gma layer.')
            
        self.BBox = self.GMALayer.Boundary
        
        if Boundary is None:    
            self.Left = self.BBox[0] - (self.BBox[2] - self.BBox[0]) * 0.05
            self.Right = self.BBox[2] + (self.BBox[2] - self.BBox[0]) * 0.05
            self.Bottom = self.BBox[1] - (self.BBox[3] - self.BBox[1]) * 0.05
            self.Top = self.BBox[3] + (self.BBox[3] - self.BBox[1]) * 0.05
        else:
            self.Left, self.Bottom, self.Right, self.Top = INITBoundary(Boundary)

            
        self.BFeature = self._CreateBGeom()
        
        if Axes is None:
            ## 根据图层范围自动调整长宽比
            X = self.Right - self.Left
            Y = self.Top - self.Bottom
            if X > Y:
                Width = 10
                Height = Y / X * Width
            else:
                Height = 10
                Width = X / Y * Height
                
            Fig = plt.figure(figsize = (Width, Height), dpi = 200)
            Axes = plt.subplot(1, 1, 1, **kwargs) 
            
        elif issubclass(plt.Subplot, type(Axes)) is False:
            raise TypeError('Please enter the matplotlib subplot.')

        self.Axes = Axes
        
        # 是否进行绘制的标志
        self.ColorOPT = []
        
        # 记录需要绘制要素的 ID
        self.DrawFeatureInfo = list(self._FeatureIterator())
 
    def _CreateBGeom(self):
        '''创建一个视图范围内的几何体'''
        Points = [[self.Left, self.Top], 
                  [self.Left, self.Bottom],
                  [self.Right, self.Bottom],
                  [self.Right, self.Top]]
        
        self.BPolygon = CreatePolygon(Points)
    
    def _FeatureIterator(self):
        '''要素迭代器'''
        i = -1
        for FID in range(self.GMALayer.FeatureCount):
            FU = self.GMALayer.GetFeature(FID)
            if FU._Geometry.Intersects(self.BPolygon):
                FEA = ogr.Feature(ogr.FeatureDefn())
                FEA.SetGeometry(FU._Geometry.Intersection(self.BPolygon))
                i = i + 1
                yield i, FID, FU, Feature(FEA)
        
    def DrawPolygon(self, FaceColor = None, EdgeColor = None, Hatch = None, LineStyle = None, LineWidth = None, **kwargs):
        '''绘制图层'''
        GetP = partial(GetPOptions, FaceColor = FaceColor, EdgeColor = EdgeColor, 
                       Hatch = Hatch, LineStyle = LineStyle, LineWidth = LineWidth)
        
        
        for i, FID, FU, FPlot in self.DrawFeatureInfo:
            
            gmp = PlotFeature(FPlot, self.Axes)
            
            FC, EC, H, LS, LW  = GetP(i)
            self.ColorOPT.append([FC, EC, H, LS, LW])

            gmp.DrawPolygon(FaceColor = FC, EdgeColor = EC, Hatch = H, LineStyle = LS, LineWidth = LW, 
                            ADBoundary = False, **kwargs)

        self.Axes.set_xlim(self.Left, self.Right)
        self.Axes.set_ylim(self.Bottom, self.Top) 

        return self.Axes
    
    def AddLegend(self, LegendName = 'Lenged', LengedInterval = 0.05, 
                  LegendSize = 10, FontFamily = 'SimSun', LabelList = None, 
                  TextInterval = 0.01, LOC = (0.1, 0.4), FontColor = 'black',
                  SCA = 0.04, AspectRatio = 1.5, Columns = 2, ColumnWide = 0.3, 
                  RowInterval = 0.015, FontSize = 8, EdgeWidth = 0.1):
        
        '''绘制图例'''
        
        if self.ColorOPT is None:
            raise RuntimeError('Please draw the layer first!')
        
        COPT = [str(X) for X in self.ColorOPT] 
        COPT = sorted(set(COPT), key = COPT.index)
            
        NUM = len(COPT)
        
        if LabelList is None:
            LabelList = [''] * NUM        
        elif isinstance(LabelList, (list, tuple,  pd.Series)):
            if len(LabelList) < NUM:
                LabelList = list(LabelList) + [LabelList[-1]] * (NUM - len(LabelList))
        else:
            LabelList = [str(LabelList)] * NUM
        
        
        # 位置处理
        MinX, MaxX = self.Axes.get_xlim()
        MinY, MaxY = self.Axes.get_ylim()
        WidthY, WidthX = MaxY - MinY, MaxX - MinX
        
        ## 每个要素大小
        YLength = WidthY * SCA
        XLength = YLength * AspectRatio
        
        # 要素间隔
        YWidth = YLength + WidthY * RowInterval
        XWidth = WidthX * ColumnWide
        
        # 确定初始位置
        SX, SY = MinX + WidthX * LOC[0], MinY + WidthY * LOC[1] - YLength
        
        # 确定每个图例 左下角位置
        Rows = int(np.ceil(NUM / Columns))
        LOCS = [(SX + XWidth * x, SY - YWidth * y)  for x in range(Columns) for y in range(Rows)]
        Box = partial(ptc.Rectangle, width = XLength, height = YLength, zorder = 100)
        
        # 绘制图例名
        self.Axes.text(s = LegendName, 
                       x = MinX + WidthX * LOC[0], 
                       y = SY + YLength + WidthY * LengedInterval, 
                       fontdict = {'family': FontFamily}, 
                       fontsize = LegendSize, 
                       color = FontColor,
                       horizontalalignment = 'left', 
                       verticalalignment = 'bottom',
                       zorder = 100)        

        for i in range(NUM):

            # 绘制方框
            OPT = eval(COPT[i])
            LEGBox = Box(LOCS[i], 
                         facecolor = OPT[0], 
                         edgecolor = OPT[1], 
                         hatch = OPT[2],
                         linestyle = OPT[3], 
                         linewidth = OPT[4])
            
            self.Axes.add_patch(LEGBox)
            # 绘制文本
            TextLOC = (LOCS[i][0] + XLength + WidthX * TextInterval, LOCS[i][1] + 0.5 * YLength)
            self.Axes.text(s = LabelList[i],
                           x = TextLOC[0],
                           y = TextLOC[1],
                           fontsize = FontSize,
                           horizontalalignment = 'left',
                           verticalalignment = 'center',
                           color = FontColor,
                           fontdict = {'family': FontFamily},
                           zorder = 100)
            
        return self.Axes
            
            
    def AddLabel(self, FieldName, Connector = '', AreaLimit = 5, **kwargs):
        '''标注图层'''
        FN = self.GMALayer.FieldsInfo['Field Name'].to_list()
        
        if isinstance(FieldName, (tuple, list)):
            pass
        else:
            FieldName = [FieldName]
        
        for F in FieldName:
            if F not in FN:
                raise ValueError(f'Field name {F} does not exist!')
            
        for i, FID, FU, FPlot in self.DrawFeatureInfo:   
            
            Fields = FU.Fields
            
            Label = str(Connector).join([str(Fields[F]) for F in FieldName])
            
            gmp = PlotFeature(FPlot, self.Axes)
            gmp.Labeling(Label = Label, AreaLimit = AreaLimit, **kwargs)
            
        return self.Axes   
            
            
        
    