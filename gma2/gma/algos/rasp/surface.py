# -*- coding: utf-8 -*-


from ..core.iplib import gdal
from ..dataio.rads import DataSet
from .utils import RasterPro, CallBack, CallBackData


class DEMProcessing(RasterPro):
    
    def __init__(self, Input, Output, Format):
        
        super().__init__([Input], Output, Format)
        self.DataSet = self.DataSetsInfo.loc[0, 'Dataset']
        
        self.GDALDataSet = self.DataSetsInfo.loc[0, 'GDALDataset']
 
    def _DetermineDEMPAR(self, ComputeEdges = True, Band = 1, **kwargs):
        '''核对DEM创建参数'''
        Bands = self.DataSet.Bands
        ## 边缘值
        if ComputeEdges != True:
            ComputeEdges = False     
        self.ComputeEdges = ComputeEdges
        
        ## 波段
        if isinstance(Band, int) is False:
            raise ValueError('The input band number must be a positive integer no greater than the total number of bands!')
        elif Band < 1 or Band > Bands:
            BandLimit = '～'.join(list(set(['1', str(Bands)])))
            raise ValueError(f'Accepted band serial number: {BandLimit}! Set value: {Band}!')   
        
        ## 计算公式
        if 'ZevenbergenThorne' in kwargs:
            if kwargs['ZevenbergenThorne'] != True:
                self.ALG = False
            else:
                self.ALG = True
                
        ## 垂直单位与水平单位的比值 
        if 'Scale' in kwargs:
            Scale = kwargs['Scale']
            try:
                if Scale < 0:
                    raise
            except:
                raise ValueError(f'The ratio of vertical units to horizontal units (Scale) must be >= 0, set value: {Scale}!') from None          
        
    def Roughness(self, ComputeEdges = True, Band = 1):
        '''
        粗糙度。从任何支持的 DEM 栅格文件计算粗糙度！
        '''
        self._DetermineDEMPAR(ComputeEdges = ComputeEdges, Band = Band)
   
        Options = gdal.DEMProcessingOptions(format = self.Format,
                                            computeEdges = self.ComputeEdges,
                                            creationOptions = self.RCOptions,
                                            band = Band,
                                            callback = CallBack, 
                                            callback_data = CallBackData)   

        GDALResult = gdal.DEMProcessing(self.Output, self.GDALDataSet, "Roughness", options = Options) 
        GDALResult.FlushCache()
        
        return DataSet(GDALResult)
    
    def HillShade(self, ComputeEdges = True, Band = 1, ZFactor = 1.0, Scale = 1.0,
                  Azimuth = 315.0, Altitude = 45.0, Combined = False, ZevenbergenThorne = False):
        '''
        山体阴影。从任何支持的 DEM 栅格文件计算山体阴影！
        '''
        
        self._DetermineDEMPAR(ComputeEdges = ComputeEdges, Band = Band,
                              ZevenbergenThorne = ZevenbergenThorne, Scale = Scale)

        try:
            if ZFactor < 0:
                raise
        except:
            raise ValueError(f'The vertical zoom ratio (ZFactor) must be >= 0, set value: {ZFactor}!') from None     

        try:
            if (0 <= Azimuth <= 360) is False:
                raise
        except:
            raise ValueError(f'The light azimuth must satisfy 0 <= Azimuth <= 360, set value: {Azimuth}! ') from None  

        try:
            if Altitude < 0:
                raise
        except:
            raise ValueError(f'The light altitude angle must be >= 0, set value: {Altitude}!') from None

        if Combined != True:
            Combined = False

        Options = gdal.DEMProcessingOptions(format = self.Format,
                                            computeEdges = self.ComputeEdges,
                                            creationOptions = self.RCOptions,
                                            zFactor = ZFactor,
                                            scale = Scale,
                                            azimuth = Azimuth,
                                            altitude = Altitude,
                                            combined = Combined,
                                            alg = self.ALG,
                                            band = Band,
                                            callback = CallBack, 
                                            callback_data = CallBackData)   

        GDALResult = gdal.DEMProcessing(self.Output, self.GDALDataSet, "hillshade", options = Options)
        GDALResult.FlushCache()
        
        return DataSet(GDALResult)
 

    def Slope(self, ComputeEdges = True, Band = 1, Scale = 1.0, 
              UseDegree = True, ZevenbergenThorne = False):
        '''
        坡度。从任何支持的 DEM 栅格文件计算坡度！ 
        '''
        
        self._DetermineDEMPAR(ComputeEdges = ComputeEdges, Band = Band,
                              ZevenbergenThorne = ZevenbergenThorne, Scale = Scale)

        if UseDegree == True:
            slopeFormat = "degree" 
        else:
            slopeFormat = "percent"

        Options = gdal.DEMProcessingOptions(format = self.Format,
                                            computeEdges = self.ComputeEdges,
                                            creationOptions = self.RCOptions,
                                            scale = Scale,
                                            slopeFormat = slopeFormat,
                                            alg = self.ALG,
                                            band = Band,
                                            callback = CallBack, 
                                            callback_data = CallBackData)   

        GDALResult = gdal.DEMProcessing(self.Output, self.GDALDataSet, "slope", options = Options)
        GDALResult.FlushCache()

        return DataSet(GDALResult)
        
    def Aspect(self, ComputeEdges = True, Band = 1, ZevenbergenThorne = False,
               Trigonometric = False, ZeroForFlat = False):
        '''
        坡向。从任何支持的 DEM 栅格文件计算坡向！
        '''
    
        self._DetermineDEMPAR(ComputeEdges = ComputeEdges, Band = Band,
                              ZevenbergenThorne = ZevenbergenThorne)       

        if Trigonometric != True:
            Trigonometric = False

        if ZeroForFlat != True:
            ZeroForFlat = False

        Options = gdal.DEMProcessingOptions(format = self.Format,
                                            computeEdges = self.ComputeEdges,
                                            creationOptions = self.RCOptions,
                                            alg = self.ALG,
                                            band = Band,
                                            zeroForFlat = ZeroForFlat,
                                            trigonometric = Trigonometric,
                                            callback = CallBack, 
                                            callback_data = CallBackData)   

        GDALResult = gdal.DEMProcessing(self.Output, self.GDALDataSet, "aspect", options = Options)
        GDALResult.FlushCache()

        return DataSet(GDALResult)
        

        
    def TRI(self,ComputeEdges = True, Band = 1):
        '''
        地形耐用度指数。从任何支持的 DEM 栅格文件计算地形耐用度指数！  
        '''
        self._DetermineDEMPAR(DataSet, ComputeEdges = ComputeEdges, Band = Band)

        Options = gdal.DEMProcessingOptions(format = self.Format,
                                            computeEdges = self.ComputeEdges,
                                            creationOptions = self.RCOptions,
                                            band = Band,
                                            callback = CallBack, 
                                            callback_data = CallBackData)   

        GDALResult = gdal.DEMProcessing(self.Output, self.GDALDataSet, "TRI", options = Options)   
        GDALResult.FlushCache()

        return DataSet(GDALResult)

        
    def TPI(self, OutFormat = 'GTiff', ComputeEdges = True, Band = 1):
        '''
        地形位置指数。从任何支持的 DEM 栅格文件计算地形位置指数！
        '''
        self._DetermineDEMPAR(ComputeEdges = ComputeEdges, Band = Band)

        Options = gdal.DEMProcessingOptions(format = self.Format,
                                            computeEdges = self.ComputeEdges,
                                            creationOptions = self.RCOptions,
                                            band = Band,
                                            callback = CallBack, 
                                            callback_data = CallBackData)   

        GDALResult = gdal.DEMProcessing(self.Output, self.GDALDataSet, "TPI", options = Options)
        GDALResult.FlushCache()

        return DataSet(GDALResult)

