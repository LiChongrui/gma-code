# -*- coding: utf-8 -*-

from osgeo import gdal
from gma.algorithm import dataio 
from gma.relation import key
from gma.rasp import GenerateOVR
from gma.relation.initialize import CheckGEOPAR 

def Roughness(InFile, OutFile, OutFormat = 'GTiff', ComputeEdges = True, Band = 1):
    '''
    简介
    ----------
    粗糙度。从任何支持的 DEM 栅格文件计算粗糙度！
    
    注：粗糙度是中心像元及其周围单元的最大单元间差异。

    参数
    ----------
    InFile: str 。输入栅格路径。

    OutFile: str。输出栅格路径。

    **可选参数
    ----------
    OutFormat = str。输出文件格式，默认为 'GTiff'。其他格式详见 rasp.ToOtherFormat 函数。
    
    ComputeEdges = bool。是否计算栅格边缘数据和无数据值附近的数据。默认（True）是，其他设置值均视为否（False）。
    
    Band = int。需要计算的波段，编号从 1 开始。默认（1）为第一个波段。

    '''
    CheckGEOPAR(InFiles = InFile, OutFile = OutFile, RasterFormat = OutFormat)
    if ComputeEdges != True:
        ComputeEdges = False
    
    DataSet = dataio.Open(InFile)
    Bands = DataSet.Bands
        
    if isinstance(Band, int) is False:
        raise ValueError('输入波段序号必须为不大于波段总数的正整数！')
    elif (1<= Band <= Bands):
        pass
    else:
        raise ValueError(f'接受的波段序号最大值为 {Bands}，且最小值为 1 ！设置值：{Band}')
     
    RCOptions = key.GenRCOptions(OutFormat)
    
    Options = gdal.DEMProcessingOptions(format = OutFormat,
                                    computeEdges = ComputeEdges,
                                    creationOptions = RCOptions,
                                    band = Band,
                                    callback = gdal.TermProgress_nocb)   
    
    gdal.DEMProcessing(OutFile, DataSet.GetGDALDataset(), "Roughness", options = Options)   

    GenerateOVR(OutFile)

def HillShade(InFile, OutFile, OutFormat = 'GTiff', ComputeEdges = True, Band = 1, ZFactor = 1.0, Scale = 1.0,
              Azimuth = 315.0, Altitude = 45.0, Combined = False, ZevenbergenThorne = False):
    '''
    简介
    ----------
    山体阴影。从任何支持的 DEM 栅格文件计算山体阴影！

    参数
    ----------
    InFile: str 。输入栅格路径。

    OutFile: str。输出栅格路径。

    **可选参数
    ----------
    OutFormat = str。输出文件格式，默认为 'GTiff'。其他格式详见 rasp.ToOtherFormat 函数。
    
    ComputeEdges = bool。是否计算栅格边缘数据和无数据值附近的数据。默认（True）是，其他设置值均视为否（False）。
    
    Band = int。需要计算的波段，编号从 1 开始。默认（1）为第一个波段。

    ZFactor = float。垂直放大比例。默认为 1 。
    
    Scale = float。垂直单位与水平单位的比值。默认为 1 。若垂直单位为 m 而水平单位为 °（即栅格坐标系为地理坐标系），可设置 Scale = 111120。

    Azimuth = float。光线方位角（°）。默认为 315 。
   
    Altitude = float。光线高度角（°）。默认为 45 。
    
    Combined = bool。是否计算混合阴影。默认不计算（False）。不为 True 的设置值均视为否（False）。
    
    ZevenbergenThorne = False。是否改用 ZevenbergenThorne 法计算。默认（False）不使用（即采用 Horn 法计算）。不为 True 的设置均视为 Fasle。
   
    '''
    CheckGEOPAR(InFiles = InFile, OutFile = OutFile, RasterFormat = OutFormat) 
    if ComputeEdges != True:
        ComputeEdges = False
    
    DataSet = dataio.Open(InFile)
    Bands = DataSet.Bands
        
    if isinstance(Band, int) is False:
        raise ValueError('输入波段序号必须为不大于波段总数的正整数！')
    elif (1<= Band <= Bands):
        pass
    else:
        raise ValueError(f'接受的波段序号最大值为 {Bands}，且最小值为 1 ！设置值：{Band}')
    
    try:
        ZFactor = float(ZFactor)
        if ZFactor < 0:
            raise
    except:
        raise ValueError(f'垂直放大比例(ZFactor)必须 >= 0，设置值：{ZFactor} ') from None
        
    try:
        Scale = float(Scale)
        if Scale < 0:
            raise
    except:
        raise ValueError(f'垂直单位与水平单位的比值(Scale)必须 >= 0，设置值：{Scale} ') from None      
        
    try:
        Azimuth = float(Azimuth)
        if (0 <= Azimuth <= 360) is False:
            raise
    except:
        raise ValueError(f'光线方位角(Azimuth)必须满足0 <= Azimuth <= 360，设置值：{Azimuth} ') from None  
        
    try:
        Altitude = float(Altitude)
        if Altitude < 0:
            raise
    except:
        raise ValueError(f'光线高度角(Altitude)必须 >= 0，设置值：{Altitude} ') from None
        
    if Combined != True:
        Combined = False
        
    if ZevenbergenThorne != True:
        ALG = 'Horn'
    else:
        ALG = 'ZevenbergenThorne'
        
    RCOptions = key.GenRCOptions(OutFormat)
      
    Options = gdal.DEMProcessingOptions(format = OutFormat,
                                        computeEdges = ComputeEdges,
                                        creationOptions = RCOptions,
                                        zFactor = ZFactor,
                                        scale = Scale,
                                        azimuth = Azimuth,
                                        altitude = Altitude,
                                        combined = Combined,
                                        alg = ALG,
                                        band = Band,
                                        callback = gdal.TermProgress_nocb)   
    
    gdal.DEMProcessing(OutFile, DataSet.GetGDALDataset(), "hillshade", options = Options)

    GenerateOVR(OutFile)

def Slope(InFile, OutFile, OutFormat = 'GTiff', ComputeEdges = True, Band = 1, Scale = 1.0, 
          UseDegree = True, ZevenbergenThorne = False):
    '''
    简介
    ----------
    坡度。从任何支持的 DEM 栅格文件计算坡度！

    参数
    ----------
    InFile: str 。输入栅格路径。

    OutFile: str。输出栅格路径。

    **可选参数
    ----------
    OutFormat = str。输出文件格式，默认为 'GTiff'。其他格式详见 rasp.ToOtherFormat 函数。
    
    ComputeEdges = bool。是否计算栅格边缘数据和无数据值附近的数据。默认（True）是，其他设置值均视为否（False）。
    
    Band = int。需要计算的波段，编号从 1 开始。默认（1）为第一个波段。
    
    Scale = float。垂直单位与水平单位的比值。默认为 1 。若垂直单位为 m 而水平单位为 °（即栅格坐标系为地理坐标系），可设置 Scale = 111120。

    UseDegree = bool。是否使用度（°）来表示坡度。默认（True）使用。若为否（False），则采用百分比（%）表示坡度。
    
    ZevenbergenThorne = bool。是否改用 ZevenbergenThorne 法计算。默认（False）不使用（即采用 Horn 法计算）。不为 True 的设置均视为 Fasle。
   
    '''
    CheckGEOPAR(InFiles = InFile, OutFile = OutFile, RasterFormat = OutFormat) 
    if ComputeEdges != True:
        ComputeEdges = False
    
    DataSet = dataio.Open(InFile)
    Bands = DataSet.Bands
        
    if isinstance(Band, int) is False:
        raise ValueError('输入波段序号必须为不大于波段总数的正整数！')
    elif (1<= Band <= Bands):
        pass
    else:
        raise ValueError(f'接受的波段序号最大值为 {Bands}，且最小值为 1 ！设置值：{Band}')
        
    try:
        Scale = float(Scale)
        if Scale < 0:
            raise
    except:
        raise ValueError(f'垂直单位与水平单位的比值(Scale)必须 >= 0，设置值：{Scale} ') from None
        
    if UseDegree == True:
        slopeFormat = "degree" 
    else:
        slopeFormat = "percent"
        
    if ZevenbergenThorne != True:
        ALG = 'Horn'
    else:
        ALG = 'ZevenbergenThorne'
        
    RCOptions = key.GenRCOptions(OutFormat)
      
    Options = gdal.DEMProcessingOptions(format = OutFormat,
                                        computeEdges = ComputeEdges,
                                        creationOptions = RCOptions,
                                        scale = Scale,
                                        slopeFormat = slopeFormat,
                                        alg = ALG,
                                        band = Band,
                                        callback = gdal.TermProgress_nocb)   
    
    gdal.DEMProcessing(OutFile, DataSet.GetGDALDataset(), "slope", options = Options)

    GenerateOVR(OutFile)

def Aspect(InFile, OutFile, OutFormat = 'GTiff', ComputeEdges = True, Band = 1, 
           ZevenbergenThorne = False, Trigonometric = False, ZeroForFlat = False):
    '''
    简介
    ----------
    坡向。从任何支持的 DEM 栅格文件计算坡向！

    参数
    ----------
    InFile: str 。输入栅格路径。

    OutFile: str。输出栅格路径。

    **可选参数
    ----------
    OutFormat = str。输出文件格式，默认为 'GTiff'。其他格式详见 rasp.ToOtherFormat 函数。
    
    ComputeEdges = bool。是否计算栅格边缘数据和无数据值附近的数据。默认（True）是，其他设置值均视为否（False）。
    
    Band = int。需要计算的波段，编号从 1 开始。默认（1）为第一个波段。
    
    ZevenbergenThorne = bool。是否改用 ZevenbergenThorne 法计算。默认（False）不使用（即采用 Horn 法计算）。不为 True 的设置均视为 Fasle。
    
    Trigonometric = bool。是否使用（三角）角度。默认（False）不使用（即使用方位角）。不为 True 的设置均视为 Fasle。
    
        方位角角度：以正北方向为 0°，依顺时针方向到目标方向线之间的水平夹角。
        
        （三角）角度：以正东方向为 0°。依逆时针针方向到目标方向线之间的水平夹角。
        
    ZeroForFlat = bool。是否将坡向为 0°的的区域赋值为 0。默认不赋值为 0 （即赋值为 NoData(-9999)）。不为 True 的设置均视为 Fasle。
   
    '''
    CheckGEOPAR(InFiles = InFile, OutFile = OutFile, RasterFormat = OutFormat) 
    if ComputeEdges != True:
        ComputeEdges = False
    
    DataSet = dataio.Open(InFile)
    Bands = DataSet.Bands
        
    if isinstance(Band, int) is False:
        raise ValueError('输入波段序号必须为不大于波段总数的正整数！')
    elif (1<= Band <= Bands):
        pass
    else:
        raise ValueError(f'接受的波段序号最大值为 {Bands}，且最小值为 1 ！设置值：{Band}')
        
    if ZevenbergenThorne != True:
        ALG = 'Horn'
    else:
        ALG = 'ZevenbergenThorne'
        
    if Trigonometric != True:
        Trigonometric = False

    if ZeroForFlat != True:
        ZeroForFlat = False
    
    RCOptions = key.GenRCOptions(OutFormat)
      
    Options = gdal.DEMProcessingOptions(format = OutFormat,
                                        computeEdges = ComputeEdges,
                                        creationOptions = RCOptions,
                                        alg = ALG,
                                        band = Band,
                                        zeroForFlat = ZeroForFlat,
                                        trigonometric = Trigonometric,
                                        callback = gdal.TermProgress_nocb)   
    
    gdal.DEMProcessing(OutFile, DataSet.GetGDALDataset(), "aspect", options = Options)

    GenerateOVR(OutFile)

def TRI(InFile, OutFile, OutFormat = 'GTiff', ComputeEdges = True, Band = 1):
    '''
    简介
    ----------
    地形耐用度指数。从任何支持的 DEM 栅格文件计算地形耐用度指数！
    
    注：地形耐用指数：中心点高程与周围点高程的差的平均值。

    参数
    ----------
    InFile: str 。输入栅格路径。

    OutFile: str。输出栅格路径。

    **可选参数
    ----------
    OutFormat = str。输出文件格式，默认为 'GTiff'。其他格式详见 rasp.ToOtherFormat 函数。
    
    ComputeEdges = bool。是否计算栅格边缘数据和无数据值附近的数据。默认（True）是，其他设置值均视为否（False）。
    
    Band = int。需要计算的波段，编号从 1 开始。默认（1）为第一个波段。
   
    '''
    CheckGEOPAR(InFiles = InFile, OutFile = OutFile, RasterFormat = OutFormat) 
    if ComputeEdges != True:
        ComputeEdges = False
    
    DataSet = dataio.Open(InFile)
    Bands = DataSet.Bands
        
    if isinstance(Band, int) is False:
        raise ValueError('输入波段序号必须为不大于波段总数的正整数！')
    elif (1<= Band <= Bands):
        pass
    else:
        raise ValueError(f'接受的波段序号最大值为 {Bands}，且最小值为 1 ！设置值：{Band}')
    
    RCOptions = key.GenRCOptions(OutFormat)
      
    Options = gdal.DEMProcessingOptions(format = OutFormat,
                                        computeEdges = ComputeEdges,
                                        creationOptions = RCOptions,
                                        band = Band,
                                        callback = gdal.TermProgress_nocb)   
    
    gdal.DEMProcessing(OutFile, DataSet.GetGDALDataset(), "TRI", options = Options)

    GenerateOVR(OutFile)

def TPI(InFile, OutFile, OutFormat = 'GTiff', ComputeEdges = True, Band = 1):
    '''
    简介
    ----------
    地形位置指数。从任何支持的 DEM 栅格文件计算地形位置指数！
    
    注：地形位置指数：中心点高程减去周围高程的平均值。

    参数
    ----------
    InFile: str 。输入栅格路径。

    OutFile: str。输出栅格路径。

    **可选参数
    ----------
    OutFormat = str。输出文件格式，默认为 'GTiff'。其他格式详见 rasp.ToOtherFormat 函数。
    
    ComputeEdges = bool。是否计算栅格边缘数据和无数据值附近的数据。默认（True）是，其他设置值均视为否（False）。
    
    Band = int。需要计算的波段，编号从 1 开始。默认（1）为第一个波段。
   
    '''
    CheckGEOPAR(InFiles = InFile, OutFile = OutFile, RasterFormat = OutFormat) 
    if ComputeEdges != True:
        ComputeEdges = False
    
    DataSet = dataio.Open(InFile)
    Bands = DataSet.Bands
        
    if isinstance(Band, int) is False:
        raise ValueError('输入波段序号必须为不大于波段总数的正整数！')
    elif (1<= Band <= Bands):
        pass
    else:
        raise ValueError(f'接受的波段序号最大值为 {Bands}，且最小值为 1 ！设置值：{Band}')
    
    RCOptions = key.GenRCOptions(OutFormat)
      
    Options = gdal.DEMProcessingOptions(format = OutFormat,
                                        computeEdges = ComputeEdges,
                                        creationOptions = RCOptions,
                                        band = Band,
                                        callback = gdal.TermProgress_nocb)   
    
    gdal.DEMProcessing(OutFile, DataSet.GetGDALDataset(), "TPI", options = Options)

    GenerateOVR(OutFile)
