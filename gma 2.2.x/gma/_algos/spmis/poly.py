# -*- coding: utf-8 -*-
"""
几何体相关
"""

from .base import (env, np, combinations, spatial, error, init_points, creat_base_geometry, 
                   init_points_and_values, init_boundary, get_xy_resolution, CHARACTERS)

def order_poly(points):
    """有序多边形。按顺时针方向排列 Points 多边形的顶点!"""
    points = init_points(points).tolist()

    mean_x, mean_y = np.mean(points, axis = 0)
    def condition(x):
        return np.rad2deg(np.arctan2(x[0] - mean_x, x[1] - mean_y))
    return sorted(points, key = condition)

class Spint:
    def __init__(self, points, values, boundary = None, resolution = None):

        self._points, self._values = init_points_and_values(points, values)

        ############# 边界
        if boundary is None:
            self._left, self._bottom = self._points.min(axis = 0).tolist()
            self._right, self._top = self._points.max(axis = 0).tolist()
        else:
            self._left, self._bottom, self._right, self._top = init_boundary(boundary)
  
        ## 分辨率
        if resolution is None:
            resolution = np.min([self._right - self._left, self._top - self._bottom]) * 0.1
            self._resolution = [resolution, resolution]
        else:
            self._resolution = get_xy_resolution(resolution)     
            
        ## 调整分辨率
        self._adj_bou_()
        
        ## 创建仿射变换
        self._transform = (self._left, self._resolution[0], 0,
                           self._top, 0, -self._resolution[1])
        
        ## 创建插值数组
        self._init_range_array_()
       
    def _adj_bou_(self):
        '''调整四至范围'''
        if env.PixOffset == 1:
            r_x, r_y = self._resolution[0] * 0.5, self._resolution[1] * 0.5
            self._left -= r_x
            self._bottom += r_y
            self._right -= r_x
            self._top += r_y
          
    def _init_range_array_(self):
        '''生成目标经纬度数组及长宽！'''

        self._xlon = int(np.ceil((self._right - self._left) / self._resolution[0]))
        self._ylat = int(np.ceil((self._top - self._bottom) / self._resolution[1])) 
        
        lon = np.arange(self._xlon) * self._resolution[0] + self._left
        lat = self._top - np.arange(self._ylat) * self._resolution[1]

        self._xys = np.reshape(np.meshgrid(lon, lat), (2, self._xlon * self._ylat)).T

def voronoi_vertices(points):
    """
    生成泰森多边形标记（区域序号，多边形点端点位置，端点数组，无限区域序号），并使无限区域有限。
    """   
    points = init_points(points)
    
    vor = spatial.Voronoi(points, incremental = True)
    vertices = vor.vertices

    new_vertices = vertices.copy()
    
    # 几何中心和半径
    center = points.mean(axis=0)
    radius = np.ptp(points, axis = 0).max() * 2
    
    # 构建包含给定点的所有脊    
    all_ridges = {}
    ridge_points = vor.ridge_points
    ridge_vertices = vor.ridge_vertices
    for p1, p2, v1, v2 in np.concatenate([ridge_points, ridge_vertices], axis = 1):
        all_ridges.setdefault(p1, []).append((p2,v1,v2))
        all_ridges.setdefault(p2, []).append((p1,v1,v2))
        
    # 重构无限区域
    point_region = vor.point_region
    regions = vor.regions[:]
    
    # 记录无限区域，方便提取边界
    infinite_region = []

    for p1, pr in enumerate(point_region):
        x_vertice = np.array(regions[pr])
        
        # 跳过正常区域
        if (x_vertice != -1).all() and x_vertice.size != 0:
            continue
        ridges = all_ridges[p1]
        new_region = x_vertice[x_vertice != -1]
 
        for p2, v1, v2 in ridges:
            if v2 < 0:
                v1, v2 = v2, v1
            if v1 >= 0:
                # 有限脊：已在该区域
                continue

            # 计算无限脊的缺失端点
            T = points[p2] - points[p1] # 切线
            T /= np.linalg.norm(T)
            n = np.array([-T[1], T[0]])  # 正常

            mid_point = points[[p1, p2]].mean(axis=0)
            direction = np.sign(np.dot(mid_point - center, n)) * n
            far_point = vertices[v2] + direction * radius

            new_region = np.append(new_region, len(new_vertices))

            new_vertices = np.append(new_vertices, [far_point], axis = 0)
            
        # 更新 
        regions[pr] = list(new_region)
        # 记录无限区域点
        infinite_region.append(p1)

    return point_region, regions, new_vertices, infinite_region

def create_polynomial(order):
    '''生成多项式插值函数（公式）'''

    if not isinstance(order, int):
        raise error.SpmisError('The polynomial order must be an integer!')

    if order > 52:
        order = 52
        
    L = CHARACTERS[:order]
    cont_s = ['ct']
    
    equation = 'ct'
    for i in range(1, order +1):
        
        x = list(set([x for x in combinations(['x[0]'] * i + ['x[1]'] * i, i)]))

        for n in range(len(x)):
            c = L[i-1] + str(n)
            equation += f" + {c} * {' * '.join(x[n])}"
            cont_s.append(c)

    return cont_s, equation   



