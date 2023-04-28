# -*- coding: utf-8 -*-

'''栅格综合'''

from ..raster import RAProcessing
from ..core.format import _Open
from ..arrmt.kernel import *

class COMCalculation(RAProcessing):
    
    def __init__(self, InFile, OutFile, Format):
        
        RAProcessing.__init__(self, Format)
        self.OutFile = OutFile
        self.DataSet = _Open(InFile)
        
        self.DataType = self.DataSet.DataType
        self.Projection = self.DataSet.Projection
        self.Transform = self.DataSet.GeoTransform

        self.NoData = self.DataSet.NoData
        self.Bands = self.DataSet.Bands
        self.Rows = self.DataSet.Rows
        self.Columns = self.DataSet.Columns
         
    def Aggregate(self, KernelSize = 3, Method = 'Max'):
        '''栅格聚合'''
        if isinstance(KernelSize, int):
            if KernelSize <= 0:
                raise ValueError('The kernel size must be a positive integer!')
        else:
            raise ValueError('The kernel size must be a positive integer!') 
            
        Data = self.DataSet.ToArray()
        Out = KOperation(Data, KernelSize, self.NoData, Axis = (-2, -1)).Aggregate(Method)
        
        GEOT = list(self.Transform)
        GEOT[1] = GEOT[1] * KernelSize
        GEOT[-1] = GEOT[-1] * KernelSize
        
        RAProcessing.WriteRaster(self, self.OutFile, Out, 
                                 Projection = self.Projection, 
                                 Transform = tuple(GEOT),
                                 DataType = self.DataType, 
                                 NoData = self.NoData)
            