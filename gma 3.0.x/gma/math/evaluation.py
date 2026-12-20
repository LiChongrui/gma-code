# -*- coding: utf-8 -*-
"""
精度评估：误差指标、相关系数与决定系数。
"""

from .._algos.arrmt import metrics as _ev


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
        The axis to use for calculations. Missing values are excluded in pairs.
        None collapses all elements into one result.

    Returns
    ----------
    Type: array.

    '''

    return _ev.Evaluation(real, pred, axis).rmse()

def NRMSE(real, pred, axis = 0):
    '''
    NRMSE.

    The RMSE normalized by the mean of the measured data.

    Parameters
    ----------
    real: array.
        Measured data.

    pred: array.
        Simulation data.

    **Optional
    ----------
    axis = int. Default 0.
        The axis to use for calculations. Missing values are excluded in pairs.
        None collapses all elements into one result.

    Returns
    ----------
    Type: array.

    '''

    return _ev.Evaluation(real, pred, axis).nrmse()

def MAE(real, pred, axis = 0):
    '''
    Mean absolute error.

    Parameters
    ----------
    real: array.
        Measured data.

    pred: array.
        Simulation data.

    **Optional
    ----------
    axis = int. Default 0.
        The axis to use for calculations. Missing values are excluded in pairs.
        None collapses all elements into one result.

    Returns
    ----------
    Type: array.

    '''

    return _ev.Evaluation(real, pred, axis).mae()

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
        The axis to use for calculations. Missing values are excluded in pairs.
        None collapses all elements into one result.

    Returns
    ----------
    Type: array. Returns 1 when the measured values along the axis are constant
        and the prediction matches them, 0 otherwise, so no 0/0 is produced.

    '''

    return _ev.Evaluation(real, pred, axis).r2()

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
        The axis to use for calculations. Missing values are excluded in pairs.
        None collapses all elements into one result.

    Returns
    ----------
    Type: array.

    '''

    return _ev.Evaluation(real, pred, axis).d()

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
        The axis to use for calculations. Missing values are excluded in pairs.
        None collapses all elements into one result.

    Returns
    ----------
    Type: namedtuple. Returns nan when fewer than 2 valid pairs remain or either
        side is constant along the axis.

    '''

    return _ev.Evaluation(real, pred, axis).corrcoef(method)
