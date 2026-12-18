# -*- coding: utf-8 -*-
"""
空间插值！
"""

from ..base import np, spatial, error, init_points, to_numeric_array
from ..meatran import great_circle_distance
from . import variogram

DEFAULT_PARAMETERS = {'Linear': ['Slope', 'Nugget'],
                     'Power': ['Scale', 'Exponent', 'Nugget'],
                     'Gaussian': ['PSill', 'Range', 'Nugget'],
                     'Spherical': ['PSill', 'Range', 'Nugget'],
                     'Exponential': ['PSill', 'Range', 'Nugget'],
                     'HoleEffect': ['PSill', 'Range', 'Nugget']}

def adjust_anisotropy(points, center, scale, angle):
    """调整数据坐标以考虑各向异性。"""
    points, center = init_points(points), to_numeric_array(center)
    ndim_point = points.shape[1]
    scale = to_numeric_array(scale).flatten()
    scale = np.pad(scale, (0, np.max([0, ndim_point - scale.size])), mode = 'edge')
    
    angle = to_numeric_array(angle).flatten()
    angle = np.pad(angle, (0, np.max([0, ndim_point - angle.size])), mode = 'edge')    
    angle = np.radians(angle)

    if ndim_point == 2:
        stretch = np.array([[1, 0], 
                            [0, scale[0]]])
        rot_tot = np.array([[np.cos(-angle[0]), -np.sin(-angle[0])],
                           [np.sin(-angle[0]), np.cos(-angle[0])]])
    elif ndim_point == 3:
        stretch = np.array([[1.0, 0.0, 0.0], 
                            [0.0, scale[0], 0.0], 
                            [0.0, 0.0, scale[1]]])
        rotate_x = np.array([[1.0, 0.0, 0.0],
                            [0.0, np.cos(-angle[0]), -np.sin(-angle[0])],
                            [0.0, np.sin(-angle[0]), np.cos(-angle[0])]])
        rotate_y = np.array([[np.cos(-angle[1]), 0.0, np.sin(-angle[1])],
                            [0.0, 1.0, 0.0],
                            [-np.sin(-angle[1]), 0.0, np.cos(-angle[1])]])
        rotate_z = np.array([[np.cos(-angle[2]), -np.sin(-angle[2]), 0.0],
                            [np.sin(-angle[2]), np.cos(-angle[2]), 0.0],
                            [0.0, 0.0, 1.0]])
        rot_tot = np.dot(rotate_z, np.dot(rotate_y, rotate_x))
      
    points = points - center 

    adj_points = np.dot(stretch, np.dot(rot_tot, points.T)).T + center

    return adj_points

def init_variogram_parameters(model, parameters):
    """获取半变异函数参数"""
    if model not in DEFAULT_PARAMETERS:
        raise error.SpmisError(errors = model, all_sels = DEFAULT_PARAMETERS)
    
    if parameters is None:
        pars = None
    elif isinstance(parameters, dict):
        par_names = DEFAULT_PARAMETERS[model]

        set_names = parameters.keys()
        errors = [p_n for p_n in par_names if p_n not in set_names]
        if errors:
            raise error.ParameterError(errors = errors, all_sels = par_names)
        
        pars = [parameters[p] for p in par_names]
    else:
        raise error.GMAError("Variogram parameters must be None or a dictionary!")  

    fun = getattr(variogram, model) 

    return model, fun, pars

def init_variogram_model(points, values, n_lags, gtype):
    """初始化半变异模型其他参数"""
    points = init_points(points)
    if gtype == 'GEOGCS':
        d = great_circle_distance(points, points)
        g = 0.5 * (values[None, :] - values[:, None]) ** 2.0
        indices = np.indices(d.shape)
        d = d[(indices[0, :, :] > indices[1, :, :])]
        g = g[(indices[0, :, :] > indices[1, :, :])]
    elif gtype == 'PROJCS':
        d = spatial.distance.pdist(points, metric = "euclidean")
        g = 0.5 * spatial.distance.pdist(values[:, None], metric = "sqeuclidean")
    else:
        raise error.SpmisError(errors = gtype)
    
    d_max = np.max(d)
    d_min = np.min(d)
    dd = (d_max - d_min) / n_lags
    bins = d_min + dd * np.arange(n_lags)
    d_max += 0.001
    bins = np.append(bins, d_max)

    lags = np.zeros(n_lags)
    semivariance = np.zeros(n_lags)
    for n in range(n_lags):
        lags[n] = np.mean(d[(d >= bins[n]) & (d < bins[n + 1])])
        semivariance[n] = np.mean(g[(d >= bins[n]) & (d < bins[n + 1])])

    lags = lags[~np.isnan(semivariance)]
    semivariance = semivariance[~np.isnan(semivariance)]

    return lags, semivariance
