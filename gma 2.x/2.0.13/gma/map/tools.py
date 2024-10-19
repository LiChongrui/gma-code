# -*- coding: utf-8 -*-

from .base import (SpatRef, CreatExtextBOU, DefaultMaxBOU, np, Miscellaneous, 
                    INITCoordinatePoint, CreateFeature)

def CreateGridFLines(LONRange = (-180, 180, 15), LATRange = (-90, 90, 15), TargetProj = 'WGS84'):
    '''生成经纬网网格。'''
    RUS = [1800, 900]
    
    TargetProj = SpatRef(TargetProj)

    ### 获取目标坐标系边界
    Left, Bottom, Right, Top = TargetProj.AeraOfUse
    
    # 保留 X 网格线
    try:
        XLOC = np.arange(LONRange[0], LONRange[1], LONRange[2])
    except:
        XLOC = np.arange(-180, 180, 15)
    
    if Right <= Left:
        XLOC = XLOC[~((XLOC > Right)&(XLOC < Left))]
    else:
        XLOC = XLOC[(XLOC > Left)&(XLOC < Right)]

    # 保留 Y 网格线
    try:
        YLOC = np.arange(LATRange[0], LATRange[1], LATRange[2])
    except:
        YLOC = np.arange(-90, 90, 15)  

    if Top <= Bottom:
        YLOC = YLOC[~((YLOC > Top)&(YLOC < Bottom))]
    else:
        YLOC = YLOC[(YLOC > Bottom)&(YLOC < Top)]

    ##################### 生成经纬网
    PL, PB, PR, PT = TargetProj.PlotAeraOfUse # 使用绘图范围，以避免生成无效点
    
    XPoints = []
    for x in XLOC:
        YL = np.linspace([x, PB], [x, PT], RUS[1])
        YL = Miscellaneous(YL, 'WGS84').TRANCoordinate(TargetProj)
        XPoints.append(YL.tolist()) 
    if XPoints == []:
        XLineFeatrue = None
    else:
        XLineFeatrue = CreateFeature(XPoints, GeomType = 'MultiLine', Proj = TargetProj)

    YPoints = []
    for y in YLOC:
        XL = np.linspace([PL, y], [PR, y], RUS[0])
        XL = Miscellaneous(XL, 'WGS84').TRANCoordinate(TargetProj)
        YPoints.append(XL.tolist())
    if YPoints == []:
        YLineFeatrue = None
    else:    
        YLineFeatrue = CreateFeature(YPoints, GeomType = 'MultiLine', Proj = TargetProj)
    
    return XLineFeatrue, YLineFeatrue   

def CreateFrameExtent(Extent = DefaultMaxBOU, ExtentProj = 'WGS84', TargetProj = None):
    '''获取地图框四边界线(优先方形)'''
    UsedProj = SpatRef(4326)
    ExtentProj = SpatRef(ExtentProj)
    
    if UsedProj != ExtentProj:
        Pt = [[Extent[0], Extent[1]], [Extent[2], Extent[3]]]
        ExtPt = CreateFeature(Pt, GeomType = 'MultiPoint', Proj = ExtentProj)  
        ExtPt = ExtPt.Reproject(UsedProj)
        (Left, Bottom), (Right, Top) = ExtPt.Points2D
    else:
        Left, Right = np.sort(np.clip([Extent[0], Extent[2]], DefaultMaxBOU[0], DefaultMaxBOU[2]))
        Bottom, Top = np.sort(np.clip([Extent[1], Extent[3]], DefaultMaxBOU[1], DefaultMaxBOU[3]))

    UsedProj._metadata['USAGE'] = [Left, Bottom, Right, Top]
    
    Frame = UsedProj.GetUseFeature()
    if UsedProj is None:
        World = UsedProj.GetUseFeatureInWGS84()    
    else:
        TargetProj = SpatRef(TargetProj)
        TargetWorld = TargetProj.GetUseFeatureInWGS84()  
        TargetFrame = TargetProj.GetUseFeature()

        ####### 
        FrameFT = Frame.Intersection(TargetWorld).Reproject(TargetProj)
        FrameBOU = CreatExtextBOU(*FrameFT.Boundary)

        Frame = CreateFeature(FrameBOU, GeomType = 'Polygon', Proj = TargetProj)   
        
        Frame = TargetFrame.Intersection(Frame)
        World = Frame.Intersection(TargetWorld).Reproject('WGS84')
        
    return Frame, World

# def CreateFrameExtent(Extent = DefaultMaxBOU, TargetProj = None):
#     '''获取地图框四边界线(优先方形)'''

#     try:
#         Left, Right = np.sort(np.clip([Extent[0], Extent[2]], DefaultMaxBOU[0], DefaultMaxBOU[2]))
#         Bottom, Top = np.sort(np.clip([Extent[1], Extent[3]], DefaultMaxBOU[1], DefaultMaxBOU[3]))
#     except:
#         Left, Bottom, Right, Top = DefaultMaxBOU
           
#     UsedProj = SpatRef(4326) 
    
#     UsedProj._metadata['USAGE'] = [Left, Bottom, Right, Top]

#     Frame = UsedProj.GetUseFeature()    
    
#     if UsedProj is None:
#         World = UsedProj.GetUseFeatureInWGS84()    
#     else:
#         TargetProj = SpatRef(TargetProj)
#         TargetWorld = TargetProj.GetUseFeatureInWGS84()  
#         TargetFrame = TargetProj.GetUseFeature()

#         ####### 
#         FrameFT = Frame.Intersection(TargetWorld).Reproject(TargetProj)#.Extent()

#         FrameBOU = np.concatenate(CreatExtextBOU(*FrameFT.Boundary))#.tolist()
#         Frame = CreateFeature(FrameBOU, GeomType = 'Polygon', Proj = TargetProj)   
        
#         Frame = TargetFrame.Intersection(Frame)
#         World = Frame.Intersection(TargetWorld).Reproject('WGS84')
        
#     return Frame, World

def CreatePlotFeature(Points, GeomType = 'MultiPoint', Projection = 'WGS84'):
    '''
    Generate gma.Feature for plotting points, lines, or polygons.

    Parameters
    ----------
    Points: list, tuple or array.
        The X (longitude), Y (latitude) coordinates of the point (or multiple points).

        For example： Points = [(130.1, 45.2), (131.5, 40.2)]

    **Optional
    ----------
    GeomType = str. Default 'MultiPoint'.
        The feature type. May be 'Point', 'MultiPoint', 'Line', 'MultiLine', 
        'MultiPolygon', 'Polygon'.
    
    Projection = str or int. Default 'WGS84'.
        The data coordinate system. Can be EPSG, WKT, Proj4, and other types of coordinate
        characters.

    Returns
    ----------
    Feature.
    
    '''
    Points = INITCoordinatePoint(Points)
    
    if GeomType in ['Point', 'MultiPoint']:
        PsNew = Points.tolist()
    else:    
        ## 每两个点之间生成 100 个点，以保证空间平滑
        PNumber = 100
        if (Points[0] != Points[-1]).any():
            Points = np.concatenate([Points, Points[[0]]])

        PsNew = []
        for i in range(len(Points) - 1):
            P1 = Points[i]
            P2 = Points[i + 1]
            PsNew0 = np.linspace(P1, P2, PNumber).tolist()
            PsNew = PsNew + PsNew0
            
    PlotFeature = CreateFeature(PsNew, GeomType = GeomType, Proj = Projection) 
       
    return PlotFeature 
        
##########################################################   
