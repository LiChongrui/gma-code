# -*- coding: utf-8 -*-


from ...algorithm.core.gcreate import *
from ...algorithm.core.dataio import *
from ...algorithm.core.spat import SpatialReference
from ...algorithm.spmis.meatran import Miscellaneous

PNumber = 500

def CreateWorldFeature(Projection = 'WGS84'):
    '''创建世界边界。'''
    Spat = SpatialReference(Projection)

    Left, Bottom, Right, Top = Spat.AeraOfUse

    PLeft = np.linspace([Left, Top],
                        [Left, Bottom], PNumber)
    PBottom = np.linspace([Left, Bottom],
                          [Right, Bottom], PNumber)
    PRight = np.linspace([Right, Bottom],
                         [Right, Top], PNumber)          
    PTop = np.linspace([Right, Top],
                       [Left, Top], PNumber)
        
    WorldBOU = np.concatenate([PLeft, PBottom, PRight, PTop]).tolist()

    WorldFeature = CreateFeature(WorldBOU, Type = 'Polygon',
                                 Projection = 'WGS84')
    WorldFeature = WorldFeature.Reproject(Projection)
    if WorldFeature.Points2D == [[]]:
        raise RuntimeError(f'Unsupported coordinate system: {Projection}!')
    
    return WorldFeature


class PlotSpat(SpatialReference):
    '''Coordinate system!'''
    
    def __init__(self, Proj):
        super().__init__(Proj)
        self.Proj = self.Export()
        
    def GetOriginalBoundary(self):
        '''Get the world boundary of the coordinate system.'''
        Left, Bottom, Right, Top = self.AeraOfUse
        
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
        Central = self._GetCentralLongitude()
        
        if (0.01 >= Central >= -0.01):
            Central = 0
        if Central == 0 or self.EPSG != 0:  
            WorldFeature = self.GetOriginalBoundary()
        else:
            if Central > 0:
                ChangeLine = Central - 180 
            else:
                ChangeLine = Central + 180 
   
            RLim = ChangeLine + 0.01
            LLim = ChangeLine - 0.01
            
            # 左
            PLeftL = np.linspace([-180, Top], [-180, Bottom], PNumber)
            PBottomL = np.linspace([-180, Bottom],[LLim, Bottom], PNumber)
            PRightL = np.linspace([LLim, Bottom],[LLim, Top], PNumber)
            PTopL = np.linspace([LLim, Top], [-180, Top], PNumber) 
            
            # 右
            PLeftR = np.linspace([RLim, Top], [RLim, Bottom], PNumber)
            PBottomR = np.linspace([RLim, Bottom],[180, Bottom], PNumber)
            PRight = np.linspace([180, Bottom],[180, Top], PNumber) 
            PTopR = np.linspace([180, Top],[RLim, Top], PNumber)                 
                
            
            WorldBOUL = np.concatenate([PLeftL, PBottomL, PRightL, PTopL]).tolist()
            
            WorldBOUR = np.concatenate([PLeftR, PBottomR, PRight, PTopR]).tolist()

            WorldFeature = CreateFeature([[WorldBOUL], [WorldBOUR]], Type = 'MultiPolygon', Projection = 'WGS84')        
        
        return WorldFeature  
    
def CreateGridFLines(XRange = (-180, 180, 15), YRange = (-90, 90, 15), AeraOfUse = None):
    '''生成经纬网网格。'''
    #DXRange, DYRange= (-179.9, 179.9, 15), (-90, 90, 15)
    RUS = [1000, 500]
    LONRange = [-179.9, 179.9, 15]
    LATRange = [-89.9, 89.9, 15]
    
    try:
        AeraOfUse = INITBoundary(AeraOfUse)
    except:
        AeraOfUse = LONRange[0], LATRange[0], LONRange[1], LATRange[1]

    try:
        RR = ~np.isfinite(XRange)
        if RR.any():
            XRange = LONRange[0]
        elif len(XRange) != 3:
            XRange = LONRange[0]
        else:
            XRange = np.clip(XRange, LONRange[0], LONRange[1])
    except:
        XRange = DXRange
  
    try:
        RR = ~np.isfinite(DYRange)
        if RR.any():
            YRange = LATRange
        elif len(XRange) != 3:
            YRange = LATRange
        else:
            YRange = np.clip(YRange, LATRange[0], LATRange[1])
    except:
        YRange = LATRange   
        
     
    XLine = np.linspace([LONRange[0], 0], [LONRange[1], 0], RUS[0])
    XLine = XLine[(XLine[:, 0] <= AeraOfUse[2])&(XLine[:, 0] >= AeraOfUse[0])]
    YLine = np.linspace([0, LATRange[0]], [0, LATRange[1]], RUS[1])
    YLine = YLine[(YLine[:, 1] <= AeraOfUse[3])&(YLine[:, 1] >= AeraOfUse[1])]

    # 生成 X 网格线 
    XLOC = np.arange(XRange[0], XRange[1], XRange[2])
    XLOC = XLOC[(XLOC <= AeraOfUse[2])&(XLOC >= AeraOfUse[0])]
    
    XPoints = []
    for x in XLOC:
        YL = YLine.copy()
        YL[:, 0] = x
        XPoints.append(YL.tolist()) 
    
    XLineFeatrue = CreateFeature(XPoints, Type = 'MultiLineString', Projection = 'WGS84')
        
    # 生成 Y 网格线       
    YLOC = np.arange(YRange[0], YRange[1], YRange[2])
    YLOC = YLOC[(YLOC <= AeraOfUse[3])&(YLOC >= AeraOfUse[1])]
    YPoints = []
    for y in YLOC:
        XL = XLine.copy()
        XL[:, 1] = y
        YPoints.append(XL.tolist())

    YLineFeatrue = CreateFeature(YPoints, Type = 'MultiLineString', Projection = 'WGS84')
    
    return XLineFeatrue, YLineFeatrue    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    
    








