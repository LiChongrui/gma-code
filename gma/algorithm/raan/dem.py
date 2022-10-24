# -*- coding: utf-8 -*-

from osgeo import gdal
from gma.algorithm.core.format import RAFORProcessing
from gma.relation import initialize
from gma.algorithm.core import dataio 

gdal.SetConfigOption('GTIFF_VIRTUAL_MEM_IO', 'IF_ENOUGH_RAM')
gdal.UseExceptions()

class DEMProcessing(RAFORProcessing):
    
    
    def __init__(self, Format):
        
        RAFORProcessing.__init__(self, Format)
        
        
    def _DetermineDEMPAR(self, DataSet, ComputeEdges = True, Band = 1, **kwargs):
        '''核对DEM创建参数'''
        Bands = DataSet.Bands
        RAFORProcessing._DeterminePAR(self, DataSet)
        ## 边缘值
        if ComputeEdges != True:
            ComputeEdges = False     
        self.ComputeEdges = ComputeEdges
        
        ## 波段
        if isinstance(Band, int) is False:
            raise ValueError('输入波段序号必须为不大于波段总数的正整数！')
        elif Band < 1 or Band > Bands:
            BandLimit = '～'.join(list(set(['1', str(Bands)])))
            raise ValueError(f'接受的波段序号：{BandLimit}！设置值：{Band}！')   
        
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
                raise ValueError(f'垂直单位与水平单位的比值(Scale)必须 >= 0，设置值：{Scale} ') from None          
        
    def Roughness(self, InFile, OutFile, ComputeEdges = True, Band = 1):
        '''
        粗糙度。从任何支持的 DEM 栅格文件计算粗糙度！
        '''
        initialize.SUPCNFilePath(OutFile)
        
        DataSet = dataio.Open(InFile)
        DEMProcessing._DetermineDEMPAR(self, DataSet, ComputeEdges = ComputeEdges, Band = Band)
   
        Options = gdal.DEMProcessingOptions(format = self.Format,
                                            computeEdges = self.ComputeEdges,
                                            creationOptions = self.RCOptions,
                                            band = Band,
                                            callback = gdal.TermProgress_nocb)   

        gdal.DEMProcessing(OutFile, DataSet.GetGDALDataset(), "Roughness", options = Options) 
    
    
    def HillShade(self, InFile, OutFile, ComputeEdges = True, Band = 1, ZFactor = 1.0, Scale = 1.0,
                  Azimuth = 315.0, Altitude = 45.0, Combined = False, ZevenbergenThorne = False):
        '''
        山体阴影。从任何支持的 DEM 栅格文件计算山体阴影！
        '''
        initialize.SUPCNFilePath(OutFile)
        
        DataSet = dataio.Open(InFile)
        
        DEMProcessing._DetermineDEMPAR(self, DataSet, ComputeEdges = ComputeEdges, Band = Band,
                                       ZevenbergenThorne = ZevenbergenThorne, Scale = Scale)

        try:
            if ZFactor < 0:
                raise
        except:
            raise ValueError(f'垂直放大比例(ZFactor)必须为 >= 0，设置值：{ZFactor} ') from None     

        try:
            if (0 <= Azimuth <= 360) is False:
                raise
        except:
            raise ValueError(f'光线方位角(Azimuth)必须满足0 <= Azimuth <= 360，设置值：{Azimuth} ') from None  

        try:
            if Altitude < 0:
                raise
        except:
            raise ValueError(f'光线高度角(Altitude)必须 >= 0，设置值：{Altitude} ') from None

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
                                            callback = gdal.TermProgress_nocb)   

        gdal.DEMProcessing(OutFile, DataSet.GetGDALDataset(), "hillshade", options = Options)
 

    def Slope(self, InFile, OutFile, ComputeEdges = True, Band = 1, Scale = 1.0, 
              UseDegree = True, ZevenbergenThorne = False):
        '''
        坡度。从任何支持的 DEM 栅格文件计算坡度！ 
        '''
        initialize.SUPCNFilePath(OutFile)
        
        DataSet = dataio.Open(InFile)
        
        DEMProcessing._DetermineDEMPAR(self, DataSet, ComputeEdges = ComputeEdges, Band = Band,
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
                                            callback = gdal.TermProgress_nocb)   

        gdal.DEMProcessing(OutFile, DataSet.GetGDALDataset(), "slope", options = Options)

        
        
    def Aspect(self, InFile, OutFile, ComputeEdges = True, Band = 1, ZevenbergenThorne = False,
               Trigonometric = False, ZeroForFlat = False):
        '''
        坡向。从任何支持的 DEM 栅格文件计算坡向！
        '''
        initialize.SUPCNFilePath(OutFile)
        
        DataSet = dataio.Open(InFile)
        
        DEMProcessing._DetermineDEMPAR(self, DataSet, ComputeEdges = ComputeEdges, Band = Band,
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
                                            callback = gdal.TermProgress_nocb)   

        gdal.DEMProcessing(OutFile, DataSet.GetGDALDataset(), "aspect", options = Options)

        
    def TRI(self, InFile, OutFile, ComputeEdges = True, Band = 1):
        '''
        地形耐用度指数。从任何支持的 DEM 栅格文件计算地形耐用度指数！  
        '''
        initialize.SUPCNFilePath(OutFile)
        
        DataSet = dataio.Open(InFile)
        DEMProcessing._DetermineDEMPAR(self, DataSet, ComputeEdges = ComputeEdges, Band = Band)

        Options = gdal.DEMProcessingOptions(format = self.Format,
                                            computeEdges = self.ComputeEdges,
                                            creationOptions = self.RCOptions,
                                            band = Band,
                                            callback = gdal.TermProgress_nocb)   

        gdal.DEMProcessing(OutFile, DataSet.GetGDALDataset(), "TRI", options = Options)       

        
    def TPI(self, InFile, OutFile, OutFormat = 'GTiff', ComputeEdges = True, Band = 1):
        '''
        地形位置指数。从任何支持的 DEM 栅格文件计算地形位置指数！
        '''
        initialize.SUPCNFilePath(OutFile)
        
        DataSet = dataio.Open(InFile)
        DEMProcessing._DetermineDEMPAR(self, DataSet, ComputeEdges = ComputeEdges, Band = Band)

        Options = gdal.DEMProcessingOptions(format = self.Format,
                                            computeEdges = self.ComputeEdges,
                                            creationOptions = self.RCOptions,
                                            band = Band,
                                            callback = gdal.TermProgress_nocb)   

        gdal.DEMProcessing(OutFile, DataSet.GetGDALDataset(), "TPI", options = Options)
