# -*- coding: utf-8 -*-
"""
空间插值！
"""
from collections import namedtuple
from gma.algorithm.spmis.poly import *
from gma.algorithm.spmis.meatran import *
from gma.algorithm.spmis.krige import variogram
from gma.algorithm.spmis.krige.core import *
from scipy.optimize import curve_fit,least_squares
from scipy.interpolate import bisplrep, bisplev
from scipy.spatial import cKDTree
from scipy.linalg import solve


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
        
        if (9 <= W.size < 16):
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
    
class OKriging(IPolate):
    '''普通克里金法'''

    def __init__(self, Points, Values, Boundary = None, Resolution = None, 
                 InProjection = 'WGS84', 
                 VariogramModel = 'Linear',
                 VariogramParameters = None,
                 **kwargs):
        
        IPolate.__init__(self, Points, Values, Boundary, Resolution, InProjection)
        
        self.eps = eps
        
        # 制定半变异函数
        self.VariogramModel = VariogramModel
        if self.VariogramModel in DefaultParameters:
            self.VariogramFUN = getattr(variogram, self.VariogramModel)
        else:
            raise ValueError(f'请从支持的 {", ".join(DefaultParameters)} 中选择模型！')
        
        # 生成协方差函数列列表
        self.VParametersList = GetVariogramParameters(VariogramModel, VariogramParameters)     
        if self.VParametersList is None:
            self.VParametersList = self._INITVariogramModel(**kwargs)
        
        # 调整输入数据
        if self.GType == 'PROGCS':
            self.Center = (self.Points.min(axis = 0) + self.Points.max(axis = 0)) * 0.5
            self.AnisotropyScaling = AnisotropyScaling
            self.AnisotropyAngle = AnisotropyAngle
        else:
            self.Center = np.array([0,0])
            self.AnisotropyScaling = 1.0
            self.AnisotropyAngle = 0.0
        self.AdjustPoints = AdjustAnisotropy(self.Points, self.Center, 
                                             [self.AnisotropyScaling], 
                                             [self.AnisotropyAngle])
        
    def _INITVariogramModel(self, **kwargs):
        '''初始化参数'''
        
        if 'NLags' in kwargs:
            NLags = ToNumericArray(kwargs['NLags']).flatten()[0]
        else:
            NLags = 6
            
        if 'Weight' in kwargs:
            Weight = ToNumericArray(kwargs['Weight']).flatten().astype(bool)[0]
        else:
            Weight = False

        Lags, SEMI = INITVariogramModel(self.Points, self.Values, NLags, self.GType)
        
        # 为求解自动参数准备
        if self.VariogramModel == "Linear":
            X0 = [np.ptp(SEMI) / np.ptp(Lags), np.min(SEMI)]
            BNDS = ([0.0, 0.0], [np.inf, np.max(SEMI)])
        elif self.VariogramModel == "Power":
            X0 = [np.ptp(SEMI) / np.ptp(Lags), 1.1, np.min(SEMI)]
            BNDS = ([0.0, 0.001, 0.0], [np.inf, 1.999, np.max(SEMI)])
        else:
            X0 = [np.ptp(SEMI), 0.25 * np.max(Lags),  np.min(SEMI)]
            BNDS = ([0.0, 0.0, 0.0], [10.0 * np.max(SEMI), np.max(Lags), np.max(SEMI)])
        
        # 最小二乘法求解默认参数
        def _VariogramResiduals(Params, X, Y, Weight):
            if Weight:
                Weight = 1.0 / (1.0 + np.exp(-2.1972 / (0.1 * np.ptp(X)) * (0.7 * np.ptp(X) + np.min(X) - x))) + 1 
            else:
                Weight = 1
            return (self.VariogramFUN(X, *Params) - Y) * Weight

        RES = least_squares(_VariogramResiduals, X0, bounds = BNDS, loss = "soft_l1",
                            args = (Lags, SEMI, Weight))
                            
        return RES.x
        
    def _ExecLoop(self, A, BD, BDIdx):
        """通过遍历所有指定点来求解克里金插值结果。"""
        
        n = BD.shape[1]
        OKResults = np.zeros([2, len(BD)])

        for i,bd in enumerate(BD):
            BSelector = BDIdx[i] 

            ASelector = np.concatenate((BSelector, np.array([A.shape[0] - 1])))
            a = A[ASelector[:, None], ASelector]

            if np.any(np.abs(bd) <= self.eps):
                ZeroValue = True
                ZeroIndex = np.where(np.abs(bd) <= self.eps)
            else:
                ZeroIndex = None
                ZeroValue = False
            b = np.zeros((n + 1, 1))
            b[:n, 0] = -self.VariogramFUN(bd, *self.VParametersList)
            if ZeroValue:
                b[ZeroIndex[0], 0] = 0.0
            b[n, 0] = 1.0

            x = solve(a, b)

            OKResults[:, i] = x[:n, 0].dot(self.Values[BSelector]), -x[:, 0].dot(b[:, 0])

        return OKResults

    def Execute(self, SearchRadius = 12):
        """计算克里金插值结果和相关方差"""
        initialize.ValueType(SearchRadius, 'pint')
        
        if SearchRadius > len(self.AdjustPoints):
            SearchRadius = len(self.AdjustPoints)
        
        if self.GType == 'PROJCS':
            XYs = AdjustAnisotropy(self.XYs, self.Center, 
                                   [self.AnisotropyScaling], 
                                   [self.AnisotropyAngle])
            AdjustPoints = self.AdjustPoints
            LDs = cdist(AdjustPoints, AdjustPoints)
        else:
            AP = np.radians(self.AdjustPoints)
            AdjustPoints = AP.copy()
            AdjustPoints[:, 0] = np.cos(AP[:, 0]) * np.cos(AP[:, 1])
            AdjustPoints[:, 1] = np.sin(AP[:, 0]) * np.cos(AP[:, 1])
            AdjustPoints = np.concatenate([AdjustPoints, np.sin(AP[:, [1]])], axis = 1)
 
            RXYs = np.radians(self.XYs)
            XYs = RXYs.copy()
            XYs[:, 0] = np.cos(RXYs[:, 0]) * np.cos(RXYs[:, 1])
            XYs[:, 1] = np.sin(RXYs[:, 0]) * np.cos(RXYs[:, 1])
            XYs = np.concatenate([XYs, np.sin(RXYs[:, [1]])], axis = 1)
            
            LDs = GreatCircleDistance(self.AdjustPoints, self.AdjustPoints)

        # 查找最邻近的点
        Tree = cKDTree(AdjustPoints)
        BD, BDIdx = Tree.query(XYs, k = SearchRadius, eps = self.eps)

        if self.GType == 'GEOGCS':
            XY0 = np.repeat(self.XYs[:,[0]], BD.shape[1], axis = 1).flatten()
            XY1 = np.repeat(self.XYs[:,[1]], BD.shape[1], axis = 1).flatten()
            AD = np.array([self.AdjustPoints[:, 0][BDIdx].flatten(), self.AdjustPoints[:, 1][BDIdx].flatten()]).T
            BD = GreatCircleDistance(np.array([XY0, XY1]).T, AD, Mode = 1).reshape(BD.shape)
            
        n = len(AdjustPoints)
        A = np.zeros((n + 1, n + 1))
        
        A[:n, :n] = -self.VariogramFUN(LDs, *self.VParametersList)
        # 填充主对角线
        np.fill_diagonal(A, 0.0)
        # 对 n 以外的点进行修正
        A[n, :] = 1.0
        A[:, n] = 1.0
        A[n, n] = 0.0

        OKResults = self._ExecLoop(A, BD, BDIdx)
        
        NT = namedtuple('OrdinaryKrige', ['Data', 'SigmaSQ', 'Transform'])
    
        return NT(OKResults[0].reshape(self.YLAT, self.XLON), 
                   OKResults[1].reshape(self.YLAT, self.XLON), self.Transform)
