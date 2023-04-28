# -*- coding: utf-8 -*-
"""
"""
from ..core.iplib import np, pd
from ..core.arrpro import ToNumericArray, ToArrays, ToNumArraysWithSameShape
from .utils import DataPreparation, IsLeap

from .static import ET0PM, MonthDays, Slice

class GeneralDay:
    
    def __init__(self, Day):
        self.Day = ToNumericArray(Day)
    
    def Declination(self):
        '''赤纬。（red）'''
        Dec = 0.409 * np.sin(2 * np.pi * self.Day / 365 - 1.39)    #赤纬，取决于日序
        return Dec
    
    def RDBSunAndEarth(self):
        '''日地相对距离。（AU）'''
        DR = 1 + 0.033 * np.cos(2 * np.pi * self.Day / 365)  #日地相对距离，取决于日序
        return DR
    
class GeneralLAT(GeneralDay):
    
    def __init__(self, Day, LAT):
        '''计算基于纬度和日序的通用指标。返回一个 LAT × Day 的二维数组！'''
        GeneralDay.__init__(self, Day)
        self.LAT = ToNumericArray(LAT)
        
        if self.Day.ndim >= 2:
            raise ValueError('Only 1D day sequence is supported!')
        if self.LAT.ndim >= 2:
            raise ValueError('Only 1D day sequence is supported!')        

        self.LAT = np.expand_dims(self.LAT, 0)
        self.Day = np.expand_dims(self.Day, 1)

    def TimeAngle(self):
        '''时角。（AU）'''
        self.RAD = np.deg2rad(self.LAT)  # 弧度，取决于纬度
        self.Dec = GeneralDay.Declination(self)
        WS  = np.arccos(-np.tan(self.RAD) * np.tan(self.Dec)) # 时角,取决于纬度
        return WS
    
    def SolarRadiationFluxOA(self):
        '''大气层外太阳辐射通量'''
        DR = GeneralDay.RDBSunAndEarth(self)
        WS = GeneralLAT.TimeAngle(self)
        RA = 24 * 60 / np.pi * 0.082 * DR * (WS * np.sin(self.RAD) * np.sin(self.Dec) + np.cos(self.RAD) * np.cos(self.Dec) * np.sin(WS))  # 大气层外太阳辐射通量  
        return RA
    
    def DaylightHours(self):
        '''白昼时数。（h）'''
        WS = GeneralLAT.TimeAngle(self)
        ND = 24 * WS / np.pi #白昼时数
        return ND

class PenmanMonteith:
    
    def __init__(self, PRS, WIN, TMAX, TMIN, RHU, SSH, LAT, Day, ELE):
        
        Data = ToArrays(PRS, WIN, TMAX, TMIN, RHU, SSH) 
        self.PRS, self.WIN, self.TMAX, self.TMIN, self.RHU, self.SSH = Data 
        self.LAT, self.Day, self.ELE = ToNumericArray(LAT), ToNumericArray(Day), ToNumericArray(ELE)
        
        PenmanMonteith._Check(self)
        
    def _Check(self):
        
        '''数据检查'''
        ### 1.纬度值检查
        LATShape = self.LAT.shape
        FACShape = self.PRS.shape
        ErrorInfo = '%s must be a single number or an array type data with the same shape as the input element! Input latitude data shape %s, input element data shape %s !'
        if LATShape == FACShape or LATShape == (1,):
            pass
        else:
            raise ValueError(ErrorInfo % ('Latitude', LATShape, FACShape))
        ### 2.日序检查
        DayShape = self.Day.shape
        if DayShape == (1,) or DayShape == FACShape:
            pass
        else:
            raise ValueError(ErrorInfo % ('Doy', DayShape, FACShape))
        ### 3.高程检查
        EleShape = self.ELE.shape
        if EleShape == (1,) or EleShape == FACShape:
            pass
        else:
            raise ValueError(ErrorInfo % ('Elevation', EleShape, FACShape))
             
    def CAL(self):
        '''【PM_ET0】。彭曼法（Penman Monteith）计算【日】【作物参考蒸散量（ET0）】。'''
        # AS = 0.25, BS = 0.5, A = 0.23
        # AS, BS, A = ToNumericArray([str(AS), str(BS), str(A)])
        AS, BS, A = ET0PM
            
        Dec = 0.409 * np.sin(2 * np.pi * self.Day / 365 - 1.39)    #赤纬，取决于日序

        DR = 1 + 0.033 * np.cos(2 * np.pi * self.Day / 365)  #日地相对距离，取决于日序

        RAD = np.deg2rad(self.LAT)  # 弧度，取决于纬度

        WS  = np.arccos(-np.tan(RAD) * np.tan(Dec)) # 时角,取决于纬度

        RA = 24 * 60 / np.pi * 0.082 * DR * (WS * np.sin(RAD) * np.sin(Dec) + np.cos(RAD) * np.cos(Dec) * np.sin(WS)) # 大气层外太阳辐射通量

        ND = 24 * WS / np.pi #白昼时数

        E0T_MAX = 0.6108 * np.exp((17.27 * self.TMAX) / (self.TMAX + 237.3))
        E0T_MIN = 0.6108 * np.exp((17.27 * self.TMIN) / (self.TMIN + 237.3))
        ES = 0.5 * (E0T_MAX + E0T_MIN) # 饱和水气压

        U = 4.87 * self.WIN / np.log(67.8 * 10 - 5.42) # 2m高风速

        EA = (self.RHU / 100) * ES # 水气压

        RSO = (0.75 + 2 * self.ELE / 100000) * RA # 晴天地表短波辐射通量
        RS = (AS + BS * self.SSH / ND) * RA   # 地表短波辐射

        RN = (1 - A) * RS - (4.903 / (10 ** 9) * 0.5 * ((self.TMAX + 273.15) ** 4 + (self.TMIN + 273.15) ** 4) * (0.34 - 0.14 * (EA ** 0.5)) * (1.35 * RS / RSO - 0.35)) # 地表净辐射

        RC = 0.00163 * self.PRS * 0.1 / 2.45  # 干湿表常数
        MeanT = (self.TMAX + self.TMIN) * 0.5
        DT = 4098 * 0.6108 * np.exp((17.27 * MeanT) / (MeanT + 237.3)) / (MeanT + 237.3) ** 2 # Δ值

        PMET0 = (RC * 900 * U * (ES - EA) / (MeanT + 273.15) / (DT + RC * (1 + 0.34 * U)) + 0.408 * DT * RN / (DT + RC * (1 + 0.34 * U)))

        return PMET0  

class Thornthwaite:

    def __init__(self, TEM, LAT = None, Axis = None, StartYear = None, StartMonth = 1):
        PD = DataPreparation(TEM, Axis)
        self.TEM = PD.Data
        self.Axis = PD.Axis
        self.StartYear = StartYear
        self.LAT = LAT
        self.StartMonth = StartMonth
        self.SHP = self.TEM.shape
     
        Thornthwaite._Check(self)
        
    def _Check(self):
        '''检查其他参数'''
        if self.StartYear is None or self.LAT is None:
            self.LAT = None
            self.StartYear = None
        else:
            if isinstance(self.StartYear, int) is False:
                raise ValueError('The starting year of the data should be an integer!')
            Shape = list(self.SHP)
            Shape.pop(self.Axis)
            self.LAT = ToNumericArray(self.LAT)
            if Shape == list(self.LAT.shape) or self.LAT.size == 1:
                pass
            else:
                InERR1 = 'The non-calculated axial monthly temperature data should have the same shape as the latitude data! '
                InERR2 = 'Furthermore, the latitude data must be one dimension lower than the temperature data or a single value.'
                raise ValueError(InERR1 + InERR2)
            
            self.LAT = self.LAT.flatten()    
            
        if isinstance(self.StartMonth, int) is False:
            raise ValueError('The starting month of the data should be an integer and between 1 and 12!')
        elif not (1 <= self.StartMonth <= 12):
            raise ValueError('The starting month of the data should be an integer and between 1 and 12!') 
     
    def _Correct(self, Shape):
        '''矫正参数'''
        if self.StartYear is None:
            return 1
        
        # 若纬度为单个值，则进行填充
        if self.LAT.size == 1:
            self.LAT = np.full(Shape[-1], self.LAT)
        
        ## 第二个参数（月日数 / 30）
        YMs = np.array([MonthDays.Leap] * Shape[0])
        YMs[:, 1] = [29 if IsLeap(Y) else 28 for Y in range(self.StartYear, self.StartYear + Shape[0])]
        MD = YMs / 30
        
        ## 第一个参数（月平均日日照时数 / 12）
        LAT = self.LAT.flatten()
        DLH = np.zeros(Shape)
        for y in range(Shape[0]):
            YearDays = YMs[y].sum()
            for i in range(0, LAT.size, Slice):
                DLHAtLAT = GeneralLAT(range(1, YearDays + 1), LAT[i:i+Slice]).DaylightHours()
                STDoy = np.cumsum(np.concatenate(([0], YMs[y])))
                DLH[y,:,i:i+Slice] = [np.mean(DLHAtLAT[STDoy[st]: STDoy[st + 1], :], axis = 0) / 12 
                                      for st in range(len(STDoy) - 1)]
                
        return np.expand_dims(MD, -1) * DLH
        
    def CAL(self):
        '''计算 Thornthwaite 法 ET0！'''
        if self.SHP[self.Axis] < 12:
            return np.full(self.SHP, np.nan, dtype = np.float32)
        
        # 将所有数据展开到二维
        CALTEM = np.swapaxes(self.TEM, 0, self.Axis)
        S = CALTEM.shape
        
        S0, S1 = S[0], np.prod(S[1:], dtype = int)
        CALTEM = CALTEM.reshape((S0, S1))
        
        # 填充首末端不满整年的月份
        B = (CALTEM.shape[0] + self.StartMonth - 1) % 12
        PW = 0 if B == 0 else 12 - B
        CALTEM = np.pad(CALTEM, ((self.StartMonth - 1, PW), (0, 0)), mode = 'constant', constant_values = np.nan)
        Years = (S0 + self.StartMonth - 1 + PW) // 12
        
        CALTEM = CALTEM.reshape(Years, 12, S1)
        
        # 将负温度值调整为零，因为冰点以下无蒸发
        CALTEM[CALTEM < 0] = 0.0

        # 月轴上的月平均温度值
        MeanTHT = np.nanmean(CALTEM, axis = 0)
        
        # 计算热指数（I）
        HeatIndex = np.nansum(np.power(MeanTHT / 5.0, 1.514), axis = 0)
  
        # 计算a系数
        a = (6.75e-07 * HeatIndex ** 3) - (7.71e-05 * HeatIndex ** 2) + (1.792e-02 * HeatIndex) + 0.49239

        # 获取矫正量
        C = Thornthwaite._Correct(self, (Years, 12, S1))
   
        # 计算结果
        THET0 = 16 * C * ((10.0 * CALTEM / HeatIndex) ** a)
        
        # 清除首末端添加的填充数据
        EN = S0 + self.StartMonth - 1
        THET0.resize(S0 + self.StartMonth - 1 + PW, S1)
        THET0 = THET0[self.StartMonth - 1: EN]
        # 还原轴
        THET0 = np.swapaxes(THET0, self.Axis, 0)
        
        return THET0.reshape(self.SHP)
    
class Hargreaves:
    
    def __init__(self, TMAX, TMIN, LAT = 34.6, TMean = None, Axis = None, StartYear = 1992, StartDayOfYear = 1):

        if TMean is None:
            self.TMAX, self.TMIN = ToNumArraysWithSameShape(TMAX, TMIN)
            self.TMean = (self.TMAX + self.TMIN) * 0.5
        else:
            self.TMAX, self.TMIN, self.TMean = ToNumArraysWithSameShape(TMAX, TMIN, TMean)
            
        self.LAT = LAT
           
        PD = DataPreparation(self.TMAX, Axis) 
        self.TMAX = PD.Data
        self.Axis = PD.Axis
        
        self.SHP = self.TMAX.shape
        
        if self.SHP != self.TMIN.shape:
            self.TMIN.resize(self.SHP)
            self.TMean.resize(self.SHP)
        
        self.StartYear = StartYear
        
        self.StartDayOfYear = StartDayOfYear
        
        Hargreaves._Check(self)
        
    def _Check(self):
        '''检查其他参数'''
        if isinstance(self.StartYear, int) is False:
            raise ValueError('The starting year of the data should be an integer!')

        Shape = list(self.SHP)
        Shape.pop(self.Axis)
        self.LAT = ToNumericArray(self.LAT)

        if Shape == list(self.LAT.shape) or self.LAT.size == 1:
            pass
        else:
            InERR1 = 'The non-calculated axial monthly temperature data should have the same shape as the latitude data! '
            InERR2 = 'Furthermore, the latitude data must be one dimension lower than the temperature data or a single value.'
            raise ValueError(InERR1 + InERR2)

        self.LAT = self.LAT.flatten()
        
        YearDays = 366 if IsLeap(self.StartYear) else 365
        
        if isinstance(self.StartDayOfYear, int) is False:
            raise ValueError(f'The data start date sequence should be an integer and between 1 ~ {YearDays}!')
        elif not (1 <= self.StartDayOfYear <=  YearDays):
            raise ValueError(f'The data start date sequence should be an integer and between 1 ~ {YearDays}!') 
            
    def _To2DArray(self):
        '''将所有数据展开到二维'''
        self.TMAX = np.swapaxes(self.TMAX, 0, self.Axis)
        self.S = self.TMAX.shape
        
        S0, S1 = self.S[0], np.prod(self.S[1:], dtype = int)
        self.TMAX = self.TMAX.reshape((S0, S1))
        
        self.TMIN = np.swapaxes(self.TMIN, 0, self.Axis)
        self.TMIN = self.TMIN.reshape((S0, S1))
        
        self.TMean = np.swapaxes(self.TMean, 0, self.Axis)
        self.TMean = self.TMean.reshape((S0, S1))

    def CAL(self):
        
        # 构建轴方向上的日序序列
        STD = pd.to_datetime(f'{self.StartYear}{self.StartDayOfYear}', format = '%Y%j')
        DOYs = pd.date_range(STD, periods = self.SHP[self.Axis]).dayofyear.values
        # 将数据展开到二维 
        Hargreaves._To2DArray(self)
        
        HGET0 = np.full(self.TMAX.shape, np.NaN)
        
        for S in range(0, self.SHP[self.Axis], Slice):
            
            # 将纬度平铺
            # if self.LAT.size == 1:
            #     LL = self.LAT
            # else:
            #    LL = self.LAT[S:S+Slice]
            LL = self.LAT

            RA = GeneralLAT(DOYs[S:S+Slice], LL).SolarRadiationFluxOA()

            HGET0[S:S+Slice] = 0.0023 * (self.TMean[S:S+Slice] + 17.8) * (self.TMAX[S:S+Slice] - self.TMIN[S:S+Slice]) ** 0.5 * 0.408 * RA

        HGET0.resize(self.S)

        return np.swapaxes(HGET0, self.Axis, 0).reshape(self.SHP)
    
