# -*- coding: utf-8 -*-
from .utils import *
from .rcs import SpatRef
from ..algorithm.spmis.meatran import Miscellaneous

class CreateCompass:
    
    def __init__(self, Corner = (0.85, 0.85), Width = 0.05, Font = None, FontSize = 5, FontPROP = {}, Color = 'black'):
        self.Corner = Corner
        self.Width = Width
        self.FontPROP = GetFontPROP(Font, FontSize, FontPROP)
        
        self.FaceColor = iGetColor(0, Color)
        self.TextColor = iGetColor(1, Color)
    
    def GMACompass1(self):
        '''Compass 1.'''
        # 按标准形状定义指北针4个顶点坐标
        X = self.Width
        Y = self.Width / 0.6
        
        P0 = self.Corner

        P1 = [self.Corner[0] + X * 0.5, self.Corner[1] + Y]

        P2 = [self.Corner[0] + X, self.Corner[1]]

        P3 = [self.Corner[0] + X * 0.5, self.Corner[1] + Y / 3]
        
        # 指北针
        North = clt.PolyCollection([[P0, P1, P2, P3]],
                                   facecolor =  self.FaceColor,
                                   linewidth = 0,
                                   zorder = 100)
        
        # 标记
        PText = [P1[0], P1[1] + Y * 0.1]
        
        Text = plt.text(*PText, 'N', c = self.TextColor, 
                        font = self.FontPROP, ha = 'center', va = 'bottom')
        
        return [North], [Text]
    
class CreateScaleBar:
    
    def __init__(self, Corner = (0.85, 0.85), BarLength = 0.05, MapProj = 'WGS84', BarUnit = 'km', Precision = 1,
                 Font = None, FontSize = 5, FontPROP = {}, Color = 'black'):

        self.Corner = Corner
        self.BarLength = BarLength
        self.MapProj = SpatRef(MapProj)
        self.BarUnit = BarUnit
        
        self.FontPROP = GetFontPROP(Font, FontSize, FontPROP)
        self.LineColor = iGetColor(0, Color)
        self.TextColor = iGetColor(1, Color)

        self.Precision = Precision
        
        # 计算比例尺实际长度
        self.RealLength = self._CALRealLength()

    def _CALRealLength(self):
        '''Actual length.'''
        self.PST = self.Corner
        self.PEN = [self.Corner[0] + self.BarLength, self.Corner[1]]
        if self.BarUnit == 'km':
            Unit = 'kilometer'
        else:
            Unit = 'meter'
        
        RealLength = Miscellaneous([self.PST, self.PEN], self.MapProj.Proj).CALDistance(Unit = Unit)
        
        return RealLength
        

    def GMAScaleBar1(self, SpindleWidth = 0.5, ScaleHeight = 0.1, SubSCAScaling = 0.5):
        '''Scale Bar 1.'''

        # 比例尺的 Y 坐标
        Line1 = [self.PST, self.PEN]
        self.PCenter = [self.Corner[0] + self.BarLength * 0.5, self.Corner[1]]
        Height = self.BarLength * ScaleHeight
        
        # 子刻度缩放
        SubHeight = Height * SubSCAScaling
        SubWidth = SpindleWidth * SubSCAScaling
        
        Scale = [[self.PST, [self.PST[0], self.PST[1] + Height]],
                 [self.PCenter, [self.PCenter[0], self.PCenter[1] + Height]],
                 [self.PEN, [self.PEN[0], self.PEN[1] + Height]]]

        SubScale = [[[self.PST[0] + self.BarLength * 0.25, self.PST[1]],
                     [self.PST[0] + self.BarLength * 0.25, self.PST[1] + SubHeight]],
                    [[self.PST[0] + self.BarLength * 0.75, self.PST[1]],
                     [self.PST[0] + self.BarLength * 0.75, self.PST[1] + SubHeight]]]

        # 轴和刻度
        Major = clt.LineCollection([[self.PST, self.PEN]] + Scale,
                                     edgecolor = self.LineColor,
                                     linewidth = SpindleWidth,
                                     zorder = 100)
                 
        Sub = clt.LineCollection(SubScale,
                                 edgecolor = self.LineColor,
                                 linewidth = SubWidth,
                                 zorder = 100)           

        # 标记
        PText0 = [Scale[0][1][0], Scale[0][1][1] + Height * 0.01]
        PText1 = [Scale[1][1][0], Scale[1][1][1] + Height * 0.01]
        PText2 = [Scale[2][1][0], Scale[2][1][1] + Height * 0.01]

        Text0 = plt.text(*PText0, 0, c = self.TextColor,
                         font = self.FontPROP, ha = 'center', va = 'bottom')
        T1 = str(round(self.RealLength * 0.5, self.Precision)).rstrip("0").rstrip('.')
        Text1 = plt.text(*PText1, T1,
                         c = self.TextColor, font = self.FontPROP, ha = 'center', va = 'bottom')
        T2 = f'{" " * len(self.BarUnit)}{str(round(self.RealLength, self.Precision)).rstrip("0").rstrip(".")} {self.BarUnit}'
        Text2 = plt.text(*PText2, T2,
                         c = self.TextColor, font = self.FontPROP, ha = 'center', va = 'bottom')

        return [Major, Sub], [Text0, Text1, Text2]







                 
