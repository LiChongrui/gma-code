# -*- coding: utf-8 -*-
"""
空间杂项计算。
"""

from .base import pd, init_points, DataSet

def extract_values(points, gds):
    '''值提取至点'''
    
    points = init_points(points)
    if isinstance(gds, DataSet) is False:
        raise TypeError('Please enter a gma DataSet.')
        
    geot = gds.GeoTransform
    bands = gds.Bands
    
    bands_list = [f'Band_{b}' for b in range(1, bands + 1)]
    out = pd.DataFrame(columns = ['X', 'Y'] + bands_list)
    out[['X', 'Y']] = points

    for i, d in out.iterrows():
        column = int((d['X'] - geot[0]) / geot[1])
        row = int((d['Y'] - geot[3]) / geot[5])
        
        if column < 0 or row < 0:
            pass
        else:
            out.loc[i, bands_list] = gds.ToArray(row, column, 1, 1).squeeze()

    return out
        
