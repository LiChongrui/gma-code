# -*- coding: utf-8 -*-

from ..algorithm.core.gcreate import CreateFeature
from ..algorithm.core.spat import SpatialReference
import numpy as np
np.seterr(all = 'ignore')



class SpatRef(SpatialReference):
    '''Coordinate system!'''
    
    def __init__(self, Proj):
        super().__init__(Proj)
        self.Proj = self.Export()
        
    def GetUseFeature(self):
        ''''''
        Left, Bottom, Right, Top = self.AeraOfUse

        WGSBD = self._GetOriginalBoundary(Left, Bottom, Right, Top)
 
        return WGSBD.Reproject(self.Proj)
        
    def _GetOriginalBoundary(self, Left, Bottom, Right, Top):
        '''Get the world boundary of the coordinate system.'''

        PNumber = 500        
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
        LONMax = 180
        LONMin = -180
        
        if Left >= -180 and Right <= 180:
            Left = max([Left, LONMin])
            Right = min([Right, LONMax])
            WorldFeature = self._GetOriginalBoundary(Left, Bottom, Right, Top)
        else:
            if Left < -180: # 中央经线在西经
                Left = Left + 360
            else: # 中央经线在东经
                Right = Right - 360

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

            WorldFeature = CreateFeature([[WorldBOUL], [WorldBOUR]], Type = 'MultiPolygon', Projection = 'WGS84') 

        
        return WorldFeature  

    
        
    
