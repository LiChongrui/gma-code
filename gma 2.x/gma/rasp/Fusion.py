# -*- coding: utf-8 -*-

from ..algos.rasp import fusion as _fus

def Pansharpen(InPanchromatic, InMultispectral, OutFile, ResampleMethod = None, SpatAdjust = None, Bands = None,
               NumThreads = None, BitDepth = None, InNoData = None, OutFormat = 'GTiff'):

    '''
    Fusion of panchromatic and multispectral images based on Pansharpen method.
    
    Parameters
    ----------
    InPanchromatic: str.
        The panchromatic image path.

    Multispectral: str.
        The multispectral image path.

    OutFile: str.
        The output raster file path.

    **Optional
    ----------
    ResampleMethod: str. Default 'Cubic'(None).
        Resampling method. Supported resampling methods include:

        'Nearest', 'Bilinear', 'Cubic', 'CubicSpline', 'Lanczos', 'Average'.

    SpatAdjust: str. Default 'Union'（None）.
        Space coordinate system adjustment. Supported adjustments methods include:
            
        'Union', 'Intersection', 'None', 'NoneWithoutWarning'.

    Bands = list. Default None.
        List of fused multispectral bands. For example [0, 1,2...], the band count 
        starts at 0. The default is to fuse all bands of the input multispectral data (None).

        ***The weight value ('Weights') for each band is the same, determined by the 
        number of Bands, which is 1 / len(Bands).
    
    NumThreads = int or 'ALL_CPUS'. Default None. 
        The number of threads that converge on the computer's CPU. Multithreading is 
        not used by default (None).
        
    BitDepth = int. Default None.
        The amount of information used to represent each pixel or sample.

    InNoData = float. Default None.
        Invalid value for panchromatic and multispectral imagery (invalid value should be
        the same for all input data, otherwise this setting has no effect), also invalid value
        for output file. No invalid value (None) is set by default.

    OutFormat = str or a class of gma RasterFormat. Default 'GTiff'.
        Output file format. For more, see rasp.Basic.ToOtherFormat.
 
    Returns
    ----------
    Type: DataSet.

    '''
    FusionC = _fus.FusionPro(InPanchromatic, InMultispectral, OutFile, OutFormat)
    
    return FusionC.Pansharpen(ResampleMethod = ResampleMethod, SpatAdjust = SpatAdjust,
                              Bands = Bands, NumThreads = NumThreads, BitDepth = BitDepth,
                              InNoData = InNoData)
