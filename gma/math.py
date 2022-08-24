# -*- coding: utf-8 -*-
"""
一些数学运算的相关算法。
"""

import gma.algorithm.mathematics as _gmams
import gma.algorithm.arrmt.kernel as _kn
import gma.algorithm.arrmt.filter as _fl

def ToNumericArray(Data):
    '''
    简介
    ----------
    【转换为数字型数组】。强制将输入数据转为数字型数组，无法转换的值将会被修改为 nan。

    参数
    ----------
    Data: 所有数据类型。需要转换的数据。
    
    返回
    ----------
    类型: array。    

    '''
    
    return _gmams.ToNumericArray(Data)


def MKMutationTest(Data, Axis = None):
    '''
    简介
    ----------
    【Mann-Kendall 突变检验】。基于 Mann-Kendall 方法对时间序列数据进行突变检验。

    参数
    ----------
    Data: 所有数据类型。需要检验的数据。
    
    **可选参数
    ----------
    Axis = int。计算轴。如果不设置（None），多维数据会将所有数据展开到一维计算。
    
    返回
    ----------
    类型: namedtuple。

    '''
    
    return _gmams.MKMutationTest(Data, Axis)


def FillNoData(Data, FillValue = None, Method = 'linear', Axis = None, **kwargs):
    '''
    简介
    ----------
    对缺失值或异常值值进行【插补】。

    参数
    ----------
    Data: list, tuple, Series, DataFrame 或 array。需要插补的数据。

    **可选参数
    ----------
    FillValue = float 或 list。标记需要进行插补的缺失值。可为数字（float）或数字列表（list）。默认不标记缺失值（None）。

        注：1.当 FillValue 为列表时，列表内所有值都将被插补。2.数据内原有的NAN、INF以及不能被转化为数字的字符串等异常值也将被插补。

    Method = str。插补方法。默认线性插值（'linear'）。其他的插补方法还包括：

        'time'（时间）, 'index'（索引）, 'values'（序列值）, 'pad'（前向填充）, 'nearest'（最邻近）, 
        'zero'（零值）, 'slinear'（滑动线性）, 'quadratic'（2次插值）, 'cubic'（3次插值）, 'spline'（样条函数）,
        'barycentric'（重心）, 'polynomial'（分段多项式）, 'from_derivatives'（衍生）, 'krogh'（克罗格）, 
        'piecewise_polynomial'（分段多项式）,'pchip'（分段三次Hermite多项式插值）, 'akima'（akima光滑插值）, 
        'cubicspline'（3次样条）。

    Axis = int。数据插补使用的轴。默认（None）数据小于 3 维以第 1 个维度为轴，高于 3 维以倒数第 3 个维度为轴。

    **kwargs。传递给插值函数的其他参数。例如： Method 为 'polynomial' 或 'spline' 需要设置 order(阶数)，默认阶数为 3。

    返回
    ----------
    类型: Series，DataFrame 返回输入类型；list, tuple, array 返回 array。

    '''
    return _gmams.FillNoData(Data, FillValue = FillValue, Method = Method, Axis = Axis, **kwargs)

class Smooth:
    '''
    类简介
    ----------
    数据平滑（滤波）。

    初始化
    ----------
    Data: 1D data。需要平滑的 1 维数据。

    WindowSize: int。平滑窗口大小。必须为正奇数。

    Times = int。平滑次数。默认平滑 1 次。
    
    Axis = int。数据平滑使用的轴。默认（None）数据小于 3 维以第 1 个维度为轴，高于 3 维以倒数第 3 个维度为轴。

    '''

    def __init__(self, Data, WindowSize, Times = 1, Axis = None):  
        
        self._SmoothM = _gmams.Smooth(Data, WindowSize, Times, Axis)
        
    def SavitzkyGolay(self, Polyorder = 2, Delta = 1, Mode = 'interp'):
        '''
        简介
        ----------
        【Savitzky-Golay】。利用 SavitzkyGolay 方法对数据进行平滑。

        **可选参数
        ----------
        Polyorder = int。平滑多项式阶数。默认为 2 。

        Delta = float。将应用过滤器的样本间距。默认为 1。

        Mode = str。边缘数据处理方法。默认为插补（'interp'）。

            其他方法：'mirror', 'nearest', 'wrap'。

        返回
        ----------
        类型: array。

        '''
        
        return self._SmoothM.SavitzkyGolay(Polyorder, Delta, Mode)

    def MovingAverage(self, Mode = 'nearest'):
        '''
        简介
        ----------
        【滑动平均】平滑。

         **可选参数
        ----------
        Mode = str。边缘数据处理方法。默认采用最近数据填充（'nearest'）。

            其他方法：'mirror', 'interp', 'wrap'。

        返回
        ----------
        类型: array。

        '''

        return self._SmoothM.MovingAverage(Mode)

class Evaluation:
    '''
    类简介
    ----------
    数据评估。

    初始化
    ----------
    Measure: list。实测数据。

    Simulation: list。模拟数据。
    
    Axis = int。数据评估使用的轴。如果不设置（None），多维数据会将所有数据展开到一维计算。

    '''
    def __init__(self, Measure, Simulation, Axis = None):

        self._EvaluationM = _gmams.Evaluation(Measure, Simulation, Axis)

    def RMSE(self):
        '''均方根误差'''
        return self._EvaluationM.RMSE()

    def NRMSE(self):
        '''归一化均方根误差'''
        return self._EvaluationM.NRMSE()

    def D(self):
        '''D指标'''
        return self._EvaluationM.D()

    def CORR(self, Method = 'pearson'):
        '''
        【相关系数和显著性水平】
        -------

        **可选参数
        -------
        Method = str。默认计算皮尔逊相关（pearson）。其他支持的方法为：
        
            kendall（肯德尔秩相关），spearman（斯皮尔曼相关）。
            
        返回
        -------
        类型：tuple
        
        '''
        return self._EvaluationM.CORR(Method)
        
    def R2(self):
        '''决定系数'''
        return self._EvaluationM.R2()

    def MaxAE(self):
        '''最大绝对误差'''
        return self._EvaluationM.MaxAE()

    def Select(self, Method = 'ALL'):
        '''
        【选择方法】。按选择的方法返回结果。
        -------

        **可选参数
        -------
        Method = str, list, tuple 或 set。默认为输出所有方法的结果（'ALL'）。也可为：

            1、list, tuple 或 set: 列表内所有方法（ Evaluation 已经定义过算法）的结果。

            2、str: 单个评价方法（Evaluation 已经定义过算法，例如'RMSE'）的结果。
        
            注意：选择的方法只支持默认的可选参数。例如 CORR，其计算相关系数的方法只能为 pearson，不能传入其他方法。
            
        返回
        -------
        类型：dict。{方法：结果，...}。

        '''

        return self._EvaluationM.Select(Method)

    def Methods():
        '''【记录方法】。记录 Evaluation 类中所有的评估方法。'''
        return _gmams.Evaluation.Methods()

class Kernel:
    
    def Aggregate(Data, KernelSize = 3, NoData = None, Axis = None, Method = 'Max'):
        '''
        简介
        ----------
        数组聚合。生成缩小后数组。

        参数
        ----------
        Data: 所有数据类型。需要计算的数据。

        **可选参数
        ----------
        KernelSize = int。缩放系数。输出数组会缩放 KernelSize 倍。默认为 3 。
        
        NoData = float。输入数组中的无效值。此值不会参与聚合计算，默认自动设置（None）。
        
        Axis = int 或 list。计算轴。默认自动扩展到所有轴（None）。
        
        Method = str。聚合方法。指出确定每个输出像元值的方式。默认取最大值（Max）。
        
            *此外还支持：Mean（均值）， Min（最小值），Sum（求和），Median（中值）。
            
        **返回
        ----------
        类型：array。
               
        '''
        
        return _kn.KOperation(Data, KernelSize, NoData, Axis).Aggregate(Method)
    
    
    def GeneralFilter(Data, KernelSize = 3, NoData = None, Axis = None, EdgeEXPMode = 'Edge', Method = 'Mean'):
        '''
        简介
        ----------
        普通滤波。对数组进行普通滤波处理。

        参数
        ----------
        Data: 所有数据类型。需要计算的数据。

        **可选参数
        ----------
        KernelSize = int。滤波核大小。默认为 3 。
        
        NoData = float。输入数组中的无效值。此值不会参与滤波计算，默认自动设置（None）。
        
        Axis = int 或 list。计算轴。默认自动扩展到所有轴（None）。
        
        EdgeEXPMode = str 或 float。边缘数据扩展方法。默认使用边缘值扩展（'Edge'）。
        
            *此外还支持：'Edge'，'Linear_Ramp'，'Maximum'，'Mean'，'Median'，'Minimum'，            
            'Reflect'，'Symmetric'，'Wrap'，'Empty'。
            
            *若配置为常数，则用此常数扩展。
        
        Method = str。滤波方法。指出确定每个输出像元值的方式。默认取均值（Mean）。
        
            *此外还支持：Mean（均值） ， Min（最小值），Sum（求和），Median（中值）。
            
        **返回
        ----------
        类型：array。
               
        '''
        
        return _fl.FOperation(Data, KernelSize, NoData, Axis, EdgeEXPMode).GeneralFilter(Method)
    
    def GaussFilter(Data, KernelSize = 3, NoData = None, Axis = None, EdgeEXPMode = 'Edge', Sigma = 1, NSRange = 1):
        '''
        简介
        ----------
        高斯滤波。利用高斯核对数组进行滤波处理。

        参数
        ----------
        Data: 所有数据类型。需要计算的数据。

        **可选参数
        ----------
        KernelSize = int。滤波核大小。默认为 3 。
        
        NoData = float。输入数组中的无效值。此值不会参与滤波计算，默认自动设置（None）。
        
        Axis = int 或 list。计算轴。默认自动扩展到所有轴（None）。
        
        EdgeEXPMode = str 或 float。边缘数据扩展方法。默认使用边缘值扩展（'Edge'）。
        
            *此外还支持：'Edge'，'Linear_Ramp'，'Maximum'，'Mean'，'Median'，'Minimum'，            
            'Reflect'，'Symmetric'，'Wrap'，'Empty'。
            
            *若配置为常数，则用此常数扩展。
        
        Sigma = float。生成高斯滤波核的标准差。默认为 1。
        
        NSRange = float。生成高斯滤波核的范围。默认为高斯分布 ± 1 个标准差内。
            
        **返回
        ----------
        类型：array。
               
        '''
        
        return _fl.FOperation(Data, KernelSize, NoData, Axis, EdgeEXPMode).GaussFilter(Sigma, NSRange)