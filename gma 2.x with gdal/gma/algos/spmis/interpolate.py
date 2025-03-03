# -*- coding: utf-8 -*-
"""
空间插值！
"""
from .base import (np, namedtuple,spatial, optimize, interpolate, linalg, SpatRef,
                   ValueType, env, CreateFeature, ToNumericArray, partial)

from .poly import SPINT, CreatePolygon, OrderPoly, CreatePolynomial, VoronoiVertices
from .meatran import Euclidean, Haversine
from .krige import variogram
from .krige import core 
from . import static

class IPolate(SPINT):
    '''空间插值'''
    def __init__(self, Points, Values, Boundary = None, Resolution = None, 
                 InProjection = 'WGS84'):
        
        super().__init__(Points, Values, Boundary, Resolution)
        
        self.InSpat = SpatRef(InProjection)
        
        if 'projected' in self.InSpat.Type.lower():
            self.GType = 'PROJCS'  
        else:
            self.GType = 'GEOGCS'
      
    def _GetSearchID(self, DistanceMethod, Points = None):
        '''搜索距离'''

        if Points is None:
            Points = self.Points
        
        MaxPT = env.MaxPT
        Nums = int(MaxPT / len(Points)) + 1
        
        num_s = range(0, len(self.XYs), Nums)
        
        ### 回调函数使用
        l = len(num_s)
        for i, s in enumerate(num_s, 1):
            
            LDs = DistanceMethod(self.XYs[s:s + Nums], Points)  
            ### 0 值计算负指数有问题，这里对 0 重新赋值
            LDs[LDs == 0] = 1e-7
            if env.CallBack:
                env.CallBack(i / l)

            yield LDs
    
    def _init_distance_method_(self):
        '''初始化距离计算方法'''
        if self.GType == 'PROJCS' :
            return Euclidean
        else:
            Semi = (self.InSpat.SemiMajor + self.InSpat.SemiMinor) * 0.5
            return partial(Haversine, R = Semi)

    def IDW(self, Power = 2, SearchRadius = 12):
        
        P = ValueType(Power, 'real')
        SearchRadius = ValueType(SearchRadius, 'pint')
        
        DistanceMethod = self._init_distance_method_()
        
        def _CALIDW(LDs):

            Args = LDs.argsort(axis = 1)[:,:SearchRadius]
            LDs = LDs[np.ogrid[:len(LDs)], Args.T].T
            Values = self.Values[Args.T].T
            
            # 开始插值
            SumLD = LDs ** -P
            # SumVal = SumLD * Values
            SumINF = SumLD.sum(axis = 1)
            IDWResult = np.sum(SumLD * Values, axis = 1) / SumINF  
            
            return IDWResult
        
        ### 分块插值，避免数据过大时爆内存
        IDWResult = np.concatenate([_CALIDW(SearthRES) for SearthRES 
                                    in self._GetSearchID(DistanceMethod)])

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

        NewPolygon = CreateFeature(OrderPoly(BPoints), GeomType = 'Polygon', Proj = self.InSpat)

        NewLayer = NewPolygon.ToLayer()
        
        MaskDataSet = NewLayer.ToDataSet(Resolution = self.Resolution)
        MaskArray = MaskDataSet.ToArray()#.astype(np.bool8)
        
        return MaskArray

    def NaturalNeighbor(self):
        """自然邻域法插值。"""
        
        DistanceMethod = self._init_distance_method_()
                   
        # 生成泰森多边形    
        self.PointRegion, self.Regions, self.Vertices, InfiniteRegion = VoronoiVertices(self.Points)
        
        # 生成掩膜数组
        BPoints = self.Points[InfiniteRegion]
        MaskArray = self._CreatMaskArray(BPoints).flatten()
        
        # 生成顶点多边形
        NumLOC, VertexPolyMap = self._VertexPolyMap() 
        
        # 生成插值数组
        NNResult = np.full(len(self.XYs), np.nan, dtype = np.float32)
        
        for i in np.where(MaskArray == 1)[0]:
            ar = self.XYs[[i]]
        
            vor = spatial.Voronoi(self.Points, incremental = True)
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
            WeightsArea = np.array([NewPolygon.goverlay(VPM, method = 'Intersection').area 
                                    for VPM in VertexPolyMap])
       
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
            popt, pcov = optimize.curve_fit(FunC, self.Points.T, self.Values)

            TResult = FunC(self.XYs.T, *popt)
            
        NT = namedtuple('Trend', ['Data', 'Transform', 'PCOV'])
    
        return NT(TResult.reshape(self.YLAT, self.XLON), self.Transform, pcov)
    
    
    def BSpline(self, Weights = 0.1):
        '''全局 B-样条函数插值'''

        Weight = ToNumericArray(Weights).flatten()

        if (np.isfinite(Weight).all() and (Weight > 0).all()) is False:
            raise ValueError("The weight value must be a positive real number!")

        W = np.pad(Weight, (0, np.max([0, len(self.Values) - Weight.size])), mode = 'edge')
        
        if (9 <= W.size < 16):
            K = 2
        elif W.size < 9:
            K = 1
        else:
            K = 3
        
        tck = interpolate.bisplrep(*self.Points.T, self.Values, w = W, kx = K, ky = K)
        
        NewLON = np.unique(self.XYs[:,0])
        NewLAT = np.unique(self.XYs[:,1])
    
        BSResult = interpolate.bisplev(NewLON, NewLAT, tck)[:, ::-1].T
        
        NT = namedtuple('BSpline', ['Data', 'Transform'])
    
        return NT(BSResult, self.Transform)
    
class Kriging(IPolate):
    '''克里金法插值'''

    def __init__(self, Points, Values, Boundary = None, Resolution = None, 
                 InProjection = 'WGS84', 
                 VariogramModel = 'Linear',
                 VariogramParameters = None,
                 SearchRadius = 12, 
                 KMethod = 'Ordinary',
                 **kwargs):

        if KMethod not in ['Universal', 'Ordinary']:
            raise ValueError("Undefined Kriging method. Please select 'Universal' or 'Ordinary'!")
        else:
            self.KMethod = KMethod
            
        SearchRadius = ValueType(SearchRadius, 'pint')
        
        super().__init__(Points, Values, Boundary, Resolution, InProjection)
        
        self.SearchRadius = np.min([SearchRadius, len(self.Points)])
        
        self.eps = static.eps
        
        # 初始化半变异函数及参数
        self.VariogramModel, self.VParametersList = core.GetVariogramParameters(VariogramModel, VariogramParameters)
        self.VariogramFUN = getattr(variogram, self.VariogramModel)
        if self.VParametersList is None:
            self.VParametersList = self._INITVariogramModel(**kwargs)
        
        # 调整输入数据
        if self.GType == 'PROJCS':
            self.Center = (self.Points.min(axis = 0) + self.Points.max(axis = 0)) * 0.5
            self.AnisotropyScaling = static.AnisotropyScaling
            self.AnisotropyAngle = static.AnisotropyAngle
            self.DistanceMethod = spatial.distance.cdist
        else:
            # 方便后期优化
            self.Center = np.array([0,0])
            self.AnisotropyScaling = 1.0
            self.AnisotropyAngle = 0.0
            self.DistanceMethod = core.GreatCircleDistance
        
        self.AdjustPoints = core.AdjustAnisotropy(self.Points, self.Center, 
                                                  [self.AnisotropyScaling], 
                                                  [self.AnisotropyAngle])
        self.XYs = core.AdjustAnisotropy(self.XYs, self.Center,
                                         [self.AnisotropyScaling], 
                                         [self.AnisotropyAngle])
        
    def _INITVariogramModel(self, **kwargs):
        '''初始化参数'''
        
        if 'NLags' in kwargs:
            NLags = ValueType(kwargs['NLags'], 'pint')
            if NLags < 2:
                NLags = 2
        else:
            NLags = 6
            
        if 'Weight' in kwargs:
            Weight = ValueType(kwargs['Weight'], 'bool')
        else:
            Weight = False

        Lags, SEMI = core.INITVariogramModel(self.Points, self.Values, NLags, self.GType)
        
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
                Weight = 1.0 / (1.0 + np.exp(-2.1972 / (0.1 * np.ptp(X)) * (0.7 * np.ptp(X) + np.min(X) - X))) + 1 
            else:
                Weight = 1
            return (self.VariogramFUN(X, *Params) - Y) * Weight

        RES = optimize.least_squares(_VariogramResiduals, X0, bounds = BNDS, loss = "soft_l1",
                                     args = (Lags, SEMI, Weight))
                            
        return RES.x
    
    def _GetKrigingMatrix(self):
        """获取克里金矩阵"""
            
        LDs = self.DistanceMethod(self.AdjustPoints, self.AdjustPoints)
        
        A = -self.VariogramFUN(LDs, *self.VParametersList)
        A = np.pad(A, (0, 1), constant_values = 1)
        # 填充主对角线
        np.fill_diagonal(A, 0.0)
 
        return  A
    
    def _UKExec(self, A, LDs):
        """泛克里金求解"""
        Args = LDs.argsort(axis = 1)[:,:self.SearchRadius]
        Values = self.Values[Args.T].T

        B = -self.VariogramFUN(LDs, *self.VParametersList)
        B[np.abs(LDs) <= self.eps] = 0.0
        B = np.pad(B, ((0,0),(0,1)), constant_values = 1)
        
        # A 的逆矩阵
        AInv = linalg.inv(A)
        
        X = np.dot(B, AInv)

        B = B[np.ogrid[:len(B)], Args.T].T
        X = X[np.ogrid[:len(X)], Args.T].T
        X = X / X.sum(axis = 1, keepdims = True)

        UKResults = np.sum(X * Values, axis = 1), np.sum((X * -B), axis = 1)

        return UKResults
    
    def _OKExec(self, A, LDs):
        """普通克里金求解"""
        Args = LDs.argsort(axis = 1)[:,:self.SearchRadius]
        LDs = LDs[np.ogrid[:len(LDs)], Args.T].T

        B = -self.VariogramFUN(LDs, *self.VParametersList)
        B[np.abs(LDs) <= self.eps] = 0.0
        B = np.pad(B, ((0,0),(0,1)), constant_values = 1)

        OKResults = np.zeros([2, len(LDs)])

        for i, b in enumerate(B):
            
            BSelector = Args[i] 
            ASelector = np.append(BSelector, len(self.AdjustPoints))
            a = A[ASelector[:, None], ASelector]  
            x = linalg.solve(a, b)
            
            OKResults[:, i] = x[:self.SearchRadius].dot(self.Values[BSelector]), -x.dot(b)

        return OKResults
    
    def Execute(self):
        '''克里金插值''' 

        A = self._GetKrigingMatrix()

        if self.KMethod == 'Universal':
            # KResults = self._UKExec(A, LDs)
            KResults0, KResults1 = [], []
            for LDs in self._GetSearchID(self.DistanceMethod): 
                K0, K1 = self._UKExec(A, LDs)
                KResults0.append(K0)
                KResults1.append(K1)
  
            KResults0 = np.concatenate(KResults0)
            KResults1 = np.concatenate(KResults1)            
            
        else:
            LDs = self.DistanceMethod(self.XYs, self.AdjustPoints)
            KResults0, KResults1 = self._OKExec(A, LDs)

  
        NT = namedtuple('Kriging', ['Data', 'SigmaSQ', 'Transform'])
    
        return NT(KResults0.reshape(self.YLAT, self.XLON),
                  KResults1.reshape(self.YLAT, self.XLON), self.Transform)
