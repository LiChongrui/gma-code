# -*- coding: utf-8 -*-

'''栅格增强'''

from ..arrmt.filter import FOperation
from ..arrmt.kernel import KOperation
from ..dataio import save
from .utils import RasterPro

class IMCalculation(RasterPro):
    
    def __init__(self, Input, Output, Format):
        
        super().__init__([Input], Output, Format)
        
        self.DataSet = self.DataSetsInfo.loc[0, 'Dataset']
        
        self.DataType = self.DataSet.DataType
        self.Projection = self.DataSet.Projection
        self.Transform = self.DataSet.GeoTransform

        self.NoData = self.DataSet.NoData
        self.Bands = self.DataSet.Bands
        self.Rows = self.DataSet.Rows
        self.Columns = self.DataSet.Columns        
        
        
    def _WriteRaster(self, OutArray, Transform = None):
        '''写出栅格'''
        if Transform is None:
            Transform = self.Transform
            
        DataSet = save.SaveArrayAsRaster(OutArray, self.Output,
                                         Projection = self.Projection, 
                                         Transform = Transform,
                                         DataType = self.DataType, 
                                         NoData = self.NoData,
                                         Format = self.Format)

        return DataSet
    
    def GeneralFilter(self, KernelSize = 3, Method = 'Max'):
        '''普通滤波'''   
        Data = self.DataSet.ToArray()
        OutArray = FOperation(Data, KernelSize, self.NoData, Axis = (-2, -1)).GeneralFilter(Method)

        return self._WriteRaster(OutArray)

    def GaussFilter(self, KernelSize = 3):
        '''高斯滤波'''   
        Data = self.DataSet.ToArray()
        OutArray = FOperation(Data, KernelSize, self.NoData, Axis = (-2, -1)).GaussFilter()

        return self._WriteRaster(OutArray)          

    def Aggregate(self, KernelSize = 3, Method = 'Max'):
        '''栅格聚合'''

        Data = self.DataSet.ToArray()
        OutArray = KOperation(Data, KernelSize, self.NoData, Axis = (-2, -1)).Aggregate(Method)
        
        GEOT = list(self.Transform)
        GEOT[1] = GEOT[1] * KernelSize
        GEOT[-1] = GEOT[-1] * KernelSize

        return self._WriteRaster(OutArray, Transform = tuple(GEOT))  
         
    