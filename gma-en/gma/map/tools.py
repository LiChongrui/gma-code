# -*- coding: utf-8 -*-

from .rcs import *
from ..algorithm.spmis.utils import INITBoundary
from ..algorithm.spmis.meatran import Miscellaneous
    
def CreateGridFLines(LONRange = (-180, 180, 15), LATRange = (-90, 90, 15)):
    '''生成经纬网网格。
    UsedProj: 用来限制经纬网使用区域
    
    '''

    RUS = [360, 180]
    Offset = 0.001
    
    UsedProj = SpatRef('WGS84')
            
    AeraOfUse = UsedProj.AeraOfUse
    Central = UsedProj._GetCentralLongitude()
    if UsedProj.EPSG != 0:
        pass
    elif Central != 0:
        AeraOfUse[0] = AeraOfUse[0] - Central
        AeraOfUse[2] = AeraOfUse[2] - Central
        
    if AeraOfUse[0] == -180:
        AeraOfUse[0] = AeraOfUse[0] + Offset
    if AeraOfUse[2] == 180:
        AeraOfUse[2] = AeraOfUse[2] - Offset

    try:
        LR = ~np.isfinite(LONRange)
        if LR.any() or len(LR) != 3:
            raise
    except:
        LONRange = [-180, 180, 15]
  
    try:
        BT = ~np.isfinite(LATRange)
        if BT.any() or len(BT) != 3:
            raise
    except:
        LATRange = [-90, 90, 15]

    XLine = np.linspace([AeraOfUse[0], 0], [AeraOfUse[2], 0], RUS[0])
    YLine = np.linspace([0, AeraOfUse[1]], [0, AeraOfUse[3]], RUS[1])

    # 生成 X 网格线
    XLOC = np.arange(LONRange[0], LONRange[1], LONRange[2])
    if XLOC[0] == -180:
        XLOC[0] = XLOC[0] + Offset
    XLOC = XLOC[(XLOC >= AeraOfUse[0])&(XLOC <= AeraOfUse[2])]
    
    XPoints = []
    for x in XLOC:
        YL = YLine.copy()
        YL[:, 0] = x
        XPoints.append(YL.tolist()) 
    
    XLineFeatrue = CreateFeature(XPoints, Type = 'MultiLineString', Projection = 'WGS84')
        
    # 生成 Y 网格线
    YLOC = np.arange(LATRange[0], LATRange[1], LATRange[2])
    YLOC = YLOC[(YLOC >= AeraOfUse[1])&(YLOC <= AeraOfUse[3])]               

    YPoints = []
    for y in YLOC:
        XL = XLine.copy()
        XL[:, 1] = y
        YPoints.append(XL.tolist())

    YLineFeatrue = CreateFeature(YPoints, Type = 'MultiLineString', Projection = 'WGS84')
    
    return XLineFeatrue, YLineFeatrue    
          
def _CreatExtextBOU(Left, Bottom, Right, Top):
    '''生成边界范围坐标'''

    # 将四个顶点转到目标坐标系
    DUDIInTAG = [[Left, Top],
                 [Left, Bottom], 
                 [Right, Bottom],
                 [Right, Top]]    

    PLeft = np.linspace(DUDIInTAG[0], DUDIInTAG[1], PNumber)
    PBottom = np.linspace(DUDIInTAG[1], DUDIInTAG[2], PNumber)
    PRight = np.linspace(DUDIInTAG[2], DUDIInTAG[3], PNumber)          
    PTop = np.linspace(DUDIInTAG[3], DUDIInTAG[0], PNumber) 

    return PLeft, PBottom, PRight, PTop 

def CreateFrameExtent(Extent = [-179.99, -89.99, 179.99, 89.99], TargetProj = 'WGS84'):
    '''获取地图框四边界线(优先方形)'''

    UsedProj = SpatRef('WGS84')
        
    if isinstance(TargetProj, SpatRef):
        pass
    else:
        TargetProj = SpatRef(TargetProj) 
        
    Left, Bottom, Right, Top = INITBoundary(Extent)  
    ## 使用区域和目标区域
    Target = TargetProj.GetUseFeatureInWGS84()
    Used = UsedProj.GetUseFeatureInWGS84()
    WorMAX = Target.Intersection(Used)
    
    # 1、生成一个原始的边框
    PBOUPoints = np.concatenate(_CreatExtextBOU(Left, Bottom, Right, Top)).tolist()
    OInBOU = CreateFeature(PBOUPoints, Type = 'Polygon', Projection = UsedProj.Proj)
    
    # 2、用目标坐标系在 WGS84 下的范围裁剪(保证不会超过边界)
    OInBOU = OInBOU.Intersection(WorMAX)  
    
    ################## 正确
    
    # 3、确定新范围
    PBOUPoints = np.array(OInBOU.Reproject(TargetProj.Proj).Points2D)

    PLeft, PBottom, PRight, PTop = [PBOUPoints[:, 0].min(),
                                    PBOUPoints[:, 1].min(),
                                    PBOUPoints[:, 0].max(),
                                    PBOUPoints[:, 1].max()]  

    # 4.生成原生目标区域
    PBOUPs = np.concatenate(_CreatExtextBOU(PLeft, PBottom, PRight, PTop)).tolist()  
    TBOU = CreateFeature(PBOUPs, Type = 'Polygon', Projection = TargetProj.Proj)
    
    # 5.生成图框边界
    Frame = TBOU.Intersection(TargetProj.GetUseFTInWGS84ByCentral())    
    
    # 6.生成去除日期变更线的边界 / 用于裁剪图层
    World = TBOU.Intersection(WorMAX)  
    
    return Frame, World
    
    
    