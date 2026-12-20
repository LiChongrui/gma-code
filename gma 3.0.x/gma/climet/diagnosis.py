# -*- coding: utf-8 -*-
"""
气候诊断：均一性与突变检验。
"""

from .._algos.climet import cmana as _cm


def MannKendall(data, axis = None):
    '''
    Mutation test for time series data based on Mann-Kendall method.

    Parameters
    ----------
    data: array. 
        data to be tested.

        *Note: Missing values (NaN or inf) are rejected. They would otherwise be
        compared as the smallest value, which changes UFk/UBk without any warning.

    **Optional
    ----------
    axis = int. Default None. 
        Calculation axis. If not set (None), multidimensional data will be expanded to 1 dimension for calculation.

    Returns
    ----------
    Type: namedtuple.
        Contains both forward (UFk) and reverse (UBk) results.

    '''


    return _cm.MannKendallTest(data, axis).calculate()

def Buishand(data, axis = None, method = 'Q'):
    '''
    Checks homogeneity test using Buishand's methods proposed in T. A. Buishand (1982).

    Parameters
    ----------
    data: array. 
        Data to be tested.

    **Optional
    ----------
    axis = int. Default None. 
        Calculation axis. If not set (None), multidimensional data will be expanded to 1 dimension for calculation.
        
    method = str. Default 'Q'. 
        Buishand's method. Supported methods include: 

        'Q', 'Range', 'LL Ratio', 'U'.

    Returns
    ----------
    Type: namedtuple.
        Statistic:
            R('Range'): Buishand's Q Statistics range divided by squire root of sample size [R/sqrt(n)].
            
            Q('Q'): Maximum of absolute Buishand's Q Statistics divided by squire root of sample size [Q/sqrt(n)].
            
            V('LL Ratio'): Maximum of absolute Buishand's weighted adjusted partial sum S.
            
            U('U'): Buishand's U Statistics.
            
        loc: Probable change point location index (Start from 1). For every method it is 
        estimated from the maximum of the absolute adjusted partial sum S, not from the 
        peak of the reported statistic.

    *Note: Statistics are standardized by the population standard deviation (ddof = 0).
        
    '''


    return _cm.Homogeneity(data, axis).Buishand(method)

def SNHT(data, axis = None):
    '''
    Checks homogeneity test using H. Alexandersson (1986) method.

    Parameters
    ----------
    data: array. 
        Data to be tested.

    **Optional
    ----------
    axis = int. Default None. 
        Calculation axis. If not set (None), multidimensional data will be expanded to 1 dimension for calculation.
        
    Returns
    ----------
    Type: namedtuple.
        MAXT: Maximum of SNHT T Statistics.
        
        loc: Probable change point location index (Start from 1).

    *Note: The statistic is standardized by the sample standard deviation (ddof = 1).
        
    '''


    return _cm.Homogeneity(data, axis).SNHT()

def Pettitt(data, axis = None):
    '''
    Checks homogeneity test using A. N. Pettitt's (1979) method.

    Parameters
    ----------
    data: array. 
        Data to be tested.

    **Optional
    ----------
    axis = int. Default None. 
        Calculation axis. If not set (None), multidimensional data will be expanded to 1 dimension for calculation.
        
    Returns
    ----------
    Type: namedtuple.
        u_max: Maximum of absolute Pettitt's U Statistics.
        
        loc: Probable change point location index (Start from 1).
        
        p: p-value of the significance test.
        
    '''


    return _cm.Homogeneity(data, axis).Pettitt()

def PValue(data, test = 'Pettitt', axis = None, method = 'Q', n_sim = 1000, seed = None):
    '''
    Monte-Carlo (permutation) p value for homogeneity tests.

    Parameters
    ----------
    data: array. 
        Data to be tested.

    **Optional
    ----------
    test = str. Default 'Pettitt'. 
        Test to be evaluated. Supported tests include: 

        'Pettitt', 'SNHT', 'Buishand'.

    axis = int. Default None. 
        Calculation axis. If not set (None), multidimensional data will be expanded to 1 dimension for calculation.

    method = str. Default 'Q'. 
        Buishand's method, used when test = 'Buishand'. Supported methods include: 

        'Q', 'Range', 'LL Ratio', 'U'.

    n_sim = int. Default 1000. 
        Number of permutations.

    seed = int. Default None. 
        Random seed for reproducible permutations.

    *Note: The null hypothesis is that the series is exchangeable, so the p value does not 
    assume a distribution. Serial correlation is destroyed by permutation, which makes the 
    p value anti-conservative for strongly autocorrelated series.

    Returns
    ----------
    Type: namedtuple.
        p: Permutation p value.
        
        stat: Observed statistic.
        
        loc: Probable change point location index (Start from 1).
        
    '''


    return _cm.Permutation(data, axis, test, method, n_sim, seed).calculate()
