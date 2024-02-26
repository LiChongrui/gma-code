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
        
        self.PlotAeraOfUse = self._PlotAeraOfUse
        
    @property     
    def _PlotAeraOfUse(self):
        West, South, East, North = self.AeraOfUse
          
        if South > North:
            South, North = North, South
        
        if (abs(East) + abs(West) == 360) or East == West:
            East = East - 0.01
            West = West + 0.01
            
        if West > East:
            East = 180 + East - (-180)    
            
        South = max([South, -89.98])
        North = min([North, 89.98])        
        
        return West, South, East, North
        
    def GetUseFeature(self):
        '''Get the use boundary Feature.'''
        Left, Bottom, Right, Top = self.PlotAeraOfUse

        WGSBD = CreateOriginalFeature(Left, Bottom, Right, Top)
 
        return WGSBD.Reproject(self.Proj)
        
    def GetUseFeatureInWGS84(self):        
        '''Get the use boundary Feature in WGS84.'''
        
        Left, Bottom, Right, Top = self.PlotAeraOfUse

        ChangeLon = self.ChangeLon
        if (ChangeLon > 179.99) or (ChangeLon < -179.99):
            ChangeLon = round(ChangeLon) 
        if (Right > 180) and (ChangeLon < 0):
            ChangeLon = ChangeLon + 360

        Lons = set([ChangeLon, 180])
        
        WorldFeature = CreateOriginalFeature(Left, Bottom, Right, Top)
        for Lon in Lons:
            if (Left <= Lon <= Right):
                NoUseFTPoints = np.concatenate(_CreatExtextBOU(Lon - 0.01, Bottom, 
                                                               Lon + 0.01, Top))#.tolist()
                
                NoUseFT = CreateFeature(NoUseFTPoints, GeomType = 'Polygon', Projection = 'WGS84')   
    
                WorldFeature = WorldFeature.Difference(NoUseFT)

        return WorldFeature.Reproject(self.Proj).Reproject('WGS84')
    
    def ShowInWorld(self):
        '''Show the area of use on a world map.'''
        from . import plot, inres

        MapF = plot.MapFrame(BaseMapProj = 4326)

        MapL0 = MapF.AddLayer(inres.WorldLayer.Land, FaceColor = '#E6E6FA', EdgeColor = 'lightgray', LineWidth = 0.1)

        MapF0 = MapF.AddFeature(self.GetUseFeatureInWGS84(),
                                FaceColor = [1, 0.84, 0, 0.4],
                                EdgeColor = 'gray', LineWidth = 0.2)
        
        return MapF
    
    @property 
    def ChangeLon(self):
        '''Date Line -> float'''
        EdgeLon = self._GetCentralLongitude() - 180
        if EdgeLon <= -180:
            EdgeLon += 360
        elif EdgeLon > 180:
            EdgeLon -= 360
        
        return EdgeLon
    
def _CreatExtextBOU(Left, Bottom, Right, Top, PNumber = 500):
    '''生成边界范围坐标'''
    # 将四个顶点转到目标坐标系
    PLeft = np.linspace([Left, Top], [Left, Bottom], PNumber, endpoint = False)
    PBottom = np.linspace([Left, Bottom], [Right, Bottom], PNumber, endpoint = False)
    PRight = np.linspace([Right, Bottom], [Right, Top], PNumber, endpoint = False)          
    PTop = np.linspace([Right, Top], [Left, Top], PNumber, endpoint = False) 

    return [PLeft, PBottom, PRight, PTop] 

def CreateOriginalFeature(Left, Bottom, Right, Top, PNumber = 500):
    '''Create the world Feature in WGS84(Unlimited boundary).'''

    WorldBOU = np.concatenate(_CreatExtextBOU(Left, Bottom, Right, Top, PNumber))#.tolist()
 
    WorldFeature = CreateFeature(WorldBOU, GeomType = 'Polygon', Projection = 'WGS84')        
        
    return WorldFeature
