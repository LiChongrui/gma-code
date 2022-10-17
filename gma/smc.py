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
    Points: list、tuple 或 array。需要转换的点（或多点）的 X（经度），Y（纬度）坐标（如果有，也可包含 Z（高程））。可为嵌套列表或元组。

        例如： Points = [(130.1, 45.2), (131.5, 40.2)]

    **可选参数
    ----------
    InProjection = str。输入坐标点的坐标系。默认为 'WGS84'（EPSG:4326）。

    OutProjection = str。输出坐标点的坐标系。默认为 'China Geodetic Coordinate System 2000'（EPSG:4490）。

    返回
    ----------
    类型：list。

    '''

    return _mt.TRANCoordinate(Points, InProjection = InProjection, OutProjection = OutProjection)

def CALDistance(Points, Projection = 'WGS84', Unit = 'meter'):
    '''
    简介
    ----------
    【计算距离】。计算输入两点或多点之间依次连接后的总距离。

    参数
    ----------
    Points: list、tuple 或 array。需要计算距离的两点（或多点）的 X（经度），Y（纬度）坐标（如果有，也可包含 Z（高程））。可为嵌套列表或元组。至少有 2 个坐标点。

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

    return _mt.CALDistance(Points, Projection = Projection, Unit = Unit)


class Interpolate:

    def IDW(Points, Values, Boundary = None, Resolution = None, Power = 2, SearchRadius = 12, InProjection = 'WGS84'):
        '''
        简介
        ----------
        【反距离权重插值】。使用反距离加权法（IDW）将点插值成二维数组。

        参数
        ----------
        Points: list、tuple 或 array。插值点 X（经度），Y（纬度）坐标，且必须为经纬度坐标。可为嵌套列表或元组，至少有 2 个坐标点。

            例如：Points = [(130.1, 45.2), (131.5, 40.2)]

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

        '''

        return _inp.IPolate(Points, Values, Boundary, Resolution, InProjection).IDW(Power, SearchRadius)
    
    
