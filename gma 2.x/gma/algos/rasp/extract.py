# -*- coding: utf-8 -*-

from ..core.iplib import gdal, os, np, ogr
# from ..core.spat import SpatialReference
from ..core.arrpro import ToNumericArray
from ..core.check import ValueType
from ..core import dtype

from ..dataio.save import SaveArrayAsRaster
# from ..dataio.rads import DataSet
from ..dataio.veds import Layer

from .utils import RaToVePro, RasterPro, CallBack, CallBackData

class ExtToVector(RaToVePro):
    '''提取分析（到矢量）'''
    def __init__(self, Input, Output, Format, Band = 1):
        
        super().__init__(Input, Output, Format)
        
        self.Band = ValueType(Band, 'uint') 
        
        if self.Band > self.DataSet.Bands:
            raise ValueError(f'The band cannot exceed {self.DataSet.Bands}!')
            
        self.GDALDataSet = self.DataSet._ToGDALDataset()
        self.TranBand = self.GDALDataSet.GetRasterBand(self.Band)
        self.NoData = self.TranBand.GetNoDataValue()        
        self.Spat = self.GDALDataSet.GetSpatialRef()
              
    def Isopleth(self, Interval = 50, Base = 0):
        '''
        等值线。从任何支持的栅格生成等值线！
        '''
        Interval = ValueType(Interval, 'ureal')
        Base = ValueType(Base, 'real') 
        
        oDS = ogr.GetDriverByName(self.Format).CreateDataSource(self.Output)

        oLayer = oDS.CreateLayer(os.path.splitext(self.Output)[0], 
                                 srs = self.Spat,
                                 geom_type = ogr.wkbUnknown,
                                 options = self.VLCOptions)

        CFD = ogr.FieldDefn("ID", ogr.OFTInteger) 
        oLayer.CreateField(CFD) 
        CFD = ogr.FieldDefn("ELEV", ogr.OFTReal)
        oLayer.CreateField(CFD) 

        gdal.ContourGenerate(self.TranBand, Interval, Base, [], 1, self.NoData, 
                             oLayer, 0, 1,
                             callback = CallBack, 
                             callback_data = CallBackData) 
        oDS.SyncToDisk()
        
        return Layer(oLayer)
    
    def ToVector(self, FieldName = 'Value', GeomType = 'MultiPolygon'):
        '''
        【栅格转矢量】。将栅格数据转换为矢量数据。
        '''
        
        MaskBand = self.TranBand.GetMaskBand()
        GeomType = dtype.GMAToOGRCode(GeomType)
    
        oDS = ogr.GetDriverByName(self.Format).CreateDataSource(self.Output)
        oLayer = oDS.CreateLayer(os.path.splitext(self.Output)[0], srs = self.Spat,
                                 geom_type = GeomType)
    
        oFieldID = ogr.FieldDefn(str(FieldName), ogr.wkbUnknown)
        oLayer.CreateField(oFieldID)

        gdal.FPolygonize(self.TranBand, MaskBand, oLayer, 0, 
                         options = self.VLCOptions,
                         callback = CallBack, 
                         callback_data = CallBackData)
        
        oDS.SyncToDisk()     
        
        return Layer(oLayer)

class ExtToRaster(RasterPro):
    '''提取分析（到栅格）'''
    def __init__(self, Input, Output, Format):
        
        super().__init__([Input], Output, Format)
        
        self.GDALDataSet = self.DataSetsInfo.loc[0, 'GDALDataset']
        self.DataSet = self.DataSetsInfo.loc[0, 'Dataset'] 
        self.NoData = self.DataSet.NoData
        
    def _RemapRange(self, Remap, NoData, Method):
        '''生成分段函数'''
        Remap = ToNumericArray(Remap)
        
        if Remap.ndim != 2 or Remap.shape[1] != 2:
            raise ValueError('The remap object must be a 2-D array (n × 2).')
            
        Remap = Remap[~np.isnan(Remap[:, 0])] 

        if Method == 'Range':
            Remap = np.sort(Remap, axis = 0)
            Symbol = '<='
        elif Method == 'Unique':
            Symbol = '=='
        else:
            raise ValueError(f'Undefined method: {Method}. Please select one from [Range, Unique]!')
        
        CD = [f'Data=={NoData}'] + [f'Data{Symbol}{i}' if np.isfinite(i) else f'Data{Symbol}np.{str(i)}' 
              for i in Remap[:, 0]]
        CondList = ', '.join(CD) 
        
        V = [str(NoData)] + [str(i) if np.isfinite(i) else f'np.{str(i)}' for i in Remap[:, 1]]
        Values = ', '.join(V)    
        
        return CondList, Values
    
    def Reclassify(self, Remap, Method = 'Range'):
        '''
        重分类（或更改）栅格中的值。
        '''
        
        if self.NoData is None:
            self.NoData = dtype.GetDefaultNoDataValue(self.DataType)        
        
        CondList, Values = self._RemapRange(Remap, self.NoData, Method)

        Data = self.DataSet.ToArray()
        
        Data = eval(f'np.select([{CondList}], [{Values}], default = self.NoData)')
        
        GMAReault = SaveArrayAsRaster(Data, self.Output, 
                                      Projection = self.DataSet.Projection, 
                                      Transform = self.DataSet.GeoTransform, 
                                      DataType = self.DataSet.DataType, 
                                      NoData = self.DataSet.NoData, 
                                      Format = self.Format)
        
        return GMAReault 
        
        
   