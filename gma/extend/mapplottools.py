# -*- coding: utf-8 -*-
try:
    import cartopy.crs as ccrs
    from cartopy.io.shapereader import Reader
    import matplotlib.patches as ptc
except:
    raise ImportError('空间绘图支持模块依赖 cartopy 和 matplotlib！请确保正确安装 cartopy 和 matplotlib ！')   

from functools import partial

import numpy as np

from gma.algorithm.core.dataio import Open
from gma.utils import smc
from osgeo import osr


def AddCompass(ax, LOC = (0.85, 0.85), SCA = 0.05, FontSize = 14):
    '''
    简介
    ----------
    添加指北针
    
    参数
    ----------    
    ax: GeoAxesSubplot。绘制指北针的子图。
    
    **可选参数
    ----------
    LOC = tuple。指北针位置。默认 (0.85, 0.85)。
    
    SCA = float。指北针大小。默认 0.05。
    
    FontSize = int。指北针的 "N" 字母大小。默认 16。
    
    '''
    
    # 获取子图的左、右、下、上范围
    MinX, MaxX = ax.get_xlim()
    MinY, MaxY = ax.get_ylim()
    WidthY, WidthX = MaxY - MinY, MaxX - MinX
    
    # 计算指北针中心点坐标
    CP = [MinX + WidthX * LOC[0], MinY + WidthY * LOC[1]]

    # 按标准形状定义指北针4个顶点坐标
    Top = [CP[0], CP[1] + WidthY * SCA]

    Bottom = [CP[0], CP[1] - WidthY * SCA / 3]

    Left = [CP[0] - WidthY * SCA * 0.6, CP[1] - WidthY * SCA]

    Right = [CP[0] + WidthY * SCA * 0.6, CP[1] - WidthY * SCA]
    
    # 添加指北针
    North = ptc.Polygon([Left, Top, Right, Bottom], color = 'k', zorder = 100)
    ax.add_patch(North) 
    
    # 添加指北针 N 标签
    ax.text(s = 'N',
            x = CP[0],
            y = CP[1] + WidthY * SCA * 1.2,
            fontsize = FontSize,
            horizontalalignment = 'center',
            verticalalignment = 'bottom',
            zorder = 100)


def AddScaleBar(ax, LOC = (0.25, 0.1), SCA = 0.1, FontSize = 8, PROJType = 'PROJCS', Unit = 'km', UnitPad = None, BarWidth = 1):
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
    
    PROJType = str。子图的坐标系类型（投影坐标系或地理坐标系（'GEOGCS'））。默认为投影坐标系（'PROJCS'）。
    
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

def AddGeometries(ax, ShpFile, EdgeColor = 'gray', LineWidth = 0.5, FaceColor = 'none', Zorder = 2):
    '''
    添加底图。
    
    参数
    ----------    
    ax: GeoAxesSubplot。绘制底图的子图。
    
    **可选参数
    ----------
    ShpFile = str。绘制矢量底图的路径。
    
    EdgeColor = str。边框颜色。默认 'gray'。
    
    LineWidth = float。边框宽度。默认 0.5。 
    
    FaceColor = str。填充颜色。默认无填充（'none'）。
    
    Zorder = int。图层序号。默认 2（越大越考靠顶）。
    '''
    ShpDataSet = Open(ShpFile)
    ShpLY = ShpDataSet.GetLayer(0)
    WKTCRS = ShpLY.Projection
    
    shp = Reader(ShpFile)
    ax.add_geometries(shp.geometries(), 
                      crs = GetCRS(WKTCRS),
                      edgecolor = EdgeColor,
                      linewidths = LineWidth,
                      facecolor = FaceColor,
                      zorder = Zorder) 
    

def AddLegend(ax, ColorList, LegendName = 'Lenged', LengedInterval = 0.05, LegendSize = 10, LegendFamily = 'SimSun',
              LabelList = None, TextInterval = 0.01, LabelFamily = 'SimSun', 
              LOC = (0.1, 0.4), SCA = 0.04, AspectRatio = 1.5, 
              Columns = 2, ColumnWide = 0.3, RowInterval = 0.015,
              FontSize = 8, EdgeColor = 'k', EdgeWidth = 0.1):
    '''
    生成离散图例
    
    参数
    ----------    
    ax: GeoAxesSubplot。绘制底图的子图。
    
    ColorList: list。颜色列表。
    
    **可选参数
    ----------
    LegendName = str。图例标题。默认为 'Lenged'。
    
    LengedInterval = float。图例标题到图例内容的间隔。默认 0.05。
    
    LegendSize = float。图例标题字体大小。默认 10。
    
    LegendFamily = str。图例标题字体。默认宋体（SimSun）。
    
    LabelList = list。图例颜色对应的名称。默认为空（None）。
    
    TextInterval = float。图例文字到图的间隔。默认 0.01。
    
    LabelFamily = str。图例文字的字体。默认宋体（SimSun）。
      
    LOC = tuple。图例右上角位置。默认 (0.1, 0.4)。
    
    SCA = float。图例单个要素大小。默认 0.04。
    
    AspectRatio = float。图例框长宽比。默认 1.5。
    
    Columns = int。图例列数。默认 2 列。
    
    ColumnWide = float。图例列宽。默认 0.3。
    
    RowInterval = float。图例行间距。默认 0.015。
    
    FontSize = int。图例文字的大小。默认 8。    
    
    EdgeColor = 'k'。子图边框颜色。默认 'k'。
    
    EdgeWidth = float。子图边框宽度。默认 0.1。 
  
    '''
    NUM = len(ColorList)
    if LabelList == None:
        LabelList = [''] * NUM
    
    # 位置处理
    MinX, MaxX = ax.get_xlim()
    MinY, MaxY = ax.get_ylim()
    WidthY, WidthX = MaxY - MinY, MaxX - MinX
    
    ## 每个要素大小
    YLength = WidthX * SCA
    XLength = YLength * AspectRatio
    
    # 要素间隔
    YWidth = YLength + WidthY * RowInterval
    XWidth = WidthX * ColumnWide
    
    # 确定初始位置
    SX, SY = MinX + WidthX * LOC[0], MinY + WidthY * LOC[1] - YLength
    
    # 确定每个图例 左下角位置
    Rows = int(np.ceil(NUM / Columns))
    LOCS = [(SX + XWidth * x, SY - YWidth * y)  for x in range(Columns) for y in range(Rows)]
    Box = partial(ptc.Rectangle, width = XLength, height = YLength, edgecolor = EdgeColor, linewidth = EdgeWidth, zorder = 100)
    
    # 绘制图例名
    ax.text(s = LegendName, x = MinX + WidthX * LOC[0], y = SY + YLength + YWidth * LengedInterval, 
            fontdict={'family':LegendFamily}, fontsize = LegendSize, horizontalalignment = 'left', zorder = 100)    

    for i in range(NUM):
        
        # 绘制方框
        LEGBox = Box(LOCS[i], facecolor = ColorList[i])
        ax.add_patch(LEGBox)
        # 绘制文本
        TextLOC = (LOCS[i][0] + XLength * (1 + TextInterval), LOCS[i][1] + 0.5 * YLength)
        ax.text(s = LabelList[i],
                x = TextLOC[0],
                y = TextLOC[1],
                fontsize = FontSize,
                horizontalalignment = 'left',
                verticalalignment = 'center',
                fontdict={'family':LabelFamily},
                zorder = 100)
        
        

def GetCRS(WKTCRS):
    '''获取坐标系'''
    PROJ = osr.SpatialReference()
    PROJ.ImportFromWkt(WKTCRS)
    if PROJ.IsProjected() != 0:
        EPSG = PROJ.GetAttrValue('AUTHORITY',1)
        CRS = ccrs.epsg(EPSG)
    else:
        CRS = ccrs.PlateCarree()   
    return CRS
    