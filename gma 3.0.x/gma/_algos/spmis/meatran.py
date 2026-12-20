# -*- coding: utf-8 -*-
"""空间量算：球面与平面距离、多边形面积、坐标互转与各向异性变换。"""

from . import (np, env, error, init_points, get_unit, spatial,
               CoordinateTransformation, CoordinateReferenceSystem)
from .static import EARTH_RADIUS


# --------------------------------------------------------------------------- #
# 距离
# --------------------------------------------------------------------------- #
def great_circle_angle(point1, point2, mode = 0):
    """计算 Point1, Point2 之间的大圆圆心角，返回值为角度（度），不是距离（与 haversine 互为角与弧长两种口径）"""

    if mode == 0:
        x2 = point2[:,[0]].T
        y2 = point2[:,[1]].T
    else:
        x2 = point2[:,[0]]
        y2 = point2[:,[1]]
  
    if len(x2) == len(point1) or len(x2) == 1 or len(point1) == 1:
        pass
    else:
        raise error.SpmisError("The number of coordinate points in the two groups in the corresponding mode is not the same!")

    lat1, lat2 = map(np.radians, [point1[:,[1]], y2])
    d_lon = np.radians(x2 - point1[:,[0]])        
    
    c1 = np.cos(lat1)
    s1 = np.sin(lat1)
    c2 = np.cos(lat2)
    s2 = np.sin(lat2)
    cd = np.cos(d_lon)
    
    return 180.0 / np.pi * np.arctan2(np.sqrt((c2 * np.sin(d_lon)) ** 2 + (c1 * s2 - s1 * c2 * cd) ** 2), s1 * s2 + c1 * c2 * cd)


def euclidean(point1, point2):
    '''欧式距离'''
    return spatial.distance.cdist(point1, point2) 


def recursion_euclidean(points):
    '''获取相邻两点之间的欧式距离''' 
    d = np.sqrt(np.sum((points[:-1] - points[1:]) ** 2, axis = 1))
    return d


def haversine(point1, point2, r = EARTH_RADIUS):
    # 利用半正矢公式(haversine equation)计算两经纬度点的距离！

    nums = int(env.MaxPT / len(point2)) + 1 
    
    r_point1, r_point2 = np.radians(point1), np.radians(point2)
    
    lon2 = r_point2[:,[0]].T
    lat2 = r_point2[:,[1]].T
    
    p_lon1 = r_point1[:,[0]]
    p_lat1 = r_point1[:,[1]]

    dis = np.zeros((len(r_point1), len(r_point2)))
    for i in np.arange(0, len(r_point1), nums):
        
        lon1 = p_lon1[i:i+nums]
        lat1 = p_lat1[i:i+nums]
        
        d_lons = lon2 - lon1
        d_lats = lat2 - lat1
    
        a = np.sin(d_lats * 0.5) ** 2 + np.cos(lat1) * np.cos(lat2) * np.sin(d_lons * 0.5) ** 2
        d = 2 * r * np.arcsin(np.sqrt(a))
        
        dis[i:i+nums] = d

    return dis


def recursion_haversine(points, r = EARTH_RADIUS):
    '''利用半正矢公式计算输入相邻相邻两点距离'''

    point1, point2 = np.radians(points[:-1]), np.radians(points[1:])
    
    d_lons = point1[:,0] - point2[:,0]
    d_lats = point1[:,1] - point2[:,1]
    
    a = np.sin(d_lats * 0.5) ** 2 + np.cos(point1[:,1]) * np.cos(point2[:,1]) * np.sin(d_lons * 0.5) ** 2

    d = 2 * r * np.arcsin(np.sqrt(a))   
    
    return d


# --------------------------------------------------------------------------- #
# 面积
# --------------------------------------------------------------------------- #
def shoelace(points):
    '''计算多边形面积(鞋带公式)'''

    if len(points) < 3:
        return 0.0
    
    if (points[0] != points[-1]).any():
        points = np.append(points, points[[0]], axis = 0)
    
    area = np.abs((points[:-1, 0] * points[1:, 1] - points[1:, 0] * points[:-1, 1]).sum()) * 0.5
    
    return area


def sp_area(points, r = EARTH_RADIUS):
    '''根据经纬度计算面积'''

    if len(points) < 3:
        return 0.0

    # 三元组 (前一点, 当前点, 后一点) 需覆盖全部顶点并回到起点：
    # 未闭合时追加前 2 点，已闭合时追加第 2 点，两种情况恰好留出 n 个三元组
    if (points[0] != points[-1]).any():
        points = np.append(points, points[:2], axis = 0)
    else:
        points = np.append(points, points[[1]], axis = 0)
        
    p1 = points[:-2]
    p2 = points[1:-1]
    p3 = points[2:]
    
    area = ((np.radians(p3[:, 0]) - np.radians(p1[:,0])) * np.sin(np.radians(p2[:, 1])) * r ** 2 * 0.5).sum()
    
    return np.abs(area)


# --------------------------------------------------------------------------- #
# 坐标变换
# --------------------------------------------------------------------------- #
def geo_to_cartesian(points, r = EARTH_RADIUS):
    """转换经纬度为三维笛卡尔坐标"""

    rad_lons = np.radians(points[:, 0])
    rad_lats = np.radians(points[:, 1])

    cos_lats = np.cos(rad_lats)
    cart_points = np.zeros((len(points), 3))
    cart_points[:, 0] = r * np.cos(rad_lons) * cos_lats
    cart_points[:, 1] = r * cos_lats * np.sin(rad_lons)
    cart_points[:, 2] = r * np.sin(rad_lats)
    
    return cart_points


def adjust_anisotropy(points, center, scale, angle):
    """二维坐标的各向异性变换（按角度旋转后沿 Y 拉伸），与插值方法无关。"""
    angle = np.radians(angle)

    stretch = np.array([[1.0, 0.0],
                        [0.0, scale]])
    rot_tot = np.array([[np.cos(-angle), -np.sin(-angle)],
                        [np.sin(-angle), np.cos(-angle)]])

    return np.dot(stretch, np.dot(rot_tot, (points - center).T)).T + center


class SpatialMeasure:
    '''按坐标系类型在球面模型与平面模型之间切换的空间量算与坐标转换'''

    def __init__(self, points, in_crs = 'WGS84'):

        self._crs = CoordinateReferenceSystem(in_crs)
        self._points = init_points(points)
       
        if 'projected' in self._crs.type.lower():
            self._gtype = 'PROJCS'  
        else:
            self._gtype = 'GEOGCS'

    def transform_points(self, out_crs = 'EPSG:4490'):
        '''把输入点转换到目标坐标系，统一返回 (n, 2) 数组'''
        tran = CoordinateTransformation(self._crs, out_crs) 
        xys = np.array(tran.transform_points(self._points))[:, :2]
        return np.atleast_2d(xys)
    
    def distance(self, unit = 'meter'):
        '''按输入点依次连接计算总长度，投影坐标系走平面欧氏，地理坐标系走半正矢'''
        u_value = get_unit(unit, 'Length')
        if self._gtype == 'PROJCS':
            dis_all = recursion_euclidean(self._points)
        else:
            dis_all = recursion_haversine(self._points, self._crs.radius)
        
        return dis_all.sum() / u_value
    
    def area(self, unit = 'square meter'):
        '''按输入顶点计算多边形面积，投影坐标系走鞋带公式，地理坐标系走球面盈余'''
        u_value = get_unit(unit, 'Area')

        if self._gtype == 'PROJCS':
            area = shoelace(self._points)
        else:
            area = sp_area(self._points, self._crs.radius)
            
        return area / u_value
