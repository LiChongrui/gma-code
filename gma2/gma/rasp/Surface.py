# -*- coding: utf-8 -*-

from ..algos.rasp import surface as _sf

def Roughness(InFile, OutFile, ComputeEdges = True, Band = 1, OutFormat = 'GTiff'):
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
    ComputeEdges = bool. Default True.
        Whether to compute raster edge data and data near no data values. 
        Setting values that are not True are treated as False.
    
    Band = int. Default 1.
        Number of the element calculation band. Start with 1.

    OutFormat = str or a class of gma RasterFormat. Default 'GTiff'.
        Output file format. For more, see rasp.Basic.ToOtherFormat.
        
    Returns
    ----------
    Type: DataSet.

    '''
    
    return _sf.DEMProcessing(InFile, OutFile, OutFormat).Roughness(ComputeEdges, Band)

    
def HillShade(InFile, OutFile, ComputeEdges = True, Band = 1, ZFactor = 1.0, Scale = 1.0, Azimuth = 315.0, 
              Altitude = 45.0, Combined = False, ZevenbergenThorne = False, OutFormat = 'GTiff'):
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

    OutFormat = str or a class of gma RasterFormat. Default 'GTiff'.
        Output file format. For more, see rasp.Basic.ToOtherFormat.
   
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

    
def Slope(InFile, OutFile, ComputeEdges = True, Band = 1, Scale = 1.0, 
          UseDegree = True, ZevenbergenThorne = False, OutFormat = 'GTiff'):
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
        
    OutFormat = str or a class of gma RasterFormat. Default 'GTiff'.
        Output file format. For more, see rasp.Basic.ToOtherFormat.
        
    Returns
    ----------
    Type: DataSet.
   
    '''  
    
    return _sf.DEMProcessing(InFile, OutFile, OutFormat).Slope(ComputeEdges, 
                                                        Band, 
                                                        Scale,
                                                        UseDegree, 
                                                        ZevenbergenThorne)        

def Aspect(InFile, OutFile, ComputeEdges = True, Band = 1, ZevenbergenThorne = False, 
           Trigonometric = False, ZeroForFlat = False, OutFormat = 'GTiff'):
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
        
    OutFormat = str or a class of gma RasterFormat. Default 'GTiff'.
        Output file format. For more, see rasp.Basic.ToOtherFormat.
        
    Returns
    ----------
    Type: DataSet.
   
    '''
    
    return _sf.DEMProcessing(InFile, OutFile, OutFormat).Aspect(ComputeEdges,
                                                         Band, 
                                                         ZevenbergenThorne,
                                                         Trigonometric, 
                                                         ZeroForFlat)


def TRI(InFile, OutFile, ComputeEdges = True, Band = 1, OutFormat = 'GTiff'):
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
    ComputeEdges = bool. Default True.
        Whether to compute raster edge data and data near no data values. 
        Setting values that are not True are treated as False.
    
    Band = int. Default 1.
        Number of the element calculation band. Start with 1.

    OutFormat = str or a class of gma RasterFormat. Default 'GTiff'.
        Output file format. For more, see rasp.Basic.ToOtherFormat.
        
    Returns
    ----------
    Type: DataSet.
   
    '''
    
    return _sf.DEMProcessing(InFile, OutFile, OutFormat).TRI(ComputeEdges, Band)


def TPI(InFile, OutFile, ComputeEdges = True, Band = 1, OutFormat = 'GTiff'):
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
    ComputeEdges = bool. Default True.
        Whether to compute raster edge data and data near no data values. 
        Setting values that are not True are treated as False.
    
    Band = int. Default 1.
        Number of the element calculation band. Start with 1.

    OutFormat = str or a class of gma RasterFormat. Default 'GTiff'.
        Output file format. For more, see rasp.Basic.ToOtherFormat.
        
    Returns
    ----------
    Type: DataSet.
   
    '''
    return _sf.DEMProcessing(InFile, OutFile, OutFormat).TPI(ComputeEdges, Band)
 

