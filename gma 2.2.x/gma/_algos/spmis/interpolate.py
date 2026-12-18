# -*- coding: utf-8 -*-
"""
空间插值！
"""
from .base import (np, namedtuple, partial, spatial, optimize, interpolate, linalg, SpatialReference,
                   env, to_numeric_array, create_feature, error, EPS, ANISOTROPY_ANGLE, ANISOTROPY_SCALING)

from .poly import Spint, order_poly, create_polynomial, voronoi_vertices, creat_base_geometry
from .meatran import euclidean, haversine, great_circle_distance
from .krige import variogram
from .krige import core

class IPolate(Spint):
    '''空间插值'''

    def __init__(self, points, values, boundary = None, resolution = None, 
                 proj = 'WGS84'):
        
        super().__init__(points, values, boundary, resolution)
        
        self._in_spat = SpatialReference(proj)
        
        if 'projected' in self._in_spat.Type.lower():
            self._gtype = 'PROJCS'  
        else:
            self._gtype = 'GEOGCS'
      
    def _get_search_id_(self, dis_method, points = None):
        '''搜索距离'''

        if points is None:
            points = self._points
        
        MaxPT = env.MaxPT
        nums = int(MaxPT / len(points)) + 1
        num_s = range(0, len(self._xys), nums)
        
        ### 回调函数使用
        l = len(num_s)
        for i, s in enumerate(num_s, 1):
            
            lds = dis_method(self._xys[s:s + nums], points)  
            ### 0 值计算负指数有问题，这里对 0 重新赋值
            lds[lds == 0] = 1e-7
            if env.CallBack:
                env.CallBack(i / l)

            yield lds
    
    def _init_distance_method_(self):
        '''初始化距离计算方法'''
        if self._gtype == 'PROJCS' :
            return euclidean
        else:
            semi = (self._in_spat.SemiMajor + self._in_spat.SemiMinor) * 0.5
            return partial(haversine, r = semi)

    def idw(self, power = 2, search_radius = 12):
        
        dis_method = self._init_distance_method_()
        
        def _cal_idw_(lds):

            args = lds.argsort(axis = 1)[:,:search_radius]
            lds = lds[np.ogrid[:len(lds)], args.T].T
            values = self._values[args.T].T
            
            # 开始插值
            sum_ld = lds ** -power
            # SumVal = SumLD * Values
            sum_inf = sum_ld.sum(axis = 1)
            idw_result = np.sum(sum_ld * values, axis = 1) / sum_inf
            
            return idw_result
        
        ### 分块插值，避免数据过大时爆内存
        idw_result = np.concatenate([_cal_idw_(lds) for lds in self._get_search_id_(dis_method)])

        res = namedtuple('IDW', ['Data', 'Transform'])
    
        return res(idw_result.reshape(self._ylat, self._xlon), self._transform)
        
    def _vertex_poly_map_(self, point_region, regions, vertices):
        '''生成顶点多边形'''
        vertex_poly_map = []
        num_loc = []
        
        for i, ar in enumerate(self._points):
            index = np.where(point_region == i)[0][0]
            region = regions[i]

            vertex_poly_map.append(creat_base_geometry(order_poly(vertices[region])))
            num_loc.append(index)
                
        return num_loc, vertex_poly_map 
    
    def _create_mask_array_(self, b_points):
        '''根据输入点组成的多边形生成掩膜数组'''
        n_ft = create_feature(order_poly(b_points), gtype = 'Polygon', proj = self._in_spat)

        n_ly = n_ft.ToLayer()
        
        mask_ds = n_ly.ToDataSet(self._resolution)
        mask_Ar = mask_ds.ToArray()#.astype(np.bool8)
        
        return mask_Ar

    def natural_neighbor(self):
        """自然邻域法插值。"""
        
        dis_method = self._init_distance_method_()
                   
        # 生成泰森多边形   
        point_region, regions, vertices, infinite_region = voronoi_vertices(self._points)
        
        # 生成掩膜数组
        b_points = self._points[infinite_region]
        mask_ar = self._create_mask_array_(b_points).flatten()
        
        # 生成顶点多边形
        num_loc, vertex_poly_map = self._vertex_poly_map_(point_region, regions, vertices)
        
        # 生成插值数组
        nn_result = np.full(len(self._xys), np.nan, dtype = np.float32)
        
        for i in np.where(mask_ar == 1)[0]:
            ar = self._xys[[i]]
        
            vor = spatial.Voronoi(self._points, incremental = True)
            vor.add_points(ar)
            vor.close()

            # 去除重复顶点
            new_vertices = vor.vertices # 新顶点
            new = np.array([NV for NV in new_vertices if NV not in vertices])

            if len(new) < 3:
                dis = dis_method(ar, self._points).ravel()
                loc = dis.argsort()[:12]
                d = dis[loc]
                w = d / d.sum()
                r = (self._values[loc] * w).sum()
                nn_result[i] = r
                continue

            # 计算新面积
            new_polygon = creat_base_geometry(order_poly(new))
            
            # 计算权重
            weights = np.array([new_polygon.goverlay(vpm, method = 'Intersection').area 
                                    for vpm in vertex_poly_map])
       
            nn_result[i] = (self._values[num_loc] * weights).sum() / weights.sum()
            
        res = namedtuple('NaturalNeighbor', ['Data', 'Transform'])
    
        return res(nn_result.reshape(self._ylat, self._xlon), self._transform)

    def trend(self, order = 1):    
        '''趋势面插值'''        
        cont_s, equation = create_polynomial(order)
        if len(cont_s) > len(self._points):
            t_result = np.full(len(self._xys), np.inf)
            pcov = np.full([len(cont_s)] * 2, np.nan)
        else:
            fun_c = eval(f'lambda x, {", ".join(cont_s)}: {equation}')
            popt, pcov = optimize.curve_fit(fun_c, self._points.T, self._values)

            t_result = fun_c(self._xys.T, *popt)
            
        res = namedtuple('Trend', ['Data', 'Transform', 'PCOV'])
    
        return res(t_result.reshape(self._ylat, self._xlon), self._transform, pcov)
    
    def b_spline(self, weights = 0.1):
        '''全局 B-样条函数插值'''

        weight = to_numeric_array(weights).flatten()

        if (np.isfinite(weight).all() and (weight > 0).all()) is False:
            raise error.SpmisError("Weight must be a positive real number!")

        w = np.pad(weight, (0, np.max([0, len(self._values) - weight.size])), mode = 'edge')
        k = 2 if (9 <= w.size < 16) else 1 if w.size < 9 else 3
        
        tck = interpolate.bisplrep(*self._points.T, self._values, w = w, kx = k, ky = k)
        
        new_lon = np.unique(self._xys[:,0])
        new_lat = np.unique(self._xys[:,1])
    
        bs_result = interpolate.bisplev(new_lon, new_lat, tck)[:, ::-1].T
        
        res = namedtuple('BSpline', ['Data', 'Transform'])
    
        return res(bs_result, self._transform)
    
class Kriging(IPolate):
    '''克里金法插值'''

    def __init__(self, points, values, boundary = None, resolution = None, 
                 proj = 'WGS84', 
                 variogram_model = 'Linear',
                 variogram_parameters = None,
                 search_radius = 12, 
                 k_method = 'Ordinary',
                 **kwargs):

        k_methods = ['Universal', 'Ordinary']
        if k_method not in k_methods:
            raise error.SpmisError(errors = k_method, all_sels = k_methods)
        else:
            self._k_method = k_method
        super().__init__(points, values, boundary, resolution, proj)
        
        self._search_radius = np.min([search_radius, len(self._points)])     
        self._eps = EPS
        
        # 初始化半变异函数及参数
        self._var_model, self._var_fun, self._var_par_list = core.init_variogram_parameters(variogram_model,  
                                                                                            variogram_parameters)

        if self._var_par_list is None:
            self._var_par_list = self._auto_var_model_(**kwargs)
        
        # 调整输入数据
        if self._gtype == 'PROJCS':
            self._center = (self._points.min(axis = 0) + self._points.max(axis = 0)) * 0.5
            self._anisotropy_scaling = ANISOTROPY_SCALING
            self._anisotropy_angle = ANISOTROPY_ANGLE
            self._dis_method = spatial.distance.cdist
        else:
            # 方便后期优化
            self._center = np.array([0,0])
            self._anisotropy_scaling = 1.0
            self._anisotropy_angle = 0.0
            self._dis_method = great_circle_distance
        
        self._adj_points = core.adjust_anisotropy(self._points, self._center, 
                                                  [self._anisotropy_scaling], 
                                                  [self._anisotropy_angle])
        self._xys = core.adjust_anisotropy(self._xys, self._center,
                                           [self._anisotropy_scaling], 
                                           [self._anisotropy_angle])
        
    def _auto_var_model_(self, **kwargs):
        '''初始化参数'''
        n_lags = kwargs.get('NLags', 6)
        weight = kwargs.get('Weight', False)

        lags, semi = core.init_variogram_model(self._points, self._values, n_lags, self._gtype)
        
        # 为求解自动参数准备
        if self._var_model == "Linear":
            x0 = [np.ptp(semi) / np.ptp(lags), np.min(semi)]
            bou = ([0.0, 0.0], [np.inf, np.max(semi)])
        elif self._var_model == "Power":
            x0 = [np.ptp(semi) / np.ptp(lags), 1.1, np.min(semi)]
            bou = ([0.0, 0.001, 0.0], [np.inf, 1.999, np.max(semi)])
        else:
            x0 = [np.ptp(semi), 0.25 * np.max(lags),  np.min(semi)]
            bou = ([0.0, 0.0, 0.0], [10.0 * np.max(semi), np.max(lags), np.max(semi)])
        
        # 最小二乘法求解默认参数
        def _variogram_residuals_(pars, x, y, wt):
            if wt:
                wt = 1.0 / (1.0 + np.exp(-2.1972 / (0.1 * np.ptp(x)) * (0.7 * np.ptp(x) + np.min(x) - x))) + 1 
            else:
                wt = 1
            return (self._var_fun(x, *pars) - y) * wt

        res = optimize.least_squares(_variogram_residuals_, x0, bounds = bou, loss = "soft_l1",
                                     args = (lags, semi, weight))
                            
        return res.x
    
    def _get_kriging_matrix_(self):
        """获取克里金矩阵"""
            
        lds = self._dis_method(self._adj_points, self._adj_points)
        
        a = -self._var_fun(lds, *self._var_par_list)
        a = np.pad(a, (0, 1), constant_values = 1)
        # 填充主对角线
        np.fill_diagonal(a, 0.0)
 
        return a
    
    def _universal_(self, a, lds):
        """泛克里金求解"""
        args = lds.argsort(axis = 1)[:,:self._search_radius]
        values = self._values[args.T].T

        b = -self._var_fun(lds, *self._var_par_list)
        b[np.abs(lds) <= self._eps] = 0.0
        b = np.pad(b, ((0,0),(0,1)), constant_values = 1)
        
        # A 的逆矩阵
        a_inv = linalg.inv(a)
        
        x = np.dot(b, a_inv)

        b = b[np.ogrid[:len(b)], args.T].T
        x = x[np.ogrid[:len(x)], args.T].T
        x = x / x.sum(axis = 1, keepdims = True)

        res = np.sum(x * values, axis = 1), np.sum((x * -b), axis = 1)

        return res
    
    def _ordinary_(self, a, lds):
        """普通克里金求解"""
        args = lds.argsort(axis = 1)[:,:self._search_radius]
        lds = lds[np.ogrid[:len(lds)], args.T].T

        b = -self._var_fun(lds, *self._var_par_list)
        b[np.abs(lds) <= self._eps] = 0.0
        b = np.pad(b, ((0,0),(0,1)), constant_values = 1)

        res = np.zeros([2, len(lds)])

        for i, b0 in enumerate(b):
            
            b_selector = args[i] 
            a_selector = np.append(b_selector, len(self._adj_points))
            a0 = a[a_selector[:, None], a_selector]  
            x = linalg.solve(a0, b0)
            
            res[:, i] = x[:self._search_radius].dot(self._values[b_selector]), -x.dot(b0)

        return res
    
    def execute(self):
        '''克里金插值''' 

        a = self._get_kriging_matrix_()

        if self._k_method == 'Universal':
            # KResults = self._UKExec(A, LDs)
            k_res0, k_res1 = [], []
            for lds in self._get_search_id_(self._dis_method): 
                k0, k1 = self._universal_(a, lds)
                k_res0.append(k0)
                k_res1.append(k1)
  
            k_res0 = np.concatenate(k_res0)
            k_res1 = np.concatenate(k_res1)            
            
        else:
            lds = self._dis_method(self._xys, self._adj_points)
            k_res0, k_res1 = self._ordinary_(a, lds)

        res = namedtuple('Kriging', ['Data', 'SigmaSQ', 'Transform'])
    
        return res(k_res0.reshape(self._ylat, self._xlon),
                   k_res1.reshape(self._ylat, self._xlon), self._transform)
    
    
