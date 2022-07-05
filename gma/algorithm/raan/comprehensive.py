# -*- coding: utf-8 -*-

'''栅格综合'''

import numpy as np
from gma.algorithm.raster import RAProcessing
from gma.algorithm.core.format import _Open
from gma.algorithm.core.arraypro import GMAToNumpyDT
from gma.algorithm.arrmt.kernel import *

class COMCalculation(RAProcessing):
    
    def __init__(self, InFile, OutFile, Format):
        
        RAProcessing.__init__(self, Format)
        self.OutFile = OutFile
        self.DataSet = _Open(InFile)
        
        self.DataType = self.DataSet.DataType
        self.Projection = self.DataSet.Projection
        self.Transform = self.DataSet.GeoTransform
        self.DataType = self.DataSet.DataType
        self.NoData = self.DataSet.NoData
        self.Bands = self.DataSet.Bands
        self.Rows = self.DataSet.Rows
        self.Columns = self.DataSet.Columns
         
    def Aggregate(self, KernelSize = 3, Method = 'Max'):
        '''栅格聚合'''
        
        if isinstance(KernelSize, int):
            if KernelSize <= 0:
                raise ValueError('核大小必须为正整数')
        else:
            raise ValueError('核大小必须为正整数') 
        DT = GMAToNumpyDT(self.DataType)
        Out = np.zeros([self.Bands, int(np.ceil(self.Rows / KernelSize)), int(np.ceil(self.Columns / KernelSize))], dtype = DT)

        for b in range(self.Bands):
            Out[b] = KernelOperation(self.DataSet.ToArray(BandList = b + 1), KernelSize).Aggregate(Method, self.NoData)
            
        GEOT = list(self.Transform)
        GEOT[1] = GEOT[1] * KernelSize
        GEOT[-1] = GEOT[-1] * KernelSize
        
        RAProcessing.WriteRaster(self, self.OutFile, Out, Projection = self.Projection, Transform = tuple(GEOT),
                                 DataType = self.DataType, NoData = self.NoData)
            