# -*- coding: utf-8 -*-
from .utils import VectorTool, RasterTool

class ExtractToVector(VectorTool):
    
    def __init__(self, Inputs, Output = None, Format = 'ESRI Shapefile'):
        
        super().__init__(Inputs, Output = Output, Format = Format)
        self._check_single_dataset_()
   
    def Isopleth(self, Interval = 50, Base = 0, Band = 1):
        '''
        等值线。从任何支持的栅格生成等值线！
        '''
        Interval = self.ValueType(Interval, 'ureal')
        Base = self.ValueType(Base, 'real')
        
        BaseBand = self._gdal.Dataset_GetRasterBand(self.GMADataSets[0]._dataset, 
                                                    Band)
        
        GMAResult = self.GMACreateLayer(Name = f"{self.GMADataSets[0].Name}", 
                                        Output = self.Output,
                                        Proj = self.GMADataSets[0].SpatRef,
                                        GeomType = 'UNKNOWN',
                                        Format = self.Driver)  

        CFD = self.GMABaseFieldDefn("ID", 0) 
        self._ogr.Layer_CreateField(GMAResult._layer, CFD)
        CFD = self.GMABaseFieldDefn("ELEV", 2)
        self._ogr.Layer_CreateField(GMAResult._layer, CFD)
        
        NoData = self.GMADataSets[0].NoData
        if NoData is None:
            from ..dataio.dtype import GetDefaultNoDataValue
            NoData = GetDefaultNoDataValue(self.GMADataSets[0].DataType)

        self._gdal.ContourGenerate(BaseBand, Interval, Base, [], 1, 
                                   NoData, GMAResult._layer,
                                   0, 1, callback = self.env.CallBack) 

   