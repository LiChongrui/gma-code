# -*- coding: utf-8 -*-

from ..algos.rasp import basic as _bas

def AddColorTable(InFile, TemplateFile = None, ColorTable = None):
    '''
    Add color table to the raster file.

    Parameters
    ----------
    InFile: str.
        The input raster file path.

    **Optional
    ----------
    TemplateFile = str. Default None.
        Template raster path. If a template raster is set, adds the template raster's 
        color table to the input raster.

    ColorTable = dict. Default None.
        Color table. The format is {value: (R,G,B,A)}. Default is not set (None).

        For example: ColorTable = {10:(200,50,100,255), 20:(200,50,100,255)}. 

        If ColorTable is set, then:

        1. If TemplateFile is not set (None), use ColorTable to update the color table
        of the input raster.

        2. If TemplateFile is set, use the TemplateFile color table as the basis, and use
        ColorTable to update the Basic color table, and then add the updated color table
        to the input raster.

    '''
    
    return _bas.SingleSelfPro(InFile, Mode = 1).AddColorTable(TemplateFile, ColorTable)
    
def BandSynthesis(InFiles, OutFile, OutFormat = 'GTiff'):
    '''
    Combine single-band files into a multi-band file.

    Parameters
    ----------
    InFiles: str or list.
        The input raster path or path collection.

    OutFile: str.
        The output raster file path.

    **Optional
    ----------
    OutFormat = str or a class of gma RasterFormat. Default 'GTiff'.
        Output file format. For more, see rasp.Basic.ToOtherFormat.
        
    Returns
    ----------
    Type: DataSet.

    '''
   
    return _bas.MultiInPro(InFiles, OutFile, OutFormat).BandSynthesis()
    
def ChangeDataType(InFile, OutFile, DataType, OutFormat = 'GTiff'):
    '''
    Convert the data type of raster.

    Parameters
    ----------
    InFile: str.
        The input raster file path.

    OutFile: str.
        The output raster file path.

    DataType: str.
        A code or string tag for the output raster data type. Supported data 
        types include:

        'Unknown', 'Byte', 'UInt16', 'Int16', 'UInt32', 'Int32','Float32',
        'Float64', 'CInt16', 'CInt32', 'CFloat32', 'CFloat64'

    **Optional
    ----------
    OutFormat = str or a class of gma RasterFormat. Default 'GTiff'.
        Output file format. For more, see rasp.Basic.ToOtherFormat.

    Returns
    ----------
    Type: DataSet.
        
    '''
    
    return _bas.SingleInPro(InFile, OutFile, OutFormat).ChangeDataType(DataType)

def Clip(InFile, OutFile, CutLineFile, LayerID = 0, FeatureID = None, InNoData = None, OutNoData = None, OutFormat = 'GTiff'):
    '''
    Clip the raster by the vector boundary.

    Parameters
    ----------
    InFile: str.
        The input raster file path.

    OutFile: str.
        The output raster file path.

    CutLineFile: str.
        The cut line vector file path.

    **Optional
    ----------
    LayerID = int. Default 0.
        Layer ID of the cut line vector.
    
    FeatureID = list. Default None.
        Feature ID of the mask layer. Default masks all features (None).
    
    InNoData = float. Default None.
        Invalid value for the input raster.

    OutNoData = float. Default None.
        Invalid value for the output raster.

    OutFormat = str or a class of gma RasterFormat. Default 'GTiff'.
        Output file format. For more, see rasp.Basic.ToOtherFormat.
        
    Returns
    ----------
    Type: DataSet.

    '''
    
    return _bas.SingleInPro(InFile, OutFile, OutFormat).Clip(CutLineFile, 
                                                             LayerID,
                                                             FeatureID,
                                                             InNoData,
                                                             OutNoData)

def Deformation(InFiles, OutFile, CutLineFile = None, ResampleMethod = 'Nearest', Resolution = None,
                OutProjection = None, InNoData = None, OutNoData = None, OutFormat = 'GTiff'):

    '''
    Complete one or more functions of mosaic-cropping-resampling-reprojection-format conversion.

    Parameters
    ----------
    InFiles: str or list.
        The input raster path or path collection. If it is a list, Mosaic will be executed.

    OutFile: str.
        The output raster file path.

    **Optional
    ----------
    CutLineFile: str. Default None.
        The cut line vector file path. If present, the output raster will be clipped with 
        this vector file.
        
    ResampleMethod = str. Default 'Nearest'.
        Resampling method. For other resampling methods, see Basic.Resample.
        
    Resolution = float. Default None.
        Resampling resolution. The default (None) does not perform resampling.
    
    OutProjection = str, int, None or a class of gma SpatialReference. Default None.
        Coordinate system. Can be EPSG, WKT, Proj4, and other types of coordinate
        characters or SpatialReference class. By default(None), the coordinate system 
        will be automatically read.

    InNoData = float. Default None.
        Invalid value for the input raster.

    OutNoData = float. Default None.
        Invalid value for the output raster.

    OutFormat = str or a class of gma RasterFormat. Default 'GTiff'.
        Output file format. For more, see rasp.Basic.ToOtherFormat.
        
    Returns
    ----------
    Type: DataSet.

    '''

    return _bas.MultiInPro(InFiles, OutFile, OutFormat).Deformation(CutLineFile, 
                                                                    ResampleMethod, 
                                                                    Resolution, 
                                                                    OutProjection, 
                                                                    InNoData, 
                                                                    OutNoData)

def GenerateOVR(InFile, Force = False, MINSize = 10.0, Resample = 'Nearest', BlockSize = 128):
    '''
    Construct .ovr raster pyramids for GTiff files, or compulsorily construct .ovr pyramids for other types of raster format.

    Parameters
    ----------
    InFile: str.
        The input raster file path.

    **Optional
    ----------
    Force = bool. Default False.
        Whether to construct .ovr pyramids for all types of files. The default (False) 
        only adds pyramids to GTiff rasters.

    MINSize = float. Default 10.0.
        Minimum file size (MB). Raster files smaller than this size will not be pyramided.
        
    Method = str. Default 'Nearest'.
        Resampling method. Supported resampling methods include: 
            
        'Nearest', 'Bilinear', 'Cubic', 'CubicSpline', 'Lanczos',
        'Average', 'RMS', 'Mode'. 
                                
    BlockSize = int. Default 128.
        The block size for generating the pyramid process.               
    
    '''
    return _bas.SingleSelfPro(InFile).GenerateOVR(Force,
                                                  MINSize,
                                                  Resample,
                                                  BlockSize)

def Mosaic(InFiles, OutFile, InNoData = None, OutNoData = None, OutFormat = 'GTiff'):
    '''
    Combine multiple raster datasets into a new raster dataset.

    Parameters
    ----------
    InFiles: str or list.
        The input raster path or path collection.

    OutFile: str.
        The output raster file path.

    **Optional
    ----------
    InNoData = float. Default None.
        Invalid value for the input raster.

    OutNoData = float. Default None.
        Invalid value for the output raster.

    OutFormat = str or a class of gma RasterFormat. Default 'GTiff'.
        Output file format. For more, see rasp.Basic.ToOtherFormat.
        
    Returns
    ----------
    Type: DataSet.
        
    '''
    return _bas.MultiInPro(InFiles, OutFile, OutFormat).Mosaic(InNoData, OutNoData)

def OrthophotoCorrection(InFile, OutFile, DEM = None, ReMethod = 'Nearest', OutFormat = 'GTiff'):
    '''
    Orthorectify the image based on rational polynomial coefficients (RPC).

    Parameters
    ----------
    InFile: str.
        The input raster file path.

        The input raster must have internal RPC metadata or an external .rpb or _RPC.txt 
        file in the same path describing the RPC.

    OutFile: str.
        The output raster file path.

    **Optional
    ----------
    DEM = float or str. Default None.
        The name of the fixed height or DEM file used for RPC calculations. Default is
        not set (None).

    ReMethod = str. Default 'Nearest'.
        Resampling method. For other resampling methods, see Basic.Resample.

    OutFormat = str or a class of gma RasterFormat. Default 'GTiff'.
        Output file format. For more, see rasp.Basic.ToOtherFormat.
        
    Returns
    ----------
    Type: DataSet.

    '''
    
    return _bas.SingleInPro(InFile, OutFile, OutFormat).OrthophotoCorrection(DEM, ReMethod)

def Resample(InFile, OutFile, Resolution, ReMethod = 'Nearest', 
             InNoData = None, OutNoData = None, OutFormat = 'GTiff'):
    '''
    Change the spatial resolution of the raster.

    Parameters
    ----------
    InFile: str.
        The input raster file path.

    OutFile: str.
        The output raster file path.

    Resolution: float or list.
        Resampling resolution(X, Y).

    **Optional
    ----------
    ReMethod = str. Default 'Nearest'.
        Resampling method. Supported resampling methods include: 
            
        'Nearest', 'Bilinear', 'Cubic', 'CubicSpline', 'Lanczos',
        'Average', 'RMS', 'Mode'. 

    InNoData = float. Default None.
        Invalid value for the input raster.

    OutNoData = float. Default None.
        Invalid value for the output raster.

    OutFormat = str or a class of gma RasterFormat. Default 'GTiff'.
        Output file format. For more, see rasp.Basic.ToOtherFormat.

    Returns
    ----------
    Type: DataSet.
        
    '''
    
    return _bas.SingleInPro(InFile, OutFile, OutFormat).Resample(Resolution,
                                                                 ReMethod,
                                                                 InNoData, 
                                                                 OutNoData)

def Reproject(InFile, OutFile, OutProjection, InNoData = None, OutNoData = None, OutFormat = 'GTiff'):
    '''
    Project a raster from one coordinate system to another.

    Parameters
    ----------
    InFile: str.
        The input raster file path.

    OutFile: str.
        The output raster file path.

    Projection = str, int or a class of gma SpatialReference.
        Coordinate system. Can be EPSG, WKT, Proj4, and other types of coordinate
        characters or SpatialReference class.

    **Optional
    ----------
    InNoData = float. Default None.
        Invalid value for the input raster.

    OutNoData = float. Default None.
        Invalid value for the output raster.

    OutFormat = str or a class of gma RasterFormat. Default 'GTiff'.
        Output file format. For more, see rasp.Basic.ToOtherFormat.
        
    Returns
    ----------
    Type: DataSet.
        
    '''
    return _bas.SingleInPro(InFile, OutFile, OutFormat).Reproject(OutProjection, 
                                                                  InNoData,
                                                                  OutNoData)

def ToOtherFormat(InFile, OutFile, OutFormat = 'GTiff'):
    '''
    Convert the raster format to another.

    Parameters
    ----------
    InFile: str.
        The input raster file path.

    OutFile: str.
        The output raster file path.

    **Optional
    ----------
    OutFormat = str or a class of gma RasterFormat. Default 'GTiff'.
        Output file format. Supported formats include:
            
        'AAIGrid', 'ADRG', 'ARG', 'BAG', 'BLX', 'BMP', 'BT', 'BYN', 'CALS',
        'CEOS', 'COG', 'CTable2', 'DDS', 'DTED', 'EHdr', 'ELAS', 'ENVI', 'ERS', 'EXR', 'FIT',
        'FITS', 'GIF', 'GPKG', 'GS7BG', 'GSBG', 'GTiff', 'HDF4Image', 'HF2', 'HFA', 'ILWIS', 'ISCE',
        'ISIS2', 'ISIS3', 'JP2OpenJPEG', 'JPEG', 'KMLSuperoverlay', 'KRO', 'LCP', 'Leveller',
        'MBTiles', 'MEM', 'MFF', 'MFF2', 'MRF', 'NITF', 'NTv2', 'NWT_GRD', 'PAux', 'netCDF',
        'PCIDSK', 'PCRaster', 'PDF', 'PDS4', 'PNG', 'PNM', 'PostGISRaster', 'R', 'RMF', 'ROI_PAC',
        'RRASTER', 'RST', 'Rasterlite', 'SAGA', 'SGI', 'SIGDEM', 'SQLite', 'Terragen', 'USGSDEM',
        'VICAR', 'VRT', 'WEBP', 'WMS', 'XPM', 'XYZ', 'ZMAP', 'Zarr'.
        
    Returns
    ----------
    Type: DataSet.
        
    '''
    return _bas.SingleInPro(InFile, OutFile, OutFormat).ToOtherFormat()
