# -*- coding: utf-8 -*-
"""
栅格分析函数包。
"""

from .algorithm.raan import dem as _demp
from .algorithm.raan import generalization as _gen
from .algorithm.raan import enhance as _eh
from .algorithm.raan import extract as _ex

class DEM:
    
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
        
        _demp.DEMProcessing(OutFormat).Roughness(InFile, OutFile, ComputeEdges = ComputeEdges, Band = Band)
        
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
        
        ZevenbergenThorne = bool。是否改用 'ZevenbergenThorne' 法计算。默认（False）不使用（即采用 'Horn' 法计算）。不为 True 的设置均视为 Fasle。
       
        '''
        
        _demp.DEMProcessing(OutFormat).HillShade(InFile, OutFile, ComputeEdges = ComputeEdges, Band = Band, ZFactor = ZFactor, 
                                                 Scale = Scale, Azimuth = Azimuth, Altitude = Altitude, Combined = Combined, 
                                                 ZevenbergenThorne = ZevenbergenThorne)
        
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
        
        ZevenbergenThorne = bool。是否改用 'ZevenbergenThorne' 法计算。默认（False）不使用（即采用 'Horn' 法计算）。不为 True 的设置均视为 Fasle。
       
        '''  
        
        _demp.DEMProcessing(OutFormat).Slope(InFile, OutFile, ComputeEdges = ComputeEdges, Band = Band, Scale = Scale,
                                             UseDegree = UseDegree, ZevenbergenThorne = ZevenbergenThorne)        
    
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
        
        ZevenbergenThorne = bool。是否改用 'ZevenbergenThorne' 法计算。默认（False）不使用（即采用 'Horn' 法计算）。不为 True 的设置均视为 Fasle。
        
        Trigonometric = bool。是否使用（三角）角度。默认（False）不使用（即使用方位角）。不为 True 的设置均视为 Fasle。
        
            方位角角度：以正北方向为 0°，依顺时针方向到目标方向线之间的水平夹角。
            
            （三角）角度：以正东方向为 0°。依逆时针针方向到目标方向线之间的水平夹角。
            
        ZeroForFlat = bool。是否将坡向为 0°的的区域赋值为 0。默认不赋值为 0 （即赋值为 NoData(-9999)）。不为 True 的设置均视为 Fasle。
       
        '''
        
        _demp.DEMProcessing(OutFormat).Aspect(InFile, OutFile, ComputeEdges = ComputeEdges, Band = Band, ZevenbergenThorne = ZevenbergenThorne, 
                                              Trigonometric = Trigonometric, ZeroForFlat = ZeroForFlat)
    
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
        
        _demp.DEMProcessing(OutFormat).TRI(InFile, OutFile, ComputeEdges = ComputeEdges, Band = Band)
    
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
        _demp.DEMProcessing(OutFormat).TPI(InFile, OutFile, ComputeEdges = ComputeEdges, Band = Band)


class Kernel:
    
    
    def Aggregate(InFile, OutFile, KernelSize = 3, Method = 'Max', OutFormat = 'GTiff'):
        '''
        简介
        ----------
        栅格聚合。生成低分辨率栅格。

        参数
        ----------
        InFile: str 。输入栅格路径。

        OutFile: str。输出栅格路径。

        **可选参数
        ----------
        KernelSize = int。像元系数。输出栅格分辨率会缩小 KernelSize 倍。默认为 3 。
        
        Method = str。聚合方法。指出确定每个输出像元值的方式。默认取最大值（Max）。
        
            *此外还支持：Mean（均值） ， Min（最小值），Sum（求和），Median（中值），Prod（乘积）。
        
        OutFormat = str。输出文件格式，默认为 'GTiff'。其他格式详见 rasp.ToOtherFormat 函数。
        
        **相关函数
        ----------
        rasp.Resample
        
        '''
        _gen.COMCalculation(InFile, OutFile, OutFormat).Aggregate(KernelSize, Method)
    
    
    def GeneralFilter(InFile, OutFile, KernelSize = 3, Method = 'Median', OutFormat = 'GTiff'):
        '''
        简介
        ----------
        普通滤波。对影像进行普通滤波处理。

        参数
        ----------
        InFile: str 。输入栅格路径。

        OutFile: str。输出栅格路径。

        **可选参数
        ----------
        KernelSize = int。滤波核大小。默认为 3（× 3）。
        
        Method = str。滤波方法。默认中值滤波（Median）。
        
            *此外还支持：Mean（均值滤波），Min（最小值滤波），Sum（求和滤波），Max（最大值滤波）。
        
        OutFormat = str。输出文件格式，默认为 'GTiff'。其他格式详见 rasp.ToOtherFormat 函数。
        
        **相关函数
        ----------
        math.Kernel.GeneralFilter

        '''
        _eh.IMCalculation(InFile, OutFile, OutFormat).GeneralFilter(KernelSize, Method)    
        
    def GaussFilter(InFile, OutFile, KernelSize = 3, OutFormat = 'GTiff'):
        '''
        简介
        ----------
        高斯滤波。利用高斯核对影像进行滤波处理。

        参数
        ----------
        InFile: str 。输入栅格路径。

        OutFile: str。输出栅格路径。

        **可选参数
        ----------
        KernelSize = int。滤波核大小。默认为 3（× 3）。
        
        OutFormat = str。输出文件格式，默认为 'GTiff'。其他格式详见 rasp.ToOtherFormat 函数。
        
        **相关函数
        ----------
        math.Kernel.GaussFilter

        '''
        _eh.IMCalculation(InFile, OutFile, OutFormat).GaussFilter(KernelSize) 
    
class Extraction:  
    
    def Isopleth(InFile, OutFile, Band = 1, Interval = 50, Base = 0, OutFormat = 'ESRI Shapefile'):
        '''
        简介
        ----------
        等值线。生成数量指标值相等的各点连成的平滑曲线。

        参数
        ----------
        InFile: str 。输入栅格路径。

        OutFile: str。输出矢量路径。

        **可选参数
        ----------
        Band = int。需要计算的波段，编号从 1 开始。默认（1）为第一个波段。

        Interval = float。等值线间隔。默认为 50。

        Base = float。相对于间隔起始零点的偏移量。默认为 0。
        
        OutFormat = str。输出文件格式，默认为 'ESRI Shapefile'。其他格式详见 vesp.ToOtherFormat 函数。

        '''

        _ex.EToVProcessing(OutFormat).Isopleth(InFile, OutFile, Band, Interval, Base) 


