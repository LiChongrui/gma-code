# -*- coding: utf-8 -*-
"""
几何体相关
"""

from ..core.iplib import np, ogr, combinations, spatial
from .utils import INITPoint, INITInput, INITBoundary
from .static import Letters
from ..core.arrpro import ToNumericArray
from ..core.check import ValueType

def OrderPoly(Points):
    """有序多边形。按顺时针方向排列 Points 多边形的顶点!"""
    Points = INITPoint(Points).tolist()
    MeanX, MeanY = np.mean(Points, axis = 0)
    def Condition(x):
        return np.rad2deg(np.arctan2(x[0] - MeanX, x[1] - MeanY))
    return sorted(Points, key = Condition)

def CreatePolygon(Points):
    '''创建多边形'''
    Points = INITPoint(Points)
    Polygon = ogr.Geometry(ogr.wkbPolygon)
    
    LR = ogr.Geometry(ogr.wkbLinearRing)
    for XY in Points: 
        LR.AddPoint(*XY)
    LR.CloseRings()
    
    Polygon.AddGeometry(LR)
    return Polygon

def CreateLine(Points):
    '''创建线要素'''
    Points = INITPoint(Points)

    GEOM = ogr.Geometry(ogr.wkbLineString)
    for XY in Points: 
        GEOM.AddPoint(*XY)
    
    return GEOM

def CreatePoint(Points):
    '''创建点要素'''
    Points = INITPoint(Points)

    GEOM = ogr.Geometry(ogr.wkbMultiPoint)

    for XY in Points: 
        PO = ogr.Geometry(ogr.wkbPoint)
        PO.AddPoint(*XY)
        GEOM.AddGeometry(PO)
    
    return GEOM

class SPINT:
    
    def __init__(self, Points, Values, Boundary = None, Resolution = None):
        
        self.Points, self.Values = INITInput(Points, Values)
        SPINT._GetBoundary(self, Boundary)  
        SPINT._GetResolution(self, Resolution)
        
        self.HR = self.Resolution * 0.5
        if Boundary is None:
            self.Transform = (self.Left - self.HR, self.Resolution, 0, self.Top + self.HR, 0, -self.Resolution)
        else:
            self.Transform = (self.Left, self.Resolution, 0, self.Top, 0, -self.Resolution)
  
        SPINT._GetRangeArray(self)
    
    def _GetBoundary(self, Boundary):
        '''获取边界！'''
        if Boundary is None:
            self.Left, self.Bottom = self.Points.min(axis = 0)
            self.Right, self.Top = self.Points.max(axis = 0)
        else:
            self.Left, self.Bottom, self.Right, self.Top = INITBoundary(Boundary)
            
    def _GetResolution(self, Resolution):
        '''获取分辨率！'''
        if Resolution is None:
            self.Resolution = np.min([self.Right - self.Left, self.Top - self.Bottom]) * 0.1
        else:
            self.Resolution = ValueType(Resolution, 'preal')
            
    def _GetRangeArray(self):
        '''生成目标经纬度数组及长宽！'''
        
        # LON = np.arange(self.Left, self.Right + self.HR, self.Resolution)
        # LAT = np.arange(self.Top, self.Bottom - self.HR, -self.Resolution)

        # self.XLON, self.YLAT = len(LON), len(LAT)

        self.XLON = int(np.ceil((self.Right - self.Left) / self.Resolution))
        self.YLAT = int(np.ceil((self.Top - self.Bottom) / self.Resolution))
        
        LON = np.arange(self.XLON) * self.Resolution + self.Left
        LAT = self.Top - np.arange(self.YLAT) * self.Resolution     

        self.XYs = ToNumericArray(np.meshgrid(LON, LAT)).reshape(2, self.XLON * self.YLAT).T

def VoronoiVertices(Points):
    """
    生成泰森多边形标记（区域序号，多边形点端点位置，端点数组，无限区域序号），并使无限区域有限。
    """   
    Points = INITPoint(Points)
    
    VOR = spatial.Voronoi(Points, incremental = True)
    Vertices = VOR.vertices
    
    # NewRegions = []
    NewVertices = Vertices.copy()
    
    # 几何中心和半径
    Center = Points.mean(axis=0)
    Radius = Points.ptp(axis = 0).max() * 2
    
    # 构建包含给定点的所有脊    
    AllRidges = {}
    RidgePoints = VOR.ridge_points
    RidgeVertices = VOR.ridge_vertices
    for p1, p2, v1, v2 in np.concatenate([RidgePoints, RidgeVertices], axis = 1):
        AllRidges.setdefault(p1, []).append((p2,v1,v2))
        AllRidges.setdefault(p2, []).append((p1,v1,v2))
        
    # 重构无限区域
    PointRegion = VOR.point_region
    Regions = VOR.regions[:]
    
    # 记录无限区域，方便提取边界
    InfiniteRegion = []

    for p1, pr in enumerate(PointRegion):
        Vertice = np.array(Regions[pr])
        
        # 跳过正常区域
        if (Vertice != -1).all() and Vertice.size != 0:
            continue
        Ridges = AllRidges[p1]
        NewRegion = Vertice[Vertice != -1]
 
        for p2, v1, v2 in Ridges:
            if v2 < 0:
                v1, v2 = v2, v1
            if v1 >= 0:
                # 有限脊：已在该区域
                continue

            # 计算无限脊的缺失端点
            T = Points[p2] - Points[p1] # 切线
            T /= np.linalg.norm(T)
            n = np.array([-T[1], T[0]])  # 正常

            MidPoint = Points[[p1, p2]].mean(axis=0)
            Direction = np.sign(np.dot(MidPoint - Center, n)) * n
            FarPoint = Vertices[v2] + Direction * Radius

            NewRegion = np.append(NewRegion, len(NewVertices))

            NewVertices = np.append(NewVertices, [FarPoint], axis = 0)
            
        # 更新 
        Regions[pr] = list(NewRegion)
        # 记录无限区域点
        InfiniteRegion.append(p1)

    return PointRegion, Regions, NewVertices, InfiniteRegion

def CreatePolynomial(Order):
    '''生成多项式插值函数（公式）'''
    Order = ValueType(Order, 'pint')
    if Order > 52:
        Order = 52
        
    L = Letters[:Order]
    ContS = ['ct']
    
    Equation = 'ct'
    for i in range(1, Order +1):
        
        X = list(set([x for x in combinations(['X[0]'] * i + ['X[1]'] * i, i)]))

        n = 0
        for n in range(len(X)):
            C = L[i-1] + str(n)
            Equation = f"{Equation} + {C} * {' * '.join(X[n])}"
            ContS.append(C)
            n = n + 1
    
    return ContS, Equation   



