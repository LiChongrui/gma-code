# -*- coding: utf-8 -*-

from .._algos.spmis import extraction as _ext

def ExtractValues(Points, GMADataSet):
    '''
    Extracting data from raster dataset based on point coordinates.

    Parameters
    ----------
    Points: list, tuple or array.
        The X (longitude), Y (latitude) coordinates (and Z (elevation), if any) of the point 
        (or multiple points) to be transformed.

        For example: Points = [(130.1, 45.2), (131.5, 40.2)]
    
    GMADataSet: DataSet.
        A gma raster dataset.

    Returns
    ----------
    Type：DataFrame.

    '''

    return _ext.extract_values(Points, GMADataSet)

