# -*- coding: utf-8 -*-
"""
空间杂项计算。
"""

from . import (np, env, error, init_points, get_unit, MEAN_EARTH_SEMI, spatial, 
               CoordinateTransformation, CoordinateReferenceSystem)

def great_circle_distance(point1, point2, mode = 0):
    """计算 Point1, Point2 之间的大圆距离"""
    point1 = init_points(point1)
    point2 = init_points(point2)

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
    point1, point2 = init_points(point1), init_points(point2)
    return spatial.distance.cdist(point1, point2) 

def recursion_euclidean(points):
    '''获取相邻两点之间的欧式距离''' 
    points = init_points(points)
    d = np.sqrt(np.sum((points[:-1] - points[1:]) ** 2, axis = 1))
    return d

def haversine(point1, point2, r = MEAN_EARTH_SEMI):
    # 利用半正矢公式(haversine equation)计算两经纬度点的距离！

    point1, point2 = init_points(point1), init_points(point2)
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

def recursion_haversine(points, r = MEAN_EARTH_SEMI):
    '''利用半正矢公式计算输入相邻相邻两点距离'''
    points = init_points(points)
    point1, point2 = np.radians(points[:-1]), np.radians(points[1:])
    
    d_lons = point1[:,0] - point2[:,0]
    d_lats = point1[:,1] - point2[:,1]
    
    a = np.sin(d_lats * 0.5) ** 2 + np.cos(point1[:,1]) * np.cos(point2[:,1]) * np.sin(d_lons * 0.5) ** 2

    d = 2 * r * np.arcsin(np.sqrt(a))   
    
    return d

def shoelace(points):
    '''计算多边形面积(鞋带公式)'''
    points = init_points(points)

    if len(points) < 3:
        return 0.0
    
    if (points[0] != points[-1]).any():
        points = np.append(points, points[[0]], axis = 0)
    
    area = np.abs((points[:-1, 0] * points[1:, 1] - points[1:, 0] * points[:-1, 1]).sum()) * 0.5
    
    return area

def sp_area(points, r = MEAN_EARTH_SEMI):
    '''根据经纬度计算面积'''
    points = init_points(points)
 
    if len(points) < 3:
        return 0.0
    
    if (points[0] != points[-1]).any():
        points = np.append(points, points[:2], axis = 0)
    else:
        points = np.append(points, points[[1]], axis = 0)
        
    p1 = points[:-2]
    p2 = points[1:-1]
    p3 = points[2:]
    
    area = ((np.radians(p3[:, 0]) - np.radians(p1[:,0])) * np.sin(np.radians(p2[:, 1])) * r ** 2 * 0.5).sum()
    
    return np.abs(area)

class Miscellaneous:
    
    def __init__(self, points, in_srs = 'WGS84'):

        self._crs = CoordinateReferenceSystem(in_srs)
        self._points = init_points(points)
       
        if 'projected' in self._crs.type.lower():
            self._gtype = 'PROJCS'  
        else:
            self._gtype = 'GEOGCS'

    def tran_points(self, out_srs = 'EPSG:4490'):
        '''
        【坐标转换】。将输入单点或多点的坐标转换为目标坐标系下的坐标。
        '''
        tran = CoordinateTransformation(self._crs, out_srs) 
        xys = np.array(tran.transform_points(self._points))[:, :2].squeeze()
        return xys
    
    def cal_distance(self,  unit = 'meter'):
        '''
        【计算距离】。计算输入两点或多点之间依次连接后的总距离。
        '''
        u_value = get_unit(unit, 'Length')
        if self._gtype == 'PROJCS':
            dis_all = recursion_euclidean(self._points)
        else:
            semi = (self._crs.semi_major + self._crs.semi_minor) * 0.5
            dis_all = recursion_haversine(self._points, semi)
        
        return dis_all.sum() / u_value
    
    def cal_area(self, unit = 'square meter'):
        '''
        【计算面积】。计算输入多点组成多边形的面积。
        '''
        u_value = get_unit(unit, 'Area')

        if self._gtype == 'PROJCS':
            area = shoelace(self._points)
        else:
            semi = (self._crs.semi_major + self._crs.semi_minor) * 0.5
            area = sp_area(self._points, semi)
            
        return area / u_value

def coord_transform(points, in_crs = 'WGS84', out_crs = 'EPSG:4490'):
    '''
    Transform the coordinates of the input point to the coordinates of the target coordinate system.

    Parameters
    ----------
    points: list, tuple or array.
        The X (longitude), Y (latitude) coordinates (and Z (elevation), if any) of the point 
        (or multiple points) to be transformed.

        For example: points = [(130.1, 45.2), (131.5, 40.2)]

    **Optional
    ----------
    in_crs = str, int or a class of gma CoordinateReferenceSystem. Default 'WGS84'.
        Coordinate system. Can be EPSG, WKT, Proj4, and other types of coordinate
        characters or CoordinateReferenceSystem class.

    out_crs = str, int or a class of gma CoordinateReferenceSystem. Default 'WGS84'.
        Coordinate system. Can be EPSG, WKT, Proj4, and other types of coordinate
        characters or CoordinateReferenceSystem class.

    Returns
    ----------
    Type：array.

    '''

    return Miscellaneous(points, in_crs).tran_points(out_crs)

def calculate_distance(points, in_crs = 'WGS84', unit = 'meter'):
    '''
    Calculate the distance between two or more input points.

    Parameters
    ----------
    points: list, tuple or array.
        The X (longitude), Y (latitude) coordinates of two points (or multiple points) for 
        which distances need to be calculated. 

        For example: points = [(130.1, 45.2), (131.5, 40.2)]
        
    **Optional
    ----------
    in_crs = str, int or a class of gma CoordinateReferenceSystem. Default 'WGS84'.
        Coordinate system. Can be EPSG, WKT, Proj4, and other types of coordinate
        characters or CoordinateReferenceSystem class.

    unit = str. Default 'meter'.
        The unit in which to calculate the distance result.

        Other supported units: 'decimeter', 'centimeter', 'millimeter', 'micron', 'picometer',
        'fermi', 'kilometer', 'inch', 'foot', 'yard', 'mile', 'mil', 'point', 'survey foot',
        'survey mile', 'nautical mile', 'angstrom', 'astronomical unit', 'light year', 'parsec'.

    Returns
    ----------
    Type：array.

    '''

    return Miscellaneous(points, in_crs).cal_distance(unit)


def calculate_area(points, in_crs = 'WGS84', unit = 'square meter'):
    '''
    Calculate the area of the polygon formed by the input multipoints.

    Parameters
    ----------
    points: list, tuple or array.
        The X (longitude), Y (latitude) coordinates of the vertices of the polygon 
        need to be calculated.

        For example: points = [(130.1, 45.2), (131.5, 40.2), (131.5, 45.2)]

    **Optional
    ----------
    in_crs = str, int or a class of gma CoordinateReferenceSystem. Default 'WGS84'.
        Coordinate system. Can be EPSG, WKT, Proj4, and other types of coordinate
        characters or CoordinateReferenceSystem class.

    unit = str. Default 'square meter'.
        The unit in which to calculate the area result.
        
        Other supported units: 'square meter', 'square millimeter', 'square centimeter',
        'square decimeter', 'square kilometer', 'hectare', 'acre', 'mu'.

    Returns
    ----------
    Type：array.

    '''

    return Miscellaneous(points, in_crs).cal_area(unit)