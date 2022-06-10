# -*- coding: utf-8 -*-

import os, re
from osgeo import gdal, ogr, osr, gdal_array
import numpy as np
from gma.relation import key, initialize
from gma import osf, config, math
from gma.algorithm import dataio, vector
import xml.etree.ElementTree as ET

gdal.SetConfigOption('GTIFF_VIRTUAL_MEM_IO', 'IF_ENOUGH_RAM')
gdal.UseExceptions()


def _Open(InFile, Mode = 0):
    '''打开栅格'''
    DataSet = dataio.RasterOpen(InFile, Mode)
    Subsets = DataSet.RasterTran.GetSubDatasets()
    if Subsets: 
        raise TypeError('不支持对含有子数据集的多维数据的直接处理！请先将子数据集转出！')
    else:
        return DataSet

class FORProcessing:
    
    def __init__(self, Format):
        
        '''驱动和输入参数检查'''
        self.Format = str(Format)
        CFormat = config.RasterFormatInfo().TransformableFormats
        if self.Format not in CFormat:
            CreateFS = ', '.join(list(config.RasterFormatInfo().CreatableFormats))
            CopyFS = ', '.join(list(config.RasterFormatInfo().CopyableFormats))
            raise TypeError(f'不支持生成 {Format} 格式的栅格文件！\n（支持创建的格式：{CreateFS}；\n支持复制的格式：{CopyFS}）')
        self._FormatSet = config.GetRasterFormat(Format)
        self.RCOptions = key.GenRCOptions(Format) 
        self.MemoryLimit = key.SetMemoryUse()

    def _DeterminePAR(self, DataSet, **kwargs):
        '''检查输出驱动是否支持配置的数据类型、波段设置或色彩映射表！'''
        # 定位配置参数（数据类型，多波段支持）（输入驱动不支持坐标系时会创建外部坐标参数，这里不做检查）
        ################## 将核对值（未配置则以输入栅格的对应值），就将核对值与驱动支持的结果进行核对
        ###### 检查数据类型
        FSCDataType = self._FormatSet.CreationDataType
        SupportedDT = list(sum(FSCDataType.items(), ()))
        if 'DataType' in kwargs:
            SetedDT = kwargs['DataType']
        else:
            SetedDT = DataSet.DataType
            
        if SetedDT in SupportedDT:
            pass
        else:
            FSCDataTypeName = ', '.join(FSCDataType.keys())
            if isinstance(SetedDT, int):
                DTCodeValue = {v:k for k,v in key.SupportedDataType.RasterDataType.items()}
                SetedDT = DTCodeValue[SetedDT]
            raise TypeError(f'输出驱动格式 {self.Format} 仅支持 {FSCDataTypeName} 类型的数据。配置类型：{SetedDT}！')
        
        if 'COMPRESS=JPEG' in self.RCOptions:
            if SetedDT not in ['Byte', 1, 'UInt16', 2]:
                raise TypeError("JPEG 压缩仅支持 Byte, UInt16 类型的数据！")
            CTable = DataSet.GetGDALDataset().GetRasterBand(1).GetColorTable()
            if CTable is not None:
                raise TypeError("JPEG 压缩不支持色彩映射表！")
        
        ###### 检查波段
        SupportedBands = self._FormatSet.Multiband
        if 'Bands' in kwargs:
            SetedBands = kwargs['Bands']
        else:
            SetedBands = DataSet.Bands
   
        if SupportedBands == 'Yes':
            pass
        elif SupportedBands != 'No':
            if SetedBands not in SupportedBands:
                raise TypeError(f'输出驱动格式 {self.Format} 仅支持 {SupportedBands} 波段！配置波段数 {SetedBands} ！')
        else:
            if SetedBands != 1:
                raise TypeError(f'输出驱动格式 {self.Format} 仅支持单波段数据！配置波段数 {SetedBands} ！')
                
    def _OpenFs(self, InFiles, AllHavePROJ = False, Bands = None):
        '''打开并检查文件列表'''
        if isinstance(InFiles, list) is False:
            InFiles= [InFiles]           
        Projection = []    
        GDALDataSets = []
        for InFile in InFiles:
            DataSet = _Open(InFile)
            P = DataSet.Projection
            if P != '':
                Projection.append(P)
            if Bands is not None:
                Bands = len(InFiles)
            else:
                Bands = DataSet.Bands
            RAProcessing._DeterminePAR(self, DataSet, Bands = Bands)
            GDALDataSets.append(DataSet.GetGDALDataset())
            
        if AllHavePROJ == False:
            Include = [0, len(InFiles)]
            Info = '全含或全不含'
        else:
            Include = [len(InFiles)]
            Info = '全含'
            
        if len(Projection) not in Include:
            raise TypeError(f'输入栅格必须{Info}坐标系 ！')
        
        return GDALDataSets
    
class RAProcessing(FORProcessing):
    
    def __init__(self, Format):
        
        FORProcessing.__init__(self, Format)
        
    def BandSynthesis(self, InFiles, OutFile):
        '''
        波段合成。将单波段文件合成多波段文件。
        '''
        initialize.SUPCNFilePath(OutFile, self.Format)
            
        GDALDataSets = RAProcessing._OpenFs(self, InFiles, Bands = 'NUMInFiles')

        VRTXML = gdal.BuildVRT("", GDALDataSets, separate = True, bandList = [1])

        Options = gdal.TranslateOptions(format = self.Format,
                                        creationOptions = self.RCOptions,
                                        callback = gdal.TermProgress_nocb)

        gdal.Translate(OutFile, VRTXML, options = Options) 
        
    def BandDecomposition(self, InFile, OutPath, Bands = None):
        '''
        波段分解。将多波段文件拆分（或提取）为单波段文件。
        '''
        DataSet = _Open(InFile)
        initialize.SUPCNDirPath(OutPath, self.Format)
        if Bands is None:
            Bands = range(1, DataSet.Bands + 1)
        else:
            Bands = math.ToNumericArray(Bands)
            if Bands.ndim == 0:
                Bands = np.array([Bands])
                
            if np.isnan(Bands).any() == False:
                if (min(Bands) < 1) or (max(Bands) > DataSet.Bands):
                    BandLimit = '～'.join(list(set(['1', str(DataSet.Bands)])))
                    raise TypeError(f'接受的波段序号：{BandLimit}！设置值：{list(Bands)}！')
                Bands = list(set(Bands))
            else:
                raise TypeError('波段设置值必须为 int, 整数型 list 或 None！')
                

        RAProcessing._DeterminePAR(self, DataSet, Bands = 1)    

        EXT = self._FormatSet.Extension
        OutName = os.path.splitext(os.path.join(OutPath, os.path.basename(InFile)))[0]

        for b in Bands:

            OutFile = OutName + '_' + str(b) + EXT

            Options = gdal.TranslateOptions(format = self.Format,
                                            creationOptions = self.RCOptions,
                                            bandList = [b],
                                            callback = gdal.TermProgress_nocb)

            gdal.Translate(OutFile, DataSet.GetGDALDataset(), options = Options)

    def Clip(self, InFile, OutFile, CutLineFile, LayerID = 0, FeatureID = None, InNoData = None, OutNoData = None):
        '''
        按矢量裁剪栅格。
        '''
        initialize.SUPCNFilePath(OutFile, self.Format)
        initialize.CheckGEOPAR(CutLineFile = CutLineFile, InNoData = InNoData,
                               OutNoData = OutNoData, LayerID = LayerID)
        
        DataSet = _Open(InFile)
        RAProcessing._DeterminePAR(self, DataSet)
            
        if DataSet.Projection == '':
            raise RuntimeError('输入栅格数据不含坐标系或坐标系异常！')
            
        VDataSet = dataio.VectorOpen(CutLineFile)
        # 图层配置
        Layers = VDataSet.LayerCount
        if LayerID not in range(Layers):
            raise RuntimeError(f'输入矢量的最大图层 ID 为 {Layers - 1}，设置值：{LayerID}！')
            
        VLayer = VDataSet.GetLayer(LayerID)
        if VLayer.Projection == '':
            raise RuntimeError('输入矢量数据不含坐标系或坐标系异常！')
            
        LayerName = VLayer.Layer.GetName()
        
        # 要素配置
        if FeatureID is None:
            FID = None
        elif isinstance(FeatureID, list):
            Feature = VLayer.FeatureCount
            SetFID = math.ToNumericArray(FeatureID)
            if SetFID.ndim == 0:
                SetFID = [SetFID]
            FID = [f"'{int(i)}'" for i in SetFID if i in range(Feature)]
            if FID == []:
                raise RuntimeError(f'要素 ID 设置 {FeatureID} 不在可接受的范围 (0 - {Feature - 1}) 内！')
            FID = f"FID in ({','.join(FID)})"
            
        else:
            raise RuntimeError('要素 ID 必须为 None 或 列表！')
        
        Options = gdal.WarpOptions(format = self.Format,
                                   cutlineDSName = CutLineFile,
                                   srcNodata = InNoData,
                                   dstNodata = OutNoData,
                                   warpMemoryLimit = self.MemoryLimit,
                                   creationOptions = self.RCOptions,
                                   cutlineLayer = LayerName,
                                   cropToCutline = True,
                                   cutlineWhere = FID,
                                   callback = gdal.TermProgress_nocb)


        gdal.Warp(OutFile, DataSet.GetGDALDataset(), options = Options)
            
    def ToOtherFormat(self, InFile, OutFile):
        '''
        格式转换。将一个栅格数据集转换为其他格式。
        '''
        initialize.SUPCNFilePath(OutFile, self.Format)
        DataSet = _Open(InFile)
        
        RAProcessing._DeterminePAR(self, DataSet)

        Options = gdal.TranslateOptions(format = self.Format,
                                        creationOptions = self.RCOptions,
                                        callback = gdal.TermProgress_nocb)

        gdal.Translate(OutFile, DataSet.GetGDALDataset(), options = Options)
        
    def Mosaic(self, InFiles, OutFile, InNoData = None, OutNoData = None):
        '''
        【栅格镶嵌】。将多个栅格数据集合并到一个新的栅格数据集中。
        '''
        initialize.SUPCNFilePath(OutFile, self.Format)
        initialize.CheckGEOPAR(InNoData = InNoData, OutNoData = OutNoData)
        
        GDALDataSets = RAProcessing._OpenFs(self, InFiles)
        if len({GDS.RasterCount for GDS in GDALDataSets}) != 1:
            raise RuntimeError('所有输入栅格必须含有相同的波段数！')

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
                                   callback = gdal.TermProgress_nocb)

        gdal.Warp(OutFile, GDALDataSets, options = Options)
        
    def Resample(self, InFile, OutFile, Resolution, Method = 2, InNoData = None, OutNoData = None):
        '''
        【重采样】。更改栅格数据的空间分辨率。
        '''
        initialize.SUPCNFilePath(OutFile, self.Format)
        initialize.CheckGEOPAR(Resolution = Resolution, ResampleMethod = Method, 
                               InNoData = InNoData, OutNoData = OutNoData)
        
        DataSet = _Open(InFile)
        RAProcessing._DeterminePAR(self, DataSet)
        
        if InNoData is None:
            InNoData = DataSet.NoData

        if OutNoData is None:
            OutNoData = InNoData

        VRTXML = gdal.BuildVRT("", DataSet.GetGDALDataset(), 
                               xRes = Resolution, yRes = Resolution, 
                               srcNodata = InNoData,
                               VRTNodata = OutNoData,
                               resampleAlg = Method)

        gdal.GetDriverByName(self.Format).CreateCopy(OutFile, VRTXML, False,
                                                     self.RCOptions,
                                                     callback = gdal.TermProgress_nocb)
        
    def Reproject(self, InFile, OutFile, OutProjection, InNoData = None, OutNoData = None):
        '''
        【重投影】。将空间数据从一种坐标系投影到另一种坐标系。
        '''
        initialize.SUPCNFilePath(OutFile, self.Format)
        initialize.CheckGEOPAR(Projection = OutProjection, InNoData = InNoData, OutNoData = OutNoData)
        
        DataSet = _Open(InFile)
        RAProcessing._DeterminePAR(self, DataSet)
        
        if InNoData is None:
            InNoData = DataSet.NoData

        if OutNoData is None:
            OutNoData = InNoData
            
        if DataSet.Projection == '':
            TFO = ['SRC_METHOD=NO_GEOTRANSFORM']
        else:
            TFO = []

        Options = gdal.WarpOptions(format = self.Format,
                                   dstSRS = OutProjection,
                                   srcNodata = InNoData,
                                   dstNodata = OutNoData,
                                   transformerOptions = TFO,
                                   creationOptions = self.RCOptions,
                                   warpMemoryLimit = self.MemoryLimit,
                                   callback = gdal.TermProgress_nocb)

        gdal.Warp(OutFile, DataSet.GetGDALDataset(), options = Options)
        
    def Deformation(self, InFiles, OutFile, CutLineFile = None, ResampleMethod = 0, Resolution = None,
                    OutProjection = None, InNoData = None, OutNoData = None):
    
        '''
        【流程化处理】。完成镶嵌-裁剪-重采样-重投影-格式转换等其中一个或多个功能。
        '''
        initialize.SUPCNFilePath(OutFile, self.Format)
        initialize.CheckGEOPAR(Resolution = Resolution, ResampleMethod = ResampleMethod,
                               Projection = OutProjection, InNoData = InNoData, OutNoData = OutNoData)
               
        GDALDataSets = RAProcessing._OpenFs(self, InFiles, AllHavePROJ = True)
        if len({GDS.RasterCount for GDS in GDALDataSets}) != 1:
            raise RuntimeError('所有输入栅格必须含有相同的波段数！')
    
        if CutLineFile is not None:
                    
            VDataSet = dataio.VectorOpen(CutLineFile)        
            for i in range(VDataSet.LayerCount):
                VLayer = VDataSet.GetLayer(i)
                if VLayer.Projection == '':
                    raise RuntimeError('输入矢量数据不含坐标系或坐标系异常！')        
            
    
        Options = gdal.WarpOptions(format = self.Format,
                                   cutlineDSName = CutLineFile,
                                   cropToCutline = True,
                                   srcNodata = InNoData,
                                   dstNodata = OutNoData,
                                   dstSRS = OutProjection,
                                   xRes = Resolution,
                                   yRes = Resolution,
                                   resampleAlg = ResampleMethod,
                                   creationOptions = self.RCOptions,
                                   warpMemoryLimit = self.MemoryLimit,
                                   callback = gdal.TermProgress_nocb)
    
        gdal.Warp(OutFile, GDALDataSets, options = Options)
        
    def OrthophotoCorrection(self, InFile, OutFile, DEM = None, Resample = 0):
        '''
        【正射校正】。根据有理多项式系数（RPC）对影像进行正射校正。
        '''
        initialize.SUPCNFilePath(OutFile, self.Format)
        initialize.CheckGEOPAR(ResampleMethod = Resample)
        
        if DEM is None:
            TFO = ''
        elif isinstance(DEM, str):
            _Open(DEM)
            TFO = [r'RPC_DEM=%s' % DEM]
        else:
            DEM = math.ToNumericArray(DEM)
            if DEM.ndim == 0 and np.isnan(DEM).any() == False:
                TFO = ['RPC_HEIGHT=%s' % DEM]
            else:
                raise TypeError('DEM 必须为 None, 数字或一个栅格文件的路径。')
                
        DataSet = _Open(InFile)
        RAProcessing._DeterminePAR(self, DataSet)
        Info = str(DataSet.Info).lower()
        if 'rpc ' in Info or "'rpc'" in Info:
            pass
        else:
            raise ValueError("未找到输入栅格的 RPC（有理多项式系数）元数据！输入栅格必须有内部 RPC 或同路径下描述 RPC 的外部 .rpb 或 _RPC.txt 文件。") 

        Options = gdal.WarpOptions(format = self.Format,
                                   rpc = True,
                                   transformerOptions = TFO,
                                   resampleAlg = Resample,
                                   creationOptions = self.RCOptions,
                                   warpMemoryLimit = self.MemoryLimit,
                                   callback = gdal.TermProgress_nocb)

        gdal.Warp(OutFile, DataSet.GetGDALDataset(), options = Options)
        
        
    def ChangeDataType(self, InFile, OutFile, DataType):
        '''
        【数据类型转换】。转换栅格数据的数据类型。
        '''
        initialize.SUPCNFilePath(OutFile, self.Format)
        DataSet = _Open(InFile)
        DataType = initialize.INITDataType(DataType)
        RAProcessing._DeterminePAR(self, DataSet, DataType = DataType)
        
        GDALDataSet = DataSet.GetGDALDataset()

        Options = gdal.TranslateOptions(format = self.Format,
                                        creationOptions = self.RCOptions,
                                        outputType = DataType,
                                        callback = gdal.TermProgress_nocb)

        gdal.Translate(OutFile, GDALDataSet, options = Options)        


    def WriteRaster(self, OutFile, DataArray, Projection = None, Transform = None, DataType = None, NoData = None):
        '''
        【写出栅格】。将数组保存为栅格文件。
        '''
        CFormat = config.RasterFormatInfo().CreatableFormats
        if self.Format not in CFormat:
            if 'VRT' in CFormat:
                CFormat.remove('VRT')
            CFormatS = ', '.join(list(CFormat))
            raise ValueError(f'不支持将数组写出为 {self.Format} 格式！（支持写出的格式：{CFormatS}）')
        
        initialize.CheckGEOPAR(Projection = Projection, OutNoData = NoData)
        initialize.SUPCNFilePath(OutFile, self.Format)
        
        # 初始化数据
        if isinstance(DataArray, np.ndarray) is False:
            raise TypeError('写出数据必须为数组！')       
        
        if Transform is None:
            pass
        else:
            Transform = math.ToNumericArray(Transform)
            if Transform.ndim == 1 and np.isnan(Transform).any() == False:
                if len(Transform) == 6:
                    Transform = tuple(Transform)
                else:
                    raise TypeError('仿射变换必须为 6 数据元组！')
            else:
                raise TypeError('仿射变换必须为 6 数据元组！')


        if DataType is not None:
            DataType = initialize.INITDataType(DataType)
        else:
            DataArrayType = DataArray.dtype.name

            if DataArrayType == 'int8':
                DataType = 1
            elif DataArrayType == 'uint16':
                DataType = 2
            elif DataArrayType == 'int16':
                DataType = 3
            elif DataArrayType == 'uint32':
                DataType = 4
            elif DataArrayType == 'int32':
                DataType = 5
            elif DataArrayType == 'float32':
                DataType = 6
            elif DataArrayType == 'float64':
                DataType = 7
            elif 'complex' in DataArrayType:
                DataType = 11
            elif 'uint' in DataArrayType:
                DataType = 4
            elif 'int' in DataArrayType:
                DataType = 5
            else:
                raise TypeError(f'不支持 {DataArrayType} 类型数据的写出！')
                
        # 初始化数据类型
        FSCDataType = self._FormatSet.CreationDataType
        if DataType not in FSCDataType.values():
            DTCodeValue = {v:k for k,v in key.SupportedDataType.RasterDataType.items()}
            SDT = ', '.join(list(FSCDataType.keys()))
            raise TypeError(f'输出驱动格式 {self.Format} 仅支持 {SDT} 类型的数据。配置类型：{DTCodeValue[DataType]}！')
        
        # 初始化多波段
        DataArray = DataArray.squeeze()
        Shape = DataArray.shape
        if len(Shape) == 3:
            zsize = Shape[0]
        elif len(Shape) == 2:
            zsize = 1
        else:
            raise TypeError(f'写出数组必须为 2 维或 3 维！输入维度：{DataArray.ndim}')
        xsize = Shape[-1]
        ysize = Shape[-2]
        
        Bands = config.GetRasterFormat(self.Format).Multiband
        if Bands == 'Yes':
            pass 
        else:
            if Bands == 'No':
                Bands = [1]
            if zsize not in Bands:
                raise TypeError(f'输出驱动格式 {self.Format} 仅支持 {Bands} 波段！配置波段数： {zsize} ！')
        

        DataFormat = gdal.GetDriverByName(self.Format)

        Dataset = DataFormat.Create(OutFile, xsize, ysize, zsize, DataType, self.RCOptions)

        if Transform is not None:
            Dataset.SetGeoTransform(Transform)

        if Projection is not None:
            Dataset.SetProjection(Projection)

        for i in range(zsize):

            if NoData is not None:
                Dataset.GetRasterBand(i + 1).SetNoDataValue(NoData)

            if zsize == 1:
                Dataset.GetRasterBand(i + 1).WriteArray(DataArray)
            else:
                Dataset.GetRasterBand(i + 1).WriteArray(DataArray[i])

            Dataset.GetRasterBand(i + 1).ComputeStatistics(False)

        del Dataset
        
    def SplitImage(self, InFile, OutPath, Size = 256, Lap = 0, FillValue = None):
        '''
        【影像切片】。将一幅影像切分为特定行列数的小影像（切片）。
        '''
        initialize.SUPCNDirPath(OutPath)
        # 检查参数
        if isinstance(Size, int):
            if Size <= 0:
                raise TypeError(f'切片大小设置不正确！必须为正整数！设置值：{Size}')
        else:
            raise TypeError(f'切片大小设置不正确！必须为正整数！设置值：{Size}')
    
        if isinstance(Lap, int):
            if Lap < 0:
                raise TypeError(f'重叠度必须为自然数！设置值：{Lap}')
        else:
            raise TypeError(f'重叠度必须为自然数！设置值：{Lap}')
    
        if Lap >= Size:
            raise TypeError(f'重叠度 {Lap} 必须小于切片大小 {Size}！' )
    
        DataSet = _Open(InFile)
        RAProcessing._DeterminePAR(self, DataSet)
        
        # 获取栅格驱动和扩展名
        EXT = self._FormatSet.Extension
        
        # 记录输出基准文件名
        OutName = os.path.join(OutPath, os.path.basename(InFile))[:-len(EXT)]
    
        if self.Format in ['netCDF']:
            if initialize.ChineseStr(OutName) == True:
                raise TypeError(f'驱动格式 {self.Format} 输出路径不支持中文！输出路径：{OutName}_xx{EXT}' )
        
        # 获取无效值
        NoData = DataSet.NoData
    
        # 边缘数据处理方式
        FM = FillValue
        if FillValue == 'AUTO':
            FM = NoData
        elif isinstance(FillValue, int):
            FM = FillValue
        elif FillValue != None:
            raise TypeError(f'FillValue 值设置不正确！必须为 None、"Auto" 或者 float！设置值：{FillValue}')
    
        # 总行列数
        Columns, Rows = DataSet.Columns, DataSet.Rows
    
        # 切片间隔
        Step = Size - Lap
       
        # 生成所有切片的[输出文件名，切片范围 [左, 上, 宽度, 高度]]
        SplitWINs = []
        for LeftX in range(0, Columns, Step):
    
            for TopY in range(0, Rows, Step):
    
                OutFile = f'{OutName}_{LeftX}_{TopY}{EXT}'
                
                if FillValue != None:
                    SplitWIN = [LeftX, TopY, Size, Size]
                else:
                    if LeftX + Size > Columns:
                        XSize =  Columns - LeftX
                    else:
                        XSize = Size
    
                    if TopY + Size > Rows:
                        YSize = Rows - TopY
                    else:
                        YSize = Size
    
                    SplitWIN = [LeftX, TopY, XSize, YSize]
    
                SplitWINs.append([OutFile, SplitWIN])
    
        # 定义一个切片函数
        def SP(PAT):
            gdal.Translate(PAT[0], InFile, srcWin = PAT[1],
                           noData = FM,
                           format = self.Format,
                           creationOptions = self.RCOptions)
    
        # 多线程切片
        osf.MultiThreading(SP, SplitWINs, THNumber = 'ALL_CPUS')     

def MultiSDSToTif(InFile, OutPath, Variable = None, Dimension = None, Projection = None):
    '''
    【多维数据转 GTiff】。将含有子数据集的多维数据提取为 GTiff。
    '''
    initialize.SUPCNDirPath(OutPath)
    initialize.CheckGEOPAR(Variable = Variable, Dimension = Dimension, Projection = Projection)
    
    def _SubDataSetToTif(SubDataset, Dimension):
        
        if Dimension is not None:
            if isinstance(Dimension, list) is False:
                Dimension = [Dimension]
            Bands = set([dim for dim in Dimension if dim >= 1 and dim <= SubDataset.RasterCount])
            if Bands == set():
                raise TypeError(f'配置的维度 {Dimension} 均超过了输入多维数据的最大维度 {SubDataset.RasterCount}！')
        else:
            Bands = range(1, SubDataset.RasterCount + 1)
            
        for b in Bands:

            TranDataset = SubDataset.GetRasterBand(b)
            Metadata = TranDataset.GetMetadata()

            BaseName =  os.path.basename(InFile)
            FileNameWithoutE = BaseName[:len(BaseName.split('.')[-1])]
            VAL = [' '.join(V.split()[:3]) for V in Metadata.values()]
            OutName = FileNameWithoutE + '_' + '_'.join(VAL) + '.tif'
            OutName = re.sub(r"[\/\:\*\?\"\<\>\|\+]", "_", OutName).replace('/', '-per-')
            OutFile = os.path.join(OutPath, OutName)


            RCOptions = key.GenRCOptions('GTiff')

            Options = gdal.TranslateOptions(format = 'GTiff',
                                            creationOptions = RCOptions,
                                            bandList = [b],
                                            outputSRS = Projection,
                                            callback = gdal.TermProgress_nocb)

            gdal.Translate(OutFile, SubDataset, options = Options)

    Dataset = dataio.RasterOpen(InFile)
    
    if Projection is None:
        Projection = Dataset.Projection
        if Projection == '':
            raise ValueError('无法读取输入科学数据集的坐标系！请为输入科学数据集定义坐标系！')
    else:
        Projection = osr.GetUserInputAsWKT(Projection)    

    SDSDataset = Dataset.RasterTran

    Subsets = SDSDataset.GetSubDatasets()

    if Subsets:
        for Subset in Subsets:
            Var = Subset[0].split(':')[-1]
            if Variable is not None:
                if isinstance(Variable, list) is False:
                    Variable = [Variable]
                if Var in Variable:
                    SubDataset = gdal.Open(Subset[0])
                    _SubDataSetToTif(SubDataset, Dimension)
            else:
                SubDataset = gdal.Open(Subset[0])
                _SubDataSetToTif(SubDataset, Dimension)

    else:
          _SubDataSetToTif(SDSDataset, Dimension)   

def ToVector(InFile, OutVector, FieldName = 'Value', TranBand = 1, OutFormat = 'ESRI Shapefile'):
    '''
    【栅格转矢量】。将栅格数据转换为矢量数据。
    '''
    vector.FORProcessing(OutFormat)
    initialize.SUPCNFilePath(OutVector, OutFormat)
    initialize.CheckGEOPAR(Variable = FieldName, Bands = TranBand, VectorFormat = OutFormat)
    
    InDataSet = _Open(InFile).GetGDALDataset()
    TranData = InDataSet.GetRasterBand(TranBand)
    NoData = TranData.GetNoDataValue()
    
    # 创建掩膜。
    if NoData is None:
        Mask = None
    else:
        MaskArray = np.ones((InDataSet.RasterYSize, InDataSet.RasterXSize), np.uint8)
        MaskArray[np.where(TranData.ReadAsArray() == NoData)] = 0

        MaskDataSet = gdal_array.OpenArray(MaskArray, prototype_ds = InDataSet)
        Mask = MaskDataSet.GetRasterBand(1)

    Projection = InDataSet.GetProjection()
    Proj = osr.SpatialReference()
    Proj.ImportFromWkt(Projection)

    oDS = ogr.GetDriverByName(OutFormat).CreateDataSource(OutVector)
    oLayer = oDS.CreateLayer(os.path.splitext(OutVector)[0], srs = Proj,
                             geom_type = ogr.wkbUnknown)

    oFieldID = ogr.FieldDefn(FieldName, ogr.wkbUnknown)
    oLayer.CreateField(oFieldID)

    LCOptions = key.GenVLCOptions(OutFormat)
    gdal.FPolygonize(TranData, Mask, oLayer, 0, callback = gdal.TermProgress_nocb, options = LCOptions)
    oDS.SyncToDisk()

def GenerateOVR(InFile, Force = False, MINSize = 10, Compress = 'DEFLATE', Resample = 'NEAREST', BlockSize = 128):
    '''
    【构建栅格金字塔】。为 GTiff 文件构造 .ovr 栅格金字塔，或为其他类型的栅格数据强制构造 .ovr 金字塔 。
    '''
 
    initialize.CheckGEOPAR(Force = Force, FileSize = MINSize, BlockSize = BlockSize)
    DataSet = _Open(InFile)
    Driver = DataSet.Driver
    DataType = DataSet.DataType
    
    SUPResample = ['AVERAGE','AVERAGE_MAGPHASE','RMS','BILINEAR','CUBIC','CUBICSPLINE','GAUSS','LANCZOS','MODE','NEAREST','NONE']
    if Resample not in SUPResample:
        raise TypeError(f"不支持的重采样方法 {Resample}。请从 {', '.join(SUPResample)} 中筛选！")
      
    try:
        GDALDataSet = DataSet.GetGDALDataset()
    except:
        return
    if Driver == 'GTiff' or Force == True:
        OVRFile = InFile + '.ovr'
        
        if os.path.exists(OVRFile):
            os.remove(OVRFile)

        if GDALDataSet.RasterCount > 4:
            return

        if os.path.getsize(InFile) / 1024 ** 2 < MINSize:
            return
        
        if DataType in [6, 7, 10, 11]:
            PREDICTOR = '3'
        else:
            PREDICTOR = '2'
        
        ## 压缩检查
        CompressMode = config.GetRasterFormat('GTiff').CompressMode
        if Compress not in CompressMode:
            raise TypeError(f"不支持的压缩模式 {Compress}。请从 {', '.join(CompressMode)} 中筛选！")
        if Compress == 'JPEG' and DataType not in [1,2]:
            raise TypeError("JPEG 压缩仅支持 Byte, UInt16 类型的数据！")
  
        gdal.SetConfigOption('COMPRESS_OVERVIEW', Compress)
        gdal.SetConfigOption('TIFF_USE_OVR', 'True')
        gdal.SetConfigOption('PREDICTOR_OVERVIEW', PREDICTOR)

        Rows = GDALDataSet.RasterYSize
        Columns = GDALDataSet.RasterXSize

        MIN = min(Rows, Columns)
        MAX = max(Rows, Columns)

        Level = int(np.log2(MIN / BlockSize)  + (MAX // MIN) // 5)

        OverviewList = [int(2 ** i) for i in range(1, Level + 1)]

        GDALDataSet.BuildOverviews(resampling = Resample,
                                   overviewlist = OverviewList,
                                   callback = gdal.TermProgress_nocb)
        
        
def AddColorTable(InFile, TemplateFile = None, ColorTable = None):
    '''
    【添加色彩映射表】。为栅格数据添加色彩映射。
    '''
    # 原始数据集
    DataSet = _Open(InFile, gdal.GA_Update)
    DataType = DataSet.DataType
    
    Drive = DataSet.Driver
    FormatSet = config.GetRasterFormat(Drive)
    SUPCTDataType = FormatSet.ColorTableDataType
    
    if SUPCTDataType == {}:
        raise TypeError(f"输入文件驱动 {Drive} 不支持色彩映射表！")
    elif DataType not in SUPCTDataType.values():
        DTCodeValue = {v:k for k,v in key.SupportedDataType.RasterDataType.items()}
        SetedDT = DTCodeValue[DataType]
        raise TypeError(f"输入文件驱动 {Drive} 仅 {', '.join(SUPCTDataType.keys())} 类型的数据支持色彩映射表。配置类型：{SetedDT}！")
    
    GDALDataset = DataSet.GetGDALDataset()
    Band = GDALDataset.GetRasterBand(1)

    # 读取模板数据的色彩映射表
    if TemplateFile is not None:
        TemplateDataSet = _Open(TemplateFile).GetGDALDataset()
        CTable = TemplateDataSet.GetRasterBand(1).GetColorTable()

        if CTable is None:
            raise TypeError(f"模板文件 {TemplateFile} 的色彩映射表不存在！")
    else:
        CTable = Band.GetColorTable()
        if CTable is None:
            CTable = gdal.ColorTable()

    # 更新色彩映射表
    if ColorTable is not None:

        if isinstance(ColorTable, dict):
            for K, V in ColorTable.items(): 
                
                if isinstance(K, int) is False:
                    raise TypeError(f"映射值 {K} 必须为整数!")
                elif (-999999999 <= K <= 999999999) is False:
                    raise TypeError(f"映射值 {K} 必须在 -999999999～999999999 之间!")

                ColorVUInt8 = sum(map(lambda x:False if isinstance(x, int) is False else True if (0 <= x <= 255) else False, V))
                if ColorVUInt8 != len(V):
                    raise TypeError(f"色彩配置 {V} 必须均为整数且在 0～255 之间!")
                    
                if len(V) not in [3,4]:
                    raise TypeError(f"色彩配置 {V} 长度必须为 3 (R, G, B) 或 4 (R, G, B, A)！")
                                
                CTable.SetColorEntry(K, V)
        else:
            raise TypeError("色彩映射表必须为字典{值：色彩(R, G, B, A)}!")

    Band.SetRasterColorTable(CTable)
    Band.SetRasterColorInterpretation(gdal.GCI_PaletteIndex)
    GDALDataset.FlushCache()         
        
class Fusion:
    '''
    【影像融合】。
    '''

    def __init__(self, InPanchromatic, InMultispectral, OutFile, OutFormat = 'GTiff'):
        # 检查路径和格式
        initialize.SUPCNFilePath(OutFile, OutFormat)
        self.Format = OutFormat
        # 检查输入文件
        InPanchromaticSet = _Open(InPanchromatic)
        MultiSet = _Open(InMultispectral)
        if InPanchromaticSet.Projection == '' or MultiSet.Projection == '':
            raise TypeError('输出多光谱和全色影像必须具有坐标系/投影！')
        
        # 写出驱动检查
        FormatSet = FORProcessing(OutFormat)    
        FormatSet._DeterminePAR(MultiSet)
        self.RCOptions = FormatSet.RCOptions
        self.GDALMultiDs = MultiSet.GetGDALDataset()
  
        self.InPanchromatic = InPanchromatic

        self.OutFile = OutFile

    def Pansharpen(self, ResampleMethod = None, SpatAdjust = None, Bands = None,
                   NumThreads = None, BitDepth = None, InNoData = None):
        '''
        【Pansharp】融合。
        '''
        initialize.CheckGEOPAR(ResampleMethod = ResampleMethod, Bands = Bands, NumThreads = NumThreads, 
                               InNoData = InNoData)        
       
        AllBandsNumbers = self.GDALMultiDs.RasterCount
        if Bands is not None:
            IBands = list(set(Bands) - set(range(1, AllBandsNumbers + 1)))
            if IBands != []:
                raise TypeError(f'多光谱数据设置的波段值 {IBands} 超过了输入多光谱数据的最大值 {AllBandsNumbers}！')
        else:
            Bands = list(range(1, AllBandsNumbers + 1))

       
        PanRelative = '0'
        
        # 根节点
        Root = ET.Element('VRTDataset')
        Root.set('subClass',"VRTPansharpenedDataset")

        ## 参数节点
        PANOptions = ET.SubElement(Root, "PansharpeningOptions")

        ### 算法
        Algorithm = ET.SubElement(PANOptions, "AlgorithmOptions")
        Weights = ET.SubElement(Algorithm, "Weights")
        Weights.text = ','.join([str(1 / len(Bands)) for b in Bands])
        
        ### 重采样
        REM = ET.SubElement(PANOptions, "Resampling")
        if ResampleMethod is not None:
            REM.text = ResampleMethod     
            
        ### 多线程
        NumT = ET.SubElement(PANOptions, "NumThreads")
        if NumThreads is not None:
            NumT.text = str(NumThreads)            
            
        ### 位深
        BitD = ET.SubElement(PANOptions, "BitDepth")
        if BitDepth in range(1, 32):
            BitD.text = str(BitDepth)
            
        ### 无效值
        ND = ET.SubElement(PANOptions, "NoData")
        if InNoData is not None:
            ND.text = str(InNoData)            
        
        ### 空间坐标系调整
        SEA = ET.SubElement(PANOptions, "SpatialExtentAdjustment")
        if SpatAdjust is not None:
            SEA.text = str(SpatAdjust)   
            
        ### 全色影像
        PanB = ET.SubElement(PANOptions, "PanchroBand")
        #### 资源点
        PBSourceF = ET.SubElement(PanB, "SourceFilename")
        PBSourceF.set('relativeToVRT', PanRelative)
        PBSourceF.text = self.InPanchromatic

        PBSourceB = ET.SubElement(PanB, "SourceBand")
        PBSourceB.text = '1'   
        
        ### 多光谱影像
        for i in range(len(Bands)):
            SpeB = ET.SubElement(PANOptions, "SpectralBand")
            SpeB.set('dstBand',str(i + 1))

            SNSourceF = ET.SubElement(SpeB, "SourceFilename")
            SNSourceF.set('relativeToVRT', PanRelative)
            SNSourceF.text = self.GDALMultiDs.GetDescription()

            SNSourceB = ET.SubElement(SpeB, "SourceBand")
            SNSourceB.text = str(Bands[i])

        VRTXml = str(ET.tostring(Root), encoding = 'UTF-8')
     
        Options = gdal.TranslateOptions(format = self.Format,
                                        creationOptions = self.RCOptions,
                                        callback = gdal.TermProgress_nocb)

        gdal.Translate(self.OutFile, VRTXml, options = Options)


        