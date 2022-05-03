# -*- coding: utf-8 -*-
"""
空间杂项计算。
"""

from gma.algorithm import miscellaneous as _smc


def TRANCoordinate(Points, InProjection = 'WGS84', OutProjection = 'EPSG:4490'):
    '''
    简介
    ----------
    【坐标转换】。将输入单点或多点的坐标转换为目标坐标系下的坐标。

    参数
    ----------
    Points: list、tuple 或 array。需要转换的点（或多点）的 X（纬度），Y（经度）坐标（如果有，也可包含 Z（高程））。可为嵌套列表或元组。

        例如： Points = [(45.2, 130.1), (40.2, 131.5)]

    **可选参数
    ----------
    InProjection = str。输入坐标点的坐标系。默认为 'WGS84'（EPSG:4326）。

    OutProjection = str。输出坐标点的坐标系。默认为 'China Geodetic Coordinate System 2000'（EPSG:4490）。

    返回
    ----------
    类型：list。

    '''

    return _smc.TRANCoordinate(Points, InProjection = InProjection, OutProjection = OutProjection)

def CALDistance(Points, Projection = 'WGS84', Unit = 'meter'):
    '''
    简介
    ----------
    【计算距离】。计算输入两点或多点之间依次连接后的总距离。

    参数
    ----------
    Points: list、tuple 或 array。需要计算距离的两点（或多点）的 X（纬度），Y（经度）坐标（如果有，也可包含 Z（高程））。可为嵌套列表或元组。至少有 2 个坐标点。

        例如：Points = [(45.2, 130.1), (40.2, 131.5)]
        
        注意：每两点之间最大的经度跨度为 180°；若超过 180°，则计算短距反方向的距离！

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

    return _smc.CALDistance(Points, Projection = Projection, Unit = Unit)



