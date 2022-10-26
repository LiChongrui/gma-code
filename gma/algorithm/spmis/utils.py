# -*- coding: utf-8 -*-
"""
空间杂项计算。
"""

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
    Points = INITPoint(Points)
    Values = ToNumericArray(Values).flatten()
    if len(Points) != Values.size:
        raise ValueError(f'坐标点个数({len(Points)})与值数量({len(Values)})不一致！')
    if len(Points) < 4:
        raise ValueError('至少需要 4 个坐标点！')
    
    return Points, Values 

def INITPoint(*Points):
    '''初始化坐标点'''
    Ps = []
    for Point in Points:
        P = INITCoordinatePoint(Point)
        if P.ndim != 2:
            P = np.expand_dims(P, 0)      
        Ps.append(P)
    if len(Points) == 1:
        Ps = Ps[0]
    
    return Ps

def INITCoordinatePoint(Points):
    '''初始化坐标点数据。正确的坐标定义将返回数组'''
    try:
        Points = ToNumericArray(Points).squeeze()
    except:
        raise ValueError("输入点坐标格式错误！") from None

    NDIM = Points.ndim

    # 维度检查
    if NDIM == 2:
        if Points.shape[1] > 3:
            raise ValueError("每个点至多支持 3 个坐标参数！")
        elif Points.shape[1] < 2:
            raise ValueError("每个点至少 2 个坐标参数！")
            
    elif NDIM > 2:
        raise ValueError("不支持大于 2 层的坐标嵌套！")

    else:
        if Points.size not in [2, 3]:
            raise ValueError("输入坐标点的坐标异常！")
            
    return Points
    
def INITWeights(Weights):
    '''初始化坐标点数据。正确的坐标定义将返回数组'''
    Weights = ToNumericArray(Weights).flatten()
    if np.isnan(Weights).any() or np.isinf(Weights).any() or (Weights <= 0).any():
        raise ValueError("权重值必须为正实数！")
    
    return Weights      
    
    
    
