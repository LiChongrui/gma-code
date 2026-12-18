# -*- coding: utf-8 -*-

from .base import CreateFeature, SpatialReference, np

UnitDEGX = 0.006
UnitDEGY = 0.02
DefaultMaxBOU = [-180 + UnitDEGY, -90 + UnitDEGY, 180 - UnitDEGY, 90 - UnitDEGY]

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
        
        while West < -180:
            West += 360

        while East <= West:
            East += 360
            
        if East - West == 360:
            East = East - UnitDEGX
            West = West + UnitDEGY
               
        South = max([South, -90 + UnitDEGY])
        North = min([North, 90 - UnitDEGY])

        if South > North:
            South, North = North, 90 - UnitDEGY
        
        return [West, South, East, North]
        
    def GetUseFeature(self):
        '''Get the use boundary Feature.'''
        Left, Bottom, Right, Top = self.PlotAeraOfUse
        WGSBD = CreateOriginalFeature(Left, Bottom, Right, Top)
 
        return WGSBD.Reproject(self)
        
    def GetUseFeatureInWGS84(self):        
        '''Get the use boundary Feature in WGS84.'''
        if self.WKID[0] == 4326:
            return self.GetUseFeature()
        
        Left, Bottom, Right, Top = self.PlotAeraOfUse
        
        ChangeLon = self.ChangeLon
        if (ChangeLon > DefaultMaxBOU[2]) or (ChangeLon < DefaultMaxBOU[0]):
            ChangeLon = round(ChangeLon) 
        if (Right > 180) and (ChangeLon < 0):
            ChangeLon = ChangeLon + 360
            
        Lons = set([ChangeLon, 180, -180])
        ### 生成非绘制间隙的点
        NoUseFTPoints = []
        for Lon in Lons:
            if (Left <= Lon <= Right):
                NoPoints = CreatExtextBOU(Lon - UnitDEGX, Bottom, Lon + UnitDEGX, Top)
                NoUseFTPoints.append(NoPoints)
                
        ## 移除变更线两侧间隙
        WorldFeature = CreateOriginalFeature(Left, Bottom, Right, Top)
        if NoUseFTPoints:
            NoUseFT = CreateFeature(NoUseFTPoints, GeomType = 'MultiPolygon', Proj = 'WGS84')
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
        while EdgeLon <= -180:
            EdgeLon += 360
        while EdgeLon > 180:
            EdgeLon -= 360
        return EdgeLon
    
#######################################################################################    
def CreatExtextBOU(Left, Bottom, Right, Top, PNumber = 500):
    '''生成边界范围坐标'''
    # 将四个顶点转到目标坐标系
    Bou = np.linspace([[Left, Top], [Left, Bottom], [Right, Bottom], [Right, Top]], 
                      [[Left, Bottom], [Right, Bottom], [Right, Top], [Left, Top]], 
                      PNumber, 
                      endpoint = False, axis = 1)
    
    return np.concatenate(Bou).tolist()

def CreateOriginalFeature(Left, Bottom, Right, Top, PNumber = 500):
    '''Create the world Feature in WGS84(Unlimited boundary).'''

    WorldBOU = CreatExtextBOU(Left, Bottom, Right, Top, PNumber)#.tolist()

    WorldFeature = CreateFeature(WorldBOU, GeomType = 'Polygon', Proj = 'WGS84')        
        
    return WorldFeature
