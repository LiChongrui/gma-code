# -*- coding: utf-8 -*-

from osgeo import gdal, ogr, osr, gdal_array
from gma.algorithm import dataio 
from gma.relation import key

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

def HillShade(InFile, OutFile, OutFormat = 'GTiff', ComputeEdges = True, Band = 1, ZFactor = 1.0, Scale = 1.0,
              Azimuth = 315.0, Altitude = 45.0, Combined = False, ALG = 'Horn'):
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
    
    ALG = str。计算方法。默认 Horn 法。也可为 ZevenbergenThorne 法。其他设置均认为是 Horn 法。
   
    '''
     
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
        raise ValueError(f'光线方位角(Azimuth)必须满足 0 <= Azimuth <= 360，设置值：{Azimuth} ') from None  
        
    try:
        Altitude = float(Altitude)
        if Altitude < 0:
            raise
    except:
        raise ValueError(f'光线高度角(Altitude)必须 >= 0，设置值：{Altitude} ') from None
        
    if Combined != True:
        Combined = False
        
    if ALG not in ['ZevenbergenThorne', 'Horn']:
        ALG = 'Horn'
        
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

# def Slope(InFile, OutFile, OutFormat = 'GTiff'):
#     '''坡度'''

# def Aspect(InFile, OutFile, OutFormat = 'GTiff'):
#     '''坡向'''

# def ColorRelief(InFile, OutFile, OutFormat = 'GTiff'):
#     '''色彩渲染'''

# def TRI(InFile, OutFile, OutFormat = 'GTiff'):
#     '''地形位置指数：中心点高程减去周围高程的平均值。'''

# def TPI(InFile, OutFile, OutFormat = 'GTiff'):
#     '''地形耐用指数：中心点高程与周围点高程的差的平均值。'''

