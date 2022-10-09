
from gma.algorithm.spmis import *

def _INITBoundary(Boundary):
    '''初始化边界'''
    if len(Boundary) != 4:
        raise ValueError('插值边界设置错误!')
    Left, Bottom, Right, Top = ToNumericArray(Boundary)
    if Left >= Right:
        raise ValueError(f'右边界({Right})必须大于左边界({Left})!')
    if Bottom >= Top:
        raise ValueError(f'上边界({Top})必须大于下边界({Bottom})!')
    return Left, Bottom, Right, Top

def _INITInput(Points, Values):
    '''初始化坐标点和数据'''
    Points = initialize.INITCoordinatePoint(Points)
    Values = ToNumericArray(Values)
    if len(Points) != len(Values):
        raise ValueError(f'坐标点个数({len(Points)})与值数量不一致({len(Values)})!')
    return Points, Values 

def IDW(Points, Values, Boundary = None, Resolution = None, P = 2):
    '''反距离权重差值！'''
    Points, Values = _INITInput(Points, Values)
    
    if Boundary is None:
        Left, Bottom, Right, Top = *Points.min(axis = 0), *Points.max(axis = 0)
    else:
        Left, Bottom, Right, Top = _INITBoundary(Boundary)
    
    if Resolution is None:
        Resolution = np.min([Right - Left, Top - Bottom]) * 0.1
    else:
        initialize.CheckGEOPAR(Resolution = Resolution)
    P = ToNumericArray(P)    

    # 生成目标经纬度数组
    LON = np.arange(Left, Right + Resolution, Resolution)
    LAT = np.arange(Bottom, Top + Resolution, Resolution)
    
    XYs = ToNumericArray(np.meshgrid(LON, LAT)).reshape(2, len(LON) * len(LAT)).T
    
    LDs = np.zeros((len(XYs), len(Values)))
    for i in range(len(Points)):
        LDs[:, i] = Haversine(XYs, Points[i])
        
    SumLD = LDs ** -P
    SumINF = SumLD.sum(axis = 1)
    IDWResult = np.sum(SumLD * Values, axis = 1) / SumINF     

    return IDWResult
