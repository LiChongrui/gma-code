# -*- coding: utf-8 -*-

from ..algos.rasp import kernel as _knl

def Aggregate(InFile, OutFile, KernelSize = 3, Method = 'Max', OutFormat = 'GTiff'):
    '''
    Aggregate raster.

    Parameters
    ----------
    InFile: str.
        The input raster file path.

    OutFile: str.
        The output raster file path.

    **Optional
    ----------
    KernelSize = int. Default 3. 
        Zoom factor. The output array is scaled by a factor of KernelSize.
    
    Method = str. Default 'Max'. 
        Aggregation method. Indicate how the value of each output cell is determined. 
        The default value is the maximum value (Max). Supported methods include:
    
        'Mean', 'Max', 'Min', 'Sum', 'Median'.
    
    OutFormat = str. Default 'GTiff'.
        Output file format. For other formats, see rasp.Basic.ToOtherFormat.
        
    Returns
    ----------
    Type: DataSet.
    
    '''
    return _knl.IMCalculation(InFile, OutFile, OutFormat).Aggregate(KernelSize, Method)


def GeneralFilter(InFile, OutFile, KernelSize = 3, Method = 'Median', OutFormat = 'GTiff'):
    '''
    Apply a general filter to a raster.

    Parameters
    ----------
    InFile: str.
        The input raster file path.

    OutFile: str.
        The output raster file path.

    **Optional
    ----------
    KernelSize = int. Default 3. 
        Filter kernel size.
           
    Method = str. Default 'Median'. 
        Indicate how the value of each output cell is determined. Supported methods include:
    
        'Mean', 'Max', 'Min', 'Sum', 'Median'.
    
    OutFormat = str. Default 'GTiff'.
        Output file format. For other formats, see rasp.Basic.ToOtherFormat.
    
    Returns
    ----------
    Type: DataSet.
    
    '''
    return _knl.IMCalculation(InFile, OutFile, OutFormat).GeneralFilter(KernelSize, Method)    
    
def GaussFilter(InFile, OutFile, KernelSize = 3, OutFormat = 'GTiff'):
    '''
    Apply a gaussian filter to a raster.

    Parameters
    ----------
    InFile: str.
        The input raster file path.

    OutFile: str.
        The output raster file path.

    **Optional
    ----------
    KernelSize = int. Default 3. 
        Filter kernel size.
    
    OutFormat = str. Default 'GTiff'.
        Output file format. For other formats, see rasp.Basic.ToOtherFormat.
    
    Returns
    ----------
    Type: DataSet.
    
    '''
    return _knl.IMCalculation(InFile, OutFile, OutFormat).GaussFilter(KernelSize) 

