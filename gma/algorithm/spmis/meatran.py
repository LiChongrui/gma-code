# -*- coding: utf-8 -*-
"""
空间杂项计算。
"""

from osgeo import osr, ogr
from gma.relation import initialize
from gma.algorithm.core.arraypro import *
from gma.algorithm.spmis.utils import *
from scipy.spatial.distance import cdist
import numpy as np
np.seterr(all = 'ignore')

def Haversine(Point1, Point2, R = 6367444.657):
    '''
    利用半正矢公式(haversine equation)计算两经纬度点的距离！
    '''
    R = ToNumericArray(R)
    
    Point1, Point2 = INIT2Point(Point1, Point2)
    
    LON1, LON2, LAT1, LAT2 = map(np.radians, [Point1[:,[0]], Point2[:,[0]], Point1[:,[1]], Point2[:,[1]]])

    DLONs = LON2.T - LON1
    DLATs = LAT2.T - LAT1

    a = np.sin(DLATs * 0.5) ** 2 + np.cos(LAT1) * np.cos(LAT2.T) * np.sin(DLONs * 0.5) ** 2

    d = 2 * R * np.arcsin(np.sqrt(a))
    
    return d

def Euclidean(Point1, Point2):
    '''欧式距离'''
    Point1, Point2 = INIT2Point(Point1, Point2)
    return cdist(Point1, Point2) 

def TRANCoordinate(Points, InProjection = 'WGS84', OutProjection = 'EPSG:4490'):
    '''
    【坐标转换】。将输入单点或多点的坐标转换为目标坐标系下的坐标。
    '''
    Points = initialize.INITCoordinatePoint(Points, Type = 'Transformation')

    initialize.Check.Projection(InProjection)
    initialize.Check.Projection(OutProjection)

    InSpatWKT = osr.GetUserInputAsWKT(InProjection)
    InSpat = osr.SpatialReference(InSpatWKT)
    
    OutSpatWKT = osr.GetUserInputAsWKT(OutProjection)
    OutSpat = osr.SpatialReference(OutSpatWKT)
    
    # 更新坐标策略
    InSpat.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
    OutSpat.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
    
    # 创建坐标变换
    Tran = osr.CreateCoordinateTransformation(InSpat, OutSpat)
    
    if Points.ndim == 1:
        Points = np.expand_dims(Points, 0)
    
    XYs = np.array(Tran.TransformPoints(Points))[:, :Points.shape[1]]
    
    return XYs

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

