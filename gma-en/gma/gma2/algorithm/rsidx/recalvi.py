# -*- coding: utf-8 -*-
"""
标准的指数运算相关算法。
"""
from ..core.iplib import namedtuple, np
from ..core.check import ValueType
from ..core.arrpro import ToNumericArray
from .utils import RSVIPreparation

class MoistureVI(RSVIPreparation):
    '''水分相关植被指数！'''
    def __init__(self, *args): 

        super().__init__(*args)
          
    def TVDI(self, ValidVIRange = [0.2, 0.8], ValidLSTRange = [200, 350], Delta = 0.01,
             VINoData = None, LSTNoData = None, OutNoData = -1):
        '''【TVDI】。计算温度植被干旱指数。'''
        
        if len(self.Data) != 2:
            raise ValueError(f'TVDI requires 2 input data! Number of inputs: {len(self.Data)}!')

        VI, LST = self.Data
          
        # 格式化有效VI和LST
        
        ValidMinVI = ValueType(ValidVIRange[0], 'rnumber')
        ValidMaxVI = ValueType(ValidVIRange[1], 'rnumber')
        
        ValidMinLST = ValueType(ValidLSTRange[0], 'rnumber')
        ValidMaxLST = ValueType(ValidLSTRange[1], 'rnumber')
        
        Delta = ValueType(Delta, 'pnumber')
        
        OutNoData = ToNumericArray(OutNoData).flatten()[0]

        if VINoData != None:
            VINoData = ToNumericArray(VINoData).flatten()[0]

        if LSTNoData != None:
            LSTNoData = ToNumericArray(LSTNoData).flatten()[0]
    
        ValidValueLocation = (VI >= ValidMinVI) & (VI <= ValidMaxVI) & (LST >= ValidMinLST) & (LST <= ValidMaxLST)
           
        ValidVI = VI[ValidValueLocation]
        ValidLST = LST[ValidValueLocation]

        # 计算切片分组中心值
        XVI = np.arange(ValidMinVI + Delta * 0.5, ValidMaxVI - Delta * 0.5, Delta)
        # 获取干湿边数据
        DryLST = np.array([])
        WetLST = np.array([])
        NoVI = []
        for i in np.arange(0, len(XVI), 1):

            Left = ValidMinVI + i * Delta
            Right = ValidMinVI + (i + 1) * Delta

            SectionLST = ValidLST[(ValidVI >= Left) & (ValidVI <= Right)]
            if SectionLST.size == 0:
                NoVI.append(i)
            else:
                DryLST = np.append(DryLST, max(SectionLST))
                WetLST = np.append(WetLST, min(SectionLST))

        XVI = np.delete(XVI, NoVI)
        if len(XVI) < 2:
            return np.full(VI.shape, np.nan)
        
        # 干湿边方程拟合
        WetA, WetB = np.polyfit(XVI, WetLST, deg = 1)
        DryA, DryB = np.polyfit(XVI, DryLST, deg = 1)

        # 计算TVDI
        CAUValueLocation = (VI != VINoData) & (LST != LSTNoData)
        CAUVI = VI[CAUValueLocation]
        CAULST = LST[CAUValueLocation]

        ValidTVDI = (CAULST - (WetA * CAUVI + WetB)) / ((DryA * CAUVI + DryB) - (WetA * CAUVI + WetB))

        TVDI = np.full(VI.shape, OutNoData, dtype = VI.dtype)
        TVDI[CAUValueLocation] = ValidTVDI
        
        NT = namedtuple('TVDI', ['TVDI', 'XVI', 'WetLST', 'DryLST', 
                                 'WetA', 'WetB', 'DryA', 'DryB'])
        
        return NT(TVDI, XVI, WetLST, DryLST, WetA, WetB, DryA, DryB)



