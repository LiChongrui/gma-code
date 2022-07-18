# -*- coding: utf-8 -*-

'''栅格综合'''

from gma.algorithm.raster import RAProcessing
from gma.algorithm.core.format import _Open
from gma.algorithm.arrmt.filter import *

class IMCalculation(RAProcessing):
    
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
        
    def _WriteRaster(self, Out):
        '''写出栅格'''
        RAProcessing.WriteRaster(self, self.OutFile, Out, 
                                 Projection = self.Projection, 
                                 Transform = self.Transform,
                                 DataType = self.DataType, 
                                 NoData = self.NoData)        
         
    def Blur(self, KernelSize = 3, Method = 'Max'):
        '''普通滤波'''   
        Data = self.DataSet.ToArray()
        Out = FOperation(Data, KernelSize, self.NoData).Blur(Method)

        IMCalculation._WriteRaster(self, Out)

    def GaussBlur(self, KernelSize = 3):
        '''高斯滤波'''   
        Data = self.DataSet.ToArray()
        Out = FOperation(Data, KernelSize, self.NoData).GaussBlur()

        IMCalculation._WriteRaster(self, Out)          