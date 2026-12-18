# -*- coding: utf-8 -*-

from .._algos.climet import cmana as _cana

def MKMutationTest(Data, Axis = None):
    '''
    Mutation test for time series data based on Mann-Kendall method.

    Parameters
    ----------
    Data: array. 
        Data to be tested.

    **Optional
    ----------
    Axis = int. Default None. 
        Calculation axis. If not set (None), multidimensional data will be expanded to 1 dimension for calculation.

    Returns
    ----------
    Type: namedtuple.
        Contains both forward (UFk) and reverse (UBk) results.

    '''

    return _cana.MK_mutation_test(Data, Axis)

def Buishand(Data, Axis = None, Method = 'Q'):
    '''
    Checks homogeneity test using Buishand's methods proposed in T. A. Buishand (1982).

    Parameters
    ----------
    Data: array. 
        Data to be tested.

    **Optional
    ----------
    Axis = int. Default None. 
        Calculation axis. If not set (None), multidimensional data will be expanded to 1 dimension for calculation.
        
    Method = str. Default 'Q'. 
        Buishand's method. Supported methods include: 

        'Q', 'Range', 'LL Ration', 'U'.

    Returns
    ----------
    Type: namedtuple.
        Statistic:
            R('Range'): Buishand's Q Statistics range divided by squire root of sample size [R/sqrt(n)].
            
            Q('Q'): Maximum of absolute Buishand's Q Statistics divided by squire root of sample size [Q/sqrt(n)].
            
            V('LL Ration'): Maximum of absolute Buishand's weighted adjusted partial sum S.
            
            U('U'): Buishand's U Statistics.
        LOC: Probable change point location index (Start from 1).
        
    '''

    return _cana.Homogeneity(Data, Axis).Buishand(Method)

def SNHT(Data, Axis = None):
    '''
    Checks homogeneity test using H. Alexandersson (1986) method.

    Parameters
    ----------
    Data: array. 
        Data to be tested.

    **Optional
    ----------
    Axis = int. Default None. 
        Calculation axis. If not set (None), multidimensional data will be expanded to 1 dimension for calculation.
        
    Returns
    ----------
    Type: namedtuple.
        MAXT: Maximum of SNHT T Statistics.
        
        LOC: Probable change point location index (Start from 1).
        
    '''

    return _cana.Homogeneity(Data, Axis).SNHT()

def Pettitt(Data, Axis = None):
    '''
    Checks homogeneity test using A. N. Pettitt's (1979) method.

    Parameters
    ----------
    Data: array. 
        Data to be tested.

    **Optional
    ----------
    Axis = int. Default None. 
        Calculation axis. If not set (None), multidimensional data will be expanded to 1 dimension for calculation.
        
    Returns
    ----------
    Type: namedtuple.
        MAXU: Maximum of absolute Pettitt's U Statistics.
        
        LOC: Probable change point location index (Start from 1).
        
        p: p-value of the significance test.
        
    '''

    return _cana.Homogeneity(Data, Axis).Pettitt()


