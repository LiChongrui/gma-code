# -*- coding: utf-8 -*-

from .algorithm import raster as _rasp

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
    OutFormat = str. Default 'GTiff'.
        Output file format. For other formats, see rasp.ToOtherFormat.

    '''

    _rasp.RAProcessing(OutFormat).BandSynthesis(InFiles, OutFile)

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
    Band = int. Default None.
        Number of the element calculation band. Start with 1. Export all by default (None).

    OutFormat = str. Default 'GTiff'.
        Output file format. For other formats, see rasp.ToOtherFormat.

    '''
    
    _rasp.RAProcessing(OutFormat).BandDecomposition(InFile, OutPath, Bands = Bands)    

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

    OutFormat = str. Default 'GTiff'.
        Output file format. For other formats, see rasp.ToOtherFormat.

    '''
    
    _rasp.RAProcessing(OutFormat).Clip(InFile, OutFile, CutLineFile, 
                                       LayerID = LayerID,
                                       FeatureID = FeatureID,
                                       InNoData = InNoData,
                                       OutNoData = OutNoData)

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
    OutFormat = str. Default 'GTiff'.
        Output file format. Supported formats include:
            
        'AAIGrid', 'ADRG', 'ARG', 'BAG', 'BLX', 'BMP', 'BT', 'BYN', 'CALS',
        'CEOS', 'COG', 'CTable2', 'DDS', 'DTED', 'EHdr', 'ELAS', 'ENVI', 'ERS', 'EXR', 'FIT',
        'FITS', 'GIF', 'GPKG', 'GS7BG', 'GSBG', 'GTiff', 'HDF4Image', 'HF2', 'HFA', 'ILWIS', 'ISCE',
        'ISIS2', 'ISIS3', 'JP2OpenJPEG', 'JPEG', 'KMLSuperoverlay', 'KRO', 'LCP', 'Leveller',
        'MBTiles', 'MEM', 'MFF', 'MFF2', 'MRF', 'NITF', 'NTv2', 'NWT_GRD', 'PAux', 'netCDF',
        'PCIDSK', 'PCRaster', 'PDF', 'PDS4', 'PNG', 'PNM', 'PostGISRaster', 'R', 'RMF', 'ROI_PAC',
        'RRASTER', 'RST', 'Rasterlite', 'SAGA', 'SGI', 'SIGDEM', 'SQLite', 'Terragen', 'USGSDEM',
        'VICAR', 'VRT', 'WEBP', 'WMS', 'XPM', 'XYZ', 'ZMAP', 'Zarr'.
    '''
    
    _rasp.RAProcessing(OutFormat).ToOtherFormat(InFile, OutFile)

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

    OutFormat = str. Default 'GTiff'.
        Output file format. For other formats, see rasp.ToOtherFormat.
        
    '''

    _rasp.RAProcessing(OutFormat).Mosaic(InFiles, OutFile, InNoData = InNoData, OutNoData = OutNoData)

def Resample(InFile, OutFile, Resolution, Method = 2, InNoData = None, OutNoData = None, OutFormat = 'GTiff'):
    '''
    Change the spatial resolution of the raster.

    Parameters
    ----------
    InFile: str.
        The input raster file path.

    OutFile: str.
        The output raster file path.

    Resolution: float.
        Resampling resolution.

    **Optional
    ----------
    Method = int or str. Default 'Cubic'.
        Resampling method. Supported resampling methods include: 
            
        0: 'Nearest Neighbour', 1: 'Bilinear', 2: 'Cubic', 3: 'CubicSpline', 4: 'Lanczos',
        5: 'Average', 6: 'RMS', 7: 'Mode'. 

    InNoData = float. Default None.
        Invalid value for the input raster.

    OutNoData = float. Default None.
        Invalid value for the output raster.

    OutFormat = str. Default 'GTiff'.
        Output file format. For other formats, see rasp.ToOtherFormat.
        
    '''

    _rasp.RAProcessing(OutFormat).Resample(InFile, OutFile, Resolution, 
                                           Method = Method,
                                           InNoData = InNoData, 
                                           OutNoData = OutNoData)

def Reproject(InFile, OutFile, OutProjection, InNoData = None, OutNoData = None, OutFormat = 'GTiff'):
    '''
    Project a raster from one coordinate system to another.

    Parameters
    ----------
    InFile: str.
        The input raster file path.

    OutFile: str.
        The output raster file path.

    Projection = str or int.
        The output coordinate system. Can be EPSG, WKT, Proj4, and other types of coordinate
        characters.

    **Optional
    ----------
    InNoData = float. Default None.
        Invalid value for the input raster.

    OutNoData = float. Default None.
        Invalid value for the output raster.

    OutFormat = str. Default 'GTiff'.
        Output file format. For other formats, see rasp.ToOtherFormat.
        
    '''
    _rasp.RAProcessing(OutFormat).Reproject(InFile, OutFile, OutProjection, 
                                            InNoData = InNoData,
                                            OutNoData = InNoData)

def ChangeDataType(InFile, OutFile, DataType, OutFormat = 'GTiff'):
    '''
    Convert the data type of raster.

    Parameters
    ----------
    InFile: str.
        The input raster file path.

    OutFile: str.
        The output raster file path.

    DataType: int or str.
        A code or string tag for the output raster data type. Supported data 
        types include:

        'Unknown':0, 'Byte':1, 'UInt16':2, 'Int16':3, 'UInt32':4, 'Int32':5,'Float32':6,
        'Float64':7, 'CInt16':8, 'CInt32':9, 'CFloat32':10, 'CFloat64':11

    **Optional
    ----------
    OutFormat = str. Default 'GTiff'.
        Output file format. For other formats, see rasp.ToOtherFormat.
        
    '''
    
    _rasp.RAProcessing(OutFormat).ChangeDataType(InFile, OutFile, DataType)
                                           
def MultiSDSToTif(InFile, OutPath, Variable = None, Dimension = None, Projection = None):
    '''
    Extract multidimensional data with subdatasets into single-band GTiff files.

    Parameters
    ----------
    InFile: str.
        The input raster file path.

    OutPath: str.
        The output folder path.

    **Optional
    ----------
    Variable = list. Default None.
        The str list of variables to extract. Default all variables (None).

    Dimension = list. Default None.
        The int list of dimensions to convert. Default all dimensions (None).

    Projection = str, int or None. Default None.
        The data coordinate system. Can be EPSG, WKT, Proj4, and other types of coordinate
        characters. The default is no coordinate system!

    '''
    
    _rasp.MultiSDSToTif(InFile, OutPath, Variable = Variable, Dimension = Dimension, Projection = Projection)

def ToVector(InFile, OutVector, FieldName = 'Value', TranBand = 1, OutFormat = 'ESRI Shapefile'):
    '''
    Convert a raster file to a vector file.

    Parameters
    ----------
    InFile: str.
        The input raster file path.

    OutVector: str.
        The output vector path.

    **Optional
    ----------
    FieldName = str. Default 'Value'.
        The name of the output vector field.

    TranBand = int. Default 1.
        Number of the element calculation band. Start with 1.

    OutFormat = str. Default 'ESRI Shapefile'.
        Output file format. For other formats, see vesp.ToOtherFormat.

    Describe
    ----------
    You don't need to set the type (point, line, polygon, etc.), which is automatically 
    determined by default based on the raster data.

    '''
    
    _rasp.ToVector(InFile, OutVector, FieldName = FieldName, TranBand = TranBand, OutFormat = OutFormat)

def WriteRaster(OutFile, DataArray, Projection = None, Transform = None, Format = 'GTiff',
                DataType = None, NoData = None):
    '''
    Save the numpy array as a raster.

    Parameters
    ----------
    OutFile: str.
        The output raster file path.

    DataArray: array.
        The array that needs to be written out.

    **Optional
    ----------
    Projection = str. Default None.
        Output raster coordinate system. By default, no coordinate system is specified.

    Transform = tuple. Default None.
        Affine transformation of the output raster. The affine transformation is not 
        specified by default (None).

    Format = str. Default 'GTiff'.
        Output file format. For other formats, see rasp.ToOtherFormat.

    DataType = str. Default None.
        A code or string tag for the output raster data type. The default is determined 
        according to the data type of the written array (None). For other types, 
        see rasp.ChangeDataType.

    NoData = float. Default None.
        Invalid value for output raster. The default is not specified (None).

    '''
    
    _rasp.RAProcessing(Format).WriteRaster(OutFile, DataArray, Projection = Projection, Transform = Transform,
                                           DataType = DataType, NoData = NoData)

def GenerateOVR(InFile, Force = False, MINSize = 10.0, Compress = 'DEFLATE', Resample = 'NEAREST', BlockSize = 128):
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
    
    Compress = str. Default 'DEFLATE'.
        The compression method of the pyramid file. Supported compression methods include:
    
        'NONE', 'LZW', 'PACKBITS', 'JPEG', 'CCITTRLE', 'CCITTFAX3', 'CCITTFAX4', 'DEFLATE', 
        'LZMA', 'ZSTD', 'WEBP', 'LERC', 'LERC_DEFLATE', 'LERC_ZSTD'. 
    
    Resample = str. Default 'NEAREST'.
        The resampling method of the pyramid file. Supported resampling methods include:
    
        'AVERAGE', 'AVERAGE_MAGPHASE', 'RMS', 'BILINEAR', 'CUBIC', 'CUBICSPLINE', 'GAUSS', 
        'LANCZOS', 'MODE', 'NEAREST', 'NONE'. 
                                
    BlockSize = int. Default 128.
        The block size for generating the pyramid process.               
    
    '''
    
    _rasp.GenerateOVR(InFile, Force = Force, MINSize = MINSize, Compress = Compress, Resample = Resample, 
                      BlockSize = BlockSize)

def OrthophotoCorrection(InFile, OutFile, DEM = None, Resample = 0, OutFormat = 'GTiff'):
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

    Resample = int or str. Default 'Nearest Neighbour'.
        Resampling method. For other resampling methods, see rasp.Resample.

    OutFormat = str. Default 'GTiff'.
        Output file format. For other formats, see rasp.ToOtherFormat.

    '''
    
    _rasp.RAProcessing(OutFormat).OrthophotoCorrection(InFile, OutFile, DEM = DEM, Resample = Resample)

def Deformation(InFiles, OutFile, CutLineFile = None, ResampleMethod = 0, Resolution = None,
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
        
    ResampleMethod = int or str. Default 0.
        Resampling method. For other resampling methods, see rasp.Resample.
        
    Resolution = float. Default None.
        Resampling resolution. The default (None) does not perform resampling.
    
    OutProjection = str, int or None. Default None.
        The output coordinate system. Can be EPSG, WKT, Proj4, and other types of coordinate
        characters. By default, the coordinate system of the input multidimensional data is 
        automatically read (None).

    InNoData = float. Default None.
        Invalid value for the input raster.

    OutNoData = float. Default None.
        Invalid value for the output raster.

    OutFormat = str. Default 'GTiff'.
        Output file format. For other formats, see rasp.ToOtherFormat.

    '''

    _rasp.RAProcessing(OutFormat).Deformation(InFiles, OutFile, 
                                              CutLineFile = CutLineFile, 
                                              ResampleMethod = ResampleMethod, 
                                              Resolution = Resolution, 
                                              OutProjection = OutProjection, 
                                              InNoData = InNoData, 
                                              OutNoData = OutNoData)

class Fusion:
    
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
            List of fused multispectral bands. For example [1,2...], the band count 
            starts at 1. The default is to fuse all bands of the input multispectral data (None).

            ***The weight value ('Weights') for each band is the same, determined by the 
            number of Bands, which is 1 / len(Bands).
        
        THNumber = int or 'ALL_CPUS'. Default None. 
            The number of threads that converge on the computer's CPU. Multithreading is 
            not used by default (None).

        InNoData = float. Default None.
            Invalid value for panchromatic and multispectral imagery (invalid value should be
            the same for all input data, otherwise this setting has no effect), also invalid value
            for output file. No invalid value (None) is set by default.

        OutFormat = str. Default 'GTiff'.
            Output file format. For other formats, see rasp.ToOtherFormat.

        '''
        
        _rasp.Fusion(InPanchromatic, InMultispectral, OutFile, OutFormat).Pansharpen(ResampleMethod = ResampleMethod, SpatAdjust = SpatAdjust,
                                                                                     Bands = Bands, NumThreads = NumThreads, BitDepth = BitDepth,
                                                                                     InNoData = InNoData)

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
        ColorTable to update the basic color table, and then add the updated color table
        to the input raster.

    '''
    
    _rasp.AddColorTable(InFile, TemplateFile = TemplateFile, ColorTable = ColorTable)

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
        
    OutFormat = str. Default 'GTiff'.
        Output file format. For other formats, see rasp.ToOtherFormat.

    '''
    
    _rasp.RAProcessing(OutFormat).SplitImage(InFile, OutPath, Size = Size, Lap = Lap, FillValue = FillValue)


     
    
