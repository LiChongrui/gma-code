# -*- coding: utf-8 -*-
from .utils import *

class CreateCompass:
    
    def __init__(self, LOC = (0.85, 0.85), Width = 0.05, Font = None, FontSize = 5, FontPROP = {}, Color = 'black'):
        self.LOC = LOC
        self.Width = Width
        self.FontPROP = GetFontPROP(Font, FontSize, FontPROP)
        
        self.FaceColor = iGetColor(0, Color)
        self.TextColor = iGetColor(1, Color)
    
    def GMACompass1(self):
        '''指北针样式 1 '''
        # 按标准形状定义指北针4个顶点坐标
        X = self.Width
        Y = self.Width / 0.6
        
        P0 = [self.LOC[0], self.LOC[1] - Y / 6]
        
        P1 = [self.LOC[0] - X * 0.5, self.LOC[1] - Y / 2]
        
        P2 = [self.LOC[0], self.LOC[1] + Y / 2]
        
        P3 = [self.LOC[0] + X * 0.5, self.LOC[1] - Y / 2]
        
        # 指北针
        North = ptc.Polygon([P0, P1, P2, P3],
                            facecolor =  self.FaceColor, 
                            linewidth = 0, 
                            zorder = 100)
        
        # 标记
        PText = [P2[0], P2[1] + Y * 0.1]
        
        Text = plt.text(*PText, 'N', c = self.TextColor, 
                        font = self.FontPROP, ha = 'center', va = 'bottom')
        
        return North, Text
    
class CreateScaleBar:
    
    def __init__(self, LOC = (0.85, 0.85), Width = 0.05, Font = None, FontSize = 5, FontPROP = {}, Color = 'black'):
        self.LOC = LOC
        self.Width = Width
        self.FontPROP = GetFontPROP(Font, FontSize, FontPROP)
        self.Color = GetColor(Color)    

    def AddScaleBar(ax, LOC = (0.25, 0.1), SCA = 0.1, FontSize = 8, Unit = 'km', UnitPad = None, BarWidth = 1):
        '''
        添加比例尺。
        
        参数
        ----------    
        ax: GeoAxesSubplot。绘制比例尺的子图。
        
        **可选参数
        ----------
        LOC = tuple。指北针位置。默认 (0.25, 0.1)。
        
        SCA = float。指北针大小。默认 0.1。
        
        FontSize = int。比例尺文字的大小。默认 8。 
        
        Unit = str。比例尺单位。默认为千米（km）。
        
        UnitPad = float。比例尺单位至比例尺形状右端的比例距离。默认自动距离（None）。
        
        BarWidth = float。比例尺 Bar 线宽。默认为 1。
        
        '''
        
        if Unit == 'km':
            SS = 0.001
        else:
            Unit == 'm'
            SS = 1
    
        # 获取子图的左、右、下、上范围
        MinX, MaxX = ax.get_xlim()
        MinY, MaxY = ax.get_ylim()
        WidthY, WidthX = MaxY - MinY, MaxX - MinX
        
        # 比例尺长度
        if PROJType == 'PROJCS':
            LH = WidthX * SCA * SS
        else:
            MINLAT = (MinY + MaxY) * 0.5
            LH = smc.CALDistance([(MINLAT, 0), (MINLAT, WidthX * SCA)]) * SS
        if LH > 100:
            LH = int(LH)
        else:
            LH = round(LH, 1)
        L = LH * 2
            
        # 比例尺的 Y 坐标
        PY = MinY + WidthY * LOC[1]
        P1X = MinX + WidthY * LOC[0] - WidthX * SCA 
        P2X = MinX + WidthY * LOC[0] - WidthX * SCA * 0.5
        P3X = MinX + WidthY * LOC[0]
        P4X = MinX + WidthY * LOC[0] + WidthX * SCA 
        
        # 画线
        ax.hlines(y = PY,  xmin = P1X, xmax = P4X, colors = "black", ls = "-", lw = BarWidth, zorder = 100)
        ax.vlines(x = P1X,  ymin = PY, ymax = PY + WidthX * SCA * 0.1, colors = "black", ls = "-", lw = BarWidth, zorder = 100)
        ax.vlines(x = P2X,  ymin = PY, ymax = PY + WidthX * SCA * 0.06, colors = "black", ls = "-", lw = BarWidth * 0.5, zorder = 100)
        ax.vlines(x = P3X,  ymin = PY, ymax = PY + WidthX * SCA * 0.1, colors = "black", ls = "-", lw = BarWidth, zorder = 100)
        ax.vlines(x = P4X,  ymin = PY, ymax = PY + WidthX * SCA * 0.1, colors = "black", ls = "-", lw = BarWidth, zorder = 100)
        
        # 写标签
        ax.text(P1X, PY + WidthX * SCA * 0.15, '0', horizontalalignment = 'center', fontsize = FontSize, zorder = 100)
        ax.text(P3X, PY + WidthX * SCA * 0.15, LH, horizontalalignment = 'center', fontsize = FontSize, zorder = 100)
        ax.text(P4X, PY + WidthX * SCA * 0.15, L, horizontalalignment = 'center', fontsize = FontSize, zorder = 100)
        
        if UnitPad is None:
            XX = np.ceil(len(str(L)) * 0.5)
            UnitPad = 0.15 * XX
        ax.text(P4X + WidthX * SCA * UnitPad, PY + WidthX * SCA * 0.15, Unit, horizontalalignment = 'left', 
                fontsize = FontSize, zorder = 100)

