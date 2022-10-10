# -*- coding: utf-8 -*-
"""
空间插值！
"""
from collections import namedtuple
from gma.algorithm.spmis.utils import *
from gma.algorithm.spmis.meatran import *

def IDW(Points, Values, Boundary = None, Resolution = None, Power = 2, SearchRadius = 12):
    '''反距离权重插值！'''
    Points, Values = INITInput(Points, Values)
    
    if Boundary is None:
        Left, Bottom, Right, Top = *Points.min(axis = 0), *Points.max(axis = 0)
    else:
        Left, Bottom, Right, Top = INITBoundary(Boundary)
    
    if Resolution is None:
        Resolution = np.min([Right - Left, Top - Bottom]) * 0.1
    else:
        initialize.CheckGEOPAR(Resolution = Resolution)
        
    Transform = (Left, Resolution, 0, Top, 0, -Resolution)
    
    P = ToNumericArray(Power)
    initialize.ValueType(SearchRadius, 'pint')

    # 生成目标经纬度数组
    LON = np.arange(Left, Right + Resolution, Resolution)
    LAT = np.arange(Top + Resolution, Bottom, -Resolution)

    XYs = ToNumericArray(np.meshgrid(LON, LAT)).reshape(2, len(LON) * len(LAT)).T
    
    LDs = np.zeros((len(XYs), len(Values)))

    for i in range(len(Points)):
        LDs[:, i] = Haversine(XYs, Points[i])

    Args = LDs.argsort(axis = 1)[:,:SearchRadius]
    LDs = LDs[np.ogrid[:len(LDs)], Args.T].T
    Values = Values[Args.T].T

    SumLD = LDs ** -P
    SumVal = SumLD * Values
    SumINF = SumLD.sum(axis = 1)
    IDWResult = np.sum(SumLD * Values, axis = 1) / SumINF
    
    NT = namedtuple('IDW', ['Data', 'Transform'])

    return NT(IDWResult.reshape(len(LAT), len(LON)), Transform)

