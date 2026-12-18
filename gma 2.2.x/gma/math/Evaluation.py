# -*- coding: utf-8 -*-

from .._algos.arrmt import metrics as _mt

def RMSE(Measure, Simulation, Axis = 0):
    '''
    RMSE.

    Parameters
    ----------
    Measure: array.
        Measured data.

    Simulation: array.
        Simulation data.
        
    **Optional
    ----------
    Axis = int. Default 0. 
        The axis to use for calculations.
        
    Returns
    ----------
    Type: array.
    
    '''
    return _mt.Evaluation(Measure, Simulation, Axis).RMSE()

def NRMSE(Measure, Simulation, Axis = 0):
    '''
    NRMSE.
    
    Parameters
    ----------
    Measure: array.
        Measured data.

    Simulation: array.
        Simulation data.
        
    **Optional
    ----------
    Axis = int. Default 0. 
        The axis to use for calculations.
        
    Returns
    ----------
    Type: array.        

    '''
    return _mt.Evaluation(Measure, Simulation, Axis).NRMSE()

def D(Measure, Simulation, Axis = 0):
    '''
    D index.
    
    Parameters
    ----------
    Measure: array.
        Measured data.

    Simulation: array.
        Simulation data.
        
    **Optional
    ----------
    Axis = int. Default 0. 
        The axis to use for calculations.
        
    Returns
    ----------
    Type: array.           
    
    '''


    return _mt.Evaluation(Measure, Simulation, Axis).D()

def CORR(Measure, Simulation, Method = 'pearson', Axis = 0):
    '''
    Correlation coefficient and significance.
    
    Parameters
    ----------
    Measure: array.
        Measured data.

    Simulation: array.
        Simulation data.
        
    **Optional
    ----------
    Method = str. Default 'pearson'. 
        Supported methods include: 'pearson', 'kendall', 'spearman'.
        
    Axis = int. Default 0. 
        The axis to use for calculations.
        
    Returns
    ----------
    Type: namedtuple.
    
    '''
 
    return _mt.Evaluation(Measure, Simulation, Axis).corr(Method)
  
def R2(Measure, Simulation, Axis = 0):
    '''
    R2.
    
    Parameters
    ----------
    Measure: array.
        Measured data.

    Simulation: array.
        Simulation data.
        
    **Optional
    ----------
    Axis = int. Default 0. 
        The axis to use for calculations.
        
    Returns
    ----------
    Type: array.  
    
    '''

    return _mt.Evaluation(Measure, Simulation, Axis).R2()

def MaxAE(Measure, Simulation, Axis = 0):
    '''
    Maximum absolute error.
    
    Parameters
    ----------
    Measure: array.
        Measured data.

    Simulation: array.
        Simulation data.
        
    **Optional
    ----------
    Axis = int. Default 0. 
        The axis to use for calculations.
        
    Returns
    ----------
    Type: array.          

    '''

    return _mt.Evaluation(Measure, Simulation, Axis).max_AE()