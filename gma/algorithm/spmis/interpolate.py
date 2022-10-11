# -*- coding: utf-8 -*-
"""
空间插值！
"""
from collections import namedtuple
from gma.algorithm.spmis.utils import *
from gma.algorithm.spmis.meatran import *


class SPINT:
    
    def __init__(self, Points, Values, Boundary = None, Resolution = None):
        
        self.Points, self.Values = INITInput(Points, Values)
        SPINT._GetBoundary(self, Boundary)  
        SPINT._GetResolution(self, Resolution)
        SPINT._GetRangeArray(self)
    
    def _GetBoundary(self, Boundary = None):
        '''获取边界！'''
        if Boundary is None:
            self.Left, self.Bottom = self.Points.min(axis = 0)
            self.Right, self.Top = self.Points.max(axis = 0)
        else:
            self.Left, self.Bottom, self.Right, self.Top = INITBoundary(Boundary)
            
    def _GetResolution(self, Resolution = None):
        '''获取分辨率！'''
        if Resolution is None:
            self.Resolution = np.min([self.Right - self.Left, self.Top - self.Bottom]) * 0.1
        else:
            initialize.CheckGEOPAR(Resolution = Resolution)     
            self.Resolution = Resolution
            
    def _GetRangeArray(self):
        '''生成目标经纬度数组及长宽！'''
        LON = np.arange(self.Left, self.Right + self.Resolution, self.Resolution)
        LAT = np.arange(self.Top + self.Resolution, self.Bottom, -self.Resolution)
        
        self.XLON, self.YLAT = len(LON), len(LAT)

        self.XYs = ToNumericArray(np.meshgrid(LON, LAT)).reshape(2, self.XLON * self.YLAT).T

class IPolate(SPINT):
    '''反距离权重插值'''
    def __init__(self, Points, Values, Boundary = None, Resolution = None):
        
        SPINT.__init__(self, Points, Values, Boundary, Resolution)

    def IDW(self, Power = 2, SearchRadius = 12):
        
        Transform = (self.Left, self.Resolution, 0, self.Top, 0, -self.Resolution)
        
        P = ToNumericArray(Power)
        initialize.ValueType(SearchRadius, 'pint')
        
        LDs = np.zeros((len(self.XYs), len(self.Values)))
        
        for i in range(len(self.Points)):
            LDs[:, i] = Haversine(self.XYs, self.Points[i])
    
        Args = LDs.argsort(axis = 1)[:,:SearchRadius]
        LDs = LDs[np.ogrid[:len(LDs)], Args.T].T
        Values = self.Values[Args.T].T
        
        # 开始插值
        SumLD = LDs ** -P
        SumVal = SumLD * Values
        SumINF = SumLD.sum(axis = 1)
        IDWResult = np.sum(SumLD * Values, axis = 1) / SumINF
        
        NT = namedtuple('IDW', ['Data', 'Transform'])
    
        return NT(IDWResult.reshape(self.YLAT, self.XLON), Transform)

