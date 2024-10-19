# -*- coding: utf-8 -*-

from . import utils
from .base import np, clt, ptc

GeomStyleNames = ['FaceColors', 'EdgeColors', 'Hatchs', 'LineStyles', 
                  'LineWidths', 'PointSizes', 'PointMarkers']

OptInfoNames = ['Labels', 'Features', 'SelID', 'GeomTypes'] +  GeomStyleNames + \
                ['LOCs', 'Offsets', 'FontPROPs', 'FontColors']

def GetVertsAndCodes(ELECollection, GeomType = 'Polygon'):
    '''生成顶点和标记'''
    Verts = np.concatenate(ELECollection)
    
    PsLen = np.array([len(Ps) for Ps in ELECollection])
    GeomPLen = np.cumsum(PsLen)
    
    if GeomType == 'Polygon':
        ALLCodes = np.full(len(Verts), 2)
        ALLCodes[GeomPLen - 1] = 79
        ALLCodes[GeomPLen - PsLen] = 1
    elif GeomType == 'Line':
        ALLCodes = np.full(len(Verts), 2)
        ALLCodes[GeomPLen - PsLen] = 1
    else:       
        ALLCodes = np.full(len(Verts), 1)
        ALLCodes[GeomPLen - PsLen] = 1

    return Verts, ALLCodes

def SetExtent(Axes, **kwargs):
    '''设置视图范围'''
    Axes.autoscale(**kwargs)

class PlotGeom:
    '''绘制图形'''
    def __init__(self, OptInfo, Axes = None, **kwargs):
        self.Axes = utils.INITAxes(Axes)
        self.OptInfo = OptInfo
        self.Collection = []
        
    def _PolyCollection(self, Hatch, Data, **kwargs):
        '''添加多边形'''
      
        Col = clt.PolyCollection([], 
                                 facecolors = Data['FaceColors'].to_list(),
                                 edgecolors = Data['EdgeColors'].to_list(),
                                 hatch = Hatch,
                                 linestyles = Data['LineStyles'].to_list(),
                                 linewidths = Data['LineWidths'].to_list(),
                                 **kwargs
                                 )
        Paths = [ptc.Path(*GetVertsAndCodes(D._ele_geom_points, GeomType = 'Polygon'))
                     for D in Data['Features']]
        Col._paths = Paths
        
        self.Collection.append(Col)
        self.Axes.add_collection(Col)
        
    def _LineCollection(self, Data, **kwargs):
        '''添加线'''
        Col = clt.LineCollection([],
                                 edgecolors = Data['EdgeColors'].to_list(),
                                 linestyles = Data['LineStyles'].to_list(),
                                 linewidths = Data['LineWidths'].to_list(),
                                 **kwargs
                                 )
        
        Paths = [ptc.Path(*GetVertsAndCodes(D._ele_geom_points, GeomType = 'Line'))
                 for D in Data['Features']]        
        
        Col._paths = Paths
        
        self.Collection.append(Col)
        self.Axes.add_collection(Col)
  
    def _PointCollection(self, Marker, Hatch, Data, **kwargs):
        '''添加点'''
        
        Verts, FaceColors, PointSizes, LineStyles, LineWidths, EdgeColors = [],[],[],[],[],[]
        
        for i, D in Data.iterrows():
            VT = D['Features']._ele_geom_points
            L = len(VT)
            
            Verts += VT
            FaceColors += [D['FaceColors']] * L
            PointSizes += [D['PointSizes']] * L
            LineStyles += [D['LineStyles']] * L
            LineWidths += [D['LineWidths']] * L
            EdgeColors += [D['EdgeColors']] * L
    
        Col = utils.PointCollection(Verts, ax = self.Axes, 
                              s = PointSizes, 
                              facecolors = FaceColors,
                              edgecolors = EdgeColors,
                              marker = Marker,
                              hatch = Hatch, 
                              linewidths = LineWidths,
                              linestyles = LineStyles,
                              **kwargs)
        
        self.Collection.append(Col)
        self.Axes.add_collection(Col)
        
    def _Plot(self, **kwargs):
        '''绘制图形'''
        for GeomType, GData in self.OptInfo.groupby('GeomTypes'):
            if GeomType == 'Polygon':
                for Hatch, HData in GData.groupby('Hatchs'):
                    self._PolyCollection(Hatch, HData, **kwargs)
            elif GeomType == 'Line':
                self._LineCollection(GData, **kwargs)
            else:
                for (Marker, Hatch), MData in GData.groupby(['PointMarkers', 'Hatchs']):
                    self._PointCollection(Marker, Hatch, MData, **kwargs)    
        SetExtent(self.Axes)
        
class PlotText:
    '''绘制图形'''
    def __init__(self, OptInfo, Axes = None, **kwargs):
        self.Axes = utils.INITAxes(Axes)
        self.OptInfo = OptInfo
        self.Collection = []
           
    def _Label(self, **kwargs):
        '''绘制标注'''

        for i, D in self.OptInfo.iterrows():
            VT = D['LOCs']
            if VT == [[]]:
                continue
            
            Label = D['Labels']
            PROP = D['FontPROPs']
            Color = D['FontColors']
            Offset = D['Offsets']
            
            Ts = [self.Axes.annotate(Label, xy = (X, Y),
                                     textcoords = 'offset pixels',
                                     xytext = Offset,
                                     font = PROP,
                                     color = Color,
                                     ha = 'center',
                                     va = 'center',
                                     **kwargs
                                     ) for (X, Y) in VT]

            self.Collection += Ts

        SetExtent(self.Axes)
        
class PlotArtist:
    
    def __init__(self, OptInfo):

        self.OptInfo = OptInfo
        self.Artists = []
   
    def _Artist(self, **kwargs):
        '''获取图例项，并用 ALabels 更新原有的 Labels !'''

        for i, D in self.OptInfo.iterrows():
            LType = D['GeomTypes']
            
            ## 面
            FC = D['FaceColors']
            H = D['Hatchs']
            
            ## 面/线
            EC = D['EdgeColors']
            LS = D['LineStyles']
            LW = D['LineWidths']
            
            ## 点
            PS = D['PointSizes']
            MK = D['PointMarkers']

            if 'Polygon' in LType:
                Artist = clt.PolyCollection([[[0,0]]], facecolor = FC, edgecolor = EC,
                                            hatch = H, linestyle = LS, linewidth = LW,
                                            **kwargs)
            elif 'ConRaster' in LType:
                Artist = clt.PolyCollection([[[0,0]]], facecolor = FC, **kwargs) 
            elif 'Point' in LType:
                Artist = utils.PointCollection([[[0,0]]], facecolors = FC, edgecolors = EC,
                                          hatch = H, linestyles = LS, linewidths = LW,
                                          s = PS, marker = MK, **kwargs)   
            else:
                Artist = clt.LineCollection([[[0,0]]], edgecolor = EC, linestyle = LS, 
                                            linewidth = LW, **kwargs)
        
            self.Artists.append(Artist)
            
        return self.Artists
