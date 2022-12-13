# -*- coding: utf-8 -*-

from .algorithm.raan import dem as _demp
from .algorithm.raan import generalization as _gen
from .algorithm.raan import enhance as _eh
from .algorithm.raan import extract as _ex

class DEM:
    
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

        '''
        
        _demp.DEMProcessing(OutFormat).Roughness(InFile, OutFile, ComputeEdges = ComputeEdges, Band = Band)
        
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
       
        '''
        
        _demp.DEMProcessing(OutFormat).HillShade(InFile, OutFile, ComputeEdges = ComputeEdges, Band = Band, ZFactor = ZFactor, 
                                                 Scale = Scale, Azimuth = Azimuth, Altitude = Altitude, Combined = Combined, 
                                                 ZevenbergenThorne = ZevenbergenThorne)
        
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
       
        '''  
        
        _demp.DEMProcessing(OutFormat).Slope(InFile, OutFile, ComputeEdges = ComputeEdges, Band = Band, Scale = Scale,
                                             UseDegree = UseDegree, ZevenbergenThorne = ZevenbergenThorne)        
    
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
       
        '''
        
        _demp.DEMProcessing(OutFormat).Aspect(InFile, OutFile, ComputeEdges = ComputeEdges, Band = Band, ZevenbergenThorne = ZevenbergenThorne, 
                                              Trigonometric = Trigonometric, ZeroForFlat = ZeroForFlat)
    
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
       
        '''
        
        _demp.DEMProcessing(OutFormat).TRI(InFile, OutFile, ComputeEdges = ComputeEdges, Band = Band)
    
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
       
        '''
        _demp.DEMProcessing(OutFormat).TPI(InFile, OutFile, ComputeEdges = ComputeEdges, Band = Band)


class Kernel:
    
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
            
        **Related
        ----------
        rasp.Resample
        math.Kernel.Aggregate
        
        '''
        _gen.COMCalculation(InFile, OutFile, OutFormat).Aggregate(KernelSize, Method)
    
    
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
        
        **Related
        ----------
        math.Kernel.GeneralFilter

        '''
        _eh.IMCalculation(InFile, OutFile, OutFormat).GeneralFilter(KernelSize, Method)    
        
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
        
        **Related
        ----------
        math.Kernel.GaussFilter

        '''
        _eh.IMCalculation(InFile, OutFile, OutFormat).GaussFilter(KernelSize) 
    
class Extraction:  
    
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

        '''

        _ex.EToVector(InFile, OutFile, OutFormat).Isopleth(Band, Interval, Base) 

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

        '''

        _ex.EToRaster(InFile, OutFile, OutFormat).Reclassify(Remap, Method)
