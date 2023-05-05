# -*- coding: utf-8 -*-

from .algorithm.rasp import basic as _bas
from .algorithm.rasp import decompose as _spt
from .algorithm.rasp import fusion as _fus
from .algorithm.rasp import kernel as _knl
from .algorithm.rasp import multidim as _mtd
from .algorithm.rasp import extract as _ex
from .algorithm.rasp import surface as _sf

class Basic:
    '''Basic raster tools.'''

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
        OutFormat = str. Default 'GTiff'.
            Output file format. For other formats, see rasp.ToOtherFormat.
            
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
        OutFormat = str. Default 'GTiff'.
            Output file format. For other formats, see rasp.ToOtherFormat.
    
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
    
        OutFormat = str. Default 'GTiff'.
            Output file format. For other formats, see rasp.ToOtherFormat.
            
        Returns
        ----------
        Type: DataSet.
    
        '''
        
        return _bas.SingleInPro(InFile, OutFile, OutFormat).Clip(CutLineFile, 
                                                                 LayerID,
                                                                 FeatureID,
                                                                 InNoData,
                                                                 OutNoData)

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
    
        OutFormat = str. Default 'GTiff'.
            Output file format. For other formats, see rasp.ToOtherFormat.
            
        Returns
        ----------
        Type: DataSet.
            
        '''
        return _bas.MultiInPro(InFiles, OutFile, OutFormat).Mosaic(InNoData, OutNoData)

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
            
        Returns
        ----------
        Type: DataSet.
    
        '''
        
        return _bas.SingleInPro(InFile, OutFile, OutFormat).OrthophotoCorrection(DEM, Resample)
    
    def Resample(InFile, OutFile, Resolution, Method = 'Nearest', 
                 InNoData = None, OutNoData = None, OutFormat = 'GTiff'):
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
        Method = str. Default 'Nearest'.
            Resampling method. Supported resampling methods include: 
                
            'Nearest', 'Bilinear', 'Cubic', 'CubicSpline', 'Lanczos',
            'Average', 'RMS', 'Mode'. 
    
        InNoData = float. Default None.
            Invalid value for the input raster.
    
        OutNoData = float. Default None.
            Invalid value for the output raster.
    
        OutFormat = str. Default 'GTiff'.
            Output file format. For other formats, see rasp.ToOtherFormat.
    
        Returns
        ----------
        Type: DataSet.
            
        '''
        
        return _bas.SingleInPro(InFile, OutFile, OutFormat).Resample(Resolution,
                                                                     Method,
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
            
        Returns
        ----------
        Type: DataSet.
            
        '''
        return _bas.SingleInPro(InFile, OutFile, OutFormat).ToOtherFormat()

class Extraction:
    '''Extraction analysis tools.'''
    
    def Isopleth(InFile, OutFile, Band = 1, Interval = 50.0, Base = 0.0, OutFormat = 'ESRI Shapefile'):
        '''
        Generate a smooth curve formed by connecting points with equal quantity index values.

        Parameters
        ----------
        InFile: str.
            The input raster file path.

        OutFile: str.
            The output vector file path.

        **Optional
        ----------
        Band = int. Default 1.
            The number of the band to be calculated starts from 1.

        Interval = float. Default 50.0.
            Isopleth interval.

        Base = float. Default 0.0.
            The offset from the zero point of the start of the interval.
        
        OutFormat = str. Default 'ESRI Shapefile'.
            Output file format. For other formats, see vesp.ToOtherFormat.
            
        Returns
        ----------
        Type: Layer.

        '''

        return _ex.ExtToVector(InFile, OutFile, OutFormat, Band).Isopleth(Interval, Base) 

    def Reclassify(InFile, OutFile, Remap, Method = 'Range', OutFormat = 'GTiff'):
        '''
        Reclassifies (or changes) the values in a raster.

        Parameters
        ----------
        InFile: str.
            The input raster file path.

        OutFile: str.
            The output vector file path.
            
        Remap: list.
            Remap object. Used to remap an input value or range definition to a new value. 
            The format is [[mapping1, value1], [mapping2, value2],...].
            
            Note: Items containing NAN will be rejected directly.
            
        **Optional
        ----------
        Method = str. Default 'Range'.
            Specifies how to reclassify the values of the input raster. May be: 'Range' or 'Unique'.
            
            'Range': The data in the range will be mapped.
                
            'Unique': Mapped strictly on a one-to-one basis.
            
            For example:
                Remap = [[1000, 1],
                         [2000, 2],
                         [3000, 3]]
                
                1. Method = 'Range'.
                    Data <= 1000: --> 1
                    1000 < Data <= 1000: --> 2
                    2000 < Data <= 3000: --> 3
                    Data > 3000: --> NoData
                
                2. Method = 'Unique'.
                    Data == 1000: --> 1
                    Data == 2000: --> 2   
                    Data == 3000: --> 3 
                    Other values: --> NoData
            
        
        OutFormat = str. Default 'GTiff'.
            Output file format. For other formats, see rasp.ToOtherFormat.
        
        Returns
        ----------
        Type: DataSet.

        '''

        return _ex.ExtToRaster(InFile, OutFile, OutFormat).Reclassify(Remap, Method)

    def ToVector(InFile, OutVector, FieldName = 'Value', Band = 1, 
                 GeomType = 'Polygon', OutFormat = 'ESRI Shapefile'):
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
    
        Band = int. Default 1.
            Number of the element calculation band. Start with 1.
            
        GeomType = str. Default 'Polygon'.
            Vector geometry type. Can be 'Point', 'MultiPoint', 'Line', 'MultiLine', 'MultiPolygon' or 'Polygon'.
    
        OutFormat = str. Default 'ESRI Shapefile'.
            Output file format. For other formats, see vesp.ToOtherFormat.
        
        Returns
        ----------
        Type: Layer.

        '''
        
        return _ex.ExtToVector(InFile, OutVector, OutFormat, Band).ToVector(FieldName, GeomType)
        
class Fusion:
    '''Extraction analysis tools.'''
    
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
 
        Returns
        ----------
        Type: DataSet.

        '''
        FusionC = _fus.FusionPro(InPanchromatic, InMultispectral, OutFile, OutFormat)
        
        return FusionC.Pansharpen(ResampleMethod = ResampleMethod, SpatAdjust = SpatAdjust,
                                  Bands = Bands, NumThreads = NumThreads, BitDepth = BitDepth,
                                  InNoData = InNoData)
    
class Kernel:
    '''Kernel arithmetic and filtering tools.'''
    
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
            Output file format. For other formats, see rasp.ToOtherFormat.
            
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
            Output file format. For other formats, see rasp.ToOtherFormat.
        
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
            Output file format. For other formats, see rasp.ToOtherFormat.
        
        Returns
        ----------
        Type: DataSet.
        
        '''
        return _knl.IMCalculation(InFile, OutFile, OutFormat).GaussFilter(KernelSize) 
    
class Multidim:
    '''Multi-dimensional raster tools.'''
    
    def ToNORRaster(InFile, OutPath, Variable = None, ExtAllBands = True, Projection = None, OutFormat = 'GTiff'):
        '''
        Extract Multi-dimensional raster with subdatasets to normal raster files.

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

        ExtAllBands = bool. Default True.
            Whether to extract each waveform of each subdata to a single waveform file.

        Projection = str, int or None. Default None.
            The data coordinate system. Can be EPSG, WKT, Proj4, and other types of coordinate
            characters. The default is no coordinate system!
            
        OutFormat = str. Default 'GTiff'.
            Output file format. For other formats, see rasp.ToOtherFormat.
            
        Returns
        ----------
        Type: List of DataSet.

        '''
        
        return _mtd.ExtractionPro(InFile, OutPath, OutFormat).ToNORRaster(Variable, 
                                                                          ExtAllBands, 
                                                                          Projection)

class Decompose:
    '''Raster decomposition tools.'''
    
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
            
        Returns
        ----------
        Type: List of DataSet.
    
        '''
        
        return _spt.MultiOPro(InFile, OutPath, OutFormat).SplitImage(Size, Lap, FillValue)
    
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
    
        Returns
        ----------
        Type: List of DataSet.
    
        '''
        
        return _spt.MultiOPro(InFile, OutPath, OutFormat).BandDecomposition(Bands) 
     
class Surface:
    '''Surface analysis tools.'''

    def Roughness(InFile, OutFile, OutFormat = 'GTiff', ComputeEdges = True, Band = 1):
        '''
        Calculate roughness from any supported DEM raster file!
        
        Parameters
        ----------
        InFile: str.
            The input raster file path.

        OutFile: str.
            The output raster file path.

        **Optional
        ----------
        OutFormat = str. Default 'GTiff'.
            Output file format. For other formats, see rasp.ToOtherFormat.
        
        ComputeEdges = bool. Default True.
            Whether to compute raster edge data and data near no data values. 
            Setting values that are not True are treated as False.
        
        Band = int. Default 1.
            Number of the element calculation band. Start with 1.
            
        Returns
        ----------
        Type: DataSet.

        '''
        
        return _sf.DEMProcessing(InFile, OutFile, OutFormat).Roughness(ComputeEdges, Band)
        
    def HillShade(InFile, OutFile, OutFormat = 'GTiff', ComputeEdges = True, Band = 1, ZFactor = 1.0, Scale = 1.0,
                  Azimuth = 315.0, Altitude = 45.0, Combined = False, ZevenbergenThorne = False):
        '''
        Calculate hillshade from any supported DEM raster file!

        Parameters
        ----------
        InFile: str.
            The input raster file path.

        OutFile: str.
            The output raster file path.

        **Optional
        ----------
        OutFormat = str. Default 'GTiff'.
            Output file format. For other formats, see rasp.ToOtherFormat.
        
        ComputeEdges = bool. Default True.
            Whether to compute raster edge data and data near no data values. 
            Setting values that are not True are treated as False.
        
        Band = int. Default 1.
            Number of the element calculation band. Start with 1.

        ZFactor = float. Default 1.0.
            Vertical exaggeration.
        
        Scale = float. Default 1.0.
            The ratio of vertical units to horizontal. If the vertical unit is m 
            and the horizontal unit is °, you can set Scale = 111120.

        Azimuth = float. Default 315.0.
            Azimuth of the light(°).
       
        Altitude = float. Default 45.0.
            Altitude of the light(°).
        
        Combined = bool. Default False.
            Whether to compute blended shadows. Setting values that are not True 
            are treated as False.
        
        ZevenbergenThorne = bool. Default False.
            Whether to use the 'ZevenbergenThorne' method instead. The default (False) 
            is calculated using the 'Horn' method. Setting values that are not True 
            are treated as False.
            
        Returns
        ----------
        Type: DataSet.
       
        '''
        
        return _sf.DEMProcessing(InFile, OutFile, OutFormat).HillShade(ComputeEdges, 
                                                                       Band, 
                                                                       ZFactor, 
                                                                       Scale, 
                                                                       Azimuth, 
                                                                       Altitude, 
                                                                       Combined, 
                                                                       ZevenbergenThorne)
        
    def Slope(InFile, OutFile, OutFormat = 'GTiff', ComputeEdges = True, Band = 1, Scale = 1.0, 
              UseDegree = True, ZevenbergenThorne = False):
        '''
        Calculate slope from any supported DEM raster file!

        Parameters
        ----------
        InFile: str.
            The input raster file path.

        OutFile: str.
            The output raster file path.
            
        **Optional
        ----------
        OutFormat = str. Default 'GTiff'.
            Output file format. For other formats, see rasp.ToOtherFormat.
        
        ComputeEdges = bool. Default True.
            Whether to compute raster edge data and data near no data values. 
            Setting values that are not True are treated as False.
        
        Band = int. Default 1.
            Number of the element calculation band. Start with 1.
            
        Scale = float. Default 1.0.
            The ratio of vertical units to horizontal. If the vertical unit is m 
            and the horizontal unit is °, you can set Scale = 111120.

        UseDegree = bool. Default True.
            Whether to use degrees (°) for slope. If false (False), the slope is expressed
            as a percentage (%).
        
        ZevenbergenThorne = bool. Default False.
            Whether to use the 'ZevenbergenThorne' method instead. The default (False) 
            is calculated using the 'Horn' method. Setting values that are not True 
            are treated as False.

        Returns
        ----------
        Type: DataSet.
       
        '''  
        
        return _sf.DEMProcessing(InFile, OutFile, OutFormat).Slope(ComputeEdges, 
                                                                   Band, 
                                                                   Scale,
                                                                   UseDegree, 
                                                                   ZevenbergenThorne)        
    
    def Aspect(InFile, OutFile, OutFormat = 'GTiff', ComputeEdges = True, Band = 1, 
               ZevenbergenThorne = False, Trigonometric = False, ZeroForFlat = False):
        '''
        Calculate aspect from any supported DEM raster file!

        Parameters
        ----------
        InFile: str.
            The input raster file path.

        OutFile: str.
            The output raster file path.

        **Optional
        ----------
        OutFormat = str. Default 'GTiff'.
            Output file format. For other formats, see rasp.ToOtherFormat.
        
        ComputeEdges = bool. Default True.
            Whether to compute raster edge data and data near no data values. 
            Setting values that are not True are treated as False.
        
        Band = int. Default 1.
            Number of the element calculation band. Start with 1.
        
        ZevenbergenThorne = bool. Default False.
            Whether to use the 'ZevenbergenThorne' method instead. The default (False) 
            is calculated using the 'Horn' method. Setting values that are not True 
            are treated as False.
        
        Trigonometric = bool. Default False.
            Whether to use (triangular) angles instead of azimuths. Setting values that 
            are not True are treated as False.
        
            Azimuth angle: take the true north direction as 0°, and the horizontal included 
            angle between the clockwise direction and the target direction line.
            
            (Triangular) angle: 0° from due east. The horizontal angle between the 
            counterclockwise direction and the target direction line.
            
        ZeroForFlat = bool. Default False.
            Whether to assign 0 to areas with 0° aspect. The default (False) assignment is -9999.
            Setting values that are not True are treated as False.
            
        Returns
        ----------
        Type: DataSet.
       
        '''
        
        return _sf.DEMProcessing(InFile, OutFile, OutFormat).Aspect(ComputeEdges,
                                                                    Band, 
                                                                    ZevenbergenThorne, 
                                                                    Trigonometric, 
                                                                    ZeroForFlat)
    
    def TRI(InFile, OutFile, OutFormat = 'GTiff', ComputeEdges = True, Band = 1):
        '''
        Calculate Terrain Ruggedness Index from any supported DEM raster file!

        Parameters
        ----------
        InFile: str.
            The input raster file path.

        OutFile: str.
            The output raster file path.

        **Optional
        ----------
        OutFormat = str. Default 'GTiff'.
            Output file format. For other formats, see rasp.ToOtherFormat.
        
        ComputeEdges = bool. Default True.
            Whether to compute raster edge data and data near no data values. 
            Setting values that are not True are treated as False.
        
        Band = int. Default 1.
            Number of the element calculation band. Start with 1.

        Returns
        ----------
        Type: DataSet.
       
        '''
        
        return _sf.DEMProcessing(InFile, OutFile, OutFormat).TRI(ComputeEdges, Band)
    
    def TPI(InFile, OutFile, OutFormat = 'GTiff', ComputeEdges = True, Band = 1):
        '''
        Calculate Topographic Position Index from any supported DEM raster file!

        Parameters
        ----------
        InFile: str.
            The input raster file path.

        OutFile: str.
            The output raster file path.

        **Optional
        ----------
        OutFormat = str. Default 'GTiff'.
            Output file format. For other formats, see rasp.ToOtherFormat.
        
        ComputeEdges = bool. Default True.
            Whether to compute raster edge data and data near no data values. 
            Setting values that are not True are treated as False.
        
        Band = int. Default 1.
            Number of the element calculation band. Start with 1.
            
        Returns
        ----------
        Type: DataSet.
       
        '''
        return _sf.DEMProcessing(InFile, OutFile, OutFormat).TPI(ComputeEdges, Band)
 

