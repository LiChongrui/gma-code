# -*- coding: utf-8 -*-

from . import utils
from .base import np, clt, ptc

GEOM_STYLE_NAMES = ['FaceColors', 'EdgeColors', 'Hatchs', 'LineStyles', 
                  'LineWidths', 'PointSizes', 'PointMarkers']

OPT_INFO_NAMES = ['Labels', 'Features', 'SelID', 'GeomTypes'] + GEOM_STYLE_NAMES + \
                ['LOCs', 'Offsets', 'FontPROPs', 'FontColors']

def get_verts_and_codes(ele_geom_points, gtype = 'Polygon'):
    '''生成顶点和标记'''
    verts = np.concatenate(ele_geom_points)

    ps_len = np.array([len(Ps) for Ps in ele_geom_points])
    geom_p_len = np.cumsum(ps_len)
    
    if gtype == 'Polygon':
        all_codes = np.full(len(verts), 2)
        all_codes[geom_p_len - 1] = 79
        all_codes[geom_p_len - ps_len] = 1
    elif gtype == 'Line':
        all_codes = np.full(len(verts), 2)
        all_codes[geom_p_len - ps_len] = 1
    else:       
        all_codes = np.full(len(verts), 1)
        # all_codes[geom_p_len - ps_len] = 1

    return verts, all_codes

def auto_scale(Axes, **kwargs):
    '''设置视图范围'''
    Axes.autoscale(**kwargs)

class PlotGeom:
    '''绘制图形'''
    def __init__(self, OptInfo, Axes = None, **kwargs):
        self.Axes = utils.init_axes(Axes)
        self.OptInfo = OptInfo
        self.Collection = []
        
    def _plot_polygon_(self, hatch, data, **kwargs):
        '''添加多边形'''
        col = clt.PolyCollection([], 
                                 facecolors = data['FaceColors'].to_list(),
                                 edgecolors = data['EdgeColors'].to_list(),
                                 hatch = hatch,
                                 linestyles = data['LineStyles'].to_list(),
                                 linewidths = data['LineWidths'].to_list(),
                                 **kwargs
                                 )

        paths = [ptc.Path(*get_verts_and_codes(ft._ele_geom_points, gtype = 'Polygon'))
                 for ft in data['Features']]
        
        col._paths = paths

        self.Collection.append(col)
        self.Axes.add_collection(col)
        
    def _plot_line_(self, data, **kwargs):
        '''添加线'''
        col = clt.LineCollection([],
                                 edgecolors = data['EdgeColors'].to_list(),
                                 linestyles = data['LineStyles'].to_list(),
                                 linewidths = data['LineWidths'].to_list(),
                                 **kwargs
                                 )
        
        paths = [ptc.Path(*get_verts_and_codes(D._ele_geom_points, gtype = 'Line'))
                 for D in data['Features']]        
        
        col._paths = paths
        
        self.Collection.append(col)
        self.Axes.add_collection(col)
  
    def _plot_point_(self, marker, hatch, data, **kwargs):
        '''添加点'''
        
        verts, faceColors, pointsizes, linestyles, linewidths, edgecolors = [],[],[],[],[],[]
        
        for i, d in data.iterrows():
            vert = d['Features']._ele_geom_points
            l = len(vert)
            
            verts += vert

            faceColors += [d['FaceColors']] * l
            pointsizes += [d['PointSizes']] * l
            linestyles += [d['LineStyles']] * l
            linewidths += [d['LineWidths']] * l
            edgecolors += [d['EdgeColors']] * l
    
        col = utils.PointCollection(verts, ax = self.Axes,
                                    s = pointsizes, 
                                    facecolors = faceColors,
                                    edgecolors = edgecolors,
                                    marker = marker,
                                    hatch = hatch,
                                    linewidths = linewidths,
                                    linestyles = linestyles,
                                    **kwargs)
        
        self.Collection.append(col)
        self.Axes.add_collection(col)
        
    def plot(self, **kwargs):
        '''绘制图形'''
        
        for gtype, g_data in self.OptInfo.groupby('GeomTypes'):
            if gtype == 'Polygon':
                for hatch, h_data in g_data.groupby('Hatchs'):
                    self._plot_polygon_(hatch, h_data, **kwargs)
            elif gtype == 'Line':
                self._plot_line_(g_data, **kwargs)
            else:
                for (marker, hatch), p_data in g_data.groupby(['PointMarkers', 'Hatchs']):
                    self._plot_point_(marker, hatch, p_data, **kwargs)
        auto_scale(self.Axes)
        
class PlotText:
    '''绘制文本'''
    def __init__(self, OptInfo, Axes = None, **kwargs):
        self.Axes = utils.init_axes(Axes)
        self.OptInfo = OptInfo
        self.Texts = []
           
    def plot(self, **kwargs):
        '''绘制标注'''
        
        if 'ha' not in kwargs:
            kwargs['ha'] = 'center'
        if 'va' not in kwargs:
            kwargs['va'] = 'center'   
        if 'textcoords' not in kwargs:
            kwargs['textcoords'] = 'offset pixels'

        if 'xytext' in kwargs:
            kwargs.pop('xytext')
        if 'font' in kwargs:
            kwargs.pop('font')
        if 'color' in kwargs:
            kwargs.pop('color')  

        set_names = ['Labels', 'FontPROPs','FontColors','Offsets']      
        for i, d in self.OptInfo.iterrows():
            xys = d['LOCs']
            if xys == [[]]:
                continue

            label, prop, color, offset = d[set_names]

            text = [self.Axes.annotate(label, xy = xy,
                                       xytext = offset,
                                       font = prop,
                                       color = color,
                                       **kwargs
                                       ) for xy in xys if xy]

            self.Texts += text

        auto_scale(self.Axes)
        
class PlotArtist:
    
    def __init__(self, OptInfo):

        self.OptInfo = OptInfo
        self.Artists = []
   
    def get_artist(self, **kwargs):

        for i, d in self.OptInfo.iterrows():
            ltype = d['GeomTypes']

            fc, ec, h, ls, lw, ps, mk = d[GEOM_STYLE_NAMES]

            if 'Polygon' in ltype:
                artist = clt.PolyCollection([[[0,0]]], facecolor = fc, edgecolor = ec,
                                            hatch = h, linestyle = ls, linewidth = lw,
                                            **kwargs)
            elif 'ConRaster' in ltype:
                artist = clt.PolyCollection([[[0,0]]], facecolor = fc, **kwargs) 
            elif 'Point' in ltype:
                artist = utils.PointCollection([[[0,0]]], facecolors = fc, edgecolors = ec,
                                               hatch = h, linestyles = ls, linewidths = lw,
                                               s = ps, marker = mk, **kwargs)   
            else:
                artist = clt.LineCollection([[[0,0]]], edgecolor = ec, linestyle = ls, 
                                            linewidth = lw, **kwargs)
        
            self.Artists.append(artist)
            
        return self.Artists
