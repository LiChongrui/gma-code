# -*- coding: utf-8 -*-
'''插值、量算与提取共用的输入整理：坐标点与四至的统一校验。'''

from . import np, error, to_numeric_array

def init_points(points):
    '''把输入坐标整理为 (n, 2) 数组，列数不符时直接报错'''

    points = np.atleast_2d(points)

    if points.size == 0:
        res = np.empty((0, 2), dtype = np.float64)
    elif points.ndim != 2 or points.shape[1] != 2:
        raise error.FieldError('X, Y coordinate point format is incorrect!')
    else:
        res = points

    return res

def init_points_and_values(points, values):
    '''同时校验坐标点与数值，两者长度不一致时直接报错'''

    points = init_points(points)
    values = to_numeric_array(values).flatten()

    if len(points) != len(values):
        raise error.FieldError('The number of X, Y points and values entered are not '
            'equal!')

    return points, values

def init_boundary(boundary):
    '''校验四至并返回 (left, bottom, right, top)'''

    bou = to_numeric_array(boundary).flatten().tolist()

    if len(bou) != 4:
        raise error.ParameterError(
            f'Boundary({bou}) settings (left, bottom, right, top) '
            f'are incorrect!')

    if bou[2] <= bou[0] or bou[3] <= bou[1]:
        raise error.ParameterError(f'Boundary({bou}) settings (left < right, bottom < '
            f'top) are incorrect!')

    return bou
