# -*- coding: utf-8 -*-
"""
空间杂项计算。
"""

from .base import (np, spatial, ToNumericArray, ValueType, 
                   CreateCoordinateTransformation, partial)
from .utils import INITCoordinatePoint
from .base import SpatRef
from ..unit.utils import INITUint

from .static import EarthSemiMajor, EarthSemiMinor, MeanEarthSemi

def AutoEarthRadius(LAT):
    '''自动半径'''
    LAT = ToNumericArray(LAT)
    LAT[(LAT > 90)] = 90
    LAT[(LAT < -90)] = -90
    LAT = np.radians(LAT)
    R = ((EarthSemiMajor * np.cos(LAT)) ** 2 + (EarthSemiMinor * np.sin(LAT)) ** 2 ) ** 0.5
    
    return R

def Haversine(Point1, Point2, R = MeanEarthSemi):
    '''
    利用半正矢公式(haversine equation)计算两经纬度点的距离！
    '''
   
    Point1 = INITCoordinatePoint(Point1)
    Point2 = INITCoordinatePoint(Point2)
    
    MaxPT = 1e+7
    Nums = int(MaxPT / len(Point2)) + 1 

    if R is None:
        R = AutoEarthRadius((Point1[:, [1]] + Point2[:, [1]].T) * 0.5) 
    else:
        R = ValueType(R, 'preal')
    
    Point1, Point2 = np.radians(Point1), np.radians(Point2)
    
    LON2 = Point2[:,[0]].T
    LAT2 = Point2[:,[1]].T
    
    PLON1 = Point1[:,[0]]
    PLAT1 = Point1[:,[1]]

    Dis = np.zeros((len(Point1), len(Point2)))
    for i in np.arange(0, len(Point1), Nums):
        
        LON1 = PLON1[i:i+Nums]
        LAT1 = PLAT1[i:i+Nums]
        
        DLONs = LON2 - LON1
        DLATs = LAT2 - LAT1
    
        a = np.sin(DLATs * 0.5) ** 2 + np.cos(LAT1) * np.cos(LAT2) * np.sin(DLONs * 0.5) ** 2
        d = 2 * R * np.arcsin(np.sqrt(a))
        
        Dis[i:i+Nums] = d

    return Dis

def RecursionHaversine(Points, R = MeanEarthSemi):
    '''利用半正矢公式计算输入相邻相邻两点距离'''
    
    Points = INITCoordinatePoint(Points)
    Point1, Point2 = np.radians(Points[:-1]), np.radians(Points[1:])

    if R is None:
        R = AutoEarthRadius((Points[:, 1].mean())) 
    else:
        R = ValueType(R, 'preal')
    
    DLONs = Point1[:,0] - Point2[:,0]
    DLATs = Point1[:,1] - Point2[:,1]
    
    a = np.sin(DLATs * 0.5) ** 2 + np.cos(Point1[:,1]) * np.cos(Point2[:,1]) * np.sin(DLONs * 0.5) ** 2

    d = 2 * R * np.arcsin(np.sqrt(a))   
    
    return d

def Euclidean(Point1, Point2):
    '''欧式距离'''
    Point1 = INITCoordinatePoint(Point1)
    Point2 = INITCoordinatePoint(Point2)
    return spatial.distance.cdist(Point1, Point2) 

def RecursionEuclidean(Points):
    '''获取相邻两点之间的欧式距离'''
    Points = INITCoordinatePoint(Points)
    
    d = np.sqrt(np.sum((Points[:-1] - Points[1:]) ** 2, axis = 1))

    return d

def LinearDistance(Points):
    '''计算折线的平面距离'''
    d = np.sum(RecursionEuclidean(Points))

    return d


def Shoelace(Points):
    '''计算多边形面积(鞋带公式)'''
    Points = INITCoordinatePoint(Points)
    
    if len(Points) <= 2:
        return 0.0
    
    if (Points[0] != Points[-1]).any():
        Points = np.append(Points, Points[[0]], axis = 0)
    
    Area = np.abs((Points[:-1, 0] * Points[1:, 1] - Points[1:, 0] * Points[:-1, 1]).sum()) * 0.5
    
    return Area

def CenterOfGravity(Points):
    '''输入点组成多边形的质心'''
    Points = INITCoordinatePoint(Points)
    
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
 
    Points = INITCoordinatePoint(Points)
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
        R = ValueType(R, 'preal')
    
    Area = ((np.radians(P3[:, 0]) - np.radians(P1[:,0])) * np.sin(np.radians(P2[:, 1])) * R ** 2 * 0.5).sum()
    
    return np.abs(Area)

class Miscellaneous:
    
    def __init__(self, Points, Projection = 'WGS84'):
        self.Points = INITCoordinatePoint(Points)
        
        self.InSpat = SpatRef(Projection)

    def TRANCoordinate(self, OutProjection = 'EPSG:4490'):
        '''
        【坐标转换】。将输入单点或多点的坐标转换为目标坐标系下的坐标。
        '''
        OutSpat = SpatRef(OutProjection)
        if self.InSpat == OutSpat:
            return self.Points.copy()
        
        Tran = CreateCoordinateTransformation(self.InSpat, OutSpat)
        
        XYs = np.array(Tran.TransformPoints(self.Points))[:, :self.Points.shape[1]]

        return XYs.squeeze()
 
    def _init_cal_(self):
        '''初始化计算数据及类型'''
        
        if 'projected' in self.InSpat.Type.lower():
            GType = 'PROJCS'  
        else:
            GType = 'GEOGCS'

        return GType
            
    def CALDistance(self, Unit = 'meter'):
        '''
        【计算距离】。计算输入两点或多点之间依次连接后的总距离。
        '''
        UnitConversion = INITUint(Unit, Type = 'Length')
        
        GType = self._init_cal_()
        
        if GType == 'PROJCS':
            DistanceMethod = RecursionEuclidean 
        else:
            Semi = (self.InSpat.SemiMajor + self.InSpat.SemiMinor) * 0.5
            DistanceMethod = partial(RecursionHaversine, R = Semi)
        
        Lenth = DistanceMethod(self.Points).sum()
        
        return Lenth / UnitConversion
    
    
    def CALArea(self, Unit = 'square meter'):
        '''
        【计算面积】。计算输入多点组成多边形的面积。
        '''
       
        GType = self._init_cal_()
        
        if GType == 'PROJCS':
            AreaMethod = Shoelace 
        else:
            Semi = (self.InSpat.SemiMajor + self.InSpat.SemiMinor) * 0.5
            AreaMethod = partial(SPArea, R = Semi)
            
        UnitConversion = INITUint(Unit, Type = 'Area')
        
        Area = AreaMethod(self.Points)

        return Area / UnitConversion

