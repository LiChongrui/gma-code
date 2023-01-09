# -*- coding: utf-8 -*-

from ..algorithm.core.gcreate import CreateFeature
from ..algorithm.core.spat import SpatialReference
import numpy as np
np.seterr(all = 'ignore')

PNumber = 500

class SpatRef(SpatialReference):
    '''Coordinate system!'''
    
    def __init__(self, Proj):
        super().__init__(Proj)
        self.Proj = self.Export()
        
        
    def GetUseFeature(self):
        ''''''
        Left, Bottom, Right, Top = self.AeraOfUse
        if Left >= Right:
            ADis = (Left - Right)
            Right = Left + 360 - (Left - Right)
        elif Left == Right:
            Right = Right + 0.01
            Left = Right + 359.99
            
        # Central = self._GetCentralLongitude()
        # Bottom, Top = np.clip([Bottom, Top], -89.99, 89.99)
        WGSBD = self._GetOriginalBoundary(Left, Bottom, Right, Top)
 
        return WGSBD.Reproject(self.Proj)
        
    def _GetOriginalBoundary(self, Left, Bottom, Right, Top):
        '''Get the world boundary of the coordinate system.'''
        
        PLeft = np.linspace([Left, Top], [Left, Bottom], PNumber)
        PBottom = np.linspace([Left, Bottom], [Right, Bottom], PNumber)
        PRight = np.linspace([Right, Bottom], [Right, Top], PNumber)          
        PTop = np.linspace([Right, Top], [Left, Top], PNumber) 
                
        WorldBOU = np.concatenate([PLeft, PBottom, PRight, PTop]).tolist()
 
        WorldFeature = CreateFeature(WorldBOU, Type = 'Polygon', Projection = 'WGS84')        
        
        return WorldFeature

    def GetUseFeatureInWGS84(self):        
        '''Get the use boundary of the coordinate system.'''

        Left, Bottom, Right, Top = self.AeraOfUse
        
        if self.EPSG != 0 or Left < Right:
            WorldFeature = self._GetOriginalBoundary(Left, Bottom, Right, Top)

        else:
            # 中央经线不在 0 处: Left > Right
            # Central = self._GetCentralLongitude()
            # 左
            PL = int((Right + 180) / 0.1)
            PLeftL = np.linspace([-180, Top], [-180, Bottom], PL)
            PBottomL = np.linspace([-180, Bottom],[Right, Bottom], PL)
            PRightL = np.linspace([Right, Bottom],[Right, Top], PL)
            PTopL = np.linspace([Right, Top], [-180, Top], PL) 
            
            # 右
            PR = int((180 - Left) / 0.1)
            PLeftR = np.linspace([Left, Top], [Left, Bottom], PR)
            PBottomR = np.linspace([Left, Bottom],[180, Bottom], PR)
            PRight = np.linspace([180, Bottom],[180, Top], PR) 
            PTopR = np.linspace([180, Top],[Left, Top], PR)                 
            
            WorldBOUL = np.concatenate([PLeftL, PBottomL, PRightL, PTopL]).tolist()
            WorldBOUR = np.concatenate([PLeftR, PBottomR, PRight, PTopR]).tolist()   

            WorldFeature = CreateFeature([[WorldBOUL], [WorldBOUR]], Type = 'MultiPolygon', Projection = 'WGS84') 

        
        return WorldFeature  

    
        
    
