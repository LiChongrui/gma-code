# -*- coding: utf-8 -*-

from ..algos.arrmt import metrics as _mt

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
    EvaluationM = _mt.Evaluation(Measure, Simulation, Axis)
    Result = EvaluationM.RMSE()

    return Result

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
    EvaluationM = _mt.Evaluation(Measure, Simulation, Axis)
    Result = EvaluationM.NRMSE()

    return Result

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
    
    EvaluationM = _mt.Evaluation(Measure, Simulation, Axis)
    Result = EvaluationM.D()

    return Result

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
    
    EvaluationM = _mt.Evaluation(Measure, Simulation, Axis)
    Result = EvaluationM.CORR(Method)

    return Result
  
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
    EvaluationM = _mt.Evaluation(Measure, Simulation, Axis)
    Result = EvaluationM.R2()

    return Result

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
    EvaluationM = _mt.Evaluation(Measure, Simulation, Axis)
    Result = EvaluationM.MaxAE()

    return Result