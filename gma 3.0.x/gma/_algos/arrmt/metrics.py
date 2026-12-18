# -*- coding: utf-8 -*-
"""
一些数学运算的相关算法。
"""

from . import np, stats, error, namedtuple, to_num_arrays_with_same_shape, axis_init

class EvaUtils:
    
    def __init__(self, real, pred, axis = None):
        real, self._axis = axis_init(real, axis)
        self._real, self._pred = to_num_arrays_with_same_shape(real, pred)
        self._shape = self._real.shape
    
    def _get_corr_method_(self, method = 'pearson'):

        all_method = {'pearson': 'pearsonr', 
                      'kendall': 'kendalltau', 
                      'spearman': 'spearmanr'}
        m = all_method.get(method, None)
        if m:
            return getattr(stats, m)
        else:
            raise error.ArrmtError(error = method, all_sels = all_method.keys())   

class Evaluation(EvaUtils):
    '''数据评估。'''
    def __init__(self, real, pred, axis = None):
        super().__init__(real, pred, axis)

    def RMSE(self):
        '''均方根误差'''
        return np.sqrt(((self._real - self._pred)**2).sum(axis = self._axis) / self._shape[self._axis])

    def NRMSE(self):
        '''归一化均方根误差'''
        return self.RMSE() / self._real.mean(axis = self._axis)

    def D(self):
        '''D指标'''
        d_up = ((self._pred - self._real)**2).sum(axis = self._axis)
        mavg = np.expand_dims(self._real.mean(axis = self._axis), self._axis).repeat(self._shape[self._axis], axis = self._axis)
        d_down = ((np.absolute(self._pred - mavg) + np.absolute(self._real - mavg))**2).sum(axis = self._axis)
        return 1 - d_up / d_down

    def corrcoef(self, method = 'pearson'):
        '''相关系数和显著性水平。'''
        stats_fun = self._get_corr_method_(method)
        
        shape = list(self._shape)
        shape[self._axis] = 1
        out_corr = np.zeros(shape)
        our_p = np.zeros(shape)
        
        for index in np.ndindex(*shape):
            if self._real.size < 2:
                out_corr[index], our_p[index] = np.nan, np.nan
            else:
                slice_loc = list(index)
                slice_loc[self._axis] = slice(self._shape[self._axis])
                d_real = self._real[tuple(slice_loc)]
                d_pred = self._pred[tuple(slice_loc)]
                if len(np.unique(d_real)) == 1 or len(np.unique(d_pred)) == 1:
                    out_corr[index], our_p[index] = np.nan, np.nan
                elif np.isnan(d_real).any() or np.isnan(d_pred).any():
                    out_corr[index], our_p[index] = np.nan, np.nan
                else:
                    out_corr[index], our_p[index] = stats_fun(d_real, d_pred)
        
        res = namedtuple('corrcoef', ['value', 'p'])

        return res(out_corr.squeeze(), our_p.squeeze())
            
    def R2(self):
        '''决定系数'''

        sse = ((self._pred - self._real)**2).sum(axis = self._axis)
        vmean = self._real.mean(axis = self._axis, keepdims = True)

        sst = ((self._real - vmean)**2).sum(axis = self._axis)
        
        return 1 - (sse / sst)  

    def MAE(self):
        '''最大绝对误差'''
        return np.absolute(np.ptp(self._real - self._pred, axis = self._axis))
    

def RMSE(real, pred, axis = 0):
    '''
    RMSE.

    Parameters
    ----------
    real: array.
        Measured data.

    pred: array.
        Simulation data.
        
    **Optional
    ----------
    axis = int. Default 0. 
        The axis to use for calculations.
        
    Returns
    ----------
    Type: array.
    
    '''
    return Evaluation(real, pred, axis).RMSE()

def NRMSE(real, pred, axis = 0):
    '''
    NRMSE.
    
    Parameters
    ----------
    real: array.
        Measured data.

    pred: array.
        Simulation data.
        
    **Optional
    ----------
    axis = int. Default 0. 
        The axis to use for calculations.
        
    Returns
    ----------
    Type: array.        

    '''
    return Evaluation(real, pred, axis).NRMSE()

def D(real, pred, axis = 0):
    '''
    D index.
    
    Parameters
    ----------
    real: array.
        Measured data.

    pred: array.
        Simulation data.
        
    **Optional
    ----------
    axis = int. Default 0. 
        The axis to use for calculations.
        
    Returns
    ----------
    Type: array.           
    
    '''


    return Evaluation(real, pred, axis).D()

def corrcoef(real, pred, method = 'pearson', axis = 0):
    '''
    Correlation coefficient and significance.
    
    Parameters
    ----------
    real: array.
        Measured data.

    pred: array.
        Simulation data.
        
    **Optional
    ----------
    method = str. Default 'pearson'. 
        Supported methods include: 'pearson', 'kendall', 'spearman'.
        
    axis = int. Default 0. 
        The axis to use for calculations.
        
    Returns
    ----------
    Type: namedtuple.
    
    '''
 
    return Evaluation(real, pred, axis).corrcoef(method)
  
def R2(real, pred, axis = 0):
    '''
    Coefficient of determination.
    
    Parameters
    ----------
    real: array.
        Measured data.

    pred: array.
        Simulation data.
        
    **Optional
    ----------
    axis = int. Default 0. 
        The axis to use for calculations.
        
    Returns
    ----------
    Type: array.  
    
    '''

    return Evaluation(real, pred, axis).R2()

def MAE(real, pred, axis = 0):
    '''
    Maximum absolute error.
    
    Parameters
    ----------
    real: array.
        Measured data.

    pred: array.
        Simulation data.
        
    **Optional
    ----------
    axis = int. Default 0. 
        The axis to use for calculations.
        
    Returns
    ----------
    Type: array.          

    '''

    return Evaluation(real, pred, axis).MAE()
