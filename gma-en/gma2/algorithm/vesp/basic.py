# -*- coding: utf-8 -*-

from ..core.iplib import gdal
from ..core import dtype
from ..dataio.utils.veds import DataSource, Layer
from ..core.spat import SpatialReference
from .utils import VectorPro, CallBack, CallBackData

class SingleInPro(VectorPro):
    
    def __init__(self, Input, Output, Format):
        '''矢量处理'''
        super().__init__([Input], Output, Format)
        self.GDALDataSet = self.DataSourcesInfo.loc[0, 'GDALDataSet']
    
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
        """几何类型转换"""
        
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
        """修复几何"""
        
        Options = gdal.VectorTranslateOptions(format = self.Format,
                                              skipFailures = True,
                                              makeValid = True, 
                                              accessMode = 'overwrite',
                                              layerCreationOptions = self.VLCOptions,
                                              callback = CallBack, 
                                              callback_data = CallBackData)
    
        GDALResult = gdal.VectorTranslate(self.Output, self.GDALDataSet, options = Options)
        
        return Layer(GDALResult.GetLayer(0))       
        

    def _SimplifyFeature(self, F):
        '''简化几何的基础方法'''
        FU = self.LY.GetFeature(F)
        if FU is None:
            return
        NN = FU.GetGeometryRef()
        # 删除空面
        if NN is None:
            self.LY.DeleteFeature(F)  
            return 
        
        if self.CM is not None:
            if getattr(NN, self.CM)() < 1e-8:
                self.LY.DeleteFeature(F)
            return
        
        if self.OnlyHeal is True and NN.IsValid() is True:
            return
         
        NNValid = NN.Simplify(self.Tolerance)
        
        FU.SetGeometry(NNValid)
        self.LY.SetFeature(FU)
                           
    def Simplify(self):
        '''简化几何'''
        # 可能涉及到删除要素，为保持未简化要素 ID 不变，故采用倒序。
        for F in range(self.FCount, -1, -1):
            GeometricProcessing._SimplifyFeature(self, F)
    
    ## 主过程（以后其他矢量操作函数都可以通过主过程调用）  
    def Processing(self, PROMethod = 'Simplify'):
        '''图层处理'''
        for L in range(self.LCount):
            self.LY = self.DS.GetLayer(L)
            
            LYType = self.LY.GetGeomType()
            if LYType in [3, 6]:
                self.CM = 'GetArea'
            elif LYType in [2, 4, 101]:
                self.CM = 'Length'
            else:
                self.CM = None
 
            self.FCount = self.LY.GetFeatureCount()
            getattr(GeometricProcessing, PROMethod)(self)    
        self.DS.FlushCache() 
        

class GeometricProcessing:
    '''几何要素处理'''
    def __init__(self, InFile, OutFile = None, OnlyHeal = False, Tolerance = 0):
        self.DS = dataio.VectorOpen(InFile, 1).GetOGRDataSource()  
        if OutFile is not None:
            Drive = self.DS.GetDriver()
            initialize.SUPCNFilePath(OutFile, Drive)
            self.DS = Drive.CopyDataSource(self.DS, OutFile)
        self.Tolerance = Tolerance
        self.LCount = self.DS.GetLayerCount()
        self.OnlyHeal = OnlyHeal
                    
    def _SimplifyFeature(self, F):
        '''简化几何的基础方法'''
        FU = self.LY.GetFeature(F)
        if FU is None:
            return
        NN = FU.GetGeometryRef()
        # 删除空面
        if NN is None:
            self.LY.DeleteFeature(F)  
            return 
        
        if self.CM is not None:
            if getattr(NN, self.CM)() < 1e-8:
                self.LY.DeleteFeature(F)
            return
        
        if self.OnlyHeal is True and NN.IsValid() is True:
            return
         
        NNValid = NN.Simplify(self.Tolerance)
        
        FU.SetGeometry(NNValid)
        self.LY.SetFeature(FU)
                           
    def Simplify(self):
        '''简化几何'''
        # 可能涉及到删除要素，为保持未简化要素 ID 不变，故采用倒序。
        for F in range(self.FCount, -1, -1):
            GeometricProcessing._SimplifyFeature(self, F)
    
    ## 主过程（以后其他矢量操作函数都可以通过主过程调用）  
    def Processing(self, PROMethod = 'Simplify'):
        '''图层处理'''
        for L in range(self.LCount):
            self.LY = self.DS.GetLayer(L)
            
            LYType = self.LY.GetGeomType()
            if LYType in [3, 6]:
                self.CM = 'GetArea'
            elif LYType in [2, 4, 101]:
                self.CM = 'Length'
            else:
                self.CM = None
 
            self.FCount = self.LY.GetFeatureCount()
            getattr(GeometricProcessing, PROMethod)(self)    
        self.DS.FlushCache() 