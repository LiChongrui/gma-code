# -*- coding: utf-8 -*-


from ...algorithm.core.gcreate import *
from ...algorithm.core.dataio import *

def CreateWorldFeature():
    '''创建世界边界。'''
    
    PNumber = 1000
    Left, Right= LONRange
    Bottom, Top = LATRange
    
    PLeft = np.linspace([Left, Top],
                        [Left, Bottom], PNumber)
    PBottom = np.linspace([Left, Bottom],
                          [Right, Bottom], PNumber)
    PRight = np.linspace([Right, Bottom],
                         [Right, Top], PNumber)          
    PTop = np.linspace([Right, Top],
                       [Left, Top], PNumber)              
    WorldBOU = np.concatenate([PLeft, PBottom, PRight, PTop])
    
    WorldFeature = CreateFeature(WorldBOU, Type = 'Polygon',
                                 Projection = 'WGS84')

    return WorldFeature
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    








