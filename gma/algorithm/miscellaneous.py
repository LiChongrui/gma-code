# -*- coding: utf-8 -*-
"""
空间杂项计算。
"""

from osgeo import osr, ogr
from gma.relation import initialize
import numpy as np
import warnings
np.seterr(all = 'ignore')

warnings.filterwarnings('error')

def TRANCoordinate(Points, InProjection = 'WGS84', OutProjection = 'EPSG:4490'):
    '''
    简介
    ----------
    【坐标转换】。将输入单点或多点的坐标转换为目标坐标系下的坐标。

    参数
    ----------
    Points: list、tuple 或 array。需要转换的点（或多点）的 X（纬度），Y（经度）坐标（如果有，也可包含 Z（高程））。可为嵌套列表或元组。

        例如： Points = [(45.2, 130.1), (40.2, 131.5)]

    **可选参数
    ----------
    InProjection = str。输入坐标点的坐标系。默认为 'WGS84'（EPSG:4326）。

    OutProjection = str。输出坐标点的坐标系。默认为 'China Geodetic Coordinate System 2000'（EPSG:4490）。

    返回
    ----------
    类型：list。

    '''
    Points = initialize.INITCoordinatePoint(Points, Type = 'Transformation')
    initialize.Check.Projection(InProjection)
    initialize.Check.Projection(OutProjection)

    InSpatWKT = osr.GetUserInputAsWKT(InProjection)
    InSpat = osr.SpatialReference(InSpatWKT)
    OutSpatWKT = osr.GetUserInputAsWKT(OutProjection)
    OutSpat = osr.SpatialReference(OutSpatWKT)

    Tran = osr.CreateCoordinateTransformation(InSpat, OutSpat)

    if Points.ndim == 1:
        Points = [Points]

    i = np.array(Points).shape[-1]

    XYs = [Tran.TransformPoint(*P)[:i] for P in Points]

    return XYs

def CALDistance(Points, Projection = 'WGS84', Unit = 'meter'):
    '''
    简介
    ----------
    【计算距离】。计算输入两点或多点之间依次连接后的总距离。

    参数
    ----------
    Points: list、tuple 或 array。需要计算距离的两点（或多点）的 X（纬度），Y（经度）坐标（如果有，也可包含 Z（高程））。可为嵌套列表或元组。至少有 2 个坐标点。

        例如：Points = [(45.2, 130.1), (40.2, 131.5)]
        
        注意：每两点之间最大的经度跨度为 180°；若超过 180°，则计算短距反方向的距离！

    **可选参数
    ----------
    Projection = str。输入坐标点的坐标系。默认为 'WGS84'（EPSG:4326）。

    Unit = str。计算距离结果的单位。默认为 'meter'（米）。

        支持的单位还有：'decimeter'（分米），'centimeter'（厘米）, 'millimeter'（毫米）, 'micron'（微米）, 'picometer'（皮米）, 
        'fermi'（费米）, 'kilometer'（千米）, 'inch'（英寸）, 'foot'（英尺）, 'yard'（码）, 'mile'（英里）, 'mil'（密尔）, 
        'point'（pt 字体大小单位）, 'survey foot'（测量英尺）, 'survey mile'（测量英里）, 'nautical mile'（海里）, 
        'angstrom'（埃）, 'astronomical unit'（天文单位）, 'light year'（光年）, 'parsec'（秒差距）。

    返回
    ----------
    类型：float。

    '''

    Points = initialize.INITCoordinatePoint(Points)
    initialize.Check.Projection(Projection)
    UnitConversion = initialize.INITUint(Unit, Type = 'Length')
    
    def SplitPoints(P, LBUTM):
        '''按输入条带增加跨 UTM 分区的点！'''
        # 确定球面短距
        if P[0,1] > P[1,1]:
            P = P[::-1]
        DS = P[1, 1] - P[0, 1]
        if DS > 180:  
            P = P[::-1]
            
        # 修改左侧点正负值
        if P[0,1] == 180:
            P[0,1] = -180
            
        # 确定输入两点之间跨了几个投影带，并增加跨带的坐标点  
        if P[0,1] > 0 and P[1,1] < 0: # 跨 180°经线
            MINDLONs = LBUTM[(LBUTM >= P[0,1])|(LBUTM < P[1,1])]
        else:
            MINDLONs = LBUTM[(LBUTM >= P[0,1])&(LBUTM < P[1,1])]

        AddP = [(P[0,0] - ((P[0,0] - P[1,0]) / (P[0,1] - P[1,1])) * (P[0,1] - LON), LON) for LON in MINDLONs]
 
        # 确定纬度是否异号。跨南北半球则增加跨赤道的坐标点
        if (abs(P[0,0]) == P[0,0]) != (abs(P[1,0]) == P[1,0]):
            if P[0,1] == P[1,1]: # 跨 0°纬线
                EquatorP = (0, P[0,1])
            else:    
                EquatorP = (0, P[0,1] - P[0,0] / ((P[0,0] - P[1,0]) / (P[0,1] - P[1,1])))
            AddP.append(EquatorP)
        
        if AddP:
            if P[0, 0] > P[1, 0]:
                AddP = sorted(AddP, reverse = True)
            else:
                AddP = sorted(AddP)
            P = np.insert(P, 1, values = AddP, axis = 0)
            P = P[sorted(np.unique(P, axis = 0, return_index = True)[1])]
            
        return P
    
    def CalculateDistance(XYs):
        '''计算距离'''
        Line = ogr.Geometry(ogr.wkbLineString)
        for XY in XYs:
            Line.AddPoint(*XY)
        Lenth = Line.Length()
        Line.Destroy()

        return Lenth
 
    def CDFromTOWWGS84(CALP):
        '''计算 2 个 WGS84 坐标系下的距离'''
        # 确定 UTM 投影带
        Location = CALP[0]
        if Location[1] in [180, -180]:
            UTMNumber = 1
        else:
            UTMNumber = int((Location[1] + 180) // 6 + 1)
        if Location[0] < 0:
            UTMSN = 32700
        elif Location[0] > 0:
            UTMSN = 32600
        else:
            if Location[1] < 0:
                UTMSN = 32700
            else:
                UTMSN = 32600
     
        EPSG = f'EPSG:{UTMSN + UTMNumber}'
        CALPUTM = TRANCoordinate(CALP, OutProjection = EPSG)
        Distance = CalculateDistance(CALPUTM)

        return Distance
    
    def CDFromWGS84sWithStrip(P, LBUTM):
        '''根据输入 UTM 分区初始条带计算分割点后的距离'''
        # 每俩个点都执行拆分
        PsNew = SplitPoints(P, LBUTM)
        # 计算每两点距离的总和
        Distance = sum([CDFromTOWWGS84(PsNew[r:r+2]) for r in range(len(PsNew) - 1)])
        return Distance
    
    InWKT = osr.GetUserInputAsWKT(Projection)
    InSpat = osr.SpatialReference(InWKT)
    
    if InSpat.IsProjected() == 0:

        if InSpat.IsGeographic() == 1 and InSpat.GetAuthorityCode('GEOGCS') == '4326':
            pass
        else:
            Points = np.array(TRANCoordinate(Points, InProjection = Projection, OutProjection = 'EPSG:4326'))
        if np.any((Points[:,1] > 180)|(Points[:,1] < -180)|(Points[:,0] > 90)|(Points[:,0] < -90)):
            raise ValueError("一个或多个坐标点的设置值超过了当前坐标系的有效范围！")

        # 提取 WGS 84 / UTM 投影带的左边界
        LBUTM = np.array(range(-180, 180, 6)) 
        Lenth = sum([CDFromWGS84sWithStrip(Points[i:i+2,:2], LBUTM) for i in range(len(Points) - 1)])

    else:
        Lenth = CalculateDistance(Points)

    return Lenth / UnitConversion



