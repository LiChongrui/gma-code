# -*- coding: utf-8 -*-
"""
空间杂项计算。
"""
from ..core.check import ValueType
from ..core.iplib import np
from ..core.arrpro import ToNumericArray

def INITBoundary(Boundary):
    '''初始化边界'''
    try:
        if len(Boundary) != 4:
            raise ValueError('Interpolation boundary must have 4 elements!')
    except:
        raise ValueError('Interpolation boundary must have 4 elements!')

    Left, Bottom, Right, Top = [ValueType(b, 'real') for b in Boundary]

    if Left >= Right:
        raise ValueError(f'The right boundary ({Right}) must be larger than the left boundary ({Left})!')
    if Bottom >= Top:
        raise ValueError(f'The top boundary ({Top}) must be larger than the bottom boundary ({Bottom})!')
    return Left, Bottom, Right, Top

def INITInput(Points, Values):
    '''初始化坐标点和数据'''
    Points = INITPoint(Points)
    if isinstance(Points, np.ndarray) is False:
        Values = ToNumericArray(Values)
    Values = Values.flatten()
    if len(Points) != Values.size:
        raise ValueError(f'The number of coordinate points ({len(Points)}) is not the same as the number of values ({len(Values)})!')
    if len(Points) < 4:
        raise ValueError('At least 4 coordinate points are needed!')
    
    return Points, Values 

def INITPoint(*Points):
    '''初始化坐标点'''
    
    Ps = []
    for i, Point in enumerate(Points):
        P = INITCoordinatePoint(Point)  
        Ps.append(P)
    
    if len(Points) == 1:
        Ps = Ps[0]

    return Ps

def INITCoordinatePoint(Points):
    '''初始化坐标点数据。正确的坐标定义将返回数组'''
    if isinstance(Points, np.ndarray):
        pass
    else:
        try:
            Points = ToNumericArray(Points).squeeze().astype(float)
        except:
            raise ValueError("The format of the input point coordinates is wrong!") from None

    NDIM = Points.ndim

    # 维度检查
    if NDIM == 2:
        if Points.shape[1] > 3:
            Points = Points[:, :2]
        elif Points.shape[1] < 2:
            raise ValueError("At least 2 coordinate parameters per point!")

    elif NDIM == 1 and Points.size == 2:
        Points = np.expand_dims(Points, 0)   
            
    else:# NDIM > 2:
        raise ValueError("Coordinate nesting of more than 2 levels is not supported!")

    # else:
    #     if Points.size not in [2, 3]:
    #         raise ValueError("The coordinate of the input coordinate point is abnormal.")
            
    return Points
    
def INITWeights(Weights):
    '''初始化权重'''
    Weights = ToNumericArray(Weights).flatten()
    if np.isnan(Weights).any() or np.isinf(Weights).any() or (Weights <= 0).any():
        raise ValueError("The weight value must be a positive real number!")
    
    return Weights      
    
    
    
