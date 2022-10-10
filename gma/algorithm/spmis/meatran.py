# -*- coding: utf-8 -*-
"""
空间杂项计算。
"""

from osgeo import osr, ogr
from gma.relation import initialize
from gma.algorithm.core.arraypro import *
import numpy as np
np.seterr(all = 'ignore')

def Haversine(Point1, Point2, R = 6367444.657):
    '''
    利用半正矢公式(haversine equation)计算两经纬度点的距离！
    '''
    R = ToNumericArray(R)
    
    Point1 = initialize.INITCoordinatePoint(Point1, Type = 'Transformation')
    Point2 = initialize.INITCoordinatePoint(Point2, Type = 'Transformation')
    
    # 初始化数据
    if Point1.ndim != 2:
        Point1 = np.expand_dims(Point1, 0)
    if Point2.ndim != 2:
        Point2 = np.expand_dims(Point2, 0)

    DLONs = np.radians(Point2[:,[0]] - Point1[:,[0]].T)
    DLATs = np.radians(Point2[:,[1]] - Point1[:,[1]].T)
    
    LAT1 = np.radians([Point1[:, 1]]).repeat(len(Point2), axis = 0)
    LAT2 = np.radians([Point2[:, 1]]).T.repeat(len(Point1), axis = 1)

    a = np.sin(DLATs * 0.5) ** 2 + np.cos(LAT1) * np.cos(LAT2) * np.sin(DLONs * 0.5) ** 2

    d = 2 * R * np.arcsin(np.sqrt(a))
    
    return d.squeeze()

def TRANCoordinate(Points, InProjection = 'WGS84', OutProjection = 'EPSG:4490'):
    '''
    【坐标转换】。将输入单点或多点的坐标转换为目标坐标系下的坐标。
    '''
    Points = initialize.INITCoordinatePoint(Points, Type = 'Transformation')
    
    # 符合习惯改为 Y, X 的形式
    Points[:,:2] = Points[:, [1, 0]]
    
    initialize.Check.Projection(InProjection)
    initialize.Check.Projection(OutProjection)

    InSpatWKT = osr.GetUserInputAsWKT(InProjection)
    InSpat = osr.SpatialReference(InSpatWKT)
    OutSpatWKT = osr.GetUserInputAsWKT(OutProjection)
    OutSpat = osr.SpatialReference(OutSpatWKT)

    Tran = osr.CreateCoordinateTransformation(InSpat, OutSpat)

    if Points.ndim == 1:
        Points = [Points]

    i = np.array(Points).shape[-1]

    XYs = np.array([Tran.TransformPoint(*P)[:i] for P in Points])

    return XYs[:, [1, 0]]

def CALDistance(Points, Projection = 'WGS84', Unit = 'meter'):
    '''
    【计算距离】。计算输入两点或多点之间依次连接后的总距离。
    '''
    Points = initialize.INITCoordinatePoint(Points)

    initialize.Check.Projection(Projection)
    UnitConversion = initialize.INITUint(Unit, Type = 'Length')
    
    InWKT = osr.GetUserInputAsWKT(Projection)
    InSpat = osr.SpatialReference(InWKT)
    R = (InSpat.GetSemiMajor() + InSpat.GetSemiMinor()) * 0.5
    
    if InSpat.IsGeographic() == 1 and InSpat.GetAuthorityCode('GEOGCS') == '4326':
        pass
    else:
        Points = TRANCoordinate(Points, InProjection = Projection, OutProjection = 'EPSG:4326')

    Lenth = np.sum([Haversine(Points[i-1], Points[i], R = R) for i in range(1, len(Points))])

    return Lenth / UnitConversion

