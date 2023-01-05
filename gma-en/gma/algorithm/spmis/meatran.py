# -*- coding: utf-8 -*-
"""
空间杂项计算。
"""

from osgeo import osr, ogr
from ...relation import initialize
from ..core.arraypro import *
from .utils import *
from .static import *
from scipy.spatial.distance import cdist
import numpy as np
np.seterr(all = 'ignore')

def AutoEarthRadius(LAT):
    '''自动半径'''
    LAT = initialize.INITDataArray(LAT)
    LAT[(LAT > 90)] = 90
    LAT[(LAT < -90)] = -90
    LAT = np.radians(LAT)
    R = ((EarthSemiMajor * np.cos(LAT)) ** 2 + (EarthSemiMinor * np.sin(LAT)) ** 2 ) ** 0.5
    
    return R

def Haversine(Point1, Point2, R = None):
    '''
    利用半正矢公式(haversine equation)计算两经纬度点的距离！
    '''
   
    Point1, Point2 = INITPoint(Point1, Point2)
    
    if R is None:
        R = AutoEarthRadius((Point1[:, [1]] + Point2[:, [1]].T) * 0.5) 
    else:
        R = ToNumericArray(R)
        if R.size == 1 or R.shape == (len(Point1), len(Point2)):
            pass
        else:
            R = np.mean(R)
    
    LON1, LON2, LAT1, LAT2 = map(np.radians, [Point1[:,[0]], Point2[:,[0]], Point1[:,[1]], Point2[:,[1]]]) 

    DLONs = LON2.T - LON1
    DLATs = LAT2.T - LAT1

    a = np.sin(DLATs * 0.5) ** 2 + np.cos(LAT1) * np.cos(LAT2.T) * np.sin(DLONs * 0.5) ** 2
    d = 2 * R * np.arcsin(np.sqrt(a))
    
    return d

def RecursionHaversine(Points, R = None):
    '''获取半正矢公式计算输入相邻相邻两点距离'''
    
    Points = INITPoint(Points)
    Point1, Point2 = np.radians(Points[:-1]), np.radians(Points[1:])

    if R is None:
        R = AutoEarthRadius((Points[:-1, 1] + Points[1:, 1]) * 0.5) 
    else:
        R = ToNumericArray(R)
        if R.size == 1 or R.shape == (len(Point1), len(Point2)):
            pass
        else:
            R = np.mean(R)
    
    DLONs = Point1[:,0] - Point2[:,0]
    DLATs = Point1[:,1] - Point2[:,1]
    
    a = np.sin(DLATs * 0.5) ** 2 + np.cos(Point1[:,1]) * np.cos(Point2[:,1]) * np.sin(DLONs * 0.5) ** 2

    d = 2 * R * np.arcsin(np.sqrt(a))   
    
    return d

def Euclidean(Point1, Point2):
    '''欧式距离'''
    Point1, Point2 = INITPoint(Point1, Point2)
    return cdist(Point1, Point2) 

def RecursionEuclidean(Points):
    '''获取相邻两点之间的欧式距离'''
    Points = INITPoint(Points)
    
    d = np.sqrt(np.sum((Points[:-1] - Points[1:]) ** 2, axis = 1))

    return d

def LinearDistance(Points):
    '''计算折线的平面距离'''
    d = np.sum(RecursionEuclidean(Points))

    return d


def Shoelace(Points):
    '''计算多边形面积(鞋带公式)'''
    Points = INITPoint(Points)
    
    if len(Points) <= 2:
        return 0.0
    
    if (Points[0] != Points[-1]).any():
        Points = np.append(Points, Points[[0]], axis = 0)
    
    Area = np.abs((Points[:-1, 0] * Points[1:, 1] - Points[1:, 0] * Points[:-1, 1]).sum()) * 0.5
    
    return Area

def CenterOfGravity(Points):
    '''输入点组成多边形的质心'''
    Points = INITPoint(Points)
    
    if (Points[0] != Points[-1]).any():
        Points = np.append(Points, Points[[0]], axis = 0)
    
    X = Points[:, 0]
    Y = Points[:, 1]
    
    A = (X[:-1] * Y[1:] - X[1:] * Y[:-1]).sum() * 0.5
    CGX = np.sum((X[:-1] + X[1:]) * (X[:-1] * Y[1:] - X[1:] * Y[:-1])) / (6 * A)
    CGY = np.sum((Y[:-1] + Y[1:]) * (X[:-1] * Y[1:] - X[1:] * Y[:-1])) / (6 * A)

    return np.array([CGX, CGY])

def SPArea(Points, R = MeanEarthSemi):
    '''根据经纬度计算面积'''
 
    Points = INITPoint(Points)
    if len(Points) < 3:
        return 0
    
    if (Points[0] != Points[-1]).any():
        Points = np.append(Points, Points[:2], axis = 0)
    else:
        Points = np.append(Points, Points[[1]], axis = 0)
        
    P1 = Points[:-2]
    P2 = Points[1:-1]
    P3 = Points[2:]        
        
    if R is None:
        R = AutoEarthRadius(np.mean([P1[:,1], P2[:,1], P3[:,1]], axis = 0)) 
    else:
        R = ToNumericArray(R) 
        if R.size == 1 or len(R) == len(Points):
            pass
        else:
            R = np.mean(R)
    
    Area = ((np.radians(P3[:, 0]) - np.radians(P1[:,0])) * np.sin(np.radians(P2[:, 1])) * R ** 2 * 0.5).sum()
    
    return np.abs(Area)

class Miscellaneous:
    
    def __init__(self, Points, Projection = 'WGS84'):
        self.Points = INITPoint(Points)
        initialize.Check.Projection(Projection)
        
        InSpatWKT = osr.GetUserInputAsWKT(Projection)
        InSpat = osr.SpatialReference(InSpatWKT)
        
        self.InSpat = InSpat
        
    def TRANCoordinate(self, OutProjection = 'EPSG:4490'):
        '''
        【坐标转换】。将输入单点或多点的坐标转换为目标坐标系下的坐标。
        '''
        initialize.Check.Projection(OutProjection)
        
        OutSpatWKT = osr.GetUserInputAsWKT(OutProjection)
        OutSpat = osr.SpatialReference(OutSpatWKT)
        
        # 更新坐标策略
        OutSpat.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER) 
        self.InSpat.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)

        # 创建坐标变换
        Tran = osr.CreateCoordinateTransformation(self.InSpat, OutSpat)

        XYs = np.array(Tran.TransformPoints(self.Points))[:, :self.Points.shape[1]]

        return XYs.squeeze()
 
    def _INITCAL(self):
        '''初始化计算数据及类型'''
        if self.InSpat.IsProjected() == 1:
            GType = 'PROJCS' 
        else:
            GType = 'GEOGCS'
            if self.InSpat.IsGeographic() == 1 and self.InSpat.GetAuthorityCode('GEOGCS') == '4326':
                pass
            else:
                self.Points = self.TRANCoordinate(OutProjection = 'EPSG:4326')
        
        return GType
            
    def CALDistance(self, Unit = 'meter'):
        '''
        【计算距离】。计算输入两点或多点之间依次连接后的总距离。
        '''
        UnitConversion = initialize.INITUint(Unit, Type = 'Length')
        
        GType = Miscellaneous._INITCAL(self)
        
        DistanceMethod = RecursionEuclidean if GType == 'PROJCS' else RecursionHaversine 
        
        Lenth = DistanceMethod(self.Points).sum()
        
        return Lenth / UnitConversion
    
    
    def CALArea(self, Unit = 'square meter'):
        '''
        【计算面积】。计算输入多点组成多边形的面积。
        '''
        UnitConversion = initialize.INITUint(Unit, Type = 'Area')
        
        GType = Miscellaneous._INITCAL(self)
        
        AreaMethod = Shoelace if GType == 'PROJCS' else SPArea

        Area = AreaMethod(self.Points)

        return Area / UnitConversion

