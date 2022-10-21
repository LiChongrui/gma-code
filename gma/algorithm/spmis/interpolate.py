# -*- coding: utf-8 -*-
"""
空间插值！
"""
from collections import namedtuple
from gma.algorithm.spmis.utils import *
from gma.algorithm.spmis.meatran import *
from scipy.spatial import Voronoi

def OrderPoly(Points):
    """有序多边形。按顺时针方向排列 Points 多边形的顶点!"""
    Points = INITPoint(Points)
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
            initialize.CheckGEOPAR(Resolution = Resolution)     
            self.Resolution = Resolution
            
    def _GetRangeArray(self):
        '''生成目标经纬度数组及长宽！'''
        
        LON = np.arange(self.Left, self.Right + self.HR, self.Resolution)
        LAT = np.arange(self.Top, self.Bottom - self.HR, -self.Resolution)
        
        self.XLON, self.YLAT = len(LON), len(LAT)

        self.XYs = ToNumericArray(np.meshgrid(LON, LAT)).reshape(2, self.XLON * self.YLAT).T

class IPolate(SPINT):
    '''反距离权重插值'''
    def __init__(self, Points, Values, Boundary = None, Resolution = None, InProjection = 'WGS84'):
        
        SPINT.__init__(self, Points, Values, Boundary, Resolution)
        IPolate._INITData(self, InProjection)
 
    def _INITData(self, InProjection):
        '''根据坐标系确定距离矫正方式'''
        InWKT = osr.GetUserInputAsWKT(InProjection)
        
        if InWKT in [5, 6]:
            raise ValueError(f'不支持的坐标系 {InProjection}!')
        
        InSpat = osr.SpatialReference(InWKT)
        
        if InSpat.IsProjected() == 0:
            # 非投影坐标系
            if InSpat.IsGeographic() == 1 and InSpat.GetAuthorityCode('GEOGCS') == '4326':
                pass
            else:
                self.Points = TRANCoordinate(self.Points, InProjection = InProjection, OutProjection = 'EPSG:4326')
                self.XYs = TRANCoordinate(self.XYs, InProjection = InProjection, OutProjection = 'EPSG:4326')
            self.GType = 'GEOGCS'
        else:
            # 投影坐标系
            self.GType = 'PROJCS'  
  
    def IDW(self, Power = 2, SearchRadius = 12):
        
        P = ToNumericArray(Power)
        initialize.ValueType(SearchRadius, 'pint')
        
        DistanceMethod = Euclidean if self.GType == 'PROJCS' else Haversine 

        LDs = np.zeros((len(self.XYs), len(self.Values)))
        
        for i in range(len(self.Points)):
            LDs[:, i] = DistanceMethod(self.XYs, self.Points[i]).squeeze()
    
        Args = LDs.argsort(axis = 1)[:,:SearchRadius]
        LDs = LDs[np.ogrid[:len(LDs)], Args.T].T
        Values = self.Values[Args.T].T

        # 开始插值
        SumLD = LDs ** -P
        SumVal = SumLD * Values
        SumINF = SumLD.sum(axis = 1)
        IDWResult = np.sum(SumLD * Values, axis = 1) / SumINF
        
        NT = namedtuple('IDW', ['Data', 'Transform'])
    
        return NT(IDWResult.reshape(self.YLAT, self.XLON), self.Transform)
        
    def _VertexPolyMap(self):
        '''生成顶点多边形'''
        PointRegion = self.VOR.point_region
        Regions = self.VOR.regions
        
        VertexPolyMap = []
        NumLOC = []

        for i, ar in enumerate(self.Points):
            Index = np.where(PointRegion == i)[0][0]
            Region = Regions[i]
            if -1 not in Region and Region != []:
                VertexPolyMap.append(CreatePolygon(OrderPoly(self.Vertices[Region])))
                NumLOC.append(Index)
                
        return NumLOC, VertexPolyMap       

    def NaturalNeighbor(self):
        """自然邻域法插值。"""
        
        # 生成泰森多边形
        self.VOR = Voronoi(self.Points, incremental = True)
        # 顶点
        self.Vertices = self.VOR.vertices
        
        # 生成顶点多边形
        NumLOC, VertexPolyMap = IPolate._VertexPolyMap(self) 
        
        # 生成插值数组
        NNResult = np.zeros(len(self.XYs))
        
        for i, ar in enumerate(self.XYs):
            vor = Voronoi(self.Points, incremental = True)
            vor.add_points(np.array([ar]))
            vor.close()

            # 去除重复顶点
            NewVertices = vor.vertices # 新顶点
            New = np.array([NV for NV in NewVertices if NV not in self.Vertices])

            if len(New) < 3:
                NNResult[i] = self.Values[Euclidean([ar], self.Points).ravel().argsort() <= 2].mean()
                continue

            # 计算新面积
            NewPolygon = CreatePolygon(OrderPoly(New))
            # NewPolygonArea = NewPolygon.Area()
            
            # 计算权重
            WeightsArea = np.array([NewPolygon.Intersection(VPM).Area() for VPM in VertexPolyMap])
            
            # 重置面积
            # NewPolygonArea = np.min([WeightsArea.sum(), NewPolygonArea])
            
            NNResult[i] = (self.Values[NumLOC] * WeightsArea).sum() / WeightsArea.sum()
            
        NT = namedtuple('NaturalNeighbor', ['Data', 'Transform'])
    
        return NT(NNResult.reshape(self.YLAT, self.XLON), self.Transform)
