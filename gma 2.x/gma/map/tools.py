# -*- coding: utf-8 -*-

from .exspat import SpatRef, np, CreateFeature, _CreatExtextBOU
from ..algos.spmis.meatran import Miscellaneous, INITPoint
    
def CreateGridFLines(LONRange = (-180, 180, 15), LATRange = (-90, 90, 15), TargetProj = 'WGS84'):
    '''生成经纬网网格。'''
    RUS = [3600, 1800]
    
    if isinstance(TargetProj, SpatRef):
        pass
    else:
        TargetProj = SpatRef(TargetProj)

    ### 获取目标坐标系边界
    Left, Bottom, Right, Top = TargetProj.PlotAeraOfUse

    try:
        LONRange = np.array(LONRange)
        LR = ~np.isfinite(LONRange)
        if LR.any() or len(LR) != 3:
            raise
    except:
        LONRange = [-180, 180, 15]
  
    try:
        LATRange = np.array(LATRange)
        BT = ~np.isfinite(LATRange)
        if BT.any() or len(BT) != 3:
            raise
    except:
        LATRange = [-90, 90, 15]

    # 滑动经度边界
    if LONRange[1] == 180:
        if Right > LONRange[1]:
            LONRange[1] = Right

    XLine = np.linspace([Left, 0], [Right, 0], RUS[0])
    YLine = np.linspace([0, Bottom], [0, Top], RUS[1])

    # 生成 X 网格线
    XLOC = np.arange(LONRange[0], LONRange[1], LONRange[2])
    XLOC = XLOC[(XLOC >= Left)&(XLOC <= Right)]

    XPoints = []
    for x in XLOC:
        YL = YLine.copy()
        YL[:, 0] = x
        YL = Miscellaneous(YL, 'WGS84').TRANCoordinate(TargetProj.Proj)
        XPoints.append(YL.tolist()) 
    if XPoints == []:
        XLineFeatrue = None
    else:
        XLineFeatrue = CreateFeature(XPoints, GeomType = 'MultiLine', Projection = TargetProj.Proj)
        
    # 生成 Y 网格线
    YLOC = np.arange(LATRange[0], LATRange[1], LATRange[2])
    YLOC = YLOC[(YLOC >= Bottom)&(YLOC <= Top)]               

    YPoints = []
    for y in YLOC:
        XL = XLine.copy()
        XL[:, 1] = y
        XL = Miscellaneous(XL, 'WGS84').TRANCoordinate(TargetProj.Proj)
        YPoints.append(XL.tolist())
    if YPoints == []:
        YLineFeatrue = None
    else:    
        YLineFeatrue = CreateFeature(YPoints, GeomType = 'MultiLine', Projection = TargetProj.Proj)
    
    return XLineFeatrue, YLineFeatrue   

def CreateFrameExtent(Extent = [-179.99, -89.98, 179.99, 89.98], TargetProj = None):
    '''获取地图框四边界线(优先方形)'''

    try:
        Left, Right = np.sort(np.clip([Extent[0], Extent[2]], -179.99, 179.99))
        Bottom, Top = np.sort(np.clip([Extent[1], Extent[3]], -89.98, 89.98))
    except:
        Left, Bottom, Right, Top = [-179.99, -89.98, 179.99, 89.98]
           
    UsedProj = SpatRef(4326)    
    UsedProj.PlotAeraOfUse = Left, Bottom, Right, Top    

    Frame = UsedProj.GetUseFeature()    
    
    if UsedProj is None:
        World = UsedProj.GetUseFeatureInWGS84()    
    else:
        TargetProj = SpatRef(TargetProj)
        TargetWorld = TargetProj.GetUseFeatureInWGS84()  
        TargetFrame = TargetProj.GetUseFeature()
        
        FrameLY = Frame.ToLayer().Reproject(TargetProj).Envelope()
        FrameBOU = np.concatenate(_CreatExtextBOU(*FrameLY.Boundary)).tolist()
        Frame = CreateFeature(FrameBOU, GeomType = 'Polygon', Projection = TargetProj)   
        
        Frame = TargetFrame.Intersection(Frame)
        World = TargetWorld.Intersection(Frame)
        
    return Frame, World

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
    Points = INITPoint(Points)
    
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
            
    PlotFeature = CreateFeature(PsNew, GeomType = GeomType, Projection = Projection) 
       
    return PlotFeature 
        
##########################################################   

