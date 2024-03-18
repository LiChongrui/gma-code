# -*- coding: utf-8 -*-

from ..algos.rasp import decompose as _spt

def SplitImage(InFile, OutPath, Size = 256, Lap = 0, FillValue = None, OutFormat = 'GTiff'):
    '''
    Split an image into smaller images (slices) of a specific number of rows and columns.

    Parameters
    ----------
    InFile: str.
        The input raster file path.

    OutPath: str.
        The output folder path. Output slices are automatically named. Naming rules:

        <input file name>_<slice left border>_<slice upper border>.xxx

        Where xxx is the extension of the input video driver format.

    **Optional
    ----------
    Size = int. Default 256.
        Slice size. The row and column size of the slice result.

    Lap = int. Default 0.
        Outputs the degree of overlap of adjacent slices.

    FillValue = None, float or 'AUTO'. Default None.
        The processing method when the edge slice is not enough size. The meaning of
        the different parameters:

        (1) None: Ignore edge values. No expansion will be performed, and partial 
        slices that are less than Size will be discarded.

        (2) float: The part that is less than Size will be filled with this value.

        (3) 'AUTO': The part that is not enough Size will be filled with the NoData 
        value of the input raster. If NoData does not exist, it automatically tries 
        to expand the fill value.
        
    OutFormat = str or a class of gma RasterFormat. Default 'GTiff'.
        Output file format. For more, see rasp.Basic.ToOtherFormat.

    '''
    
    _spt.MultiOPro(InFile, OutPath, OutFormat).SplitImage(Size, Lap, FillValue)

def BandDecomposition(InFile, OutPath, Bands = None, OutFormat = 'GTiff'):
    '''
    Split (or extract) a multi-band file into single-band files.

    Parameters
    ----------
    InFile: str.
        The input raster file path.

    OutPath: str.
        The output folder path.

    **Optional
    ----------
    Bands = int. Default None.
        Number of the element calculation band. Start with 0. Export all by default (None).

    OutFormat = str or a class of gma RasterFormat. Default 'GTiff'.
        Output file format. For more, see rasp.Basic.ToOtherFormat.

    '''
    
    _spt.MultiOPro(InFile, OutPath, OutFormat).BandDecomposition(Bands) 


