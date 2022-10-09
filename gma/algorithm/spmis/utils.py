# -*- coding: utf-8 -*-
"""
空间杂项计算。
"""

from gma.relation import initialize
from gma.algorithm.mathematics import ToNumericArray
import numpy as np
np.seterr(all = 'ignore')

def Haversine(Point1, Point2):
    '''
    利用半正矢公式(haversine equation)计算两经纬度点的距离！
    '''
    R = 6367444.657
    
    Point1 = initialize.INITCoordinatePoint(Point1, Type = 'Transformation')
    Point2 = initialize.INITCoordinatePoint(Point2, Type = 'Transformation')
    
    # 初始化数据
    if Point1.ndim != 2:
        Point1 = np.expand_dims(Point1, 0)
    if Point2.ndim != 2:
        Point2 = np.expand_dims(Point2, 0)

    DLONLATs = np.radians(Point2 - Point1)
    LAT1 = np.radians(Point1[:, 1])
    LAT2 = np.radians(Point2[:, 1])

    a = np.sin(DLONLATs[:,1] * 0.5) ** 2 + np.cos(LAT1) * np.cos(LAT2) * np.sin(DLONLATs[:,0] * 0.5) ** 2

    d = 2 * R * np.arcsin(np.sqrt(a))
    
    return d


