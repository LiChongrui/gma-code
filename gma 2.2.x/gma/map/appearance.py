# -*- coding: utf-8 -*-
from .import utils

from .base import clt, text, SpatRef, CoordinateTransformation, Miscellaneous

class CreateCompass:
    
    def __init__(self, Corner = (0.85, 0.85), Width = 0.05, Font = None, FontSize = 5, FontPROP = {}, Color = 'black'):
        self.Corner = Corner
        self.Width = Width

        self.FontPROP = utils.get_font_prop(Font, FontSize, FontPROP)
        
        self.LineWidth = 0.3

        self.FaceColor = utils.i_get_color(0, Color)
        self.TextColor = utils.i_get_color(1, Color)
    
    def GMACompass1(self):
        '''GMA Compass 1.'''
        # 按标准形状定义指北针4个顶点坐标
        X = self.Width
        Y = self.Width / 0.6
        
        P0 = self.Corner
        P1 = [self.Corner[0] + X * 0.5, self.Corner[1] + Y]
        P2 = [self.Corner[0] + X, self.Corner[1]]
        P3 = [self.Corner[0] + X * 0.5, self.Corner[1] + Y / 3]
        
        # 指北针
        North1 = clt.PolyCollection([[P0, P1, P2, P3]], facecolor = self.FaceColor,
                                    linewidth = 0, zorder = 50)
        
        North2 = clt.PolyCollection([[P0, P1, P2, P3]], facecolor = 'none',
                                    edgecolor = self.FaceColor,
                                    linewidth = self.LineWidth, zorder = 50)
        
        # 标记
        PText = [P1[0], P1[1] + Y * 0.1]
        
        Text = text.Text(*PText, 'N', c = self.TextColor, 
                         font = self.FontPROP, ha = 'center', va = 'bottom')
        
        return [North1, North2], [Text]

    def GMACompass2(self):
        '''GMA Compass 2.'''
        
        # 按标准形状定义指北针顶点坐标
        X = self.Width
        Y = self.Width / 0.6
        
        P0 = self.Corner
        P1 = [self.Corner[0] + X * 0.5, self.Corner[1] + Y]
        P2 = [self.Corner[0] + X, self.Corner[1]]
        P3 = [self.Corner[0] + X * 0.5, self.Corner[1] + Y / 3]

        # 指北针
        North1 = clt.PolyCollection([[P0, P1, P3]], facecolor = self.FaceColor, edgecolor = self.FaceColor,
                                    linewidth = self.LineWidth, zorder = 50)
        North2 = clt.PolyCollection([[P0, P1, P2, P3]], facecolor =  'none', edgecolor = self.FaceColor,
                                   linewidth = self.LineWidth, zorder = 50)

        # 标记
        PText = [P1[0], P1[1] + Y * 0.1]
        
        Text = text.Text(*PText, 'N', c = self.TextColor, 
                        font = self.FontPROP, ha = 'center', va = 'bottom')

        return [North1, North2], [Text]

    def GMACompass3(self):
        '''GMA Compass 3.'''
        
        # 按标准形状定义指北针顶点坐标
        X = Y = self.Width
        
        PB0 = [self.Corner[0], self.Corner[1] + Y * 0.5]
        PB1 = [self.Corner[0] + X * 0.5, self.Corner[1] + Y]
        PB2 = [self.Corner[0] + X, self.Corner[1] + Y * 0.5]
        PB3 = [self.Corner[0] + X * 0.5, self.Corner[1]]

        PL0 = [self.Corner[0] + X * 5 / 12, self.Corner[1] + Y * 7 / 12]
        PL1 = [self.Corner[0] + X * 7 / 12, self.Corner[1] + Y * 7 / 12]
        PL2 = [self.Corner[0] + X * 7 / 12, self.Corner[1] + Y * 5 / 12]
        PL3 = [self.Corner[0] + X * 5 / 12, self.Corner[1] + Y * 5 / 12]
        

        # 指北针
        North1 = clt.PolyCollection([[PB0, PL0, PL2, PB2],
                                     [PB1, PL1, PL3, PB3]],
                                    facecolor = self.FaceColor, edgecolor = self.FaceColor,
                                    linewidth = self.LineWidth, zorder = 50)
        
        North2 = clt.PolyCollection([[PB0, PL0, PB1, PL1, PB2, PL2, PB3, PL3]],
                                    facecolor =  'none', edgecolor = self.FaceColor,
                                    linewidth = self.LineWidth, zorder = 50)

        # 标记
        PText = [PB1[0], PB1[1] + Y * 0.05]
        
        Text = text.Text(*PText, 'N', c = self.TextColor, 
                        font = self.FontPROP, ha = 'center', va = 'bottom')

        return [North1, North2], [Text]

    def GMACompass4(self):
        '''GMA Compass 4.'''
        
        # 按标准形状定义指北针顶点坐标
        X = Y = self.Width
        
        PB0 = [self.Corner[0], self.Corner[1] + Y * 0.5]
        PB1 = [self.Corner[0] + X * 0.5, self.Corner[1] + Y]
        PB2 = [self.Corner[0] + X, self.Corner[1] + Y * 0.5]
        PB3 = [self.Corner[0] + X * 0.5, self.Corner[1]]
 
        PM0 = [self.Corner[0] + X * 0.25, self.Corner[1] + Y * 0.75]
        PM1 = [self.Corner[0] + X * 0.75, self.Corner[1] + Y * 0.75]
        PM2 = [self.Corner[0] + X * 0.75, self.Corner[1] + Y * 0.25]
        PM3 = [self.Corner[0] + X * 0.25, self.Corner[1] + Y * 0.25]

        PL0 = [self.Corner[0] + X * 1 / 3, self.Corner[1] + Y * 7 / 12]
        PL1 = [self.Corner[0] + X * 5 / 12, self.Corner[1] + Y * 2 / 3]
        PL2 = [self.Corner[0] + X * 7 / 12, self.Corner[1] + Y * 2 / 3]
        PL3 = [self.Corner[0] + X * 2 / 3, self.Corner[1] + Y * 7 / 12]
        
        PL4 = [self.Corner[0] + X * 2 / 3, self.Corner[1] + Y * 5 / 12]
        PL5 = [self.Corner[0] + X * 7 / 12, self.Corner[1] + Y * 1 / 3]
        PL6 = [self.Corner[0] + X * 5 / 12, self.Corner[1] + Y * 1 / 3]
        PL7 = [self.Corner[0] + X * 1 / 3, self.Corner[1] + Y * 5 / 12]

        # 指北针
        North1 = clt.PolyCollection([[PB0, PL7, PL3, PB2],
                                     [PB1, PL1, PL5, PB3],
                                     [PM0, PL0, PL4, PM2],
                                     [PM1, PL2, PL6, PM3]
                                     ],
                                    facecolor = self.FaceColor, edgecolor = self.FaceColor,
                                    linewidth = self.LineWidth, zorder = 50)
        
        North2 = clt.PolyCollection([[PB0, PL0, PM0, PL1,
                                      PB1, PL2, PM1, PL3,
                                      PB2, PL4, PM2, PL5,
                                      PB3, PL6, PM3, PL7]],
                                    facecolor = 'none',
                                    edgecolor = self.FaceColor,
                                    linewidth = self.LineWidth, zorder = 50)

        # 标记
        PText0 = [PB0[0] - X * 0.05, PB0[1]]
        PText1 = [PB1[0], PB1[1] + Y * 0.05]
        PText2 = [PB2[0] + X * 0.05, PB2[1]]
        PText3 = [PB3[0], PB3[1] - Y * 0.05]
        
        Text1 = text.Text(*PText0, 'W', c = self.TextColor,
                         font = self.FontPROP, ha = 'right', va = 'center')
        Text2 = text.Text(*PText1, 'N', c = self.TextColor,
                         font = self.FontPROP, ha = 'center', va = 'bottom')
        Text3 = text.Text(*PText2, 'E', c = self.TextColor,
                         font = self.FontPROP, ha = 'left', va = 'center')
        Text4 = text.Text(*PText3, 'S', c = self.TextColor,
                         font = self.FontPROP, ha = 'center', va = 'top')

        return [North1, North2], [Text1, Text2, Text3, Text4]
    
class CreateScaleBar:
    
    def __init__(self, Corner = (0.85, 0.85), BarLength = 0.05, MapProj = 'WGS84', 
                 BarUnit = 'km', Precision = 1, Font = None, FontSize = 5, FontPROP = {}, 
                 Color = 'black'):

        self.Corner = Corner
        self.BarLength = BarLength
        self.MapProj = SpatRef(MapProj)
        self.BarUnit = BarUnit
        
        self.FontPROP = utils.get_font_prop(Font, FontSize, FontPROP)
        self.LineColor = utils.i_get_color(0, Color)
        self.TextColor = utils.i_get_color(1, Color)

        self.Precision = Precision
        
        # 计算比例尺实际长度
        self.RealLength = self._cla_real_length_()

    def _cla_real_length_(self):
        '''Actual length.'''
        self.PST = self.Corner
        self.PEN = [self.Corner[0] + self.BarLength, self.Corner[1]]

        # if self.BarUnit == 'km':
        #     Unit = 'kilometer'
        # else:
        #     Unit = 'meter'

        misc = Miscellaneous([self.PST, self.PEN], self.MapProj)
        real_length = misc.cal_distance() / 1000
 
        return real_length
        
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
                                     zorder = 50)
                 
        Sub = clt.LineCollection(SubScale,
                                 edgecolor = self.LineColor,
                                 linewidth = SubWidth,
                                 zorder = 50)           

        # 标记
        PText0 = [Scale[0][1][0], Scale[0][1][1] + Height * 0.01]
        PText1 = [Scale[1][1][0], Scale[1][1][1] + Height * 0.01]
        PText2 = [Scale[2][1][0], Scale[2][1][1] + Height * 0.01]

        Text0 = text.Text(*PText0, 0, c = self.TextColor,
                         font = self.FontPROP, ha = 'center', va = 'bottom')
        T1 = str(round(self.RealLength * 0.5, self.Precision)).rstrip("0").rstrip('.')
        Text1 = text.Text(*PText1, T1,
                         c = self.TextColor, font = self.FontPROP, ha = 'center', va = 'bottom')
        T2 = f'{" " * len(self.BarUnit)}{str(round(self.RealLength, self.Precision)).rstrip("0").rstrip(".")} {self.BarUnit}'
        Text2 = text.Text(*PText2, T2,
                         c = self.TextColor, font = self.FontPROP, ha = 'center', va = 'bottom')

        return [Major, Sub], [Text0, Text1, Text2]

