# -*- coding: utf-8 -*-

from ..core.iplib import gdal, ogr
from ..core import dtype, check
from ..dataio.veds import DataSource, Layer
from ..core.spat import SpatialReference
from .utils import VectorPro, CallBack, CallBackData

class SingleInPro(VectorPro):
    
    def __init__(self, Input, Output, Format):
        '''简单矢量处理'''
        super().__init__([Input], Output, Format)
        self.GDALDataSet = self.InVectorInfo.loc[0, 'GDALDataSet']
    
    def Reproject(self, Projection):
        '''矢量【重投影】'''

        OutSpatRef = SpatialReference(Projection)
        OutProj = OutSpatRef.Export()
        
        Options = gdal.VectorTranslateOptions(format = self.Format,
                                              skipFailures = True,
                                              makeValid = True, 
                                              dstSRS = OutProj,
                                              layerCreationOptions = self.VLCOptions,
                                              callback = CallBack, 
                                              callback_data = CallBackData)

        GDALResult = gdal.VectorTranslate(self.Output, self.GDALDataSet, options = Options)
        
        return Layer(GDALResult.GetLayer(0))
        
    def ToOtherFormat(self):
        '''矢量【格式转换】。'''

        Options = gdal.VectorTranslateOptions(format = self.Format,
                                              skipFailures = True,
                                              makeValid = True, 
                                              layerCreationOptions = self.VLCOptions,
                                              callback = CallBack, 
                                              callback_data = CallBackData)

        GDALResult = gdal.VectorTranslate(self.Output, self.GDALDataSet, options = Options)
        
        return Layer(GDALResult.GetLayer(0))

    def ChangeGeometryType(self, GType = 'MultiPolygon'):
        '''几何类型转换'''
        
        GType = dtype.GMAToOGRDT(GType)

        Options = gdal.VectorTranslateOptions(format = self.Format,
                                              skipFailures = True,
                                              makeValid = True, 
                                              geometryType = GType,
                                              layerCreationOptions = self.VLCOptions,
                                              callback = CallBack, 
                                              callback_data = CallBackData)
    
        GDALResult = gdal.VectorTranslate(self.Output, self.GDALDataSet, options = Options)
        
        return Layer(GDALResult.GetLayer(0))

    def FixGeometry(self):
        '''修复几何'''
        
        Options = gdal.VectorTranslateOptions(format = self.Format,
                                              skipFailures = True,
                                              makeValid = True, 
                                              accessMode = 'overwrite',
                                              layerCreationOptions = self.VLCOptions,
                                              callback = CallBack, 
                                              callback_data = CallBackData)
    
        GDALResult = gdal.VectorTranslate(self.Output, self.GDALDataSet, options = Options)
        
        return Layer(GDALResult.GetLayer(0))
    
    def Simplify(self, Tolerance = 0):
        '''简化几何'''
        Tolerance = check.ValueType(Tolerance, 'ureal')
        Drive = ogr.GetDriverByName(self.Format)
        
        OGRDataSource = self.InVectorInfo.loc[0, 'DataSource']._ToOGRDataSource()
        
        DS = Drive.CopyDataSource(OGRDataSource, self.Output)     
        
        SLayer = DS.GetLayer(0)
        
        for F in range(SLayer.GetFeatureCount(), -1, -1):
            
            FT = SLayer.GetFeature(F)
            if FT is None:
                continue
            NN = FT.GetGeometryRef()
            # 删除空面
            if NN is None:
                SLayer.DeleteFeature(F)  
                continue
             
            NNValid = NN.Simplify(Tolerance)
            
            FT.SetGeometry(NNValid)
            SLayer.SetFeature(FT)            
            
        DS.FlushCache()         
        
        return Layer(SLayer)
        