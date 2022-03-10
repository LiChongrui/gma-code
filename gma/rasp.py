# -*- coding: utf-8 -*-
"""
栅格处理函数包。
"""

from gma.algorithm import raster
from gma.relation import initialize

os = raster.os
Open = raster.Open
CheckPAT = initialize.CheckGEOPAR

def BandSynthesis(InFiles, OutFile, OutFormat = 'GTiff'):
    '''
    简介
    ----------
    【文件合并】。将单波段文件合成多波段文件。

    参数
    ----------
    InFiles: str 或 list。波段合成路径的结合。

    OutFile: str。输出栅格路径。

    **可选参数
    ----------
    OutFormat = str。输出栅格文件格式。默认为 'GTiff'，其他格式详见 ToOtherFormat 函数。

    '''

    CheckPAT(InFiles = InFiles, OutFile = OutFile, RasterFormat = OutFormat)

    raster.BandSynthesis(InFiles, OutFile, OutFormat)

def BandDecomposition(InFile, OutPath, Bands = None, OutFormat = 'GTiff'):
    '''
    简介
    ----------
    【波段分解】。将多波段文件拆分（或提取）为单波段文件。

    参数
    ----------
    InFile: str。输入栅格路径。

    OutPath: str。输出文件夹路径。

    **可选参数
    ----------
    Bands = None 或 list。需要导出文件的波段，编号从 1 开始。默认全部导出（None）。

    OutFormat = str。输出栅格文件格式。默认为 'GTiff'，其他格式详见 ToOtherFormat 函数。

    '''
    CheckPAT(InFiles = InFile, OutFile = OutPath, Bands = Bands, RasterFormat = OutFormat)

    raster.BandDecomposition(InFile, OutPath, Bands = Bands, OutFormat = OutFormat)

def Clip(InFile, OutFile, CutLineFile, InNoData = None, OutNoData = None, MaskBoundary = True, OutFormat = 'GTiff'):
    '''
    简介
    ----------
    【裁剪】。按矢量边界裁剪栅格。

    参数
    ----------
    InFile: str。输入栅格路径。

    OutFile: str。输出栅格路径。

    CutLineFile: str。裁剪矢量文件路径。

    **可选参数
    ----------
    InNoData = float。输入栅格的无效值。默认不指定（None）无效值。

    OutNoData = float。输出栅格的无效值。默认不指定（None）无效值。

    MaskBoundary = bool。是否掩膜边界外数据。默认掩膜（True）。

    OutFormat = str。输出栅格文件格式。默认为 'GTiff'，其他格式详见 ToOtherFormat 函数。

    '''

    CheckPAT(InFiles = InFile, OutFile = OutFile, CutLineFile = CutLineFile,
             InNoData = InNoData, OutNoData = OutNoData,
             MaskBoundary = MaskBoundary, RasterFormat = OutFormat)

    raster.Clip(InFile, OutFile, CutLineFile, InNoData = InNoData,
                OutNoData = OutNoData, MaskBoundary = MaskBoundary,
                OutFormat = OutFormat)

def ToOtherFormat(InFile, OutFile, OutFormat = 'GTiff'):
    '''
    简介
    ----------
    【格式转换】。一种栅格格式转换为另一种栅格格式。

    参数
    ----------
    InFile: str。输入栅格路径。

    OutFile: str。输出栅格路径。

    **可选参数
    ----------
    OutFarmat = str。输出数据驱动。默认为'GTiff'。

        其他支持的格式:'AAIGrid', 'BT', 'CALS', 'COG', 'DTED', 'EHdr', 'ENVI', 'ERS',
                        'EXR', 'FIT', 'GIF', 'GPKG', 'GRIB', 'GS7BG', 'GSAG', 'GSBG',
                        'GTiff', 'HDF4Image','HF2', 'HFA', 'ISCE', 'ISIS2', 'ISIS3',
                        'JP2OpenJPEG', 'JPEG', 'LAN', 'MBTiles', 'XPM', 'XYZ', 'netCDF',
                        'MFF2', 'MRF', 'NITF', 'PAux', 'PCIDSK', 'PCRaster', 'PNG',
                        'RST', 'Rasterlite', 'SIGDEM', 'USGSDEM', 'VICAR', 'VRT', 'BMP'。

        注意：目前，除部分自带压缩的驱动，仅对 GTiff, HFA, netCDF 进行了完整的压缩支持。
        多维数据（netCDF, HDF4Image等）转出请使用 MultiSDSToTif。

    '''

    CheckPAT(InFiles = InFile, OutFile = OutFile, RasterFormat = OutFormat)

    raster.ToOtherFormat(InFile, OutFile, OutFormat = OutFormat)

def Mosaic(InFiles, OutFile, InNoData = None, OutNoData = None, OutFormat = 'GTiff'):
    '''
    简介
    ----------
    【栅格镶嵌】。将多个栅格数据集合并到一个新的栅格数据集中。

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

    CheckPAT(InFiles = InFiles, OutFile = OutFile, InNoData = InNoData,
             OutNoData = OutNoData, RasterFormat = OutFormat)

    raster.Mosaic(InFiles, OutFile, InNoData = InNoData, OutNoData = OutNoData, OutFormat = OutFormat)

def Resample(InFile, OutFile, Resolution, Method = 2, InNoData = None, OutNoData = None, OutFormat = 'GTiff'):
    '''
    简介
    ----------
    【重采样】。更改栅格数据的空间分辨率。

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

    CheckPAT(InFiles = InFile, OutFile = OutFile, Resolution =  Resolution,
             ResampleMethod = Method, InNoData = InNoData, OutNoData = OutNoData, RasterFormat = OutFormat)

    raster.Resample(InFile, OutFile, Resolution, Method = Method,
                    InNoData = InNoData, OutNoData = OutNoData, OutFormat = OutFormat)

def Reproject(InFile, OutFile, OutProjection, InNoData = None, OutNoData = None, OutFormat = 'GTiff'):
    '''
    简介
    ----------
    【重投影】。将空间数据从一种坐标系投影到另一种坐标系。

    参数
    ----------
    InFile: str。输入栅格路径。

    OutFile: str。输出栅格路径。

    OutProjection: str。输出栅格坐标系（EPSG 或 wkb 格式）。

    **可选参数
    ----------
    InNoData = float。输入栅格的无效值。默认自动搜索输入栅格的无效值（None）。

    OutNoData = float。输出栅格的无效值。默认与 InNoData 的无效值相同（None）。

    OutFormat = str。输出栅格文件格式。默认为 'GTiff'，其他格式详见 ToOtherFormat 函数。

    '''
    CheckPAT(InFiles = InFile, OutFile = OutFile, Projection = OutProjection,
             InNoData = InNoData, OutNoData = OutNoData, RasterFormat = OutFormat)

    raster.Reproject(InFile, OutFile, OutProjection, InNoData = InNoData,
                     OutNoData = InNoData, OutFormat = OutFormat)

def ChangeDataType(InFile, OutFile, DataType, OutFormat = 'GTiff'):
    '''
    简介
    ----------
    【数据类型转换】。转换栅格数据的数据类型。

    参数
    ----------
    InFiles: str 输入栅格路径。

    OutFile: str。输出栅格路径。

    DataType: int 或 str。输出栅格数据类型的代码或字符串标记。

        数据类型包括：
            'Unknown':0, 'Byte':1, 'UInt16':2, 'Int16':3, 'UInt32':4, 'Int32':5,'Float32':6,
            'Float64':7, 'CInt16':8, 'CInt32':9, 'CFloat32':10, 'CFloat64':11

    **可选参数
    ----------
    OutFormat = str。输出栅格文件格式。默认为 'GTiff'，其他格式详见 ToOtherFormat 函数。

    '''
    CheckPAT(InFiles = InFile, OutFile = OutFile, RasterFormat = OutFormat)

    DataType = initialize.INITDataType(DataType)

    raster.ChangeDataType(InFile, OutFile, DataType, OutFormat = OutFormat)

def MultiSDSToTif(InFile, OutPath, Variable = None, Dimension = None, Projection = None):
    '''
    简介
    ----------
    【多维数据转 GTiff】。将含有子数据集的多维数据提取为 GTiff。

    参数
    ----------
    InFile: str。输入栅格路径。

    OutPath: str。输出文件夹路径。

    **可选参数
    ----------
    Variable = list。要转换变量的 字符串 列表。默认转换所有变量（None）。

    Dimension = list。要转换维度的 整型数 列表。默认转换所有维度（None）。

    Projection = str。输入数据的 X，Y 坐标系。默认自动读取输入多维数据的坐标系（None）。

    '''
    CheckPAT(InFiles = InFile, OutFile = OutPath)
    if Variable is not None:
        CheckPAT(Variable = Variable)
    if Dimension is not None:
        CheckPAT(Dimension = Dimension)
    if Projection is not None:    
        CheckPAT(Projection = Projection)

    raster.MultiSDSToTif(InFile, OutPath, Variable = Variable,
                         Dimension = Dimension, Projection = Projection)

def ToVector(InFile, OutVector, FieldName = 'Value', TranBand = 1, OutFormat = 'ESRI Shapefile'):
    '''
    简介
    ----------
    【栅格转矢量】。将栅格数据转换为矢量数据。

    参数
    ----------
    InFile: str。输入栅格路径。

    OutVector: str。输出矢量路径

    **可选参数
    ----------
    FieldName = str。输出矢量字段的名称。默认为 'Value'。

    TranBand = int。要转换的波段。默认转换第一个波段（1）。

    OutFormat = str。输出文件格式。默认为 'ESRI Shapefile'，其他格式详见 gma.vesp.ToOtherFormat 函数。

    描述
    ----------
    不需要设置类型（点、线、面等），默认根据栅格数据自动确定类型。

    '''

    CheckPAT(InFiles = InFile, OutFile = OutVector, Variable = FieldName, Bands = TranBand,
             VectorFormat = OutFormat)

    raster.ToVector(InFile, OutVector, FieldName = FieldName, TranBand = TranBand,
                          OutFormat = OutFormat)

def WriteRaster(OutFile, DataArray, Projection = None, Transform = None, Format = 'GTiff',
                DataType = None, NoData = None):
    '''
    简介
    ----------
    【写出栅格】。将数组保存为栅格文件。

    参数
    ----------
    OutFile: str。输出栅格路径。

    DataArray: array。输入数组。

    **可选参数
    ----------
    Projection = str。输出栅格坐标系。默认不指定坐标系（None）。

    Transform = tuple。输出栅格的仿射变换。默认不指定仿射变换（None）。

    Format = str。输出栅格文件格式。默认为 'GTiff'，其他格式详见 ToOtherFormat 函数。

    DataType = int 或 str。输出栅格数据类型的代码或字符串标记。默认根据写出数组的数据类型确定（None），其他类型详见 ChangeDataType 函数。

    NoData = int。输出栅格的无效值。默认不设置无效值（None）。

    '''
    CheckPAT(OutFile = OutFile, Projection = Projection, RasterFormat = Format, OutNoData = NoData)

    if isinstance(DataArray, raster.np.ndarray) is False:
        raise TypeError(' 写出数据 必须为 数组! ')

    if isinstance(Transform, tuple) is False:
        raise TypeError(' 仿射变换 必须为 6 数据元组! ')
    elif len(Transform) != 6:
        raise TypeError(' 仿射变换 必须为 6 数据元组! ')

    if DataType is not None:

        DataType = initialize.INITDataType(DataType)

    raster.WriteRaster(OutFile, DataArray, Projection = Projection, Transform = Transform,
                       Format = Format, DataType = DataType, NoData = NoData)

def GenerateOVR(InFile, Force = False, MINSize = 10):
    '''
    简介
    ----------
    【构建栅格金字塔】。为 GTiff 文件构造 .ovr 栅格金字塔，或为其他类型的栅格数据强制构造 .ovr 金字塔 。

    参数
    ----------
    InFile: str。栅格文件路径。

    **可选参数
    ----------
    Force = bool。是否为所有类型的文件添加 .ovr 金字塔。默认（False）只为 GTiff 驱动的栅格添加金字塔。

    MINSize = float。需要创建金字塔的栅格文件的最小文件大小（MB）。小于此大小的栅格文件不会被创建金字塔。默认为 10 MB。

    '''
    CheckPAT(InFiles = InFile, Force = Force, FileSize = MINSize)

    raster.GenerateOVR(InFile, Method = 'NEAREST', BlockSize = 128, Force = Force, MINSize = MINSize)

def OrthophotoCorrection(InFile, OutFile, DEM = None, Resample = 0, OutFormat = 'GTiff'):
    '''
    参数
    ----------
    【正射校正】。根据有理多项式系数（RPC）对影像进行正射校正。

    参数
    ----------
    InFile: str。栅格文件路径。

        输入栅格必须有内部 RPC（有理多项式系数）元数据或同路径下描述 RPC 的外部 .rpb 或 _RPC.txt 文件。

    OutFile: str。输出栅格路径。

    **可选参数
    ----------
    DEM = float 或 str。用于 RPC 计算的固定高度 或 DEM 文件的名称。默认不设置此参数（None）。

    Resample = int 或 str。重采样方法。默认为 'Nearest Neighbour'法（0）。其他重采样方法详见 Resample 函数。

    OutFormat = str。输出栅格文件格式。默认为 'GTiff'，其他格式详见 ToOtherFormat 函数。

    '''

    CheckPAT(InFiles = InFile, OutFile = OutFile, ResampleMethod = Resample, RasterFormat = OutFormat)
    if DEM is None:
        pass
    elif isinstance(DEM, (int, float, str)) is False:
        raise TypeError('DEM 必须为 None, 数字或一个栅格文件的路径。')
    elif isinstance(DEM, str):
        if os.path.isfile(str(DEM)) is False:
            raise TypeError('DEM 必须为 None, 数字或一个栅格文件的路径。')

    raster.OrthophotoCorrection(InFile, OutFile, DEM = None, Resample = Resample, OutFormat = OutFormat)

def Deformation(InFiles, OutFile, CutLineFile = None,
                ResampleMethod = 0, Resolution = None,
                OutProjection = 'WGS84',
                InNoData = None, OutNoData = None,
                OutFormat = 'GTiff'):

    '''
    简介
    ----------
    【流程化处理】。完成镶嵌-裁剪-重采样-重投影-格式转换等其中一个或多个功能。

    参数
    ----------
    InFiles: str 或 list。输入栅格路径。如果为列表，则列表内所有的栅格将被【镶嵌】（Mosaic）。

    OutFile: str。输出栅格路径。

    **可选参数
    ----------
    CutLineFile = str。裁剪矢量文件路径。如果有，将用此矢量文件裁剪输出栅格。

    Resolution = float。重采样分辨率。设置重采样分辨率。

    ResampleMethod = int 或 str。重采样方法。默认为 'Nearest Neighbour'法（0）。其他重采样方法详见 Resample 函数。

    OutProjection = str。重投影栅格坐标系名称。输出栅格坐标系（EPSG 、 wkb 或 坐标名称）。

    InNoData = float。输入无效值。输入栅格的无效值。

    OutNoData = float。输出无效值。默认与 InNoData 的无效值相同（None）。

    OutFormat = str。输出栅格文件格式。默认为 'GTiff'，其他格式详见 ToOtherFormat 函数。

    '''

    CheckPAT(InFiles = InFiles, OutFile = OutFile, CutLineFile = CutLineFile,
             Resolution = Resolution, ResampleMethod = ResampleMethod,
             Projection = OutProjection, InNoData = InNoData, OutNoData = OutNoData,
             RasterFormat = OutFormat)

    raster.Deformation(InFiles, OutFile, CutLineFile = CutLineFile,
                       ResampleMethod = ResampleMethod, Resolution = Resolution,
                       OutProjection = OutProjection,
                       InNoData = InNoData, OutNoData = OutNoData,
                       OutFormat = OutFormat)

class Fusion:
    '''
    类简介
    ----------
    【影像融合】。

    初始化
    ----------
    InPanchromatic: str。输入全色影像路径。

    Multispectral: str。输入多光谱影像数据。

    OutFile: str。输出栅格路径。

    '''

    def __init__(self, InPanchromatic, InMultispectral, OutFile):

        CheckPAT(InFiles = [InPanchromatic, InMultispectral], OutFile = OutFile)

        self.FusionFileSet = raster.Fusion(InPanchromatic, InMultispectral, OutFile)

    def Pansharpen(self, ResampleMethod = None, SpatAdjust = None, Bands = None,
                   NumThreads = None, InNoData = None, OutFormat = 'GTiff'):
        '''
        简介
        ----------
        【Pansharpen】融合。对全色影像和多光谱影像基于Pansharpen方法进行融合。

        **可选参数
        ----------
        ResampleMethod: str。重采样方法。默认为 'Cubic'（None）。

            重采样方法包括：'Nearest', 'Bilinear', 'Cubic', 'CubicSpline', 'Lanczos', 'Average'。

        SpatAdjust: str。空间坐标系调整。默认为'Union'（None）。

            调整方法包括：'Union', 'Intersection', 'None', 'NoneWithoutWarning'。

        Bands = list。融合多光谱波段列表。例如[1,2...]，波段计数从 1 开始。默认融合输入多光谱数据的所有波段（None）。

            ***每个波段的权重值（'Weights'）相同，根据 Bands 数量确定，为 1 / len(Bands)。

        NumThreads = int 或 'ALL_CPUS'。融合使用计算机 CPU 的线程数。默认不使用多线程（None）。

        InNoData = float。全色和多光谱影像的无效值（所有输入数据的无效值应当相同，否则该设置无效），输出文件的无效值也为该值。默认不设置无效值（None）。

        OutFormat = str。输出栅格文件格式。默认为 'GTiff'，其他格式详见 ToOtherFormat 函数。

        '''
        CheckPAT(ResampleMethod = ResampleMethod, Projection = SpatAdjust, Bands = Bands,
                 NumThreads = NumThreads, InNoData = InNoData,
                 RasterFormat = OutFormat)


        self.FusionFileSet.Pansharpen(ResampleMethod = ResampleMethod, SpatAdjust = SpatAdjust,
                                      Bands = Bands, NumThreads = NumThreads,
                                      InNoData = InNoData, OutFormat = OutFormat)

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

    CheckPAT(InFiles = InFile)
    if TemplateFile is None:
        pass
    else:
        CheckPAT(InFiles = TemplateFile)

    raster.AddColorTable(InFile, TemplateFile = TemplateFile, ColorTable = ColorTable)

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

    CheckPAT(InFiles = InFile, OutFile = OutPath)

    raster.SplitImage(InFile, OutPath, Size = Size, Lap = Lap, FillValue = FillValue)
     
    