# -*- coding: utf-8 -*-
"""
气候指数。
"""

from ..core.iplib import np, stats
from ..core.arrpro import ToNumArraysWithSameShape
from ..core.check import ValueType

from .utils import ParameterFitting, DataPreparation, GetDistribution, UAxisInit


class Indices(DataPreparation):
    
    def __init__(self, Data, Axis = None, Scale = 1, Periodicity = 12):
        ''''''
        ## 0. 普通参数
        self.Scale = ValueType(Scale, 'uint')
        self.Periodicity = ValueType(Periodicity, 'pint')

        self.FitPars = None
        
        ## 1. 准备数据
        super().__init__(Data, Axis)
        
        self.Data = self.SumScale(self.Scale)
        
    def _ReshapeAndExtend(self):
        '''更改输入数据维度为 （Axis / Periodicity, Periodicity, N），并补充末尾缺失数据'''
        # 交换设置轴到 0 
        if self.Data.ndim > 1:
            Data = np.swapaxes(self.Data, 0, self.Axis)
        else:
            Data = np.expand_dims(self.Data, -1)
        
        # 填充不足 Data.shape[0] / Periodicity
        B = Data.shape[0] % self.Periodicity
        self.AddRows = 0 if B == 0 else self.Periodicity - B
        
        Pad = [(0, self.AddRows)] + [(0, 0)] * (Data.ndim - 1)
        Data = np.pad(Data, Pad, mode = "constant", constant_values = np.nan)
        
        # 更改为目标维度（3维）
        PeriodicityTimes = Data.shape[0] // self.Periodicity 
        
        Data = Data.reshape(PeriodicityTimes, self.Periodicity, *Data.shape[1:])   

        return Data
         
    def _RestoreReshapeAndExtend(self, ScaleData):
        '''对 _ReshapeAndExtend 修改的维度和数据进行还原'''
        # 还原为原始维度（2维）
        ScaleData = ScaleData.reshape(np.prod(ScaleData.shape[:2]), *ScaleData.shape[2:])

        # 去除尾部填充值
        ScaleData = ScaleData[:len(ScaleData) - self.AddRows]

        ScaleData = np.swapaxes(ScaleData, self.Axis, 0).reshape(self.Data.shape)
        
        return ScaleData   

    def AutoFit(self, Distribution = 'Gamma', FitMethod = 'MLE', Calibration = None):
        '''自动拟合参数'''

        if getattr(Probabilities, Distribution, False) == False:
            PFs = [pf for pf in dir(Probabilities) if '_' not in pf]
            raise TypeError(f"Unsupported fitting method:'{Distribution}'. Please select one from: {PFs}.") from None
            
        FitData = self._ReshapeAndExtend()
        
        # 1. 计算累积概率
        Prob = Probabilities(FitData, 0, FitMethod = FitMethod, Calibration = Calibration)
            
        ProResult = getattr(Prob, Distribution)()
        
        if self.Periodicity == 1:
            ProResult = np.expand_dims(ProResult, 1)
            
        # 2.生成结果
        OutInScale = stats.norm.ppf(ProResult)

        # 3.还原数据
        OutInScale = self._RestoreReshapeAndExtend(OutInScale)    
        
        return OutInScale
    
        
        
        

class Probabilities:
    '''计算累积分布概率'''
    
    def __init__(self, Data, Axis, FitMethod = 'MLE', Calibration = None):

        self.Data, self.Axis = UAxisInit(Data, Axis)
        
        if getattr(ParameterFitting, FitMethod, False) == False:
            PFs = [pf for pf in dir(ParameterFitting) if '_' not in pf]
            raise TypeError(f"Unsupported fitting method:'{FitMethod}'. Please select one from: {PFs}.") from None
            
        if Calibration is None:
            self.Slice = slice(None)
        else:
            if isinstance(Calibration, slice):
                self.Slice = Calibration
            else:
                try:
                    Calibration = [int(c) for c in Calibration]
                    self.Slice = slice(*Calibration)
                except:
                    raise ValueError(f'Incorrect calibration interval: {Calibration}!') from None

        self.FitMethod = FitMethod
  
    def _FitPars(self, MakePositive = True):
        '''gamma 分布累积概率'''
        
        FitData = self.Data[self.Slice]
        if MakePositive == True:
            if np.nanmin(FitData) < 0:
                FitData = FitData + np.abs(np.nanmin(FitData)) * 2
                        
        PF = ParameterFitting(FitData, self.Axis)
        Pars = getattr(PF, self.FitMethod)()
        
        return Pars
    
    def Gamma(self):
        '''gamma 分布累积概率'''
    
        # 计算 0 值概率并填充 0 值 为 NaN
        Zeros = (self.Data == 0).sum(axis = self.Axis, keepdims = True)
        ProOfZero = Zeros / self.Data.shape[self.Axis]
        self.Data[self.Data == 0] = np.nan
        
        Pars = self._FitPars()
        if len(Pars) == 3:
            Alpha, Beta = Pars[0], Pars[1]
        else:
            Alpha, Beta = Pars

        # 使用gamma CDF 查找 gamma 概率值
        GammaPro = stats.gamma.cdf(self.Data, a = Alpha, scale = Beta)
        
        GammaPro = ProOfZero + (1 - ProOfZero) * GammaPro
        
        return GammaPro
    
    def LogLogistic(self):
        '''Log-Logistic 分布累积概率'''
        Pars = self._FitPars(MakePositive = False)
        
        if len(Pars) == 3:
            Alpha, Beta, Gamma1 = Pars
        else:
            Alpha, Beta, Gamma1 = *Pars, 0

        LogLogisticPro = 1 / (1 + (Alpha / (self.Data - Gamma1)) ** Beta)
        # Probabilities = stats.fisk.cdf(PF.Data, Beta, loc = Gamma1, scale = Alpha)

        return LogLogisticPro

    def Pearson3(self):
        '''pearson III 分布累积概率'''  
        
        Pars = self._FitPars()
        if len(Pars) == 3:
            Scale, Skew, Loc = Pars
        else:
            Scale, Skew, Loc = *Pars, 0

        Alpha = 4.0 / (Skew ** 2)
        MINPossible = Loc - ((Alpha * Scale * Skew) / 2.0)

        Zeros = (self.Data == 0).sum(axis = self.Axis, keepdims = True)
        ProOfZero = Zeros / self.Data.shape[self.Axis]

        Pearson3Pro = stats.pearson3.cdf(self.Data, Skew, Loc, Scale)

        Pearson3Pro[(self.Data < 0.0005) & (ProOfZero > 0.0)] = 0.0
        Pearson3Pro[(self.Data < 0.0005) & (ProOfZero <= 0.0)] = 0.0005

        Pearson3Pro[(self.Data <= MINPossible) & (Skew >= 0)] = 0.0005
        Pearson3Pro[(self.Data >= MINPossible) & (Skew < 0)] = 0.9995
        
        Pearson3Pro = ProOfZero + (1.0 - ProOfZero) * Pearson3Pro

        return Pearson3Pro

#################################### 累积概率计算
def GammaCP(Data, Axis):
    '''gamma 分布累积概率'''
    if np.nanmin(Data) < 0:
        Data = Data + np.abs(np.nanmin(Data)) * 2    
        # Data = Data + 1000

    PF = ParameterFitting(Data, Axis = Axis)
    Data = PF.Data
    Axis = PF.Axis

    # 计算 0 值概率并填充 0 值 为 NaN
    Zeros = (Data == 0).sum(axis = Axis, keepdims = True)
    ProbabilitiesOfZero = Zeros / Data.shape[Axis]
    Data[Data == 0] = np.nan

    Alphas, Betas = ParameterFitting(Data, Axis = Axis).MLE()
    # 使用gamma CDF 查找 gamma 概率值
    GammaProbabilities = stats.gamma.cdf(Data, a = Alphas, scale = Betas)
    
    Probabilities = ProbabilitiesOfZero + (1 - ProbabilitiesOfZero) * GammaProbabilities
    
    return Probabilities 

def LogLogisticCP(Data, Axis):
    '''Log-Logistic 分布累积概率'''
    PF = ParameterFitting(Data, Axis)
    Alpha, Beta, Gamma1 = PF.LMoment()
     
    Probabilities = 1 / (1 + (Alpha / (PF.Data - Gamma1)) ** Beta)
    
    # 由于 scipy 对 non 值处理过于简单，这里不使用 scipy 的函数
    # Probabilities = stats.fisk.cdf(PF.Data, Beta, loc = Gamma1, scale = Alpha)

    return Probabilities

def Pearson3CP(Data, Axis):
    '''pearson III 分布累积概率'''
    if np.nanmin(Data) < 0:
        Data = Data + np.abs(np.nanmin(Data)) * 2    

    PF = ParameterFitting(Data, Axis)
    Data = PF.Data
    Axis = PF.Axis  

    Scale, Skew, Loc = PF.LMoment2()

    Alpha = 4.0 / (Skew ** 2)
    MINPossible = Loc - ((Alpha * Scale * Skew) / 2.0)
    
    Zeros = (Data == 0).sum(axis = Axis, keepdims = True)
    ProbabilitiesOfZero = Zeros / Data.shape[Axis]

    Probabilities = stats.pearson3.cdf(Data, Skew, Loc, Scale)

    Probabilities[(Data < 0.0005) & (ProbabilitiesOfZero > 0.0)] = 0.0
    Probabilities[(Data < 0.0005) & (ProbabilitiesOfZero <= 0.0)] = 0.0005

    Probabilities[(Data <= MINPossible) & (Skew >= 0)] = 0.0005
    Probabilities[(Data >= MINPossible) & (Skew < 0)] = 0.9995

    Probabilities = ProbabilitiesOfZero + (1.0 - ProbabilitiesOfZero) * Probabilities

    return Probabilities

def _ReshapeAndExtend(Data, Axis, Periodicity):
    '''更改输入数据维度为 （Axis / Periodicity, Periodicity, N），并补充末尾缺失数据'''
    # 交换设置轴到 0 
    if Data.ndim > 1:
        Data = np.swapaxes(Data, 0, Axis)
        S = Data.shape
        S0, S1 = S[0], np.prod(S[1:], dtype = int)
        Data = Data.reshape((S0, S1))
    else:
        Data = np.expand_dims(Data, -1)
    
    # 填充不足 Data.shape[0] / Periodicity
    B = Data.shape[0] % Periodicity
    PW = 0 if B == 0 else Periodicity - B
    
    Data = np.pad(Data, ((0, PW), (0,0)), mode = "constant", constant_values = np.nan)
    
    # 更改为目标维度（3维）
    PeriodicityTimes = Data.shape[0] // Periodicity 
    
    return Data.reshape(PeriodicityTimes, Periodicity, Data.shape[1])

def _RestoreReshapeAndExtend(Data, Axis, Shape):
    '''对 _ReshapeAndExtend 修改的维度和数据进行还原'''
    # 还原为原始维度（2维）
    Data = Data.reshape(np.prod(Data.shape[:2]), *Data.shape[2:])

    # 去除尾部填充值
    Data = Data[:Shape[Axis]]

    # 还原到初始状态
    SHP = list(Shape)
    SHP.pop(Axis)
    SHP = [Shape[Axis]] + SHP

    Data = Data.reshape(SHP)
    Data = np.swapaxes(Data, Axis, 0)
    
    return Data

############### 不同的计算方式
def _Fit(WBInScale, Periodicity, Distribution):
    '''计算标准化指数'''
    # 1.计算累积概率
    Probabilities = eval(f'{Distribution}CP')(WBInScale, 0)
    if Periodicity == 1:
        Probabilities = np.expand_dims(Probabilities, 1)
        
    # 2.生成结果
    OutInScale = stats.norm.ppf(Probabilities)
    
    return OutInScale

def _API(WBInScale, Axis):
    '''计算距平指数'''
    # 1.计算平均值或趋势值
    Mean = np.nanmean(WBInScale, axis = Axis, dtype = np.float64, keepdims = True)
    
    # 4.生成结果
    OutInScale = (WBInScale - Mean) / Mean
    
    return OutInScale

############### 计算结果
def _Compute(Data, Axis, Scale, Periodicity, Distribution):
    '''自动计算'''   
    Periodicity = ValueType(Periodicity, 'pint')
    
    # 0.数据准备
    DP = DataPreparation(Data, Axis) 
    Data = DP.Data
    SHP = Data.shape
    Axis = DP.Axis
    
    # 1.计算尺度
    WBInScale = DP.SumScale(Scale)
    if not (SHP[Axis] > Periodicity) and (SHP[Axis] > Scale):
        return np.full(WBInScale.shape, np.nan)

    # 2.更改输入数据维度为 （Axis / Periodicity, Periodicity, N）
    WBInScale = _ReshapeAndExtend(WBInScale, Axis, Periodicity)

    # 3.生成结果
    if Distribution == 'API':
        OutInScale = _API(WBInScale, Axis)
    else:
        OutInScale = _Fit(WBInScale, Periodicity, Distribution)

    # 4.还原数据
    OutInScale = _RestoreReshapeAndExtend(OutInScale, Axis, SHP)    
    
    return OutInScale
    
#################################### SPEI
def SPEI(PRE, PET, Axis = None, Scale = 1, Periodicity = 12, Distribution = 'LogLogistic'):
    '''计算SPEI'''
    Distribution = GetDistribution(Distribution)
    PRE, PET = ToNumArraysWithSameShape(PRE, PET)

    WB = np.subtract(PRE, PET, dtype = PRE.dtype)
    
    SPEIInScale = _Compute(WB, Axis, Scale, Periodicity, Distribution)
    
    return SPEIInScale

#################################### SPI
def SPI(PRE, Axis = None, Scale = 1, Periodicity = 12, Distribution = 'Gamma'):
    '''计算 SPI'''
    Distribution = GetDistribution(Distribution)
    SPIInScale = _Compute(PRE, Axis, Scale, Periodicity, Distribution)
    
    return SPIInScale

#################################### PAP
def PAP(PRE, Axis = None, Scale = 1, Periodicity = 12):
    '''降水距平百分率'''
    PAPInScale = _Compute(PRE, Axis, Scale, Periodicity, 'API') 
    
    return PAPInScale
