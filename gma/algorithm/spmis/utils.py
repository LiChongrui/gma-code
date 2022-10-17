# -*- coding: utf-8 -*-
"""
空间杂项计算。
"""

from gma.relation import initialize
from gma.algorithm.mathematics import ToNumericArray
import numpy as np
np.seterr(all = 'ignore')

def INITBoundary(Boundary):
    '''初始化边界'''
    if len(Boundary) != 4:
        raise ValueError('插值边界设置错误!')
    Left, Bottom, Right, Top = ToNumericArray(Boundary)
    if Left >= Right:
        raise ValueError(f'右边界({Right})必须大于左边界({Left})!')
    if Bottom >= Top:
        raise ValueError(f'上边界({Top})必须大于下边界({Bottom})!')
    return Left, Bottom, Right, Top

def INITInput(Points, Values):
    '''初始化坐标点和数据'''
    Points = initialize.INITCoordinatePoint(Points)
    Values = ToNumericArray(Values)
    if len(Points) != len(Values):
        raise ValueError(f'坐标点个数({len(Points)})与值数量不一致({len(Values)})!')
    return Points, Values 

def INIT2Point(Point1, Point2):
    '''初始化坐标点'''
    Point1 = initialize.INITCoordinatePoint(Point1, Type = 'Transformation')
    Point2 = initialize.INITCoordinatePoint(Point2, Type = 'Transformation')
    
    # 初始化数据
    if Point1.ndim != 2:
        Point1 = np.expand_dims(Point1, 0)
    if Point2.ndim != 2:
        Point2 = np.expand_dims(Point2, 0)
    return Point1, Point2

