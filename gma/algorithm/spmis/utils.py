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

def INITPoint(*Points):
    '''初始化坐标点'''
    Ps = []
    for Point in Points:
        P = initialize.INITCoordinatePoint(Point)
        if P.ndim != 2:
            P = np.expand_dims(P, 0)      
        Ps.append(P)
    if len(Points) == 1:
        Ps = Ps[0]
    
    return Ps
    
    
    
    
    
