# -*- coding: utf-8 -*-

from .base import CreateFeature, SpatialReference, np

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
        
        if isinstance(Proj, SpatRef):
            self._spat_ref = Proj._spat_ref
            self._metadata = Proj._metadata
        else:
            super().__init__(Proj)
        
    @property     
    def PlotAeraOfUse(self):
        West, South, East, North = self.AeraOfUse
          
        if South > North:
            South, North = North, South
        
        if (abs(East) + abs(West) == 360) or East == West:
            East = East - UnitDEG
            West = West + UnitDEG
            
        if West > East:
            East = 180 + East - (-180)    
            
        South = max([South, DefaultMaxBOU[1]])
        North = min([North, DefaultMaxBOU[3]])
        
        return [West, South, East, North]
        
    def GetUseFeature(self):
        '''Get the use boundary Feature.'''
        Left, Bottom, Right, Top = self.PlotAeraOfUse
        WGSBD = CreateOriginalFeature(Left, Bottom, Right, Top)
 
        return WGSBD.Reproject(self)
        
    def GetUseFeatureInWGS84(self):        
        '''Get the use boundary Feature in WGS84.'''
        
        Left, Bottom, Right, Top = self.PlotAeraOfUse

        ChangeLon = self.ChangeLon
        if (ChangeLon > DefaultMaxBOU[1]) or (ChangeLon < DefaultMaxBOU[0]):
            ChangeLon = round(ChangeLon) 
        if (Right > 180) and (ChangeLon < 0):
            ChangeLon = ChangeLon + 360

        Lons = set([ChangeLon, 180])
        
        WorldFeature = CreateOriginalFeature(Left, Bottom, Right, Top)
        for Lon in Lons:
            if (Left <= Lon <= Right):
                NoUseFTPoints = np.concatenate(CreatExtextBOU(Lon - UnitDEG, Bottom,
                                                              Lon + UnitDEG, Top))
                
                NoUseFT = CreateFeature(NoUseFTPoints, GeomType = 'Polygon', Proj = 'WGS84')   
    
                WorldFeature = WorldFeature.Difference(NoUseFT)
                
        return WorldFeature.Reproject(self).Reproject('WGS84')
    
    def ShowInWorld(self):
        '''Show the area of use on a world map.'''
        from ...map import plot, inres

        MapF = plot.MapFrame(BaseMapProj = 4326)

        MapF.AddLayer(inres.WorldLayer.Land, FaceColor = '#E6E6FA',
                      LineColor = 'lightgray', LineWidth = 0.1)

        MapF.AddFeature(self.GetUseFeatureInWGS84(),
                        FaceColor = [1, 0.84, 0, 0.4],
                        LineColor = 'gray', LineWidth = 0.2)
        
        return MapF
    
    @property 
    def ChangeLon(self):
        '''Date Line -> float'''
        EdgeLon = self._central_longitude - 180
        if EdgeLon <= -180:
            EdgeLon += 360
        elif EdgeLon > 180:
            EdgeLon -= 360
        
        return EdgeLon
    
def CreatExtextBOU(Left, Bottom, Right, Top, PNumber = 500):
    '''生成边界范围坐标'''
    # 将四个顶点转到目标坐标系
    PLeft = np.linspace([Left, Top], [Left, Bottom], PNumber, endpoint = False)
    PBottom = np.linspace([Left, Bottom], [Right, Bottom], PNumber, endpoint = False)
    PRight = np.linspace([Right, Bottom], [Right, Top], PNumber, endpoint = False)          
    PTop = np.linspace([Right, Top], [Left, Top], PNumber, endpoint = False) 

    return [PLeft, PBottom, PRight, PTop] 

def CreateOriginalFeature(Left, Bottom, Right, Top, PNumber = 500):
    '''Create the world Feature in WGS84(Unlimited boundary).'''

    WorldBOU = np.concatenate(CreatExtextBOU(Left, Bottom, Right, Top, PNumber))#.tolist()

    WorldFeature = CreateFeature(WorldBOU, GeomType = 'Polygon', Proj = 'WGS84')        
        
    return WorldFeature

DefaultMaxBOU = [-179.994, -89.980, 179.994, 89.980]
UnitDEG = 0.006

