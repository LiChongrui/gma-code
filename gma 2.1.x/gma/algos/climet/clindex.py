# -*- coding: utf-8 -*-
"""
气候指数。
"""

from .base import np, stats, ToNumArraysWithSameShape, ValueType

from .utils import ParameterFitting, DataPreparation, UAxisInit

#################################### SPEI
def SPEI(PRE, PET, Axis = None, Scale = 1, Periodicity = 12, Distribution = 'LogLogistic',
         FitMethod = 'LMoment', Calibration = None):
    '''计算 标准化降水蒸散指数！'''

    PRE, PET = ToNumArraysWithSameShape(PRE, PET)

    WB = np.subtract(PRE, PET, dtype = PRE.dtype)
    
    CalIndices = Indices(WB, Axis, Scale, Periodicity)
    
    SPIResult = CalIndices.AutoFit(Distribution, FitMethod, Calibration)

    return SPIResult

#################################### PAP
def PAP(PRE, Axis = None, Scale = 1, Periodicity = 12):
    '''计算 降水距平百分率！'''
    
    CalIndices = Indices(PRE, Axis, Scale, Periodicity)

    PAPInScale = CalIndices.Percentage()
    
    return PAPInScale

#################################### PAP
def PCI(PRE, Axis = None, Scale = 1, Periodicity = 12):
    '''相对 降水聚集度指数！'''
    
    CalIndices = Indices(PRE, Axis, Scale, Periodicity)

    PCIInScale = CalIndices.Concentration()
    
    return PCIInScale


#################################### SPI
def SPI(PRE, Axis = None, Scale = 1, Periodicity = 12, Distribution = 'Gamma', 
        FitMethod = 'MLE', Calibration = None):   
    '''计算 标准化降水指数！'''
    CalIndices = Indices(PRE, Axis, Scale, Periodicity)
    
    SPIResult = CalIndices.AutoFit(Distribution, FitMethod, Calibration)

    return SPIResult

#################################### SPI
def RMI(PRE, PET, Axis = None, Scale = 1):   
    '''计算 相对湿润度指数！'''
    
    PRE, PET = ToNumArraysWithSameShape(PRE, PET)
    
    if Scale != 1:
        PRE = DataPreparation(PRE, Axis).SumScale(Scale)
        PET = DataPreparation(PET, Axis).SumScale(Scale)
    
    MIResult = (PRE - PET) / PET

    return MIResult

#################################### SPI
def SWAP(PRE, a = 0.9, N = 44, Axis = None, Scale = 1, Periodicity = 365, Distribution = 'Gamma', 
        FitMethod = 'MLE', Calibration = None):   
    
    '''计算 标准化加权平均降水量 指数！'''
    
    CalIndices = Indices(PRE, Axis, Scale, Periodicity)

    # 加权重建数据(WAP)
    omega = (1 - a) * a ** np.arange(N + 1)/(1 - a ** (N + 1)) 
    
    CalIndices.Data = CalIndices.Convolve(omega, method = 'direct', FitConstant = 0)  

    # 按照 SPI 方式计算结果
    SWAPResult = CalIndices.AutoFit(Distribution, FitMethod, Calibration)

    return SWAPResult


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
        self.DataShape = list(self.Data.shape)
        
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

        ScaleData = np.swapaxes(ScaleData, self.Axis, 0).reshape(self.DataShape)
        
        return ScaleData      
         
    
    def Percentage(self):
        '''百分率指数'''
        ReData = self._ReshapeAndExtend()
        
        Mean = np.nanmean(ReData, axis = 0, keepdims = True)

        PAPInScale = (ReData - Mean) / Mean

        OutInScale = self._RestoreReshapeAndExtend(PAPInScale)    

        return OutInScale      
    
    def Concentration(self):
        '''聚集度指数'''
        ReData = self._ReshapeAndExtend()
        
        SqSum = np.sum(ReData ** 2, axis = 1, keepdims = True)
        
        SumSq = np.sum(ReData, axis = 1, keepdims = True) ** 2

        PAPInScale = SqSum / SumSq # * 100
        
        ### 重建数组据形状
        self.DataShape[self.Axis] = PAPInScale.shape[0]
        self.AddRows = 0
        
        # print(ReData.shape, PAPInScale.shape)
        
        OutInScale = self._RestoreReshapeAndExtend(PAPInScale)    

        return  OutInScale  
        
    def AutoFit(self, Distribution = 'Gamma', FitMethod = 'MLE', Calibration = None):
        '''自动拟合参数'''

        if getattr(Probabilities, Distribution, False) == False:
            PFs = [pf for pf in dir(Probabilities) if '_' not in pf]
            raise TypeError(f"Unsupported fitting method:'{Distribution}'. Please select one from: {PFs}.") from None
            
        ReData = self._ReshapeAndExtend()
        
        # 1. 计算累积概率
        Prob = Probabilities(ReData, 0, FitMethod = FitMethod, Calibration = Calibration)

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
        '''拟合参数'''
        if MakePositive == True: ## 使数据均为 正数
            MinD = np.nanmin(self.Data, axis = self.Axis, keepdims = True)
            
            MDV = MinD.min()
            if MDV < 0:
                if MDV < -10000:
                    self.Data[self.Data < -10000] = -10000
                    MinD[MinD < -10000] = -10000
                
                MinD[MinD > 0] = 0
                
                self.Data = self.Data + np.abs(MinD) * 2
                
        FitData = self.Data[self.Slice]
        
        PF = ParameterFitting(FitData, self.Axis)
        Pars = getattr(PF, self.FitMethod)()
        
        #### 统一处理为3参数
        if len(Pars) == 3:
            P1, P2, P3 = Pars
        else:
            P1, P2 = Pars
            P3 = 0
        
        return P1, P2, P3
    
    def Gamma(self):
        '''gamma 分布累积概率'''
    
        # 计算 0 值概率并填充 0 值 为 NaN
        Zeros = (self.Data == 0).sum(axis = self.Axis, keepdims = True)
        ProOfZero = Zeros / self.Data.shape[self.Axis]
        self.Data[self.Data == 0] = np.nan
        
        Alpha, Beta, Loc = self._FitPars()#[:2]

        # 使用gamma CDF 查找 gamma 概率值
        GammaPro = stats.gamma.cdf(self.Data, a = Alpha, scale = Beta, loc = Loc)
        
        GammaPro = ProOfZero + (1 - ProOfZero) * GammaPro

        return GammaPro
    
    def LogLogistic(self):
        '''Log-Logistic 分布累积概率'''
        Alpha, Beta, Gamma1 = self._FitPars(MakePositive = False)

        LogLogisticPro = 1 / (1 + (Alpha / (self.Data - Gamma1)) ** Beta)
        # Probabilities = stats.fisk.cdf(self.Data, Beta, loc = Gamma1, scale = Alpha)

        return LogLogisticPro

    def Pearson3(self):
        '''pearson III 分布累积概率'''  
        
        Scale, Skew, Loc = self._FitPars()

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
    