# -*- coding: utf-8 -*-
"""
一些数学运算的相关算法。
"""

from .base import np, stats, namedtuple, ToNumArraysWithSameShape, UAxisInit

class EvaUtils:
    
    def __init__(self, YTrue, YPred, Axis = None):
        YTrue, self.Axis = UAxisInit(YTrue, Axis)
        self.M, self.S = ToNumArraysWithSameShape(YTrue, YPred)
        self.Shape = self.M.shape
    
    def _GetCORRMethod(self, Method = 'pearson'):
        
        if Method == 'pearson':
            Method ='pearsonr'
        elif Method == 'kendall':
            Method ='kendalltau'
        elif Method == 'spearman':
            Method ='spearmanr'
        else:
            Methods = ['pearson', 'kendall', 'spearman']
            raise ValueError(f'The Method {Method} is incorrect. Please select one from {Methods}!' )
            
        return Method

class Evaluation(EvaUtils):
    '''数据评估。'''
    def __init__(self, Measure, Simulation, Axis = None):
        super().__init__(Measure, Simulation, Axis)

    def RMSE(self):
        '''均方根误差'''
        return np.sqrt(((self.M - self.S)**2).sum(axis = self.Axis) / self.M.shape[self.Axis])

    def NRMSE(self):
        '''归一化均方根误差'''
        return Evaluation.RMSE(self) / self.M.mean(axis = self.Axis)

    def D(self):
        '''D指标'''
        DUp = ((self.S - self.M)**2).sum(axis = self.Axis)
        MAVG = np.expand_dims(self.M.mean(axis = self.Axis), self.Axis).repeat(self.M.shape[self.Axis], axis = self.Axis)
        DDown = ((np.absolute(self.S - MAVG) + np.absolute(self.M - MAVG))**2).sum(axis = self.Axis)
        return 1 - DUp / DDown

    def CORR(self, Method = 'pearson'):
        '''相关系数和显著性水平。'''
        Method = self._GetCORRMethod(Method)
        
        Shape = list(self.Shape)
        Shape[self.Axis] = 1
        OutCORR = np.zeros(Shape)
        OurP = np.zeros(Shape)
        
        for Index in np.ndindex(*Shape):
            if self.M.size < 2:
                OutCORR[Index], OurP[Index] = np.nan, np.nan
            else:
                SliceLOC = list(Index)
                SliceLOC[self.Axis] = slice(self.Shape[self.Axis])
                DataM = self.M[tuple(SliceLOC)]
                DataS = self.S[tuple(SliceLOC)]
                if len(np.unique(DataM)) == 1 or len(np.unique(DataS)) == 1:
                    OutCORR[Index], OurP[Index] = np.nan, np.nan
                elif np.isnan(DataM).any() or np.isnan(DataS).any():
                    OutCORR[Index], OurP[Index] = np.nan, np.nan
                else:
                    OutCORR[Index], OurP[Index] = getattr(stats, Method)(DataM, DataS)
        
        NT = namedtuple('CORR', ['CORR', 'P'])

        return NT(OutCORR.squeeze(), OurP.squeeze())
            
    def R2(self):
        '''决定系数'''

        SSE = ((self.S - self.M)**2).sum(axis = self.Axis)
        MeanM = self.M.mean(axis = self.Axis, keepdims = True)
        # SSR = ((self.S - MeanM)**2).sum(axis = self.Axis)
        # SST = SSR + SSE
        
        SST = ((self.M - MeanM)**2).sum(axis = self.Axis)
        
        return 1 - (SSE / SST)  

    def MaxAE(self):
        '''最大绝对误差'''
        return np.absolute((self.M - self.S).ptp(axis = self.Axis))
