# -*- coding: utf-8 -*-

from .rcs import *
from ..algorithm.spmis.meatran import Miscellaneous, INITPoint
    
def CreateGridFLines(LONRange = (-180, 180, 15), LATRange = (-90, 90, 15), TargetProj = 'WGS84'):
    '''生成经纬网网格。'''
    RUS = [3600, 1800]
    
    if isinstance(TargetProj, SpatRef):
        pass
    else:
        TargetProj = SpatRef(TargetProj)

    ### 获取目标坐标系边界
    Left, Bottom, Right, Top = TargetProj.AeraOfUse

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

    # if Left < LONRange[0]:
    #     LONRange[0] = Left - (Left - LONRange[0]) % LONRange[2]
    # if Right > LONRange[1]:
    #    LONRange[1] = Right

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
    
    XLineFeatrue = CreateFeature(XPoints, Type = 'MultiLine', Projection = TargetProj.Proj)
        
    # 生成 Y 网格线
    YLOC = np.arange(LATRange[0], LATRange[1], LATRange[2])
    YLOC = YLOC[(YLOC >= Bottom)&(YLOC <= Top)]               

    YPoints = []
    for y in YLOC:
        XL = XLine.copy()
        XL[:, 1] = y
        XL = Miscellaneous(XL, 'WGS84').TRANCoordinate(TargetProj.Proj)
        YPoints.append(XL.tolist())

    YLineFeatrue = CreateFeature(YPoints, Type = 'MultiLine', Projection = TargetProj.Proj)
    
    return XLineFeatrue, YLineFeatrue    
          
def _CreatExtextBOU(Left, Bottom, Right, Top):
    '''生成边界范围坐标'''
    PNumber = 500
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
    try:
        Extent = np.array(Extent, dtype = np.float32)
        LR = ~np.isfinite(Extent)
        if LR.any() or len(LR) != 4:
            raise
        Left, Bottom, Right, Top = Extent
        AreaOfUse = TargetProj.AeraOfUse
    except:
        Left, Bottom, Right, Top = [-179.99, -89.99, 179.99, 89.99]
 
    ## 使用区域和目标区域
    Target = TargetProj.GetUseFeatureInWGS84()
    Used = UsedProj.GetUseFeatureInWGS84()
    WorMAX = Target.Intersection(Used)
    
    # 1、生成一个原始的边框
    if Left <= Right:
        OInBOU = CreateOriginalFeature(Left, Bottom, Right, Top)
    else:
        OInBOU = CreateWGS84Feature(Left, Bottom, Right, Top)
    
    # 2、用目标坐标系在 WGS84 下的范围裁剪(保证不会超过边界)
    OInBOU = OInBOU.Intersection(WorMAX)  
    if OInBOU is None:
        print('Out of range of coordinate system supported, modified to coordinate system range!')
        OInBOU = WorMAX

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
    Frame = TBOU.Intersection(TargetProj.GetUseFeature())    
    
    # 6.生成去除日期变更线的边界 / 用于裁剪图层
    World = TBOU.Intersection(WorMAX)  
    
    return Frame, World

def CreatePlotFeature(Points, Type = 'MultiPoint', Projection = 'WGS84'):
    '''
    Generate gma.Feature for plotting points, lines, or polygons.

    Parameters
    ----------
    Points: list, tuple or array.
        The X (longitude), Y (latitude) coordinates of the point (or multiple points).

        For example： Points = [(130.1, 45.2), (131.5, 40.2)]

    **Optional
    ----------
    Type = str. Default 'MultiPoint'.
        The feature type. May be 'Point', 'MultiPoint', 'Line', 'MultiLine', 
        'MultiPolygon', 'Polygon'.
    
    Projection = str or int. Default 'WGS84'.
        The data coordinate system. Can be EPSG, WKT, Proj4, and other types of coordinate
        characters.
    
    '''
    Points = INITPoint(Points)
    
    if Type in ['Point', 'MultiPoint']:
        PsNew = Points.tolist()
    else:    
        ## 每两个点之间生成 100 个点，以保证空间平滑
        PNumber = 100
        PsNew = []
        for i in range(len(Points) - 1):
            P1 = Points[i]
            P2 = Points[i + 1]
            PsNew0 = np.linspace(P1, P2, PNumber).tolist()
            PsNew = PsNew + PsNew0
            
    PlotFeature = CreateFeature(PsNew, Type = Type, Projection = Projection) 
       
    return PlotFeature 
        
########################################################## 内核崩溃，弃用    
def FeatureToMaskDataSet(Feature, Resolution):
    '''Rasterize Feature to dataset.'''
    # DTCode = GMADTToGDALCode(DataType)

    # 1.初始化分辨率
    if isinstance(Resolution, (int, float)):
        if Resolution <= 0:
           raise ValueError('Resolution must be a positive real number!') 
    else:
        raise ValueError('Resolution must be a positive real number!')

    ## 1.1 计算 Rows 和 Columns, 并构造仿射变换
    BOU = Feature.Boundary
    Rows = int((BOU[2] - BOU[0]) / Resolution + 1)
    Columns = int((BOU[3] - BOU[1]) / Resolution + 1)
    GeoT = (BOU[0], Resolution, 0, BOU[3], 0, -Resolution)

    OutNoData = 0
    burnValues = [1]

    # 3.创建变化目标
    TRLayer = CreateLayer(Projection = Feature.Projection)
    

    TRDataset = CreateDataSet(1, Rows, Columns, DataType = 0,
                              Transform = GeoT, Projection = Feature.Projection)


    Options = gdal.RasterizeOptions(noData = OutNoData,
                                    xRes = Resolution,
                                    yRes = Resolution,
                                    burnValues = burnValues)

    gdal.RasterizeLayer(TRDataset.GetGDALDataset(), [1],
                        TRLayer._Layer, burn_values=[1])

    del TRLayer

    return DataSet(TRDataset)
