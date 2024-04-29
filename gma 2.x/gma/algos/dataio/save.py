# -*- coding: utf-8 -*-

from ..dataio.rads import DataSet
from ..core.check import ParentPath, IterOBJ, ValueType
from ..core.arrpro import ToNumericArray
from ..spat.spatref import SpatialReference
from ..core import dtype
from ..core.iplib import gdal, np
from ..format.driver import RAFORProcessing

def SaveArrayAsRaster(Array, Output, Projection = None, Transform = None,
                      DataType = None, NoData = None, Format = 'GTiff'):
    '''保存数组到 栅格！'''
    
    SaveRA = SaveArray(Array, Output, Format)
    
    ResultDataSet = SaveRA.Write(DataType, Transform, Projection, NoData)
  
    return ResultDataSet

class SaveArray(RAFORProcessing):
    '''根据数组创建数据集！'''
    def __init__(self, Array, Output, Format):
        
        super().__init__(Format)
        
        self.Array = ToNumericArray(Array)
        
        if self.Format == 'MEM':
            self.Output = ''
        else:
            self.Output = ParentPath(Output, self.Format)   

    def _CDataType(self, DataType):
        '''数据类型'''
        if DataType is not None:
            DTCode = dtype.GMADTToGDALCode(DataType)
        else:
            NPDataType = self.Array.dtype.name
            DataType = dtype.NumpyToGMADT(NPDataType)
            DTCode = dtype.GMADTToGDALCode(DataType)     
            
        return DTCode, DataType
    
    def _CTransform(self, Transform):
        '''仿射变换'''
        if Transform is not None:
            Transform = [ValueType(i, 'real') for i in IterOBJ(Transform)]
            if len(Transform) != 6:
                raise TypeError('The affine transformation must be a 6 real number tuple!') 
        else:
            Transform = (0, 1, 0, 0, 0, -1)
            
        return Transform
    
    def _CProjection(self, Projection):
        '''坐标系'''    
        if Projection is not None:
            Projection = SpatialReference(Projection).Export()
        else:
            Projection = ''
        
        return Projection
    
    def _CNoData(self, NoData, DataType):
        '''输出无效值'''      
        if NoData is None:
            NoData = dtype.GetDefaultNoDataValue(DataType)
        else:
            NoData = ValueType(NoData, 'unfinite')

        return NoData
    
    def Write(self, DataType = None, Transform = None, Projection = None, NoData = None):
        '''写出数据集'''
        
        DTCode, DataType = self._CDataType(DataType)
        
        Transform = self._CTransform(Transform)
        
        Projection = self._CProjection(Projection)
        
        NoData = self._CNoData(NoData, DataType)
        
        if self.Array.ndim not in [2, 3]:
            raise TypeError(f'The output array must be 2 or 3 dimensional! Input dimension: {self.Array.ndim}!')
        elif self.Array.ndim == 2:
            self.Array = np.expand_dims(self.Array, 0)

        Bands, Rows, Columns = self.Array.shape    
    
        # 创建数据集
        Driver = gdal.GetDriverByName(self.Format)
        GDALDataSet = Driver.Create(self.Output, Columns, Rows, Bands, DTCode, 
                                    options = self.RCOptions)
        GDALDataSet.SetGeoTransform(Transform)   
        GDALDataSet.SetProjection(Projection) 
        
        # 写入波段
        for i in range(Bands):
            # 写入数据
            GDALDataSet.GetRasterBand(i + 1).SetNoDataValue(NoData)
            GDALDataSet.GetRasterBand(i + 1).WriteArray(self.Array[i])
            GDALDataSet.GetRasterBand(i + 1).ComputeStatistics(False)
        GDALDataSet.FlushCache()
        
        return DataSet(GDALDataSet)
        




