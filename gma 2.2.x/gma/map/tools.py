# -*- coding: utf-8 -*-

from .base import (SpatRef, creat_extent_bou, create_original_feature, np, create_feature, 
                   DEFAULT_MAX_BOU, CoordinateTransformation)

def create_grid_lines(lon_range = (-180, 180, 15), lat_range = (-90, 90, 15), target_proj = 'WGS84'):
    '''生成经纬网网格。'''
    RUS = [1800, 900]
    
    target_proj = SpatRef(target_proj)

    ### 获取目标坐标系边界
    left, bottom, right, top = target_proj.AeraOfUse
    
    # 保留 X 网格线
    xloc = np.arange(*lon_range)
    
    if right <= left:
        xloc = xloc[~((xloc > right)&(xloc < left))]
    else:
        xloc = xloc[(xloc > left)&(xloc < right)]

    # 保留 Y 网格线
    yloc = np.arange(*lat_range)


    if top <= bottom:
        yloc = yloc[~((yloc > top)&(yloc < bottom))]
    else:
        yloc = yloc[(yloc > bottom)&(yloc < top)]

    ##################### 生成经纬网
    p_left, p_bottom, p_right, p_top = target_proj.PlotAeraOfUse # 使用绘图范围，以避免生成无效点
    
    x_points = []
    tran = CoordinateTransformation('WGS84', target_proj)
    for x in xloc:
        yl = np.linspace([x, p_bottom], [x, p_top], RUS[1])
        yl = tran.TransformPoints(yl)
        x_points.append(yl) 
    if x_points == []:
        x_line_feature = None
    else:
        x_line_feature = create_feature(x_points, gtype = 'MultiLine', proj = target_proj)

    y_points = []
    for y in yloc:
        xl = np.linspace([p_left, y], [p_right, y], RUS[0])
        xl = tran.TransformPoints(xl)
        y_points.append(xl)
    if y_points == []:
        y_line_feature = None
    else:
        y_line_feature = create_feature(y_points, gtype = 'MultiLine', proj = target_proj)
    
    return x_line_feature, y_line_feature   

def create_frame_extent(extent = DEFAULT_MAX_BOU, extent_proj = 'WGS84', target_proj = None):
    '''获取地图框四边界线(优先方形)'''
    used_proj = SpatRef(4326)
    extent_proj = SpatRef(extent_proj)
    
    if used_proj != extent_proj:
        pt = [[extent[0], extent[1]], [extent[2], extent[3]]]
        ext_pt = create_feature(pt, gtype = 'MultiPoint', proj = extent_proj)  
        ext_pt = ext_pt.Reproject(used_proj)
        (left, bottom), (right, top) = ext_pt.Points2D
    else:
        left, right = np.sort(np.clip([extent[0], extent[2]], DEFAULT_MAX_BOU[0], DEFAULT_MAX_BOU[2]))
        bottom, top = np.sort(np.clip([extent[1], extent[3]], DEFAULT_MAX_BOU[1], DEFAULT_MAX_BOU[3]))

    used_proj._metadata['USAGE'] = [left, bottom, right, top]
    
    frame = used_proj.GetUseFeature()
    if used_proj is None:
        world = used_proj.GetUseFeatureInWGS84()    
    else:
        target_proj = SpatRef(target_proj)
        target_world = target_proj.GetUseFeatureInWGS84()  
        target_frame = target_proj.GetUseFeature()

        ####### 
        frame_ft = frame.Intersection(target_world).Reproject(target_proj)
        frame_bou = creat_extent_bou(*frame_ft.Boundary)

        frame = create_feature(frame_bou, gtype = 'Polygon', proj = target_proj)   
        
        frame = target_frame.Intersection(frame)
        world = frame.Intersection(target_world).Reproject('WGS84')
        
    return frame, world

def CreatePlotFeature(Points, GeomType = 'MultiPoint', Proj = 'WGS84'):
    '''
    Generate gma.Feature for plotting points, lines, or polygons.

    Parameters
    ----------
    Points: list, tuple or array.
        The X (longitude), Y (latitude) coordinates of the point (or multiple points).

        For example： Points = [(130.1, 45.2), (131.5, 40.2)]

    **Optional
    ----------
    GeomType = str. Default 'MultiPoint'.
        The feature type. May be 'Point', 'MultiPoint', 'Line', 'MultiLine', 
        'MultiPolygon', 'Polygon'.
    
    Proj = str or int. Default 'WGS84'.
        The data coordinate system. Can be EPSG, WKT, Proj4, and other types of coordinate
        characters.

    Returns
    ----------
    Feature.
    
    '''

    if GeomType in ['Point', 'MultiPoint']:
        PsNew = np.array(Points).tolist()
    else:    
        ## 每两个点之间生成 100 个点，以保证空间平滑
        PNumber = 100
        if (Points[0] != Points[-1]).any():
            Points = np.concatenate([Points, Points[[0]]])

        PsNew = []
        for i in range(len(Points) - 1):
            P1 = Points[i]
            P2 = Points[i + 1]
            PsNew0 = np.linspace(P1, P2, PNumber).tolist()
            PsNew = PsNew + PsNew0
            
    PlotFeature = create_feature(PsNew, gtype = GeomType, proj = Proj) 
       
    return PlotFeature 
        
##########################################################   
