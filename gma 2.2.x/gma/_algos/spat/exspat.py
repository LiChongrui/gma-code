# -*- coding: utf-8 -*-

from .base import np, create_feature, SpatialReference, GMAHTMLTable

UNIT_DEG_X = 0.01
UNIT_DEG_Y = 0.02
DEFAULT_MAX_BOU = [-180 + UNIT_DEG_Y, -90 + UNIT_DEG_Y, 180 - UNIT_DEG_Y, 90 - UNIT_DEG_Y]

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
        west, south, east, north = self.AeraOfUse
        
        while west < -180:
            west += 360

        while east <= west:
            east += 360
            
        if east - west == 360:
            east = east - UNIT_DEG_X
            west = west + UNIT_DEG_Y
               
        south = max([south, -90 + UNIT_DEG_Y])
        north = min([north, 90 - UNIT_DEG_Y])

        if south > north:
            south, north = north, 90 - UNIT_DEG_Y
        
        return [west, south, east, north]
        
    def GetUseFeature(self):
        '''Get the use boundary Feature.'''
        left, bottom, right, top = self.PlotAeraOfUse
        o_ft = create_original_feature(left, bottom, right, top)

        return o_ft.Reproject(self)
        
    def GetUseFeatureInWGS84(self):        
        '''Get the use boundary Feature in WGS84.'''
        if self.WKID[0] == 4326:
            return self.GetUseFeature()
        
        left, bottom, right, top = self.PlotAeraOfUse
        
        change_lon = self.ChangeLon
        if (change_lon > DEFAULT_MAX_BOU[2]) or (change_lon < DEFAULT_MAX_BOU[0]):
            change_lon = round(change_lon) 
        if (right > 180) and (change_lon < 0):
            change_lon = change_lon + 360
            
        lons = set([change_lon, 180, -180])
        ### 生成非绘制间隙的点
        unuse_ft_points = []
        for lon in lons:
            if (left <= lon <= right):
                unuse_points = creat_extent_bou(lon - UNIT_DEG_X, bottom, lon + UNIT_DEG_X, top)
                unuse_ft_points.append(unuse_points)
                
        ## 移除变更线两侧间隙
        world_feature = create_original_feature(left, bottom, right, top)
        if unuse_ft_points:
            unuse_ft = create_feature(unuse_ft_points, gtype = 'MultiPolygon', proj = 'WGS84')
            world_feature = world_feature.Difference(unuse_ft)
                
        return world_feature.Reproject(self).Reproject('WGS84')
    
    def ShowInWorld(self):
        '''Show the area of use on a world map.'''
        from ...map import plot, inres

        mf = plot.MapFrame(BaseMapProj = 4326)

        mf.AddLayer(inres.WorldLayer.Land, FaceColor = '#E6E6FA', LineColor = 'lightgray', 
                    LineWidth = 0.1, OnlyForPreview = True)
        # mf.AddDataSetDiscrete(inres.WorldDataSet.NaturalEarth, OnlyForPreview = True)

        mf.AddFeature(self.GetUseFeatureInWGS84(), FaceColor = [1, 0.84, 0, 0.4],
                      LineColor = 'red', LineWidth = 0.2, OnlyForPreview = True)
        
        mf.Axes.set_xlim(-180, 180)
        mf.Axes.set_ylim(-90, 90)
  
        return mf

    def _preview_to_bytes_io_(self, format = 'png', **kwargs):
        
        from io import BytesIO
        import matplotlib.pyplot as plt
        bio = BytesIO()
        plt.ioff()
        
        show_ft = self.ShowInWorld(**kwargs)
        ax = show_ft.Axes
        plt.savefig(bio, format = format, transparent=True, bbox_inches = 'tight')
        plt.ion()
        plt.close(ax.get_figure())

        return bio, ax
    
    def _repr_html_(self):
        tb = self.Info

        import base64
        bio, ax = self._preview_to_bytes_io_()
        fig_data = bio.getvalue()
        encoded = base64.b64encode(fig_data).decode('ascii')
        fig_data = f"data:image/png;base64,{encoded}"

        ########################################################
        width_bou = ax.get_xlim()
        width = width_bou[1] - width_bou[0]
        height_bou = ax.get_ylim()
        height = height_bou[1] - height_bou[0]
        bili = width / height

        height_base = min(35 * len(tb._data), 250)
        height_base = 250 if height_base < 250 else height_base
        width_base = height_base * bili
        if width_base > 600:
            width_base = 600
            height_base = width_base / bili
        ########################################################
        img = f'<img src="{fig_data}" class="img" width="{width_base}" height="{height_base}">'

        table1 = GMAHTMLTable(1, 0, 0, False) 
        table1.add_head(['Show In World'])
        table1.add_row([img])
        
        tb.add_container(table1.to_html()) 

        return tb.to_html()
    
    @property 
    def ChangeLon(self):
        '''Date Line -> float'''
        edge_lon = self._central_longitude - 180
        while edge_lon <= -180:
            edge_lon += 360
        while edge_lon > 180:
            edge_lon -= 360
        return edge_lon
    
#######################################################################################    
def creat_extent_bou(left, bottom, right, top, p_number = 500):
    '''生成边界范围坐标'''
    # 将四个顶点转到目标坐标系
    bou = np.linspace([[left, top], [left, bottom], [right, bottom], [right, top]], 
                      [[left, bottom], [right, bottom], [right, top], [left, top]], 
                      p_number, 
                      endpoint = False, axis = 1)
    
    return np.concatenate(bou).tolist()

def create_original_feature(left, bottom, right, top, p_number = 500):
    '''Create the world Feature in WGS84(Unlimited boundary).'''

    origina_bou = creat_extent_bou(left, bottom, right, top, p_number)#.tolist()

    origina_feature = create_feature(origina_bou, gtype = 'Polygon', proj = 'WGS84')        
        
    return origina_feature
