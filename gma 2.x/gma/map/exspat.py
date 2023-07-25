# -*- coding: utf-8 -*-

from ..algos.dataio.create import CreateFeature
from ..algos.spat.spatref import SpatialReference
from ..algos.core.iplib import np

class SpatRef(SpatialReference):
    '''
    Coordinate system!
    
    **Optional
    ----------
    Proj = str, int or a class of gma SpatialReference. Default 'WGS84'.
        Coordinate system. Can be EPSG, WKT, Proj4, and other types of coordinate
        characters or SpatialReference class.

    '''
    
    def __init__(self, Proj = 'WGS84'):
        
        if isinstance(Proj, SpatialReference):
            Proj = Proj._Spat
        super().__init__(Proj)
        self.Proj = self.Export()
        
    @property     
    def PlotAeraOfUse(self):
        West, South, East, North = self.AeraOfUse
          
        if South > North:
            South, North = North, South
        
        if (abs(East) + abs(West) == 360) or East == West:
            East = East - 0.0001
            West = West + 0.0001
            
        if West > East:
            East = 180 + East - (-180)    
            
        South = max([South, -89.9999])
        North = min([North, 89.9999])        
        
        return West, South, East, North
        
    def GetUseFeature(self):
        '''Get the use boundary Feature.'''
        Left, Bottom, Right, Top = self.PlotAeraOfUse

        WGSBD = CreateOriginalFeature(Left, Bottom, Right, Top)
 
        return WGSBD.Reproject(self.Proj)
        
    def GetUseFeatureInWGS84(self):        
        '''Get the use boundary Feature in WGS84.'''

        Left, Bottom, Right, Top = self.PlotAeraOfUse
        
        if Left >= -180 and Right <= 180:
            Left = max([Left, -180])
            Right = min([Right, 180])
            WorldFeature = CreateOriginalFeature(Left, Bottom, Right, Top)
        else:
            WorldFeature = CreateWGS84Feature(Left, Bottom, Right, Top)
 
        return WorldFeature  

def CreateOriginalFeature(Left, Bottom, Right, Top):
    '''Create the world Feature in WGS84(Unlimited boundary).'''

    PNumber = 500        
    PLeft = np.linspace([Left, Top], [Left, Bottom], PNumber)
    PBottom = np.linspace([Left, Bottom], [Right, Bottom], PNumber)
    PRight = np.linspace([Right, Bottom], [Right, Top], PNumber)          
    PTop = np.linspace([Right, Top], [Left, Top], PNumber) 
                
    WorldBOU = np.concatenate([PLeft, PBottom, PRight, PTop]).tolist()
 
    WorldFeature = CreateFeature(WorldBOU, GeomType = 'Polygon', Projection = 'WGS84')        
        
    return WorldFeature

def _ChangeLONTo180(Longitude):
    '''-180 ~ 180.'''
    if Longitude < -180: 
        Longitude = (Longitude - 180) % (-360) + 180
    elif Longitude > 180:
        Longitude = (Longitude + 180) % 360 - 180
        
    return Longitude

        
def CreateWGS84Feature(Left, Bottom, Right, Top):
    '''Create the world boundary(limited with WGS84 boundary).'''

    LONMax = 180
    LONMin = -180

    # 先将左右边界都控制在 -180 ~ 180 之间
        
    Left = _ChangeLONTo180(Left)
    Right = _ChangeLONTo180(Right)
    

    if Left < Right:
        WorldFeature = CreateOriginalFeature(Left, Bottom, Right, Top)
    else:

        # 变更线左
        PR = int((LONMax - Left) / 0.1)
        PLeftR = np.linspace([Left, Top], [Left, Bottom], PR)
        PBottomR = np.linspace([Left, Bottom],[LONMax, Bottom], PR)
        PRight = np.linspace([LONMax, Bottom],[LONMax, Top], PR) 
        PTopR = np.linspace([LONMax, Top],[Left, Top], PR)
            
        # 变更线右
        PL = int((Right - LONMin) / 0.1)
        PLeftL = np.linspace([LONMin, Top], [LONMin, Bottom], PL)
        PBottomL = np.linspace([LONMin, Bottom],[Right, Bottom], PL)
        PRightL = np.linspace([Right, Bottom],[Right, Top], PL)
        PTopL = np.linspace([Right, Top], [LONMin, Top], PL) 
    
        WorldBOUL = np.concatenate([PLeftL, PBottomL, PRightL, PTopL]).tolist()
        WorldBOUR = np.concatenate([PLeftR, PBottomR, PRight, PTopR]).tolist()   

        WorldFeature = CreateFeature([[WorldBOUL], [WorldBOUR]], GeomType = 'MultiPolygon', Projection = 'WGS84')
        
    return WorldFeature

def AlbersEqualArea(CentralLongitude = 112, CentralLatitude = 34, FalseEasting = 0.0,
                    FalseNorthing = 0.0, StandardParallels = (25, 47)):
    '''
    An Albers Equal Area projection.
    
    **Optional
    ----------    
    CentralLongitude = float. Default 112.
        The central longitude.
        
    CentralLatitude = float. Default 34.
        The central latitude.

    FalseEasting = float. Default 0.
        X offset from planar origin in metres.

    FalseNorthing = float. Default 0.
        Y offset from planar origin in metres.

    CentralLongitude = float. Default 112.
        The central longitude.

    StandardParallels = tuple. Default (25, 47).
        The one or two latitudes of correct scale.       
    
    Returns
    ----------
    SpatRef. 
    
    '''    

    Base = '+proj=aea +lat_0=%s +lon_0=%s +lat_1=%s +lat_2=%s +x_0=%s +y_0=%s ' + \
            '+ellps=WGS84 +units=m +no_defs +type=crs'
    
    Albers = Base % (CentralLatitude, CentralLongitude, *StandardParallels, FalseEasting,
                     FalseNorthing)

    return SpatRef(Albers)

    
def CustomGCS(CentralLongitude = 112):
    '''
    Customized geographic coordinate system.
    
    **Optional
    ----------    
    CentralLongitude = float. Default 112.
        The central longitude.
    
    Returns
    ----------
    SpatRef. 
    
    '''

    Base = '+proj=longlat +ellps=WGS84 +pm=%s +no_defs'
    
    CustomGCS = Base % (CentralLongitude)
    
    return SpatRef(CustomGCS)    
    
def Mollweide(CentralLongitude = 112):
    '''
    A Mollweide projection.
    
    **Optional
    ----------    
    CentralLongitude = float. Default 112.
        The central longitude.
    
    Returns
    ----------
    SpatRef. 
    
    '''

    Base = '+proj=moll +lon_0=%s +x_0=0 +y_0=0 +R=6378137 +units=m +no_defs +type=crs'
    
    MollW = Base % (CentralLongitude)
    
    return SpatRef(MollW)  

def Robinson(CentralLongitude = 112):
    '''
    A Robinson projection.
    
    **Optional
    ----------    
    CentralLongitude = float. Default 112.
        The central longitude.
    
    Returns
    ----------
    SpatRef. 
    
    '''

    Base = '+proj=robin +lon_0=%s +x_0=0 +y_0=0 +R=6378137 +units=m +no_defs +type=crs'
    
    Rob = Base % (CentralLongitude)
    
    return SpatRef(Rob)     
