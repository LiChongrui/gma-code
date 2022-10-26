# -*- coding: utf-8 -*-
"""
空间插值！
"""
from collections import namedtuple
from gma.algorithm.spmis.poly import *
from gma.algorithm.spmis.meatran import *
from scipy.optimize import curve_fit
from scipy.interpolate import bisplrep, bisplev

class IPolate(SPINT):
    '''空间插值'''
    def __init__(self, Points, Values, Boundary = None, Resolution = None, InProjection = 'WGS84'):
        
        SPINT.__init__(self, Points, Values, Boundary, Resolution)
        IPolate._INITData(self, InProjection)
 
    def _INITData(self, InProjection):
        '''根据坐标系确定距离矫正方式'''
        self.InWKT = osr.GetUserInputAsWKT(InProjection)
        
        if self.InWKT in [5, 6]:
            raise ValueError(f'不支持的坐标系 {InProjection}!')
        
        self.InSpat = osr.SpatialReference(self.InWKT)
        
        if self.InSpat.IsProjected() == 0:
            # 非投影坐标系
            if self.InSpat.IsGeographic() == 1 and self.InSpat.GetAuthorityCode('GEOGCS') == '4326':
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
        VertexPolyMap = []
        NumLOC = []
        
        for i, ar in enumerate(self.Points):
            Index = np.where(self.PointRegion == i)[0][0]
            Region = self.Regions[i]

            VertexPolyMap.append(CreatePolygon(OrderPoly(self.Vertices[Region])))
            NumLOC.append(Index)
                
        return NumLOC, VertexPolyMap  
    
    def _CreatMaskArray(self, BPoints):
        '''根据输入点组成的多边形生成掩膜数组'''
        
        # 创建要素
        NewPolygon = CreatePolygon(OrderPoly(BPoints))
        
        # 创建图层
        Driver = ogr.GetDriverByName('Memory')
        DS = Driver.CreateDataSource('')
        LY = DS.CreateLayer('', srs = self.InSpat, geom_type = ogr.wkbMultiPolygon)
        
        # 定义要素
        FeatureDefn = ogr.FeatureDefn()
        FeatureDefn.SetGeomType(ogr.wkbMultiPolygon)
        
        # 写入要素    
        FU = ogr.Feature(FeatureDefn)
        FU.SetGeometry(NewPolygon)
        LY.CreateFeature(FU)
        
        # 创建栅格数据集
        DataSet = gdal.GetDriverByName('MEM').Create('', self.XLON, self.YLAT, 1, 1)
        DataSet.SetProjection(self.InWKT)
        DataSet.SetGeoTransform(self.Transform)   
        
        # 转换
        gdal.RasterizeLayer(DataSet, [1], LY, burn_values = [1]) 
        
        # 获取掩膜数组
        MaskArray = DataSet.ReadAsArray().astype(np.bool8)
        
        return MaskArray

    def NaturalNeighbor(self):
        """自然邻域法插值。"""
        
        DistanceMethod = Euclidean if self.GType == 'PROJCS' else Haversine 
                   
        # 生成泰森多边形    
        self.PointRegion, self.Regions, self.Vertices, InfiniteRegion = VoronoiVertices(self.Points)
        
        # 生成掩膜数组
        BPoints = self.Points[InfiniteRegion]
        MaskArray = IPolate._CreatMaskArray(self, BPoints).flatten()
        
        # 生成顶点多边形
        NumLOC, VertexPolyMap = IPolate._VertexPolyMap(self) 
        
        # 生成插值数组
        NNResult = np.full(len(self.XYs), np.nan, dtype = np.float32)
        
        for i in np.where(MaskArray == 1)[0]:
            ar = self.XYs[[i]]
        
            vor = Voronoi(self.Points, incremental = True)
            vor.add_points(ar)
            vor.close()

            # 去除重复顶点
            NewVertices = vor.vertices # 新顶点
            New = np.array([NV for NV in NewVertices if NV not in self.Vertices])

            if len(New) < 3:
                DIS = DistanceMethod(ar, self.Points).ravel()
                LOC = DIS.argsort()[:12]
                D = DIS[LOC]
                W = D / D.sum()
                R = (self.Values[LOC] * W).sum()
                NNResult[i] = R
                continue

            # 计算新面积
            NewPolygon = CreatePolygon(OrderPoly(New))
            
            # 计算权重
            WeightsArea = np.array([NewPolygon.Intersection(VPM).Area() for VPM in VertexPolyMap])
       
            NNResult[i] = (self.Values[NumLOC] * WeightsArea).sum() / WeightsArea.sum()
            
        NT = namedtuple('NaturalNeighbor', ['Data', 'Transform'])
    
        return NT(NNResult.reshape(self.YLAT, self.XLON), self.Transform)

    def Trend(self, Order = 1):    
        '''趋势面插值'''        
        ContS, Equation = CreatePolynomial(Order)
        if len(ContS) > len(self.Points):
            TResult = np.full(len(self.XYs), np.inf)
            pcov = np.full([len(ContS)] * 2, np.nan)
        else:
            FunC = eval(f'lambda X, {", ".join(ContS)}: {Equation}')
            popt, pcov = curve_fit(FunC, self.Points.T, self.Values)

            TResult = FunC(self.XYs.T, *popt)
            
        NT = namedtuple('Trend', ['Data', 'Transform', 'PCOV'])
    
        return NT(TResult.reshape(self.YLAT, self.XLON), self.Transform, pcov)
    
    
    def BSpline(self, Weights = 0.1):
        '''全局 B-样条函数插值'''
        
        Weight = INITWeights(Weights)

        W = np.pad(Weight, (0, np.max([0, len(self.Values) - Weight.size])), mode = 'edge')
        
        if (9 < W.size <= 16):
            K = 2
        elif W.size < 9:
            K = 1
        else:
            K = 3
        
        tck = bisplrep(*self.Points.T, self.Values, w = W, kx = K, ky = K)
        
        NewLON = np.unique(self.XYs[:,0])
        NewLAT = np.unique(self.XYs[:,1])
    
        BSResult = bisplev(NewLON, NewLAT, tck)[:, ::-1].T
        
        NT = namedtuple('BSpline', ['Data', 'Transform'])
    
        return NT(BSResult, self.Transform)
