# -*- coding: utf-8 -*-

'''栅格增强'''

from .utils import RasterTool
from ..arrmt.filter import FOperation
from ..arrmt.kernel import KOperation

class RasterCal(RasterTool):
    
    def __init__(self, Inputs, Output = None, Format = 'GTiff'):
        if isinstance(Inputs, str):
            Inputs = [Inputs]      
        super().__init__(*Inputs, Output = Output, Format = Format)
        self._check_single_dataset_()
        self.DataSet = self.GMADataSets[0]
       
    def _save_(self, OutArray, Transform = None):
        '''写出栅格'''
        if Transform is None:
            Transform = self.DataSet.GeoTransform
        
        DataSet = self.GMACreateDataSet(OutArray, 
                                        Output = self.Output,
                                        Projection = self.DataSet.Projection, 
                                        Transform = Transform,
                                        DataType = self.DataSet.DataType,
                                        NoData = self.DataSet.NoData,
                                        Format = self.Format)

        return DataSet
    
    def GeneralFilter(self, KernelSize = 3, Method = 'Max'):
        '''普通滤波'''   
        Data = self.DataSet.ToArray()
        OutArray = FOperation(Data, KernelSize, self.DataSet.NoData, 
                              Axis = (-2, -1)).GeneralFilter(Method)

        return self._save_(OutArray)

    def GaussFilter(self, KernelSize = 3):
        '''高斯滤波'''   
        Data = self.DataSet.ToArray()
        OutArray = FOperation(Data, KernelSize, self.DataSet.NoData, 
                              Axis = (-2, -1)).GaussFilter()

        return self._save_(OutArray)          

    def Aggregate(self, KernelSize = 3, Method = 'Max'):
        '''栅格聚合'''

        Data = self.DataSet.ToArray()
        OutArray = KOperation(Data, KernelSize, self.DataSet.NoData, 
                              Axis = (-2, -1)).Aggregate(Method)
        
        GEOT = list(self.DataSet.GeoTransform)
        GEOT[1] = GEOT[1] * KernelSize
        GEOT[-1] = GEOT[-1] * KernelSize

        return self._save_(OutArray, Transform = tuple(GEOT))  
         
    