# -*- coding: utf-8 -*-

import os, re
from osgeo import gdal, ogr, osr, gdal_array
import numpy as np
from gma.relation import key, initialize
from gma import osf, config
from gma.algorithm import dataio 

Open = dataio.RasterOpen

gdal.SetConfigOption('GTIFF_VIRTUAL_MEM_IO', 'IF_ENOUGH_RAM')
gdal.UseExceptions()

class RAProcessing:
    
    def __init__(self, Format):
        
        '''驱动和输入参数检查'''
        self._FormatSet = config.GetRasterFormat(Format)
        Details = self._FormatSet.Details
        # 检查参数是否满足配置需求
        if Details['Creation'] == 'No' and Details['Copy'] == 'No':
            raise TypeError(f'驱动格式 {Format} 不支持创建！')
        self.RCOptions = key.GenRCOptions(Format)
        self.Format = Format
        self.MemoryLimit = key.SetMemoryUse()

    def _DeterminePAR(self, DataSet, **kwargs):
        '''检查输出驱动是否支持配置的数据类型、波段设置或色彩映射表！'''
        # 定位配置参数（坐标系，数据类型，色彩映射表，多波段支持）
        ################## 将核对值（未配置则以输入栅格的对应值），就将核对值与驱动支持的结果进行核对
        ###### 检查数据类型
        SupportedDT = list(sum(self._FormatSet.CreationDataType.items(), ()))
        if 'DataType' in kwargs:
            SetedDT = kwargs['DataType']
        else:
            SetedDT = DataSet.DataType
            
        if SetedDT in SupportedDT:
            pass
        else:
            raise TypeError(f'输出驱动格式 {self.Format} 不支持 {SetedDT} 数据类型！')
        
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
                
        ###### 色彩映射表（可配置的检查）
        if 'ColorTable' in kwargs:
            SupportedCDT = list(sum(self._FormatSet.ColorTableDataType.items(), ()))
            SetedCDT = SetedDT
            if SetedCDT not in SupportedCDT:
                raise TypeError(f'输出驱动格式 {self.Format} 配置的数据类型 {SetedDT} 不支持色彩映射表 ！')
        
    def BandSynthesis(self, InFiles, OutFile):
        '''
        波段合成。将单波段文件合成多波段文件。
        '''
        initialize.Check.OutFile(OutFile)
        if isinstance(InFiles, list) is False:
            InFiles= [InFiles]
            
        GDALDataSets = []    
        for InFile in InFiles:
            DataSet = dataio.RasterOpen(InFile)
            RAProcessing._DeterminePAR(self, DataSet, Bands = len(InFiles))
            GDALDataSets.append(DataSet.GetGDALDataset())       

        VRTXML = gdal.BuildVRT("", GDALDataSets, separate = True, bandList = [1])

        Options = gdal.TranslateOptions(format = self.Format,
                                        creationOptions = self.RCOptions,
                                        callback = gdal.TermProgress_nocb)

        gdal.Translate(OutFile, VRTXML, options = Options) 
        
    def BandDecomposition(self, InFile, OutPath, Bands = None):
        '''
        波段分解。将多波段文件拆分（或提取）为单波段文件。
        '''
        DataSet = dataio.RasterOpen(InFile)
        initialize.Check.OutDirPath(OutPath)
        if Bands is None:
            Bands = range(1, DataSet.Bands + 1)
        elif isinstance(Bands, int):
            Bands = [Bands]
        elif isinstance(Bands, list) is False:
            raise TypeError('Bands 类型必须为 int, 整数型 list 或 None！')
        else:
            try:
                Bands = [int(B) for B in Bands]
            except:
                raise TypeError('Bands 类型必须为 int, 整数型 list 或 None！')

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

    def Clip(self, InFile, OutFile, CutLineFile, InNoData = None, OutNoData = None, MaskBoundary = True):
        '''
        按矢量裁剪栅格。
        '''
        initialize.CheckGEOPAR(InFiles = InFile, OutFile = OutFile, CutLineFile = CutLineFile,
                               InNoData = InNoData, OutNoData = OutNoData, MaskBoundary = MaskBoundary)
        
        DataSet = dataio.Open(InFile)
        RAProcessing._DeterminePAR(self, DataSet)

        if DataSet.Projection == '':
            raise RuntimeError('输入栅格数据不含坐标系或坐标系异常！')
            
        VDataSet = dataio.VectorOpen(CutLineFile)

        for i in range(VDataSet.LayerCount):
            VLayer = VDataSet.GetLayer(i)
            if VLayer.Projection == '':
                raise RuntimeError('输入矢量数据不含坐标系或坐标系异常！')

        Options = gdal.WarpOptions(format = self.Format,
                                   cutlineDSName = CutLineFile,
                                   srcNodata = InNoData,
                                   dstNodata = OutNoData,
                                   cropToCutline = MaskBoundary,
                                   warpMemoryLimit = self.MemoryLimit,
                                   creationOptions = self.RCOptions,
                                   callback = gdal.TermProgress_nocb)

        gdal.Warp(OutFile, DataSet.GetGDALDataset(), options = Options)
            

def ToOtherFormat(InFile, OutFile, OutFormat = 'GTiff'):
    '''
    简介
    ----------
    将一个栅格数据集转换为其他格式。

    参数
    ----------
    InFile: str。输入栅格路径。

    OutFile: str。输出栅格路径。

    **可选参数
    ----------
    OutFarmat = str。输出数据驱动。默认为'GTiff'。

        其他支持的格式: VRT, COG, NITF, HFA, ELAS, AAIGrid, DTED, PNG, JPEG, MEM, GIF,
            FITS, XPM, BMP, PCIDSK, PCRaster, ILWIS, SGI, SRTMHGT, Leveller, Terragen, GMT,
            netCDF, HDF4Image, ISIS3, ISIS2, PDS4, VICAR, ERS, JP2OpenJPEG, FIT, GRIB,
            RMF, WMS, RST, INGR, GSAG, GSBG, GS7BG, R, KMLSUPEROVERLAY, WEBP, PDF,
            Rasterlite, MBTiles, CALS, WMTS, MRF, PNM, PAux, MFF, MFF2, BT, LAN, IDA,
            LCP, GTX, NTv2, CTable2, KRO, ROI_PAC, RRASTER, BYN, ARG, USGSDEM, BAG, NWT_GRD,
            ADRG, BLX, PostGISRaster, SAGA, XYZ, HF2, ZMap, SIGDEM, EXR, DB2ODBC,
            GPKG, NGW, ENVI, EHdr, ISCE。

        注意：目前，除部分自带压缩的驱动，仅对 GTiff, HFA, netCDF 进行了完整的压缩支持。
        多维数据（netCDF, HDF4Image等）转出请使用 MultiSDSToTif。

    '''
    GDALDataSet = Open(InFile).GetGDALDataset()
    
    RCOptions = key.GenRCOptions(OutFormat)

    Options = gdal.TranslateOptions(format = OutFormat,
                                    creationOptions = RCOptions,
                                    callback = gdal.TermProgress_nocb)

    gdal.Translate(OutFile, GDALDataSet, options = Options)

    GenerateOVR(OutFile)

def Mosaic(InFiles, OutFile, InNoData = None, OutNoData = None, OutFormat = 'GTiff'):
    '''
    简介
    ----------
    影像【镶嵌】。

    参数
    ----------
    InFiles: list。镶嵌影像路径集合。

    OutFile: str。输出文件路径。

    **可选参数
    ----------
    InNoData = float 或 list。输入栅格的无效值。默认自动搜索每个输入栅格的无效值（None）。

    OutNoData = float。输出栅格的无效值。默认根据输入栅格自动设置（None）。

    OutFarmat = str。输出数据格式。默认为'GTiff'。其他格式详见 ToOtherFormat 函数。

    '''
    if isinstance(InFiles, list) is False:
        InFiles= [InFiles]
    GDALDataSets = [Open(InFile).GetGDALDataset() for InFile in InFiles]
       
    if InNoData is None:
        WO = ['UNIFIED_SRC_NODATA=NO']
    else:
        WO = []

    RCOptions = key.GenRCOptions(OutFormat)
    MemoryLimit = key.SetMemoryUse()

    Options = gdal.WarpOptions(format = OutFormat,
                               srcNodata = InNoData,
                               dstNodata = OutNoData,
                               creationOptions = RCOptions,
                               warpOptions = WO,
                               warpMemoryLimit = MemoryLimit,
                               callback = gdal.TermProgress_nocb)

    gdal.Warp(OutFile, GDALDataSets, options = Options)

    GenerateOVR(OutFile)

def Resample(InFile, OutFile, Resolution, Method = 2, InNoData = None, OutNoData = None, OutFormat = 'GTiff'):
    '''
    简介
    ----------
    栅格【重采样】。

    参数
    ----------
    InFile: str。输入栅格路径。

    OutFile: str。输出栅格路径。

    Resolution: float。重采样分辨率。

    **可选参数
    ----------
    Method = int 或 str。重采样方法。默认为 'Cubic'法（2）。

        支持的重采样方法包括：0: Nearest Neighbour, 1: Bilinear, 2: Cubic, 3: CubicSpline, 4: Lanczos,
        5: Average, 6: RMS, 7: Mode。

    InNoData = float。输入栅格的无效值。默认自动搜索输入栅格的无效值（None）。

    OutNoData = float。输出栅格的无效值。默认与 InNoData 的无效值相同（None）。

    OutFarmat = str。输出数据格式。默认为'GTiff'。其他格式详见 ToOtherFormat 函数。

    '''
    DataSet = Open(InFile)
    
    if InNoData is None:
        InNoData = DataSet.NoData

    if OutNoData is None:
        OutNoData = InNoData

    VRTXML = gdal.BuildVRT("", DataSet.GetGDALDataset(), 
                           xRes = Resolution, yRes = Resolution, 
                           srcNodata = InNoData,
                           VRTNodata = OutNoData,
                           resampleAlg = Method)
    
    RCOptions = key.GenRCOptions(OutFormat)
    
    gdal.GetDriverByName(OutFormat).CreateCopy(OutFile, VRTXML, False,
                                               RCOptions,
                                               callback = gdal.TermProgress_nocb)

    GenerateOVR(OutFile)

def Reproject(InFile, OutFile, OutProjection, InNoData = None, OutNoData = None, OutFormat = 'GTiff'):
    '''
    简介
    ----------
    栅格【重投影】。

    参数
    ----------
    InFile: str。输入栅格路径。

    OutFile: str。输出栅格路径。

    OutProjection: str。输出栅格坐标系（EPSG 或 wkb 格式）。

    **可选参数
    ----------
    InNoData = float。输入栅格的无效值。默认自动搜索输入栅格的无效值（None）。

    OutNoData = float。输出栅格的无效值。默认与 InNoData 的无效值相同（None）。

    OutFormat = str。输出文件格式，默认为 'GTiff'。其他格式详见 ToOtherFormat 函数。

    '''
    DataSet = Open(InFile)
    
    if InNoData is None:
        InNoData = DataSet.NoData

    if OutNoData is None:
        OutNoData = InNoData

    RCOptions = key.GenRCOptions(OutFormat)
    MemoryLimit = key.SetMemoryUse()

    Options = gdal.WarpOptions(format = OutFormat,
                               dstSRS = OutProjection,
                               srcNodata = InNoData,
                               dstNodata = OutNoData,
                               creationOptions = RCOptions,
                               warpMemoryLimit = MemoryLimit,
                               callback = gdal.TermProgress_nocb)

    gdal.Warp(OutFile, DataSet.GetGDALDataset(), options = Options)

    GenerateOVR(OutFile)

def MultiSDSToTif(InFile, OutPath, Variable = None, Dimension = None, Projection = None):
    '''
    简介
    ----------
    将 科学数据集 数据【转换】为 GTiff 数据。

    参数
    ----------
    InFile: str。输入栅格路径。

    OutPath: str。输出文件夹路径。

    **可选参数
    ----------
    Variable = list。要转换变量的 字符串 列表。默认转换所有变量（None）。

    Dimension = list。要转换维度的 整型数 列表。默认转换所有维度（None）。

    Projection = str。输入数据的 X,Y 坐标系。默认为 'WGS84'。

    '''

    def _SubDataSetToTif(SubDataset):

        if Dimension is not None:

            Bands = [int(dim) for dim in Dimension if dim >= 0 and dim <= SubDataset.RasterCount - 1]

            if Bands is False:
                raise TypeError('维度参数设置错误！')
        else:
            Bands = np.arange(0, SubDataset.RasterCount)

        for b in Bands:

            TranDataset = SubDataset.GetRasterBand(int(b + 1))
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
                                            bandList = [b + 1],
                                            outputSRS = Projection,
                                            callback = gdal.TermProgress_nocb)

            gdal.Translate(OutFile, SubDataset, options = Options)

            GenerateOVR(OutFile)

    Dataset = Open(InFile)
    
    if Projection is None:
        Projection = Dataset.Projection
        if Projection == '':
            raise ValueError('无法读取输入科学数据集的坐标系！请为输入科学数据集定义坐标系！')
    else:
        Projection = osr.GetUserInputAsWKT(Projection)    

    SDSDataset = Dataset.GetGDALDataset()

    Subsets = SDSDataset.GetSubDatasets()

    if Subsets:

        for Subset in Subsets:
            Var = Subset[0].split(':')[-1]

            if Variable is not None:
                if Var in Variable:
                    SubDataset = gdal.Open(Subset[0])
                    _SubDataSetToTif(SubDataset)

            else:
                SubDataset = gdal.Open(Subset[0])
                _SubDataSetToTif(SubDataset)

    else:
          _SubDataSetToTif(SDSDataset)

def ToVector(InFile, OutVector, FieldName = 'Value', TranBand = 1, OutFormat = 'ESRI Shapefile'):
    '''
    简介
    ----------
    栅格转矢量。

    参数
    ----------
    InFile: str。输入栅格路径。

    OutVector: str。输出矢量路径

    **可选参数
    ----------
    FieldName = str。输出矢量字段的名称。默认为 'Value'。

    TranBand = int。要转换的波段。默认转换第一个波段（1）。

    OutFormat = str。输出文件格式，默认为 'ESRI Shapefile'。其他格式详见 vesp.gma.ToOtherFormat 函数。

    描述
    ----------
    不需要设置类型（点、线、面等），默认根据栅格数据自动确定类型。

    '''

    InDataSet = Open(InFile).GetGDALDataset()
    TranData = InDataSet.GetRasterBand(TranBand)
    NoData = TranData.GetNoDataValue()
    
    # 创建掩膜。
    if NoData is None:
        Mask = None
    else:
        MaskArray = np.ones((InDataSet.RasterYSize, InDataSet.RasterXSize), int)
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

    LCOptions = key.GenVCOptions(OutFormat)
    gdal.FPolygonize(TranData, Mask, oLayer, 0, callback = gdal.TermProgress_nocb, options = LCOptions)
    oDS.SyncToDisk()

def WriteRaster(OutFile, DataArray, Projection = None, Transform = None, Format = 'GTiff',
                DataType = None, NoData = None):

    '''
    简介
    ----------
    将数组保存为栅格文件。

    参数
    ----------
    OutFile: str。输出栅格路径。

    DataArray: array。输入数组。

    **可选参数
    ----------
    Projection = str。输出栅格坐标系。默认不指定坐标系（None）。

    Transform = tuple。输出栅格的仿射变换。默认不指定仿射变换（None）。

    Format = str。输出文件格式。默认为 'GTiff'。其他格式详见 ToOtherFormat 函数。

    DataType = int。输出栅格数据类型。默认根据写出数组的数据类型确定（None）。

        其他的数据类型还包括：
            '未知类型': 0, '8位无符号整型': 1, '16位无符号整型': 2, '16位整型': 3, '32位无符号整型': 4,
            '32位整型': 5, '32位浮点': 6, '64位浮点': 7, '16位复整型': 8, '32位复整型': 9,
            '32位复浮点型': 10, '64位复浮点型': 11。

    NoData = int。输出栅格的无效值。默认不设置无效值（None）。

    '''

    if DataType is None:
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
            raise ValueError(f'不支持 {DataArrayType} 类型数据的写出！')

    xsize = DataArray.shape[-1]
    ysize = DataArray.shape[-2]
    if len(DataArray.shape) == 2:
        zsize = 1
    else:
        zsize = DataArray.shape[-3]

    DataFormat = gdal.GetDriverByName(Format)

    RCOptions = key.GenRCOptions(Format)
    Dataset = DataFormat.Create(OutFile, xsize, ysize, zsize, DataType, RCOptions)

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

    GenerateOVR(OutFile)

def GenerateOVR(InFile, Method = 'NEAREST', BlockSize = 128, Force = False, MINSize = 10):
    '''
    简介
    ----------
    创建 .ovr 金字塔。

    参数
    ----------
    InFile: str。栅格文件路径。

    **可选参数
    ----------
    Method = str。创建 .ovr 金字塔重采样方法。默认为 'NEAREST'。其他方法包括：

        'AVERAGE'，'AVERAGE_MAGPHASE'，'RMS'，'BILINEAR'，'CUBIC'，'CUBICSPLINE'，
        'GAUSS'，'LANCZOS'，'MODE' 或 'NONE'。

    BlockSize = int。金字塔块大小。默认 128。BlockSize 值在 64 ~ 4096之间。

    Force = bool。是否为所有类型的文件添加 .ovr 金字塔。默认只为 GTiff 驱动的栅格添加金字塔。

    MINSize = float。需要创建金字塔的栅格文件的最小文件大小（MB）。小于此大小的栅格文件不会被创建金字塔。默认为 10 MB。

    '''

    DataSet = Open(InFile)
    Driver = DataSet.Driver
    try:
        GDALDataSet = DataSet.GetGDALDataset()
    except:
        return
    if Driver == 'GTiff' or Force == True:

        if GDALDataSet.RasterCount > 4:
            return

        if os.path.getsize(InFile) / 1024 ** 2 < MINSize:
            return

        gdal.SetConfigOption('COMPRESS_OVERVIEW', 'DEFLATE')
        gdal.SetConfigOption('TIFF_USE_OVR', 'True')
        gdal.SetConfigOption('PREDICTOR_OVERVIEW', '2')

        Rows = GDALDataSet.RasterYSize
        Columns = GDALDataSet.RasterXSize

        MIN = min(Rows, Columns)
        MAX = max(Rows, Columns)

        Level = int(np.log2(MIN / BlockSize)  + (MAX // MIN) // 5)

        OverviewList = [int(2 ** i) for i in range(1, Level + 1)]

        GDALDataSet.BuildOverviews(resampling = Method,
                                   overviewlist = OverviewList,
                                   callback = gdal.TermProgress_nocb)

class Fusion:
    '''
    类方法
    ----------
    【影像融合】。

    初始化
    ----------
    InPanchromatic: str。输入全色影像路径。

    Multispectral: str。输入多光谱影像数据。

    OutFile: str。输出栅格路径。

    '''

    def __init__(self, InPanchromatic, InMultispectral, OutFile):

        self.InPanchromatic = InPanchromatic
        self.InMultispectral = InMultispectral
        self.OutFile = OutFile

    def Pansharpen(self, ResampleMethod = None, SpatAdjust = None, Bands = None,
                   NumThreads = None, BitDepth = None, InNoData = None, OutFormat = 'GTiff'):
        '''
        简介
        ----------
        【Pansharp】融合。

        **可选参数
        ----------
        ResampleMethod: str。重采样方法。默认为 'Cubic'（None）。

            重采样方法包括：'Nearest', 'Bilinear', 'Cubic', 'CubicSpline', 'Lanczos', 'Average'。

        SpatAdjust: str。空间坐标系调整。默认为'Union'（None）。

            调整方法包括：'Union', 'Intersection', 'None', 'NoneWithoutWarning'。

        Bands = list。融合多光谱波段列表。例如[1,2...]，波段计数从 1 开始。默认融合输入多光谱数据的所有波段（None）。

            ***每个波段的权重值（'Weights'）相同，根据 Bands 数量确定，为 1 / len(Bands)。

        NumThreads = int 或 'ALL_CPUS'。融合使用计算机 CPU 的线程数。默认不使用多线程（None）。

        BitDepth = int。生成数据的位深。默认不设置位深（None）, 但如果全色波段存在 NBITS 值，则使用该值作为位深。

        InNoData = float。全色和多光谱影像的无效值（所有输入数据的无效值应当相同，否则该设置无效），输出文件的无效值也为该值。默认不设置无效值（None）。

        OutFormat = str。输出文件格式，默认为 'GTiff'。其他格式详见 ToOtherFormat 函数。

        '''

        Open(self.InPanchromatic)

        MultiDs = Open(self.InMultispectral).GetGDALDataset()

        AllBandsNumbers = MultiDs.RasterCount
        if Bands is None:
            MultiDataset = [MultiDs.GetRasterBand(b + 1) for b in range(AllBandsNumbers)]
            Bands = [b + 1 for b in range(AllBandsNumbers)]
        else:
            MultiDataset = [MultiDs.GetRasterBand(b) for b in Bands]

        Weights = [1 / len(Bands) for b in Bands]

        VRTXml = """<VRTDataset subClass="VRTPansharpenedDataset">\n""" + """  <PansharpeningOptions>\n"""

        VRTXml += """      <AlgorithmOptions>\n"""
        VRTXml += """        <Weights>"""

        for i, weight in enumerate(Weights):
            if i > 0:
                VRTXml += ","
            VRTXml += "%.16g" % weight
        VRTXml += "</Weights>\n"
        VRTXml += """      </AlgorithmOptions>\n"""

        if ResampleMethod is not None:
            VRTXml += '      <Resampling>%s</Resampling>\n' % ResampleMethod

        if NumThreads is not None:
            VRTXml += '      <NumThreads>%s</NumThreads>\n' % NumThreads

        if BitDepth is not None:
            VRTXml += '      <BitDepth>%s</BitDepth>\n' % BitDepth

        if InNoData is not None:
            VRTXml += '      <NoData>%s</NoData>\n' % InNoData

        if SpatAdjust is not None:
            VRTXml += '      <SpatialExtentAdjustment>%s</SpatialExtentAdjustment>\n' % SpatAdjust

        PanRelative = '0'

        VRTXml += """    <PanchroBand>
          <SourceFilename relativeToVRT="%s">%s</SourceFilename>
          <SourceBand>1</SourceBand>
        </PanchroBand>\n""" % (PanRelative, self.InPanchromatic)

        for i, SBand in enumerate(MultiDataset):
            DstBand = ''
            for j, band in enumerate(Bands):
                if i + 1 == band:
                    DstBand = ' dstBand="%d"' % (j + 1)
                    break

            MsRelative = '0'
            MsName = MultiDs.GetDescription()

            VRTXml += """    <SpectralBand%s>
          <SourceFilename relativeToVRT="%s">%s</SourceFilename>
          <SourceBand>%d</SourceBand>
        </SpectralBand>\n""" % (DstBand, MsRelative, MsName, SBand.GetBand())

        VRTXml += """  </PansharpeningOptions>\n"""
        VRTXml += """</VRTDataset>\n"""

        VRTDataSet = gdal.Open(VRTXml)
        RCOptions = key.GenRCOptions(OutFormat)
        gdal.GetDriverByName(OutFormat).CreateCopy(self.OutFile, VRTDataSet, 0,
                                                   RCOptions,
                                                   callback = gdal.TermProgress_nocb)

        GenerateOVR(self.OutFile)

def OrthophotoCorrection(InFile, OutFile, DEM = None, Resample = 0, OutFormat = 'GTiff'):
    '''
    参数
    ----------
    正射校正。

    参数
    ----------
    InFile: str。栅格文件路径。

        输入栅格必须有内部 RPC（有理多项式系数）元数据或同路径下描述 RPC 的外部 .rpb 或 _RPC.txt 文件。

    OutFile: str。输出栅格路径。

    **可选参数
    ----------
    DEM = float 或 str。用于 RPC 计算的固定高度 或 DEM 文件的名称。默认不设置此参数（None）。

    Resample = int 或 str。重采样方法。默认为 'Nearest Neighbour'法（0）。

        支持的重采样方法包括：0: Nearest Neighbour, 1: Bilinear, 2: Cubic, 3: CubicSpline, 4: Lanczos,
        5: Average, 6: RMS, Mode。

    OutFormat = str。输出文件格式，默认为 'GTiff'。其他格式详见 ToOtherFormat 函数。

    '''
    DataSet = Open(InFile)
    Info = str(DataSet.Info).lower()
    if 'rpc ' in Info or "'rpc'" in Info:
        pass
    else:
        raise ValueError("未找到输入栅格的 RPC（有理多项式系数）元数据！输入栅格必须有内部 RPC 或同路径下描述 RPC 的外部 .rpb 或 _RPC.txt 文件。") 
            
        
    if DEM is None:
        TFO = ''
    elif isinstance(DEM, str):
        TFO = [r'RPC_DEM=%s' % DEM]
    else:
        TFO = ['RPC_HEIGHT=%s' % float(DEM)]

    RCOptions = key.GenRCOptions(OutFormat)
    MemoryLimit = key.SetMemoryUse()

    Options = gdal.WarpOptions(format = OutFormat,
                               rpc = True,
                               transformerOptions = TFO,
                               resampleAlg = Resample,
                               creationOptions = RCOptions,
                               warpMemoryLimit = MemoryLimit,
                               callback = gdal.TermProgress_nocb)

    gdal.Warp(OutFile, DataSet.GetGDALDataset(), options = Options)

    GenerateOVR(OutFile)

def Deformation(InFiles, OutFile, CutLineFile = None,
                ResampleMethod = 0, Resolution = None,
                OutProjection = None,
                InNoData = None, OutNoData = None,
                OutFormat = 'GTiff'):

    '''
    简介
    ----------
    栅格形变。完成镶嵌-裁剪-重采样-重投影-格式转换等其中一个或多个功能。

    参数
    ----------
    InFiles: str 或 list。输入栅格路径。如果为列表，则列表内所有的栅格将被【镶嵌】（Mosaic）。

    OutFile: str。输出栅格路径。

    **可选参数
    ----------
    CutLineFile = str。【裁剪】。如果有，将用此 矢量文件 裁剪输出栅格。

    Resolution = float。【重采样分辨率】。设置重采样分辨率。

    Resample = int 或 str。【重采样】方法。默认为 'Nearest Neighbour'法（0）。

        支持的重采样方法包括：0: Nearest Neighbour, 1: Bilinear, 2: Cubic, 3: CubicSpline, 4: Lanczos,
        5: Average, 6: RMS, Mode。

    OutProjection = str。【重投影】栅格坐标系名称。输出栅格坐标系（EPSG 、 wkb 或 坐标名称）。

    InNoData = float。【输入无效值】。输入栅格的无效值。

    OutNoData = float。【输出无效值】。输出栅格的无效值。

    OutFormat = str。【格式转换】。输出栅格格式，默认为 'GTiff'。其他格式详见 ToOtherFormat 函数。

    '''
    if isinstance(InFiles, list) is False:
        InFiles = [InFiles]
    GDALDataSets = [Open(InFile).GetGDALDataset() for InFile in InFiles]
    
    RCOptions = key.GenRCOptions(OutFormat)
    MemoryLimit = key.SetMemoryUse()

    if CutLineFile is not None:
        for GDALDS in GDALDataSets:
            if GDALDS.GetProjection() == '':
                raise RuntimeError(f'输入栅格 {GDALDS.GetDescription()} 不含坐标系或坐标系异常！')
                
        VDataSet = dataio.VectorOpen(CutLineFile)        
        for i in range(VDataSet.LayerCount):
            VLayer = VDataSet.GetLayer(i)
            if VLayer.Projection == '':
                raise RuntimeError('输入矢量数据不含坐标系或坐标系异常！')        
        

    Options = gdal.WarpOptions(format = OutFormat,
                               cutlineDSName = CutLineFile,
                               cropToCutline = True,
                               srcNodata = InNoData,
                               dstNodata = OutNoData,
                               dstSRS = OutProjection,
                               xRes = Resolution,
                               yRes = Resolution,
                               resampleAlg = ResampleMethod,
                               creationOptions = RCOptions,
                               warpMemoryLimit = MemoryLimit,
                               callback = gdal.TermProgress_nocb)

    gdal.Warp(OutFile, GDALDataSets, options = Options)

    GenerateOVR(OutFile)

def ChangeDataType(InFile, OutFile, DataType, BitDepth = None, OutFormat = 'GTiff'):
    '''
    简介
    ----------
    【数据类型转换】。转换栅格数据的数据类型。

    参数
    ----------
    InFiles: str 输入栅格路径。

    OutFile: str。输出栅格路径。

    DataType: int。输出栅格数据类型的代码。

        数据类型包括：
            '未知类型（字节型）': 0, '8位无符号整型': 1, '16位无符号整型': 2, '16位整型': 3, '32位无符号整型': 4,
            '32位整型': 5, '32位浮点': 6, '64位浮点': 7, '16位复整型': 8, '32位复整型': 9,
            '32位复浮点型': 10, '64位复浮点型': 11。

    **可选参数
    ----------
    NBITS = int。输出栅格位深。仅为 'GTiff' 文件提供位深支持。

    OutFormat = str。输出栅格格式，默认为 'GTiff'。其他格式详见 ToOtherFormat 函数。

    '''
    GDALDataSet = Open(InFile).GetGDALDataset()
    if OutFormat == 'GTiff' and BitDepth is not None:
        RCOptions = key.GetGTiffOptions(NBITS = BitDepth)
    else:
        RCOptions = key.GenRCOptions(OutFormat)

    Options = gdal.TranslateOptions(format = OutFormat,
                                    creationOptions = RCOptions,
                                    outputType = DataType,
                                    callback = gdal.TermProgress_nocb)

    gdal.Translate(OutFile, GDALDataSet, options = Options)

    GenerateOVR(OutFile)

def AddColorTable(InFile, TemplateFile = None, ColorTable = None):
    '''
    简介
    ----------
    【添加色彩映射表】。为栅格数据添加色彩映射。

    参数
    ----------
    InFile: str 输入栅格路径。

    **可选参数
    ----------
    TemplateFile = str。模板栅格路径。若设置模板栅格，则将模板栅格的色彩映射表添加到输入栅格。

    ColorTable = dict。色彩映射表。格式为 {值: (R,G,B,A)}。默认不设置（None）。

        例如：ColorTable = {10:(200,50,100,255), 20:(200,50,100,255)}。

        若设置了 ColorTable，则：

        1、若 TemplateFile 未设置（None），则用 ColorTable 更新输入栅格的色彩映射表。

        2、若设置了 TemplateFile，则以 TemplateFile 色彩映射表为基础，并用 ColorTable 更新该基础色彩映射表，
        然后将更新后的色彩映射表添加到输入栅格中。

    '''
    # 原始数据集
    DataSet = Open(InFile, gdal.GA_Update).GetGDALDataset()
    Band = DataSet.GetRasterBand(1)

    # 读取模板数据的色彩映射表
    if TemplateFile is not None:
        TemplateDataSet = gdal.Open(TemplateFile)
        CTable = TemplateDataSet.GetRasterBand(1).GetColorTable()

        if CTable is None:
            raise AttributeError("模板文件 %s 的色彩映射表不存在！" % TemplateFile)
    else:
        CTable = Band.GetColorTable()
        if CTable is None:
            CTable = gdal.ColorTable()

    # 更新色彩映射表
    if ColorTable is not None:

        if isinstance(ColorTable, dict):
            for K, V in ColorTable.items():
                CTable.SetColorEntry(K, V)
        else:
            raise TypeError("色彩映射表必须为字典{值：色彩(R, G, B, A)}!")

    Band.SetRasterColorTable(CTable)
    Band.SetRasterColorInterpretation(gdal.GCI_PaletteIndex)
    DataSet.FlushCache()

def SplitImage(InFile, OutPath, Size = 256, Lap = 0, FillValue = None):
    '''
    简介
    ----------
    【影像切片】。将一幅影像切分为特定行列数的小影像（切片）。

    参数
    ----------
	InFile: str。输入栅格路径。

    OutPath: str。输出文件夹路径。

        输出切片会自动命名。命名规则：

            <输入文件名>_<切片左边界>_<切片上边界>.xxx

            其中 xxx 为输入影像驱动格式的扩展名。

    **可选参数
    ----------
    Size = int。切片大小。切片结果的行列数大小。默认为 256。

    Lap = int。输出相邻切片的重叠度，默认不重叠（0）。

    FillValue = None、float 或 'AUTO'。边缘切片不足 Size 大小时的处理方法。不同参数的含义：

        （1）None: （默认设置）忽略边缘值。不会进行扩展，不足 Size 大小的部分切片时将被舍弃。

        （2）float: 不足 Size 的部分将用此值填充。

        （2）'AUTO': 不足 Size 的部分将用输入栅格的 NoData 值填充。若 NoData不存在，则自动尝试扩展填充值。

    '''
    # 检查参数
    if isinstance(Size, int):
        if Size <= 0:
            raise TypeError('切片大小设置不正确！必须为 正整数！设置值：%s' % Size)
    else:
        raise TypeError('切片大小设置不正确！必须为 正整数！设置值：%s' % Size)

    if isinstance(Lap, int):
        if Lap < 0:
            raise TypeError('重叠度设置不正确！必须 >= 0！设置值：%s' % Lap)
    else:
        raise TypeError('重叠度设置不正确！必须 >= 0！设置值：%s' % Lap)

    if Lap >= Size:

        raise TypeError('重叠度 <%s> 必须小于切片大小 <%s>！' % (Lap, Size))

    DataSet = Open(InFile)

    # 获取无效值
    NoData = DataSet.NoData

    # 边缘数据处理方式
    FM = FillValue
    if FillValue == 'AUTO':
        FM = NoData
    elif isinstance(FillValue, int):
        FM = FillValue
    elif FillValue != None:
        raise TypeError('FillValue 值设置不正确！必须为 None、"Auto" 或者 float！设置值：%s' % FillValue)

    # 总行列数
    Columns, Rows = DataSet.Columns, DataSet.Rows

    # 获取栅格驱动和扩展名
    OutFormat = DataSet.Driver
    EXT = key.GetRasterEXTFromDriver(OutFormat)

    # 生成创建选项
    RCOptions = key.GenRCOptions(OutFormat)

    # 切片间隔
    Step = Size - Lap

    # 记录输出基准文件名
    OutName = os.path.join(OutPath, os.path.basename(InFile))[:-len(EXT)]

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
                       format = OutFormat,
                       creationOptions = RCOptions)

    # 多线程切片
    osf.MultiThreading(SP, SplitWINs, THNumber = 'ALL_CPUS')

