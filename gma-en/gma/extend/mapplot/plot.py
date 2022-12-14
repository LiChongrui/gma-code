# -*- coding: utf-8 -*-

import matplotlib.patches as ptc

from functools import partial

import numpy as np

from ...algorithm.core.dataio import *
from ...algorithm.spmis.meatran import *
from .utils import *

class PlotFeature:
    '''绘制矢量要素'''
    def __init__(self, GMAFeature, Axes, **kwargs):
           
        if not isinstance(GMAFeature, Feature):
            raise
        else:
            self.GMAFeature = GMAFeature
           
        if issubclass(plt.Subplot, type(Axes)) is False:
            raise
        else:
            self.Axes = Axes
        
        plt.axis('equal')
  
        self.ELECollection = self.ELECollection()
          
    def ELECollection(self):
        '''解包多要素集合'''
        P = self.GMAFeature.Points

        while isinstance(P[0], list):
            if isinstance(P[0][0], list):
                if isinstance(P[0][0][0], list) is False:
                    break
            P = sum(P, [])
        return P
            
    def Polygon(self, FaceColor = None, EdgeColor = None, Hatch = None, LineStyle = None, LineWidth = None, ADBoundary = True, **kwargs):
        '''绘制多边形'''
        
        for k in ['facecolor', 'edgecolor', 'hatch', 'linestyle', 'linewidth']:
            if k in kwargs:
                kwargs.pop(k)

        XMIN, XMAX, YMIN, YMAX = [np.inf, -np.inf, np.inf, -np.inf]
        FaceColor, EdgeColor, Hatch, LineStyle, LineWidth = PlotOptions(FaceColor, EdgeColor, Hatch, LineStyle, LineWidth)

        for ELE in self.ELECollection:
            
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
            
        return self.Axes
    
class PlotLayer: 
    '''绘制矢量图层'''
    
    def __init__(self, GMALayer, Axes = None, Boundary = None, **kwargs):
        
        if not isinstance(GMALayer, Layer):
            raise 
        else:
            self.GMALayer = GMALayer
            
        self.BBox = self.GMALayer.Boundary

        if Boundary is None:    
            self.Left = self.BBox[0] - (self.BBox[2] - self.BBox[0]) * 0.05
            self.Right = self.BBox[2] + (self.BBox[2] - self.BBox[0]) * 0.05
            self.Bottom = self.BBox[1] - (self.BBox[3] - self.BBox[1]) * 0.05
            self.Top = self.BBox[3] + (self.BBox[3] - self.BBox[1]) * 0.05
        else:
            self.Left, self.Bottom, self.Right, self.Top = INITBoundary(Boundary)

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
                
            Fig = plt.figure(figsize = (Width, Height), dpi = 100)
            Axes = plt.subplot(1, 1, 1, **kwargs) 
            
        elif issubclass(plt.Subplot, type(Axes)) is False:
            raise

        self.Axes = Axes
        
    def Plot(self, FaceColor = None, EdgeColor = None, Hatch = None, LineStyle = None, LineWidth = None, **kwargs):
        '''绘制图层'''
        GetP = partial(GetPOptions, FaceColor = FaceColor, EdgeColor = EdgeColor, 
                       Hatch = Hatch, LineStyle = LineStyle, LineWidth = LineWidth)

        for i in range(self.GMALayer.FeatureCount):
            
            FU = self.GMALayer.GetFeature(i)
            gmp = PlotFeature(FU, self.Axes)
            
            FC, EC, H, LS, LW  = GetP(i)

            gmp.Polygon(FaceColor = FC, EdgeColor = EC, Hatch = H, LineStyle = LS, LineWidth = LW, 
                        ADBoundary = False, **kwargs)
        
        self.Axes.set_xlim(self.Left, self.Right)
        self.Axes.set_ylim(self.Bottom, self.Top) 

        return self.Axes