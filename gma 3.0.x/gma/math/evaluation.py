# -*- coding: utf-8 -*-
'''
Accuracy evaluation: error metrics, correlation coefficient and coefficient of
determination.
'''

from .._algos.arrmt import metrics as _ev


def RMSE(real, pred, axis = 0):
    '''
    Root mean square error.

    Parameters
    ----------
    real: array.
        Measured data.

    pred: array.
        Simulation data.

    Optional
    --------
    axis = int. Default 0.
        The axis to use for calculations. Missing values are excluded in pairs. None
        collapses all elements into one result.

    Returns
    --------
    array
        The result.

    Examples
    --------
    >>> from gma import sample_data
    >>> from gma.math import evaluation

    >>> d = sample_data.get('monthly')
    >>> real = d.data['pr']
    >>> # a simulated series running 10% low
    >>> pred = real * 0.9 + 2
    >>> rmse = evaluation.RMSE(real, pred)
    >>> print('RMSE %.2f' % rmse)
    RMSE 1.55
    '''

    return _ev.Evaluation(real, pred, axis).rmse()

def NRMSE(real, pred, axis = 0):
    '''
    Normalized root mean square error.

    The RMSE normalized by the mean of the measured data.

    Parameters
    ----------
    real: array.
        Measured data.

    pred: array.
        Simulation data.

    Optional
    --------
    axis = int. Default 0.
        The axis to use for calculations. Missing values are excluded in pairs. None
        collapses all elements into one result.

    Returns
    --------
    array
        The result.

    Examples
    --------
    >>> from gma import sample_data
    >>> from gma.math import evaluation

    >>> d = sample_data.get('monthly')
    >>> real = d.data['pr']
    >>> # a simulated series running 10% low
    >>> pred = real * 0.9 + 2
    >>> nrmse = evaluation.NRMSE(real, pred)
    >>> print('NRMSE %.3f' % nrmse)
    NRMSE 0.071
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

    Optional
    --------
    axis = int. Default 0.
        The axis to use for calculations. Missing values are excluded in pairs. None
        collapses all elements into one result.

    Returns
    --------
    array
        The result.

    Examples
    --------
    >>> from gma import sample_data
    >>> from gma.math import evaluation

    >>> d = sample_data.get('monthly')
    >>> real = d.data['pr']
    >>> # a simulated series running 10% low
    >>> pred = real * 0.9 + 2
    >>> mae = evaluation.MAE(real, pred)
    >>> print('MAE %.2f' % mae)
    MAE 1.17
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

    Optional
    --------
    axis = int. Default 0.
        The axis to use for calculations. Missing values are excluded in pairs. None
        collapses all elements into one result.

    Returns
    --------
    array. Returns 1 when the measured values along the axis are constant and the
    prediction matches them, 0 otherwise, so no 0/0 is produced.

    Examples
    --------
    >>> from gma import sample_data
    >>> from gma.math import evaluation

    >>> d = sample_data.get('monthly')
    >>> real = d.data['pr']
    >>> # a simulated series running 10% low
    >>> pred = real * 0.9 + 2
    >>> r2 = evaluation.R2(real, pred)
    >>> print('R2 %.3f' % r2)
    R2 0.990
    '''

    return _ev.Evaluation(real, pred, axis).r2()

def D(real, pred, axis = 0):
    '''
    Index of agreement.

    Parameters
    ----------
    real: array.
        Measured data.

    pred: array.
        Simulation data.

    Optional
    --------
    axis = int. Default 0.
        The axis to use for calculations. Missing values are excluded in pairs. None
        collapses all elements into one result.

    Returns
    --------
    array
        The result.

    Examples
    --------
    >>> from gma import sample_data
    >>> from gma.math import evaluation

    >>> d = sample_data.get('monthly')
    >>> real = d.data['pr']
    >>> # a simulated series running 10% low
    >>> pred = real * 0.9 + 2
    >>> d_index = evaluation.D(real, pred)
    >>> print('D %.3f' % d_index)
    D 0.997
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

    Optional
    --------
    method = str. Default 'pearson'.
        Supported methods include: 'pearson', 'kendall', 'spearman'.

    axis = int. Default 0.
        The axis to use for calculations. Missing values are excluded in pairs. None
        collapses all elements into one result.

    Returns
    --------
    namedtuple. Returns nan when fewer than 2 valid pairs remain or either side is
    constant along the axis.

    Examples
    --------
    >>> from gma import sample_data
    >>> from gma.math import evaluation

    >>> d = sample_data.get('monthly')
    >>> pr = d.data['pr']
    >>> pet = d.data['et0_fao']
    >>> cb = evaluation.corrcoef(pr, pet)
    >>> print('r %.3f  p %.2e' % (cb.value, cb.p))
    r 0.511  p 2.67e-25
    '''

    return _ev.Evaluation(real, pred, axis).corrcoef(method)
