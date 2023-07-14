# -*- coding: utf-8 -*-

from ..core.iplib import gdal, os, np
from ..spat.spatref import SpatialReference
from ..dataio.open import OpenVector
from ..dataio.rads import DataSet
from ..core.check import ValueType, IterOBJ
from ..core import dtype

from .utils import RasterPro, RasterUpPro, OpenNORRaster, CallBack, CallBackData

from . import tools

class MultiInPro(RasterPro):
    '''多文件输入 => 单文件输出'''
    
    def __init__(self, Inputs, Output, Format):

        super().__init__(Inputs, Output, Format)
        self.GDALDataSet = list(self.DataSetsInfo['GDALDataset'])

    def BandSynthesis(self):
        '''
        波段合成。将单波段文件合成多波段文件。
        '''
        
        VRTXML = gdal.BuildVRT("", self.GDALDataSet, separate = True, bandList = [1])

        Options = gdal.TranslateOptions(format = self.Format,
                                        creationOptions = self.RCOptions,
                                        callback = CallBack, 
                                        callback_data = CallBackData)
        
        GDALResult = gdal.Translate(self.Output, VRTXML, options = Options)
        GDALResult.FlushCache()
        
        return DataSet(GDALResult)

    def Mosaic(self, InNoData = None, OutNoData = None):
        '''
        【栅格镶嵌】。将多个栅格数据集合并到一个新的栅格数据集中。
        '''
        
        Bands = self.DataSetsInfo['Bands'].values
        
        if len(set(Bands)) != 1:
            raise RuntimeError('All input rasters must contain the same number of bands!')

        if InNoData is None:
            WO = ['UNIFIED_SRC_NODATA=NO']
        else:
            WO = []

        Options = gdal.WarpOptions(format = self.Format,
                                   srcNodata = InNoData,
                                   dstNodata = OutNoData,
                                   creationOptions = self.RCOptions,
                                   warpOptions = WO,
                                   warpMemoryLimit = self.MemoryLimit,
                                   callback = CallBack, 
                                   callback_data = CallBackData)

        GDALResult = gdal.Warp(self.Output, self.GDALDataSet, options = Options)
        GDALResult.FlushCache()
        
        return DataSet(GDALResult)

    def Deformation(self, CutLineFile = None, ResampleMethod = 'Nearest Neighbour', 
                    Resolution = None, OutProjection = None, 
                    InNoData = None, OutNoData = None):
    
        '''
        【流程化处理】。完成镶嵌-裁剪-重采样-重投影-格式转换等其中一个或多个功能。
        '''
        
        Bands = self.DataSetsInfo['Bands'].values
        if len(set(Bands)) != 1:
            raise RuntimeError('All input rasters must contain the same number of bands!')
    
        if CutLineFile is not None: 
            DataSource = OpenVector(CutLineFile)
            Layer = DataSource.GetLayer(0)
            if Layer.Projection == '':
                raise RuntimeError('The cut line file does not contain coordinate system!')
                
        ResampleMethod = tools.GetResampleCode(ResampleMethod)
        Resolution = None if Resolution is None else ValueType(Resolution, 'preal')
        OutProjection = self.DataSetsInfo.loc[0, 'Projection'] if OutProjection is None else OutProjection

        OutSpatRef = SpatialReference(OutProjection)
        OutProj = OutSpatRef.Export()
        
        InNoData = None if InNoData is None else ValueType(InNoData, 'real')
        OutNoData = None if OutNoData is None else ValueType(OutNoData, 'real')        
        
        Options = gdal.WarpOptions(format = self.Format,
                                   cutlineDSName = CutLineFile,
                                   cropToCutline = True,
                                   srcNodata = InNoData,
                                   dstNodata = OutNoData,
                                   dstSRS = OutProj,
                                   xRes = Resolution,
                                   yRes = Resolution,
                                   resampleAlg = ResampleMethod,
                                   creationOptions = self.RCOptions,
                                   warpMemoryLimit = self.MemoryLimit,
                                   callback = CallBack, 
                                   callback_data = CallBackData)
    
        GDALResult = gdal.Warp(self.Output, self.GDALDataSet, options = Options)
        GDALResult.FlushCache()
        
        return DataSet(GDALResult)
    
class SingleInPro(RasterPro):
    '''单文件输入 => 单文件输出'''
    
    def __init__(self, Input, Output, Format):
        
        super().__init__([Input], Output, Format)
        self.GDALDataSet = self.DataSetsInfo.loc[0, 'GDALDataset']

    def Clip(self, CutLineFile, LayerID = 0, FeatureID = None, InNoData = None, OutNoData = None):
        '''
        按矢量裁剪栅格。
        '''
        DataSource = OpenVector(CutLineFile)
        
        # 图层检查
        LayerID = ValueType(LayerID, 'uint')
        Layer = DataSource.GetLayer(LayerID)
        if Layer.Projection == '':
            raise RuntimeError('The cut line file does not contain coordinate system!')
        
        # 要素检查
        if FeatureID is None:
            FID = None
        else:
            FeatureID = IterOBJ(FeatureID)
            
            FeatureCount = Layer.FeatureCount
            
            FID = [str(i) for i in set(FeatureID) & set(range(FeatureCount)) if i < FeatureCount]

            if FID == []:
                raise RuntimeError(f'All FeatureID must be between 0 and {FeatureCount - 1}!')
            FID = f"FID in ({','.join(FID)})"        
            
        InNoData = None if InNoData is None else ValueType(InNoData, 'real')
        OutNoData = None if OutNoData is None else ValueType(OutNoData, 'real')
        
        # 图层配置
        LayerName = DataSource.LayerNames[LayerID]
        
        Options = gdal.WarpOptions(format = self.Format,
                                   cutlineDSName = CutLineFile,
                                   srcNodata = InNoData,
                                   dstNodata = OutNoData,
                                   warpMemoryLimit = self.MemoryLimit,
                                   creationOptions = self.RCOptions,
                                   cutlineLayer = LayerName,
                                   cropToCutline = True,
                                   cutlineWhere = FID,
                                   callback = CallBack, 
                                   callback_data = CallBackData)

        GDALResult = gdal.Warp(self.Output, self.GDALDataSet, options = Options)
        GDALResult.FlushCache()
        
        return DataSet(GDALResult)
            
    def ToOtherFormat(self):
        '''
        格式转换。将一种栅格数据集转换为其他格式。
        '''
        # 检查一下输入输出数据格式是否有交集
        self._CheckDataType()

        Options = gdal.TranslateOptions(format = self.Format,
                                        creationOptions = self.RCOptions,
                                        callback = CallBack, 
                                        callback_data = CallBackData)

        GDALResult = gdal.Translate(self.Output, self.GDALDataSet, options = Options)
        GDALResult.FlushCache()
        
        return DataSet(GDALResult)
        

    def Resample(self, Resolution, Method = 'Nearest', InNoData = None, OutNoData = None):
        '''
        【重采样】。更改栅格数据的空间分辨率。
        '''
        Resolution = ValueType(Resolution, 'preal')
        
        MethodCode = tools.GetResampleCode(Method)

        InNoData = None if InNoData is None else ValueType(InNoData, 'real')
        OutNoData = None if OutNoData is None else ValueType(OutNoData, 'real')
        
        VRTXML = gdal.BuildVRT("", self.GDALDataSet, 
                               xRes = Resolution, yRes = Resolution, 
                               srcNodata = InNoData,
                               VRTNodata = OutNoData,
                               resampleAlg = MethodCode)

        GDALResult = gdal.GetDriverByName(self.Format).CreateCopy(self.Output, VRTXML, False,
                                                                  self.RCOptions,
                                                                  callback = CallBack, 
                                                                  callback_data = CallBackData)
        GDALResult.FlushCache()
        
        return DataSet(GDALResult)
        
    def Reproject(self, OutProjection, InNoData = None, OutNoData = None):
        '''
        【重投影】。将空间数据从一种坐标系投影到另一种坐标系。
        '''
        
        OutSpatRef = SpatialReference(OutProjection)
        OutProj = OutSpatRef.Export()

        InNoData = None if InNoData is None else ValueType(InNoData, 'real')
        OutNoData = None if OutNoData is None else ValueType(OutNoData, 'real')
            
        if DataSet.Projection == '':
            TFO = ['SRC_METHOD=NO_GEOTRANSFORM']
        else:
            TFO = []

        Options = gdal.WarpOptions(format = self.Format,
                                   dstSRS = OutProj,
                                   srcNodata = InNoData,
                                   dstNodata = OutNoData,
                                   transformerOptions = TFO,
                                   creationOptions = self.RCOptions,
                                   warpMemoryLimit = self.MemoryLimit,
                                   callback = CallBack, 
                                   callback_data = CallBackData)

        GDALResult = gdal.Warp(self.Output, self.GDALDataSet, options = Options)
        GDALResult.FlushCache()
        
        return DataSet(GDALResult)
 
    def OrthophotoCorrection(self, DEM = None, ResampleMethod = 'Nearest Neighbour'):
        '''
        【正射校正】。根据有理多项式系数（RPC）对影像进行正射校正。
        '''
        ResampleMethod = tools.GetResampleCode(ResampleMethod)
        
        if DEM is None:
            TFO = ''
        elif isinstance(DEM, str):
            OpenNORRaster(DEM)
            TFO = [r'RPC_DEM=%s' % DEM]
        else:
            DEM = ValueType(DEM, 'real')
            TFO = ['RPC_HEIGHT=%s' % DEM]
        
        Info = str(self.GDALDataSet.Info).lower()
        if 'rpc ' in Info or "'rpc'" in Info:
            pass
        else:
            raise ValueError('RPC (Rational Polynomial Coefficients) metadata for the input raster not found!'+
                             'The input raster must have an internal RPC or an external .rpb or _RPC.txt file describing the RPC in the same path.') 

        Options = gdal.WarpOptions(format = self.Format,
                                   rpc = True,
                                   transformerOptions = TFO,
                                   resampleAlg = ResampleMethod,
                                   creationOptions = self.RCOptions,
                                   warpMemoryLimit = self.MemoryLimit,
                                   callback = CallBack, 
                                   callback_data = CallBackData)

        GDALResult = gdal.Warp(self.Output, self.GDALDataSet, options = Options)
        GDALResult.FlushCache()
        
        return DataSet(GDALResult)
        
    def ChangeDataType(self, DataType):
        '''
        【数据类型转换】。转换栅格数据的数据类型。
        '''
        DataType = self._CheckDataType(DataType)
        GDALCode = dtype.GMADTToGDALCode(DataType)
        
        Options = gdal.TranslateOptions(format = self.Format,
                                        creationOptions = self.RCOptions,
                                        outputType = GDALCode,
                                        callback = CallBack, 
                                        callback_data = CallBackData)

        GDALResult = gdal.Translate(self.Output, self.GDALDataSet, options = Options)
        GDALResult.FlushCache()
        
        return DataSet(GDALResult)
    
class SingleSelfPro(RasterUpPro):
    '''单文件输入 => 单文件自身'''
    
    def __init__(self, Input, Mode = 0):
        super().__init__(Input, Mode)
    
    def GenerateOVR(self, Force = False, MINSize = 10, ResampleMethod = 'NEAREST', BlockSize = 128):
        '''
        【构建栅格金字塔】。为 GTiff 文件构造 .ovr 栅格金字塔，或为其他类型的栅格数据强制构造 .ovr 金字塔 。
        '''
        
        ResampleM = tools.GetResampleMethod(ResampleMethod)
            
        if self.Format == 'GTiff' or Force == True:
            OVRFile = self.Input + '.ovr'  
            if os.path.exists(OVRFile):
                os.remove(OVRFile)
    
            if os.path.getsize(self.Input) / 1024 ** 2 < MINSize:
                return

            if self.DataType in ['Float32', 'Float64', 'CFloat32', 'CFloat64']:
                PREDICTOR = '3'
            else:
                PREDICTOR = '2'
            
            Compress = 'DEFLATE'

            gdal.SetConfigOption('COMPRESS_OVERVIEW', Compress)
            gdal.SetConfigOption('TIFF_USE_OVR', 'True')
            gdal.SetConfigOption('PREDICTOR_OVERVIEW', PREDICTOR)
    
            Rows = self.GDALDataSet.RasterYSize
            Columns = self.GDALDataSet.RasterXSize
    
            MIN = min(Rows, Columns)
            MAX = max(Rows, Columns)
    
            Level = int(np.log2(MIN / BlockSize)  + (MAX // MIN) // 5)
    
            OverviewList = [int(2 ** i) for i in range(1, Level + 1)]
    
            self.GDALDataSet.BuildOverviews(resampling = ResampleM,
                                            overviewlist = OverviewList,
                                            callback = CallBack, 
                                            callback_data = CallBackData)
    
    def AddColorTable(self, TemplateFile = None, ColorTable = None):
        '''
        【添加色彩映射表】。为栅格数据添加色彩映射。
        '''
        # 原始数据集
        self._CheckColorTable()
        
        Band = self.GDALDataSet.GetRasterBand(1)
    
        # 读取模板数据的色彩映射表
        if TemplateFile is not None:
            TemplateDataSet = OpenNORRaster(TemplateFile).GetGDALDataset()
            CTable = TemplateDataSet.GetRasterBand(1).GetColorTable()
        else:
            CTable = Band.GetColorTable()
        if CTable is None:
            CTable = gdal.ColorTable()
    
        # 更新色彩映射表
        if ColorTable is not None:
            if isinstance(ColorTable, dict):
                for K, V in ColorTable.items():
                    K = ValueType(K, 'int')
                    ColorVUInt8 = tuple(np.clip([ValueType(v, 'int') for v in V ], 0, 255))
                    if len(ColorVUInt8) not in [3, 4]:
                        raise TypeError(f"The color configuration {V} must be (R, G, B) or (R, G, B, A)!")                
                    CTable.SetColorEntry(K, ColorVUInt8)
            else:
                raise TypeError("The color table must be a dictionary: {value: color(R, G, B, A)}!")
    
        Band.SetRasterColorTable(CTable)
        Band.SetRasterColorInterpretation(gdal.GCI_PaletteIndex)
        self.GDALDataSet.FlushCache()   
