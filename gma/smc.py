# -*- coding: utf-8 -*-
"""
空间杂项计算。
"""

from gma.algorithm.spmis import meatran as _mt
from gma.algorithm.spmis import interpolate as _inp


def TRANCoordinate(Points, InProjection = 'WGS84', OutProjection = 'EPSG:4490'):
    '''
    简介
    ----------
    【坐标转换】。将输入单点或多点的坐标转换为目标坐标系下的坐标。

    参数
    ----------
    Points: list、tuple 或 array。需要转换的点（或多点）的 X（经度），Y（纬度）坐标（如果有，也可包含 Z（高程））。

        例如： Points = [(130.1, 45.2), (131.5, 40.2)]

    **可选参数
    ----------
    InProjection = str。输入坐标点的坐标系。默认为 'WGS84'（EPSG:4326）。

    OutProjection = str。输出坐标点的坐标系。默认为 'China Geodetic Coordinate System 2000'（EPSG:4490）。

    返回
    ----------
    类型：list。

    '''

    return _mt.Miscellaneous(Points, InProjection).TRANCoordinate(OutProjection)

def CALDistance(Points, Projection = 'WGS84', Unit = 'meter'):
    '''
    简介
    ----------
    【计算距离】。计算输入两点或多点之间依次连接后的总距离。

    参数
    ----------
    Points: list、tuple 或 array。需要计算距离的两点（或多点）的 X（经度），Y（纬度）坐标。至少有 2 个坐标点。

        例如：Points = [(130.1, 45.2), (131.5, 40.2)]

    **可选参数
    ----------
    Projection = str。输入坐标点的坐标系。默认为 'WGS84'（EPSG:4326）。

    Unit = str。计算距离结果的单位。默认为 'meter'（米）。

        支持的单位还有：'decimeter'（分米），'centimeter'（厘米）, 'millimeter'（毫米）, 'micron'（微米）, 'picometer'（皮米）, 
        'fermi'（费米）, 'kilometer'（千米）, 'inch'（英寸）, 'foot'（英尺）, 'yard'（码）, 'mile'（英里）, 'mil'（密尔）, 
        'point'（pt 字体大小单位）, 'survey foot'（测量英尺）, 'survey mile'（测量英里）, 'nautical mile'（海里）, 
        'angstrom'（埃）, 'astronomical unit'（天文单位）, 'light year'（光年）, 'parsec'（秒差距）。

    返回
    ----------
    类型：float。

    '''

    return _mt.Miscellaneous(Points, Projection).CALDistance(Unit = Unit)


def CALArea(Points, Projection = 'WGS84', Unit = 'square meter'):
    '''
    简介
    ----------
    【计算面积】。计算输入多点组成多边形的面积。

    参数
    ----------
    Points: list、tuple 或 array。需要计算面积多边形的顶点的 X（经度），Y（纬度）坐标。

        例如：Points = [(130.1, 45.2), (131.5, 40.2), (131.5, 45.2)]

    **可选参数
    ----------
    Projection = str。输入坐标点的坐标系。默认为 'WGS84'（EPSG:4326）。

    Unit = str。计算面积结果的单位。默认为 'square meter'（平方米）。

        支持的单位还有：'square meter'（平方米），'square millimeter'（平方毫米），'square centimeter'（平方厘米），'square decimeter'（平方分米），
        'square kilometers'（平方千米），'hectare'（公顷），'acre'（英亩），'mu'（亩）。

    返回
    ----------
    类型：float。

    '''

    return _mt.Miscellaneous(Points, Projection).CALArea(Unit = Unit)


class Interpolate:

    def IDW(Points, Values, Boundary = None, Resolution = None, Power = 2, SearchRadius = 12, InProjection = 'WGS84'):
        '''
        简介
        ----------
        【反距离权重法插值】。使用反距离加权法（IDW）将点插值成二维数组。

        参数
        ----------
        Points: list、tuple 或 array。插值点 X（经度），Y（纬度）坐标。至少有 4 个坐标点。

            例如：Points = [(122.52, 52.97), (124.72, 52.35), (124.4, 51.67), (126.63, 51.73)]

        Values: array。坐标点对应的数据值，与 Points 数量相同。

        **可选参数
        ----------
        Boundary = tuple。插值结果的四至边界，分别为最小经度（左）、最小纬度（下）、最大经度（右）、最大纬度（上）。默认（None）从输入坐标点提取范围。

        Resolution = float。插值结果的分辨率。默认（None）为 Boundary 经度、纬度差最小值的十分之一。

        Power = float。距离指数（幂）。用来控制插值周围点的显著性，默认为 2。

        SearchRadius = int。搜索范围。指定要用于执行插值的最邻近输入采样点数量，默认为 12 个点。
        
        InProjection = str。输入坐标点的坐标系。默认为 'WGS84'（EPSG:4326）。

        返回
        ----------
        类型：namedtuple。包含数据（Data）和仿射变换（Transform）。

        参考文献
        ----------
        [1] Philip, G. M., and D. F. Watson. A Precise Method for Determining Contoured Surfaces.
        Australian Petroleum Exploration Association Journal 22: 205–212. 1982.

        [2] Watson, D. F., and G. M. Philip. A Refinement of Inverse Distance Weighted Interpolation.
        Geoprocessing 2:315–327. 1985.

        '''

        return _inp.IPolate(Points, Values, Boundary, Resolution, InProjection).IDW(Power, SearchRadius)
    
    def NaturalNeighbor(Points, Values, Resolution = None):
        '''
        简介
        ----------
        【自然邻域法插值】。使用自然邻域法（NaturalNeighbor）将点插值成二维数组。

        参数
        ----------
        Points: list、tuple 或 array。插值点 X（经度），Y（纬度）坐标。至少有 4 个坐标点。

            例如：Points = [(122.52, 52.97), (124.72, 52.35), (124.4, 51.67), (126.63, 51.73)]

        Values: array。坐标点对应的数据值，与 Points 数量相同。

        **可选参数
        ----------
        Resolution = float。插值结果的分辨率。默认（None）为 Boundary 经度、纬度差最小值的十分之一。

        返回
        ----------
        类型：namedtuple。包含数据（Data）和仿射变换（Transform）。
        
        参考文献
        ----------
        [1] Sibson, R. (1981). A brief description of natural neighbor interpolation (Chapter 2). 
        In V. Barnett (ed.). Interpolating Multivariate Data. Chichester: John Wiley. pp. 21–36.
        
        [2] V.V. Belikov; V.D. Ivanov; V.K. Kontorovich; S.A. Korytnik; A.Y. Semenov (1997). 
        The non-Sibsonian interpolation: A new method of interpolation of the values of a 
        function on an arbitrary set of points. Computational mathematics and mathematical physics. 37 (1): 9–15.
        
        [3] N.H. Christ; R. Friedberg, R.; T.D. Lee (1982). Weights of links and plaquettes 
        in a random lattice. Nuclear Physics B. 210 (3): 337–346.

        '''

        return _inp.IPolate(Points, Values, Resolution = Resolution).NaturalNeighbor()    
    
    def Trend(Points, Values, Boundary = None, Resolution = None, Order = 1):
        '''
        简介
        ----------
        【趋势面法插值】。使用趋势面法（Trend）（全局多项式插值法）将点插值成二维数组。

        参数
        ----------
        Points: list、tuple 或 array。插值点 X（经度），Y（纬度）坐标。至少有 4 个坐标点。

            例如：Points = [(122.52, 52.97), (124.72, 52.35), (124.4, 51.67), (126.63, 51.73)]

        Values: array。坐标点对应的数据值，与 Points 数量相同。

        **可选参数
        ----------
        Boundary = tuple。插值结果的四至边界，分别为最小经度（左）、最小纬度（下）、最大经度（右）、最大纬度（上）。默认（None）从输入坐标点提取范围。

        Resolution = float。插值结果的分辨率。默认（None）为 Boundary 经度、纬度差最小值的十分之一。
        
        Order = int。多项式阶数。默认为 1。

        返回
        ----------
        类型：namedtuple。包含数据（Data）、仿射变换（Transform）以及多项式系数的估计协方差（PCOV）。

        '''

        return _inp.IPolate(Points, Values, Boundary, Resolution).Trend(Order) 
    
    def BSpline(Points, Values, Boundary = None, Resolution = None, Weights = 0.1):
        '''
        简介
        ----------
        【B-样条函数法插值】。使用 B-样条函数法（B-Spline）将点插值成二维数组。

        参数
        ----------
        Points: list、tuple 或 array。插值点 X（经度），Y（纬度）坐标。至少有 4 个坐标点。

            例如：Points = [(122.52, 52.97), (124.72, 52.35), (124.4, 51.67), (126.63, 51.73)]

        Values: array。坐标点对应的数据值，与 Points 数量相同。

        **可选参数
        ----------
        Boundary = tuple。插值结果的四至边界，分别为最小经度（左）、最小纬度（下）、最大经度（右）、最大纬度（上）。默认（None）从输入坐标点提取范围。

        Resolution = float。插值结果的分辨率。默认（None）为 Boundary 经度、纬度差最小值的十分之一。
        
        Weights = float 或 list。权重。默认为 0.1 。

        返回
        ----------
        类型：namedtuple。包含数据（Data）、仿射变换（Transform）。

        参考文献
        ----------
        [1] Dierckx P. An algorithm for surface fitting with spline functions Ima J. Numer. Anal. 1 (1981) 267-283.

        [2] Dierckx P. An algorithm for surface fitting with spline functions report tw50, Dept. Computer Science,K.U.Leuven, 1980.

        [3] Dierckx P. Curve and surface fitting with splines, Monographs on Numerical Analysis, Oxford University Press, 1993.

        '''

        return _inp.IPolate(Points, Values, Boundary, Resolution).BSpline(Weights)     
    
    def Kriging(Points, Values, Boundary = None, Resolution = None, SearchRadius = 12, InProjection = 'WGS84',
                VariogramModel = 'Linear', VariogramParameters = None, KMethod = 'Ordinary', **kwargs):
        '''
        简介
        ----------
        【克里金法插值】。使用普通克里金法（Ordinary Kriging）或泛克里金法（Universal Kriging）将点插值成二维数组。

        参数
        ----------
        Points: list、tuple 或 array。插值点 X（经度），Y（纬度）坐标。至少有 4 个坐标点。

            例如：Points = [(122.52, 52.97), (124.72, 52.35), (124.4, 51.67), (126.63, 51.73)]

        Values: array。坐标点对应的数据值，与 Points 数量相同。

        **可选参数
        ----------
        Boundary = tuple。插值结果的四至边界，分别为最小经度（左）、最小纬度（下）、最大经度（右）、最大纬度（上）。默认（None）从输入坐标点提取范围。

        Resolution = float。插值结果的分辨率。默认（None）为 Boundary 经度、纬度差最小值的十分之一。
        
        SearchRadius = int。搜索范围。指定要用于执行插值的最邻近输入采样点数量，默认为 12 个点。
        
        InProjection = str。输入坐标点的坐标系，默认为 'WGS84'（EPSG:4326）。
        
        VariogramModel = str。克里金插值所使用的半变异函数模型，默认为 线性模型（Linear）。
        
        VariogramParameters = dict。半变异模型对应的参数。默认利用最小二乘法自动计算变异函数模型参数（None）。
        
            支持的 模型 及可 配置的参数 包括：
            
                线性模型：Linear，可配置参数：Slope，Nugget
                 
                乘方模型：Power，可配置参数：Scale, Exponent, Nugget
                 
                高斯模型：Gaussian，可配置参数：PSill, Range, Nugget
                     
                球面模型：Spherical，可配置参数：PSill, Range, Nugget
                     
                指数模型：Exponential，可配置参数：PSill, Range, Nugget
                     
                空穴效应模型：HoleEffect，可配置参数：PSill, Range, Nugget
                
        KMethod = str。克里金方法。包括 Ordinary（普通克里金）或 Universal（泛克里金），默认（或配置错误修正）为 Ordinary。
        
        ** 其他参数（kwargs）（当 VariogramParameters = None 时生效）
        ----------        
        NLags = int。半变异函数的平均箱数。默认值为 6。
        
        Weight = bool。指定是否应将较小滞后的半方差加权。默认否（False）。

        返回
        ----------
        类型：namedtuple。包含数据（Data）、误差（SigmaSQ）和仿射变换（Transform）。

        参考文献
        ----------
        [1] P.K. Kitanidis, Introduction to Geostatistcs: Applications in Hydrogeology, Cambridge University Press, 1997(p272).

        [2] N. Cressie, Statistics for spatial data, Wiley Series in Probability and Statistics, 1993(p137).

        '''

        return _inp.Kriging(Points, Values, Boundary, Resolution, InProjection, VariogramModel, VariogramParameters,
                            **kwargs).Execute(SearchRadius, KMethod)
    
    
    
    
