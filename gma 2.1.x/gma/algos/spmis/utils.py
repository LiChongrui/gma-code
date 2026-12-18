# -*- coding: utf-8 -*-
"""
空间杂项计算。
"""
from .base import np, ToNumericArray

def INITInput(Points, Values):
    '''初始化坐标点和数据'''
    Points = INITCoordinatePoint(Points)
    
    Values = ToNumericArray(Values).flatten()

    if len(Points) != Values.size:
        raise ValueError(f'The number of coordinate points ({len(Points)}) '
                         f'is not the same as the number of values ({len(Values)})!')
    if len(Points) < 4:
        raise ValueError('At least 4 coordinate points are needed!')
    
    return Points, Values 

def INITCoordinatePoint(Points):
    '''初始化坐标点数据。正确的坐标定义将返回数组'''

    Points = ToNumericArray(Points).squeeze()

    NDIM = Points.ndim

    # 维度检查
    if NDIM == 2:
        if Points.shape[1] > 3:
            Points = Points[:, :2]
        elif Points.shape[1] < 2:
            raise ValueError("At least 2 coordinate parameters per point!")
    elif NDIM == 1 and Points.size == 2:
        Points = np.expand_dims(Points, 0)         
    else:
        raise ValueError("Coordinate nesting of more than 2 levels is not supported!")
 
    return Points
    

