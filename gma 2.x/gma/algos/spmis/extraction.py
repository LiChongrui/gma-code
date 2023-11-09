# -*- coding: utf-8 -*-
"""
空间杂项计算。
"""

from ..core.iplib import pd
from .utils import INITPoint
from ..dataio.rads import DataSet

def ExtractValues(Points, GMADataSet):
    '''值提取至点'''
    
    Points = INITPoint(Points)
    if isinstance(GMADataSet, DataSet) is False:
        raise TypeError('Please enter a gma DataSet.')
        
    GeoT = GMADataSet.GeoTransform
    Bands = GMADataSet.Bands
    
    BandsList = [f'Band{i + 1}' for i in range(Bands)]
    Out = pd.DataFrame(columns = ['X', 'Y'] + BandsList)
    Out[['X', 'Y']] = Points

    for i, D in Out.iterrows():
        Column = int((D['X'] - GeoT[0]) / GeoT[1])
        Row = int((D['Y'] - GeoT[3]) / GeoT[5])
        
        if Column < 0 or Row < 0:
            pass
        else:
            Out.loc[i, BandsList] = GMADataSet.ToArray(Row, Column, 1, 1).squeeze()


    return Out
        
