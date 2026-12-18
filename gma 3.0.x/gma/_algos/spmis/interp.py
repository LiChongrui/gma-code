# -*- coding: utf-8 -*-
"""
空间插值！
"""
import warnings
from . import (np, partial, env, optimize, interpolate, error, namedtuple, 
               CoordinateReferenceSystem, 
               to_numeric_array, init_points_and_values, get_xy_resolution, init_boundary, 
               spatial, linalg)

from .poly import (KDTree, create_polynomial)
from .meatran import geo_to_cartesian
from .krige import core
from .thinplate import (TPSFit, 
                        select_knots, gcv_optimize, spherical_kernel_matrix,
                        make_x_transform_fun, 
                        make_z_transform_and_restore_funs)

def _take_n_neighbors(n_neighbors, kwargs):
    '''取出旧的 search_radius 参数（已弃用），返回近邻个数'''
    old = kwargs.pop('search_radius', None)
    if old is not None:
        warnings.warn("'search_radius' is deprecated, use 'n_neighbors' instead.", 
                      DeprecationWarning, stacklevel = 4)
        n_neighbors = old
    return n_neighbors

def _sphere_center(points):
    '''站点中心（经纬度，经度取圆均值），作为球面局部切平面的原点'''
    lon, lat = np.radians(points[:, 0]), points[:, 1]
    return (float(np.degrees(np.arctan2(np.sin(lon).mean(), np.cos(lon).mean()))),
            float(lat.mean()))

def _laea(xys, lon0, lat0, r):
    '''球面等面积方位投影（LAEA）--> 以站点中心为原点的平面坐标，单位与地球半径一致'''

    lon0, lat0 = np.radians(lon0), np.radians(lat0)
    lam, phi = np.radians(xys[:, 0]), np.radians(xys[:, 1])
    dlam = lam - lon0
    cphi, sphi = np.cos(phi), np.sin(phi)

    k = np.sqrt(2.0 / (1.0 + np.sin(lat0) * sphi + np.cos(lat0) * cphi * np.cos(dlam)))

    x = r * k * cphi * np.sin(dlam)
    y = r * k * (np.cos(lat0) * sphi - np.sin(lat0) * cphi * np.cos(dlam))
    return np.column_stack([x, y])

class XYSPreparation:
    '''根据四至范围和分辨率准备插值网格数据'''
    def __init__(self, bounds, resolution = None):

        ############# 边界
        self._left, self._bottom, self._right, self._top = init_boundary(bounds)
  
        ## 分辨率
        if resolution is None:
            res_ratio = env.Interp.get('res_ratio', 0.1)
            resolution = np.min([self._right - self._left, self._top - self._bottom]) * res_ratio
            self._resolution = [resolution, resolution]
        else:
            self._resolution = get_xy_resolution(resolution)     
            
        ## x, y 数量
        self._xlon = int(np.ceil((self._right - self._left) / self._resolution[0]))
        self._ylat = int(np.ceil((self._top - self._bottom) / self._resolution[1]))
        
        ## 创建仿射变换
        self._geo_transform = (self._left, self._resolution[0], 0,
                               self._top, 0, -self._resolution[1])
        
    def _get_group_by_xysize_(self, xsize, ysize):
        '''配置分组：nums 为每批行数，至少为 1'''
        nums = max(1, int(env.MaxPT / xsize))

        num_s = range(0, ysize, nums)
        l = len(num_s)
        return nums, num_s, l

    def _iter_xy_grid_(self):
        '''从 x, y 数组迭代 xy 网格 --> 2维 x 网格，2维 y 网格，（当前序号，总长度）'''
        h_xres = self._resolution[0] * 0.5
        h_yres = self._resolution[1] * 0.5

        # 按格点中心需要偏移半个分辨率
        xlons = np.arange(self._xlon) * self._resolution[0] + self._left + h_xres
        ylats = self._top - h_yres - np.arange(self._ylat) * self._resolution[1]

        nums, num_s, l = self._get_group_by_xysize_(len(xlons), len(ylats))

        for i, s in enumerate(num_s, 1):
            st, en = s, s + nums
            n_ylats = ylats[st:en]
            lon_grid, lat_grid = np.meshgrid(xlons, n_ylats)

            yield lon_grid, lat_grid, (i, l), (st, en)

    def _iter_xys_(self):
        '''从 x, y 数组迭代 xy 点  --> 2维 xy 坐标点，（当前序号，总长度）'''
        for lon_grid, lat_grid, (i, l), (st, en) in self._iter_xy_grid_():
            xys = np.column_stack((lon_grid.ravel(), lat_grid.ravel()))
            yield xys, (i, l), (st, en)

    def _build_nt_(self, nt_name, datas, datas_name = ['data'], addl = {}):
        '''构建生成结果'''
        name_all = datas_name + list(addl.keys()) + ['geo_transform']
        res = namedtuple(nt_name, name_all)
        return res(*datas, *addl.values(), self._geo_transform)

#######################################################################################
class InterpolationBase:
    '''空间插值基类'''

    def __init__(self, points, values, crs = None, **kwargs):
        self._points, self._values = init_points_and_values(points, values)
        self._init_crs_(crs)
        self._ipn = {'name': 'Base', 'data': ['data']} # 具名元组名称和标准输出
        self._addl_data = {} # 附加数据
        self._kwargs = kwargs # 其他插值参数

    def _init_crs_(self, crs):
        if crs is None:
            crs = 3857
        self._crs = CoordinateReferenceSystem(crs)   
        self._spatial_mode = 'PLANAR' if 'projected' in self._crs.type else 'SPHERICAL'

    @property
    def _bounds(self):
        left, bottom = self._points.min(axis = 0)
        right, top = self._points.max(axis = 0)
        return left, bottom, right, top

    def _get_group_by_size_(self, size):
        '''配置分组：nums 为每批点数，不超过 env.MaxPT'''
        nums = max(1, min(size, int(env.MaxPT)))
        num_s = range(0, size, nums)   
        l = len(num_s)

        return nums, num_s, l

    def _iter_input_xys_(self, xys):
        '''迭代 xy 坐标点'''
        nums, num_s, l = self._get_group_by_size_(len(xys))
        for i, s in enumerate(num_s, 1):
            st, en = s, s + nums
            xys_i = xys[st:en]
            yield xys_i, (i, l), (st, en)

    def _build_xp_(self, bounds = None, resolution = None):
        '''拟合区域'''
        bounds = self._bounds if bounds is None else bounds
        self._xp = XYSPreparation(bounds, resolution)
        return self._xp
    
    def _fit_(self):
        '''需要自定义'''
        pass

    def _get_fit_fun_(self):
        fit_fun = getattr(self, '_fit_fun', None)
        if fit_fun is None:
            fit_fun = self._fit_()

        self._fit_fun = fit_fun
        return fit_fun
        
    def _iter_predict_(self, xy_iter):
        '''主迭代运算...'''
        fit_fun = self._get_fit_fun_() # 使用拟合返回的函数计算每一个 xys 预测值
        env.AlgorithmProgress(0)
        for xys, (i, l), _ in xy_iter: 
            res = fit_fun(xys)
            env.AlgorithmProgress(i / l)
            yield res

    def _predict_(self, xy_iter):
        '''主迭代拟合函数'''
        result = [res for res in self._iter_predict_(xy_iter)]

        data_names = self._ipn.get('data', [])
        if not isinstance(result[0], tuple):
            return [np.concatenate(result)], data_names

        results = []
        for i in range(len(data_names)):
            parts = [res[i] for res in result]
            results.append(None if parts[0] is None else np.concatenate(parts))

        return results, data_names

    def predict_xys(self, xys):
        '''拟合 xys '''
        results, data_names = self._predict_(self._iter_input_xys_(xys))
        if len(data_names) == 1:
            return results[0]
        return results

    def predict_region(self, bounds = None, resolution = None):
        '''拟合区域'''
        xp = self._build_xp_(bounds, resolution)
        results, data_names = self._predict_(xp._iter_xys_())
        results = [None if res is None else np.reshape(res, (xp._ylat, xp._xlon))
                   for res in results]

        res = xp._build_nt_(self._ipn['name'], results, data_names, 
                            addl = self._addl_data)
        
        return res 
    
#######################################################################################
class DistanceInterpolationBase(InterpolationBase):

    '''距离插值基础类'''
    def __init__(self, points, values, crs = None, **kwargs):
        super().__init__(points, values, crs, **kwargs)
        self._init_itype_()

    def _init_itype_(self):

        if self._spatial_mode == 'PLANAR': # 平面
            self._point_func = lambda points:points
        else: # 球面
            r = self._crs.radius
            self._point_func = partial(geo_to_cartesian, r = r)

    def _get_kdtree_(self): # --> fit
        points = self._point_func(self._points)
        tree = KDTree(points)
        return tree
    
    def _fit_(self):
        ## 包装一个函数，使其可以直接 预测 xys 的结果
        tree = self._get_kdtree_()
        def cal_xys(tree, xys):
            xys = self._point_func(xys)
            res = self._cal_(tree, xys, **self._kwargs)
            return res
        
        self._fit_fun = partial(cal_xys, tree)
        return self._fit_fun

class InverseDistanceWeighting(DistanceInterpolationBase):
    '''反距离权重插值'''
    def __init__(self, points, values, crs = None, n_neighbors = 12, power = 2, **kwargs):
        n_neighbors = _take_n_neighbors(n_neighbors, kwargs)
        super().__init__(points, values, crs, **kwargs)
        self._n_neighbors = n_neighbors
        self._power = power
        self._ipn = {'name': 'IDW', 'data': ['data']}

    def _cal_(self, tree, xys, **kwargs):
        '''主算法'''
        distances, indices = tree.query(xys, k = self._n_neighbors, **kwargs)
        values = self._values[indices.T].T
        
        ### 0 值计算负指数有问题，这里对 0 重新赋值
        distances[distances == 0] = 1e-7

        # 开始插值
        sum_ld = distances ** -self._power
        sum_inf = sum_ld.sum(axis = 1)
        result = np.sum(sum_ld * values, axis = 1) / sum_inf

        return result

class Nearest(DistanceInterpolationBase):

    '''最邻近插值'''
    def __init__(self, points, values,  crs = None, **kwargs):
        super().__init__(points, values, crs, **kwargs)
        self._ipn = {'name': 'Nearest', 'data': ['data']}

    def _cal_(self, tree, xys, **kwargs):
        '''主算法'''
        _, indices = tree.query(xys, k = 1, **kwargs)
        values = self._values[indices.flatten()]
        return values

################################################################################

class NaturalNeighbor(InterpolationBase):

    '''自然邻域法空间插值'''
    def __init__(self, points, values, crs = None, **kwargs):

        super().__init__(points, values, crs, **kwargs)
        self._init_itype_()
        self._ipn = {'name': 'NaturalNeighbor', 'data': ['data']}

    def _circumcenters_(self, points, simplices):
        '''批量三角形外心 --> 外心数组'''

        a, b, c = points[simplices[:, 0]], points[simplices[:, 1]], points[simplices[:, 2]]
        ax, ay, bx, by, cx, cy = a[:, 0], a[:, 1], b[:, 0], b[:, 1], c[:, 0], c[:, 1]

        d = 2 * (ax * (by - cy) + bx * (cy - ay) + cx * (ay - by))
        a2, b2, c2 = ax * ax + ay * ay, bx * bx + by * by, cx * cx + cy * cy

        with np.errstate(divide = 'ignore', invalid = 'ignore'):
            ux = (a2 * (by - cy) + b2 * (cy - ay) + c2 * (ay - by)) / d
            uy = (a2 * (cx - bx) + b2 * (ax - cx) + c2 * (bx - ax)) / d

        return np.column_stack([ux, uy])

    def _init_itype_(self):
        '''模式 --> 坐标变换'''
        if self._spatial_mode == 'PLANAR': # 平面：原始坐标直接算
            self._pf = lambda xys: xys
        else: # 球面：先投到站点中心的等面积切平面，几何仍在平面上完成
            lon0, lat0 = _sphere_center(self._points)
            self._pf = partial(_laea, lon0 = lon0, lat0 = lat0, r = self._crs.radius)

    @staticmethod
    def _ring_(found, simplices):
        '''邻域三角形的外边界 --> 邻点环（出现两次的边在内部，异或消去；不闭合返回 None）'''

        edges = set()
        for t in found:
            st = simplices[t]
            for k in range(3):
                a, b = int(st[k]), int(st[(k + 1) % 3])
                if (b, a) in edges:
                    edges.discard((b, a))
                else:
                    edges.add((a, b))

        if len(edges) < 3: # 邻点太少，退化
            return None

        ring, v, nxt = [], next(iter(edges))[0], dict(edges)
        for _ in range(len(edges)):
            ring.append(v)
            v = nxt.pop(v, None)
            if v is None: # 边界不闭合，退化
                return None

        return ring

    @staticmethod
    def _nn_ring_table_(neighbors, depth = 4):
        '''三角形邻接环 --> 邻域候选表（外接圆含查询点的三角形落在种子的有限环内）'''

        nt = len(neighbors)
        rows = []
        for t in range(nt):
            cur, front = {t}, {t}
            for _ in range(depth):
                nxt = set()
                for u in front:
                    for nb in neighbors[u]:
                        nb = int(nb)
                        if nb >= 0:
                            nxt.add(nb)
                cur |= nxt
                front = nxt
            rows.append(sorted(cur))

        table = np.full((nt, max(len(r) for r in rows)), -1, np.int32)
        for t, row in enumerate(rows):
            table[t, :len(row)] = row

        return table

    def _init_nn_(self, points):
        '''准备数据 --> Delaunay 三角网（顶点、邻接、外心、外接圆半径平方）'''

        tri = spatial.Delaunay(points)
        simplices, neighbors = tri.simplices, tri.neighbors
        centers = self._circumcenters_(points, simplices)
        radii2 = np.max(((points[simplices] - centers[:, None, :]) ** 2).sum(axis = -1), axis = -1)

        return tri, simplices, neighbors, centers, radii2

    ###########################################################################################
    def _nn_rings_(self, xys, simp, simplices, cx, cy, radii2, table, memo):
        '''按候选表整批判定自然邻域 --> 邻点环与各邻点所在三角形（退化点为 None）'''

        # 1. 候选三角形整批取外接圆，命中情况即邻域的指纹
        cand = table[simp]
        valid = cand >= 0
        idx = np.where(valid, cand, 0)
        d2 = (cx[idx] - xys[:, 0][:, None]) ** 2 + (cy[idx] - xys[:, 1][:, None]) ** 2
        hit = valid & (d2 <= radii2[idx])

        # 2. 邻域只由种子三角形与命中集合决定，同一组合只解一次
        sig = np.column_stack([simp[:, None], np.packbits(hit, axis = 1)])
        uniq, inv = np.unique(sig, axis = 0, return_inverse = True)

        solved = []
        for u in uniq:

            s = int(u[0])
            h = np.unpackbits(u[1:].astype(np.uint8))[:cand.shape[1]].astype(bool)
            key = (s, h.tobytes())

            if key not in memo:

                found = set(table[s][h])
                ring = self._ring_(found, simplices)
                fan = None
                if ring:
                    # 3. 邻点 --> 所在邻域三角形，扇形组成只与邻点环有关
                    vt = {}
                    for t in found:
                        for p in simplices[t]:
                            vt.setdefault(int(p), []).append(t)
                    fan = [tuple(vt.get(p, ())) for p in ring]

                memo[key] = (ring, fan)

            solved.append(memo[key])

        # 4. 组合上补齐槽位，再按组合序号整批展开，省去逐点装配
        m_u = np.fromiter((len(r) if r else 0 for r, _ in solved), np.int32, len(solved))
        m_max = max(int(m_u.max()), 1)
        f_max = max((len(f) for _, fs in solved if fs for f in fs), default = 1)

        ring_u = np.full((len(solved), m_max), -1, np.int32)
        fan_u = np.full((len(solved), m_max, f_max), -1, np.int32)
        num_u = np.zeros((len(solved), m_max), np.int16)
        for j, (ring, fan) in enumerate(solved):
            if not ring:
                continue
            ring_u[j, :len(ring)] = ring
            for p, f in enumerate(fan):
                num_u[j, p] = len(f)
                fan_u[j, p, :len(f)] = f

        return ring_u[inv], fan_u[inv], num_u[inv], m_u[inv]

    def _nn_values_(self, xys, points, centers, ring_arr, fan_arr, num_arr, m_arr):
        '''补槽邻点环 --> 逐点 Sibson 加权（按邻点数分组，退化点为无值）'''

        res = np.full(len(xys), np.nan)

        # 1. 邻点数相同的点放在一起算，组内不必补到最大槽位
        order = np.argsort(m_arr, kind = 'stable')
        ms = m_arr[order]

        for m in np.unique(ms):

            if not m: # 无邻点的点保持无值
                continue

            lo, hi = np.searchsorted(ms, m), np.searchsorted(ms, m + 1)
            j = order[lo:hi]

            fans = fan_arr[j][:, :m]
            f_max = int(fans.max()) + 1

            res[j] = self._nn_group_(xys[j], points, centers,
                                     ring_arr[j][:, :m], fans[:, :, :f_max],
                                     num_arr[j][:, :m], int(m))

        return res

    def _nn_group_(self, xys, points, centers, rings, fans, nums, m):
        '''单一邻点数批量 --> 逐点 Sibson 加权'''

        slot = np.arange(m)[None, :]
        f_max = fans.shape[2]

        # 2. 每条邻点连边对应的外心只算一次
        qx, qy = xys[:, 0][:, None], xys[:, 1][:, None]
        i1 = np.take_along_axis(rings, np.mod(slot + 1, m), axis = 1)
        bx, by = points[rings, 0], points[rings, 1]
        rx, ry = points[i1, 0], points[i1, 1]

        d = 2 * (qx * (by - ry) + bx * (ry - qy) + rx * (qy - by))
        q2, b2, r2 = qx * qx + qy * qy, bx * bx + by * by, rx * rx + ry * ry
        with np.errstate(divide = 'ignore', invalid = 'ignore'):
            ux = (q2 * (by - ry) + b2 * (ry - qy) + r2 * (qy - by)) / d
            uy = (q2 * (rx - bx) + b2 * (qx - rx) + r2 * (bx - qx)) / d

        # 3. 每个邻点被夺走的面积：查询点外心与邻点旧外心围成的扇形
        #    无效的旧外心槽位填查询点外心，与相邻点重合，面积贡献为 0
        prev = np.mod(slot - 1, m)
        ux0 = np.take_along_axis(ux, prev, axis = 1)
        uy0 = np.take_along_axis(uy, prev, axis = 1)
        ok = fans >= 0
        fi = np.where(ok, fans, 0)
        ox = np.where(ok, centers[fi, 0], ux[:, :, None])
        oy = np.where(ok, centers[fi, 1], uy[:, :, None])

        xs = np.concatenate([ux0[:, :, None], ux[:, :, None], ox], axis = -1)
        ys = np.concatenate([uy0[:, :, None], uy[:, :, None], oy], axis = -1)

        num = 2 + nums
        keep = np.arange(2 + f_max)[None, None, :] < num[:, :, None]
        mx = (xs * keep).sum(axis = -1) / num
        my = (ys * keep).sum(axis = -1) / num

        angles = np.arctan2(ys - my[:, :, None], xs - mx[:, :, None])
        idx = np.argsort(angles, axis = -1)
        xs = np.take_along_axis(xs, idx, axis = -1)
        ys = np.take_along_axis(ys, idx, axis = -1)
        areas = 0.5 * np.abs((xs * np.roll(ys, -1, axis = -1)
                              - np.roll(xs, -1, axis = -1) * ys).sum(axis = -1))

        # 4. 面积加权
        area_all = areas.sum(axis = 1)
        sum_all = (areas * self._values[rings]).sum(axis = 1)

        res = np.full(len(xys), np.nan)
        good = area_all > 0 # 面积为 0 或含无值（NaN）时保持无值
        res[good] = sum_all[good] / area_all[good]

        return res

    def _cal_(self, xys, points, tri, simplices, neighbors, centers, radii2):
        '''主算法 --> 逐点 Sibson 加权（凸包外与退化点为无值）'''

        res = np.full(len(xys), np.nan)

        # 凸包外不插值，只对三角网内的点计算
        simp = tri.find_simplex(xys)
        xloc = np.nonzero(simp >= 0)[0]
        if not len(xloc):
            return res

        xys, simp = xys[xloc], simp[xloc]
        cx, cy = centers[:, 0], centers[:, 1]

        # 邻域候选表：自然邻域三角形全部落在种子三角形的有限环内
        table = self._nn_ring_table_(neighbors)

        # 同一邻域会被大量格点重复命中，解出的环与扇形按指纹缓存
        memo = {}

        # 分批计算，控制整批外心与面积数组的内存
        chunk = 10000
        for st in range(0, len(xys), chunk):
            en = min(st + chunk, len(xys))
            ring_arr, fan_arr, num_arr, m_arr = self._nn_rings_(xys[st:en], simp[st:en], simplices,
                                                                cx, cy, radii2, table, memo)
            res[xloc[st:en]] = self._nn_values_(xys[st:en], points, centers,
                                                ring_arr, fan_arr, num_arr, m_arr)

        return res
    
    def _fit_(self):

        points = self._pf(self._points)
        tri, simplices, neighbors, centers, radii2 = self._init_nn_(points)
        tree = KDTree(points)
        tol = 1e-9 * np.max(np.ptp(points, axis = 0)) # 与站点重合（外心退化）

        def cal_xys(xys):
            xys_p = self._pf(xys)
            res = self._cal_(xys_p, points, tri, simplices, neighbors, centers, radii2)
            dist, near = tree.query(xys_p, k = 1)
            same = dist <= tol
            if same.any(): # 查询点即站点，直接取站点值
                res[same] = self._values[near[same]]
            return res.astype(np.float32)
        
        self._fit_fun = cal_xys

        return self._fit_fun

####
class ScipyInterpolationBase(InterpolationBase):

    '''基于 SciPy 的插值基础类'''
    def __init__(self, points, values,  crs = None, **kwargs):
        super().__init__(points, values, crs, **kwargs)
        self._init_itype_()

    def _init_itype_(self):
        if self._spatial_mode == 'PLANAR': # 平面
            self._point_func = lambda points:points
        else: # 球面
            r = self._crs.radius
            self._point_func = partial(geo_to_cartesian, r = r)

class Trend(ScipyInterpolationBase):

    '''趋势面法'''
    def __init__(self, points, values,  crs = None, order = 2, **kwargs):
        super().__init__(points, values, crs, **kwargs)
        self._order = order
        self._ipn = {'name': 'Trend', 'data': ['data']}

    def _build_fun_(self):
        n_vars = 2 if self._spatial_mode == 'PLANAR' else 3
        cont_s, equation = create_polynomial(self._order, n_vars)
        func = eval(f'lambda x, {", ".join(cont_s)}: {equation}')
        return func

    def _fit_(self):
        '''主迭代运算...'''
        func = self._build_fun_()
        points = self._point_func(self._points)
        ocf = optimize.curve_fit(func, points.T, self._values, **self._kwargs)
        popt = ocf[0]
        self._addl_data = {'curve_fit': ocf}

        def cal_xys(xys):
            xys = self._point_func(xys)
            res = func(xys.T, *popt)
            return res

        self._fit_fun = cal_xys
        return self._fit_fun
    
class BSpline(ScipyInterpolationBase):

    '''B样条插值'''
    def __init__(self, points, values,  crs = None, weights = 0.1, **kwargs):
        super().__init__(points, values, crs, **kwargs)
        self._weights = weights
        self._ipn = {'name': 'BSpline', 'data': ['data']}
        self._init_def_par_()

    def _init_itype_(self):
        '''模式 --> 坐标变换：双变量样条只在二维上做，球面先投到站点中心的等面积切平面'''
        if self._spatial_mode == 'PLANAR':
            self._pf = lambda xys: xys
        else:
            lon0, lat0 = _sphere_center(self._points)
            self._pf = partial(_laea, lon0 = lon0, lat0 = lat0, r = self._crs.radius)

    def _init_def_par_(self):
        '''初始化参数'''

        weight = to_numeric_array(self._weights).flatten()

        if (np.isfinite(weight).all() and (weight > 0).all()) is False:
            raise error.SpmisError("Weight must be a positive real number!")

        w = np.pad(weight, (0, np.max([0, len(self._values) - weight.size])), mode = 'edge')
        self._kwargs['w'] = w

        k = 2 if (9 <= w.size < 16) else 1 if w.size < 9 else 3
        if 'kx' not in self._kwargs:
            self._kwargs['kx'] = k
        if 'ky' not in self._kwargs:
            self._kwargs['ky'] = k      

    def _fit_(self):
        '''主迭代运算...'''

        points = self._pf(self._points).T
        tck = interpolate.bisplrep(*points, self._values, **self._kwargs)

        kx = self._kwargs['kx']
        ky = self._kwargs['ky']
        coef = tck[2].reshape(tck[0].size - kx - 1, tck[1].size - ky - 1)
        spl = interpolate.NdBSpline((tck[0], tck[1]), coef, (kx, ky))

        def cal_xys(xys):
            return spl(self._pf(xys))

        self._fit_fun = cal_xys
        return self._fit_fun
    
class RadialBasisFunction(ScipyInterpolationBase):

    '''径向基函数'''
    def __init__(self, points, values, crs = None, kernel = 'thin_plate_spline',
                 n_neighbors = 12, **kwargs):
        kwargs['kernel'] = kernel
        kwargs['neighbors'] = _take_n_neighbors(n_neighbors, kwargs)
        super().__init__(points, values, crs, **kwargs)
        self._ipn = {'name': 'RBF', 'data': ['data']}

    def _fit_(self):
        '''主迭代运算...'''
        points = self._point_func(self._points)
        rbf_int = interpolate.RBFInterpolator(points, self._values, **self._kwargs)

        def cal_xys(xys):
            xys = self._point_func(xys)
            res = rbf_int(xys)
            return res
        
        self._fit_fun = cal_xys
        return self._fit_fun
    
#     def nearest(self, **kwargs):
#         '''最邻近插值，同 Nearest 效果一样'''
#         points, xys = self._init_data_()

#         n_int = interpolate.NearestNDInterpolator(points, self._values, **kwargs)
#         n_results = n_int(*xys.T)
#         n_results = n_results.reshape(self._ylat, self._xlon)

#         return self._build_nt_('Nearest', [n_results])

    # def piecewise_linear(self, **kwargs):
    #     '''分段线性插值'''
    #     pl_int = interpolate.LinearNDInterpolator(self._points, self._values, **kwargs)
    #     pl_results = pl_int(self._lon_grid, self._lat_grid)

    #     return self._build_nt_('PiecewiseLinear', [pl_results])

    # def clough_tocher(self, **kwargs):
    #     '''clough tocher插值'''
    #     ct_int = interpolate.CloughTocher2DInterpolator(self._points, self._values, **kwargs)
    #     ct_results = ct_int(self._lon_grid, self._lat_grid)

    #     return self._build_nt_('CloughTocher', [ct_results])

class Anusplin(InterpolationBase):

    '''ANUSPLIN 薄板样条插值'''

    def __init__(self, points, values, crs = None, cov_in = None, cov_out_ds = None,
                 order = 2, n_knots = None, rho = None, rho0 = None,
                 coord_scale = 'auto', x_transform = None, z_transform = None,
                 se = False, **kwargs):
        
        super().__init__(points, values, crs, **kwargs)
        self._order = self._init_order_(order)
        self._se = self._init_se_(se)
        self._x_transform = x_transform
        self._z_fwd, self._z_inv = make_z_transform_and_restore_funs(z_transform)
        self._init_itype_(coord_scale)
        self._n_knots = self._init_n_knots_(n_knots)
        self._rho = self._init_rho_(rho)
        self._rho0 = self._init_rho0_(rho0)
        self._cov_in, self._cov_out_ds = self._init_cov_(cov_in, cov_out_ds)

        self._ipn = {'name': 'Anusplin', 'data': ['data', 'sigma']}

    def _init_order_(self, order):
        '''阶数校验，薄板样条至少 2 阶，与 TPSFit 保持一致'''
        if order < 2:
            raise error.SpmisError('order must be at least 2')
        return order

    def _init_se_(self, se):
        '''标准误开关：False 不计算，True/'observed'/'fitted' 计算'''
        if se is False or se is True:
            return se
        if se in ('observed', 'fitted'):
            return se
        raise error.SpmisError("se must be False, True, 'observed' or 'fitted'")

    def _init_itype_(self, coord_scale):
        '''一次给出坐标管道、核、零空间、尺度与量纲换算。

        平面：原坐标 + 欧氏径向基 + 多项式零空间，核量纲 L^(2m-2)；
        球面：单位球坐标 + 球面薄板样条核 + 常数零空间，核尺度无关。
        '''
        m = self._order

        if self._spatial_mode == 'PLANAR':
            coord_func = lambda points:points
            kernel = exps = None
            rho_pow = 2 * m - 2
            if coord_scale is None:
                raise error.SpmisError("coord_scale must be 'auto' or a positive number")
            if isinstance(coord_scale, str):
                if coord_scale != 'auto':
                    raise error.SpmisError(
                        "coord_scale must be 'auto' or a positive number")
                scale = np.max(self._points.std(axis = 0, ddof = 1))
            else:
                scale = coord_scale
            if not np.isfinite(scale) or scale <= 0:
                raise error.SpmisError('coord_scale must be positive and finite')
            rho0_base = env.Interp.get('anusplin.rho0_2d', 1.0)
        else:
            coord_func = partial(geo_to_cartesian, r = 1.0)
            kernel = partial(spherical_kernel_matrix,
                             lmax = env.Interp.get('anusplin.lmax', 400))
            exps = [(0, 0, 0)]
            rho_pow = 0
            scale = 1.0
            rho0_base = env.Interp.get('anusplin.rho0_3d', 1.0e-3)

        # 坐标变换函数只在初始化建一次。
        xf = make_x_transform_fun(self._x_transform)
        self._scale = scale
        self._rho_pow = rho_pow
        self._unit = scale ** rho_pow
        self._rho0_base = rho0_base
        self._kernel, self._exps = kernel, exps
        self._point_func = lambda points:xf(coord_func(points)) / scale

    def _init_n_knots_(self, n_knots):
        '''节点数：默认读环境值 150'''
        if n_knots is None:
            n_knots = env.Interp.get('anusplin.n_knots', 150)
            n = self._points.shape[0]
            n_knots = n if n < n_knots else n_knots
        return n_knots

    def _init_rho_(self, rho):
        '''平滑参数：None 交给 GCV 求解，给值时必须为正'''
        if rho is not None and rho <= 0:
            raise error.SpmisError('rho must be positive')
        return rho

    def _init_rho0_(self, rho0):
        '''GCV 起点：默认读空间基准值，再按坐标尺度换算回原单位'''
        if rho0 is None:
            rho0 = self._rho0_base * self._unit
        if rho0 <= 0:
            raise error.SpmisError('rho0 must be positive')
        return rho0

    def _init_cov_(self, cov_in, cov_out_ds):
        '''初始化协变量：输入点协变量转为列并校验，输出点栅格按波段展开且列数对齐'''
        if cov_in is None:
            if cov_out_ds is not None:
                raise error.SpmisError('cov_out_ds needs cov_in')
            return None, None

        if cov_out_ds is None:
            raise error.SpmisError('cov_in needs cov_out_ds')

        cov_in = to_numeric_array(cov_in)
        if cov_in.ndim == 1:
            cov_in = cov_in[:, None]
        if cov_in.shape[0] != len(self._values):
            raise error.SpmisError('cov_in must have one row per point and value')
        if not np.isfinite(cov_in).all():
            raise error.SpmisError('cov_in must be finite')

        from ..geo.dataset import VirtualRasterDataset, Dataset
        if isinstance(cov_out_ds, Dataset):
            datasets = cov_out_ds
        else:
            datasets = VirtualRasterDataset(cov_out_ds)
        
        if datasets.shape[0] != cov_in.shape[1]:
            raise error.SpmisError('cov_out_ds band count must equal covariate count')

        return cov_in, datasets

    def _predict_cov_(self, points):
        '''按 cov_out_ds 为预测点采样协变量，未配置时返回 None'''
        if self._cov_out_ds is None:
            return None
        cov_new = self._cov_out_ds.extract_values(points, self._crs)
        return cov_new 

    def _fit_(self):

        points = self._point_func(self._points)
        cov = self._cov_in
        rho = None if self._rho is None else self._rho / self._unit
        z = self._z_fwd(self._values)

        if self._n_knots == len(points):
            knots = points
            knot_cov = cov
        else:
            ids = select_knots(points, self._n_knots)
            knots = points[ids]
            knot_cov = None if cov is None else cov[ids]

        if rho is None:
            fit = gcv_optimize(points, z, knots, self._order,
                               self._rho0 / self._unit, cov = cov, knot_cov = knot_cov,
                               kernel = self._kernel, exps = self._exps)
        else:
            fit = TPSFit(self._order, kernel = self._kernel, exps = self._exps).fit(
                points, z, knots = knots, rho = rho, cov = cov, knot_cov = knot_cov)

        if not np.isfinite(fit._rho):
            raise error.SpmisError('GCV failed to give a finite rho, '
                                   'check coord_scale or give rho explicitly')

        if self._cov_out_ds:
            dtype = self._cov_out_ds.dtype
            nodata = self._cov_out_ds.nodata
            x_nodata = dtype.default if nodata is None else nodata # 无数据填充值
        else:
            x_nodata = None

        self._addl_data = {'rho': fit._rho * self._unit, 'edf': fit.trace, 'n_knots': fit.q,
                           'n_cov': 0 if cov is None else cov.shape[1], 'nodata': x_nodata}

        def cal_xys(xys):

            cov_new = self._predict_cov_(xys)

            ## 核矩阵是 点数 × 节点数，按 MaxPT 的矩阵元素量切块，
            ## 避免整幅一次建阵（765 × 632 格点、105 节点时约 1.5 GB）
            n = xys.shape[0]
            step = max(1, int(env.MaxPT // fit.q))
            values = np.empty(n)
            sigmas = None if self._se is False else np.empty(n)
            for st in range(0, n, step):
                en = min(st + step, n)
                cov_part = None if cov_new is None else cov_new[st:en]
                values[st:en], sigma_part = fit.predict(
                    self._point_func(xys[st:en]), cov = cov_part, se = self._se)
                if sigmas is not None:
                    sigmas[st:en] = sigma_part

            res = self._z_inv(values, sigmas)

            ## 处理 nodata 位置
            if x_nodata is not None:
                if np.isfinite(x_nodata):
                    xloc = (cov_new == x_nodata).any(axis = 1)
                    if xloc.any():
                        res[0][xloc] = x_nodata
                        if res[1] is not None:
                            res[1][xloc] = x_nodata

            return res

        self._fit_fun = cal_xys
        return self._fit_fun

###################### 克里金插值
class KrigingBase(InterpolationBase):

    def __init__(self, points, values, crs = None, variogram_model = 'Linear',
                 variogram_parameters = None, n_neighbors = 12,
                 var_max_points = None, **kwargs):

        n_neighbors = _take_n_neighbors(n_neighbors, kwargs)
        super().__init__(points, values, crs, **kwargs)
        self._ipn = {'name': 'Kriging', 'data': ['data']} # 具名元组名称和标准输出
        self._eps = env.Interp.get('krige.eps', 1.0e-10)
        self._n_neighbors = n_neighbors
        self._init_itype_()
        self._var_max_points = self._init_var_max_points_(var_max_points)
        self._init_var_infos_(variogram_model, variogram_parameters)

    def _init_var_max_points_(self, var_max_points):
        '''实验变差函数参与拟合的样本点数上限，None 表示用全部样本。'''
        if var_max_points is not None and var_max_points < 2:
            raise error.ParameterError(f'var_max_points 不能小于 2：{var_max_points}')

        return var_max_points

    def _init_itype_(self):
        points = self._points
        planar = self._spatial_mode == 'PLANAR'

        if planar:
            center = (points.min(axis = 0) + points.max(axis = 0)) * 0.5
            scaling = env.Interp.get('krige.anisotropy_scaling', 1.0)
            angle = env.Interp.get('krige.anisotropy_angle', 0.0)
            point_func = lambda new_points:new_points
        else:
            center = np.array([0,0])
            scaling = 1.0
            angle = 0.0
            point_func = partial(geo_to_cartesian, r = self._crs.radius)

        # 各向异性为默认值时工作坐标即投影结果。
        if scaling == 1.0 and angle % 360.0 == 0.0:
            work_func = point_func
        else:
            def work_func(new_points):
                return point_func(core.adjust_anisotropy(new_points, center, scaling, angle))

        self._point_func = point_func
        self._work_func = work_func
        self._fit_func = work_func if planar else (lambda new_points:new_points)

        # 训练点的工作坐标，变差拟合与建树共用。
        self._adj_points = work_func(points)

    def _init_var_infos_(self, variogram_model, variogram_parameters):
        '''变差函数模型与参数，未配置参数时由实验变差函数拟合。'''
        var_pars = core.init_variogram_parameters(variogram_model, variogram_parameters)
        self._var_model, self._var_fun, self._var_par_list = var_pars

        if self._var_par_list is None:
            self._var_par_list = self._auto_var_model_()

    def _auto_var_model_(self):
        '''初始化参数'''
        n_lags = env.Interp.get('krige.n_lags', 6)
        weight = env.Interp.get('krige.var_weight', False)

        # 工作坐标在两种空间下都是欧氏度量，可直接求点对距离。
        fit_points = self._adj_points
        fit_values = self._values

        # 样本过多时固定种子抽样。
        var_max_points = self._var_max_points
        if var_max_points is not None and len(fit_points) > var_max_points:
            sub = np.random.default_rng(env.Interp.get('krige.var_seed', 0)).choice(
                len(fit_points), var_max_points, replace = False)
            fit_points, fit_values = fit_points[sub], fit_values[sub]

        d = spatial.distance.pdist(fit_points)
        lags, semi = core.init_variogram_model(d, fit_values, n_lags)
        
        # Range 上界取设定倍数的最远 lag，避免真实变程被截断。
        range_upper = env.Interp.get('krige.range_upper', 2.0) * np.max(lags)

        # 为求解自动参数准备
        if self._var_model == "Linear":
            x0 = [np.ptp(semi) / np.ptp(lags), np.min(semi)]
            bou = ([0.0, 0.0], [np.inf, np.max(semi)])
        elif self._var_model == "Power":
            x0 = [np.ptp(semi) / np.ptp(lags), 1.1, np.min(semi)]
            bou = ([0.0, 0.001, 0.0], [np.inf, 1.999, np.max(semi)])
        else:
            x0 = [np.ptp(semi), 0.25 * np.max(lags),  np.min(semi)]
            bou = ([0.0, 0.0, 0.0], [10.0 * np.max(semi), range_upper, np.max(semi)])
        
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

    
    def _init_gamma_source_(self):
        """初始化 γ 子块数据源，供 Ordinary/Universal 共用。

        n 小时预构造全局 -Γ 矩阵并置对角线为 0；n 大时只保留坐标，
        由 _get_gamma_ 从邻居坐标局部重算。
        """
        adj_points = self._adj_points
        if len(adj_points) <= env.Interp.get('krige.gamma_global_n', 2000):
            d = spatial.distance.cdist(adj_points, adj_points)
            self._gamma_global = -self._var_fun(d, *self._var_par_list)
            np.fill_diagonal(self._gamma_global, 0.0)
            self._gamma_points = None
        else:
            self._gamma_global = None
            self._gamma_points = adj_points

    def _get_gamma_(self, ids):
        """取 ids 指定邻居间的 γ 子块，形状 (c, k, k)、对角线为 0。"""
        if self._gamma_global is not None:
            return self._gamma_global[ids[:, :, None], ids[:, None, :]]

        nb = self._gamma_points[ids]                      # (c, k, d)
        sq = np.einsum("cid,cid->ci", nb, nb)             # (c, k)
        d2 = sq[:, :, None] + sq[:, None, :] - 2.0 * np.matmul(nb, nb.transpose(0, 2, 1))
        np.maximum(d2, 0.0, out = d2)                     # 数值误差可能使对角线略负
        gamma = -self._var_fun(np.sqrt(d2), *self._var_par_list)
        diag = np.arange(gamma.shape[1])
        gamma[:, diag, diag] = 0.0
        return gamma

class UniversalKriging(KrigingBase):
    """通用克里金求解（一阶漂移 + 局部搜索）"""
    def __init__(self, points, values, crs = None, variogram_model = 'Linear',
                 variogram_parameters = None, n_neighbors = 12,
                 var_max_points = None, **kwargs):
        super().__init__(points, values, crs, variogram_model, variogram_parameters,
                         n_neighbors, var_max_points, **kwargs)
        self._ipn = {'name': 'UniversalKriging', 'data': ['data', 'sigma_sq']}  # 具名元组名称和标准输出

    def _fit_(self):
        '''主迭代运算...'''
        adj_points = self._adj_points
        self._init_gamma_source_()
        tree = KDTree(adj_points)

        # 一阶漂移 f = [1, x, y]，坐标按空间口径取。
        # 中心化并按极差归一化。
        # 平面时漂移坐标即工作坐标。
        drift_src = adj_points if self._fit_func is self._work_func else self._fit_func(self._points)
        d_center = drift_src.mean(axis = 0)
        d_scale = np.max(drift_src, axis = 0) - np.min(drift_src, axis = 0)
        d_scale[d_scale <= self._eps] = 1.0
        drift_train = np.concatenate(
            [np.ones((len(drift_src), 1)), (drift_src - d_center) / d_scale], axis = 1)
        p = drift_train.shape[1]

        # 局部 k 近邻求解。
        k = self._n_neighbors

        def cal_xys(xys):
            adj_xys = self._work_func(xys)
            # 平面时漂移坐标即工作坐标。
            pred_src = adj_xys if self._fit_func is self._work_func else self._fit_func(xys)
            drift_pred = np.concatenate(
                [np.ones((len(xys), 1)), (pred_src - d_center) / d_scale], axis = 1)
            res = self._cal_(adj_xys, drift_train, drift_pred, tree, k)
            return res
  
        self._fit_fun = cal_xys
        return self._fit_fun

    def _gen_sys_(self, ids, fts):
        """组装 UK 方程左侧 [[-Γ, F], [Fᵀ, 0]]，形状 (c, k+p, k+p)。"""
        c, k, p = fts.shape
        a = np.zeros((c, k + p, k + p))
        a[:, :k, :k] = self._get_gamma_(ids)
        a[:, :k, k:] = fts
        a[:, k:, :k] = fts.transpose(0, 2, 1)
        return a

    def _cal_(self, xys, drift_train, drift_pred, tree, k):
        m = len(xys)
        p = drift_train.shape[1]
        res = np.zeros((2, m))

        # UK 方程组：[[-Γ, F], [Fᵀ, 0]] · [λ, μ] = [-γ₀, f₀]
        # 预测 = λᵀz，方差 = -[λ, μ]ᵀ[-γ₀, f₀]
        n = len(drift_train)

        # 邻域覆盖全部样本时左侧与查询点无关，只分解一次，逐批回代。
        if k >= n:
            k = n
            lu = linalg.lu_factor(self._gen_sys_(np.arange(k)[None], drift_train[None])[0],
                                  check_finite = False)
            # 单批距离矩阵约 krige.chunk_mb 指定大小。
            chunk = max(1, min(m, (env.Interp.get('krige.chunk_mb', 16) * 1024 * 1024) // ((k + p) * 8)))
            for s in range(0, m, chunk):
                e = min(s + chunk, m)
                distance = spatial.distance.cdist(xys[s:e], self._adj_points)
                b_gamma = -self._var_fun(distance, *self._var_par_list)
                b_gamma[distance <= self._eps] = 0.0

                b = np.concatenate([b_gamma, drift_pred[s:e]], axis = 1)
                w = linalg.lu_solve(lu, b.T, check_finite = False).T    # (c, k+p)

                res[0, s:e] = np.einsum("ij,j->i", w[:, :k], self._values)
                res[1, s:e] = -np.einsum("ij,ij->i", w, b)

            return res[0], res[1]

        distances, indices = tree.query(xys, k = k)
        vals = self._values[indices]

        b_gamma = -self._var_fun(distances, *self._var_par_list)
        b_gamma[np.abs(distances) <= self._eps] = 0.0

        ft = drift_train[indices]  # (m, k, p)
        fp = drift_pred            # (m, p)

        # 分块批量 solve，单批张量约 krige.chunk_mb 指定大小。
        chunk = max(1, min(m, (env.Interp.get('krige.chunk_mb', 16) * 1024 * 1024) // ((k + p) ** 2 * 8)))
        for s in range(0, m, chunk):
            e = min(s + chunk, m)

            A = self._gen_sys_(indices[s:e], ft[s:e])
            b = np.concatenate([b_gamma[s:e], fp[s:e]], axis = 1)
            w = np.linalg.solve(A, b[..., None])[..., 0]    # (c, k+p)，numpy 2.x 需显式 K 维

            res[0, s:e] = np.einsum("ij,ij->i", w[:, :k], vals[s:e])
            res[1, s:e] = -np.einsum("ij,ij->i", w, b)

        return res[0], res[1]
    
class OrdinaryKriging(KrigingBase):
    """普通克里金求解"""
    def __init__(self, points, values, crs = None, variogram_model = 'Linear',
                 variogram_parameters = None, n_neighbors = 12,
                 var_max_points = None, **kwargs):
        super().__init__(points, values, crs, variogram_model, variogram_parameters,
                         n_neighbors, var_max_points, **kwargs)
        self._ipn = {'name': 'OrdinaryKriging', 'data': ['data', 'sigma_sq']} # 具名元组名称和标准输出

    def _fit_(self):
        '''主迭代运算...'''

        adj_points = self._adj_points
        self._init_gamma_source_()
        tree = KDTree(adj_points)

        def cal_xys(xys):

            xys = self._work_func(xys)
            res = self._cal_(xys, tree)
            return res
        
        self._fit_fun = cal_xys
        return self._fit_fun

    def _cal_(self, xys, tree):

        k = self._n_neighbors
        distances, indices = tree.query(xys, k = k)

        b = -self._var_fun(distances, *self._var_par_list)
        b[np.abs(distances) <= self._eps] = 0.0
        b = np.pad(b, ((0,0),(0,1)), constant_values = 1)

        m = len(distances)
        res = np.zeros([2, m])
        # 单批张量约 krige.chunk_mb 指定大小。
        chunk = max(1, min(m, (env.Interp.get('krige.chunk_mb', 16) * 1024 * 1024) // ((k + 1) ** 2 * 8)))

        for s in range(0, m, chunk):
            e = min(s + chunk, m)
            bs = b[s:e]
            ids = indices[s:e]

            a0 = np.ones((e - s, k + 1, k + 1))
            a0[:, :k, :k] = self._get_gamma_(ids)
            a0[:, k, k] = 0.0

            x = np.linalg.solve(a0, bs[..., None])[..., 0] 
            vals = self._values[ids]
            res[0, s:e] = np.einsum("ij,ij->i", x[:, :k], vals)
            res[1, s:e] = -np.einsum("ij,ij->i", x, bs)

        return res[0], res[1]
    
def rbf(points, values, bounds = None, resolution = None,  crs = None,
        kernel = 'thin_plate_spline', n_neighbors = 12, **kwargs):
    '''
    Use Radial Basis Function method to interpolate points into a 2D array.

    Parameters
    ----------
    points: list, tuple or array.
        Interpolate point X (longitude), Y (latitude) coordinates. There must be at least
        4 coordinate points.

    values: array.
        The data value corresponding to the coordinate point, which is the same as the number 
        of points.

    **Optional
    ----------
    bounds = tuple. Default None.
        The four boundaries of the interpolation result are the minimum longitude (left), 
        the minimum latitude (bottom), the maximum longitude (right), and the maximum 
        latitude (top). The default (None) is to extract the range from the input coordinate points.

    resolution = float. Default None.
        The resolution of the interpolation result. The default (None) is 1/10 of the minimum 
        bounds X and Y difference.

    crs = str, int or CoordinateReferenceSystem. Default None.
        Coordinate system. Can be EPSG, WKT, Proj4, and other types of coordinate
        characters or CoordinateReferenceSystem.

    kernel = str. Default 'thin_plate_spline'.
        Type of RBF. This should be one of:

            'linear'               : -r.
            'thin_plate_spline'    : r**2 * log(r).
            'cubic'                : r**3.
            'quintic'              : -r**5.
            'multiquadric'         : -sqrt(1 + r**2).
            'inverse_multiquadric' : 1/sqrt(1 + r**2).
            'inverse_quadratic'    : 1/(1 + r**2).
            'gaussian'             : exp(-r**2).

    n_neighbors = int. Default 12.
        The value of the interpolant at each evaluation point
        will be computed using only this many nearest data points.

    **kwargs:
        Additional keyword arguments, passed unchanged to
        scipy.interpolate.RBFInterpolator (e.g., degree, smoothing,
        neighbors, epsilon).

    Returns
    ----------
    Type: namedtuple. 
        Contains data (data) and affine transformation (geo_transform).

    References
    ----------
    [1] Fasshauer, G., 2007. Meshfree Approximation Methods with Matlab. World Scientific Publishing Co.

    [2] http://amadeus.math.iit.edu/~fass/603_ch3.pdf

    [3] Wahba, G., 1990. Spline Models for Observational Data. SIAM.

    [4] http://pages.stat.wisc.edu/~wahba/stat860public/lect/lect8/lect8.pdf

    '''

    rbf_ip = RadialBasisFunction(points, values, crs, kernel, n_neighbors, **kwargs)
    res = rbf_ip.predict_region(bounds, resolution)
    return res

def nearest(points, values, bounds = None, resolution = None,  crs = None, **kwargs):
    '''
    Use Nearest-neighbor method to interpolate points into a 2D array.

    Parameters
    ----------
    points: list, tuple or array.
        Interpolate point X (longitude), Y (latitude) coordinates. There must be at least
        4 coordinate points.

    values: array.
        The data value corresponding to the coordinate point, which is the same as the number 
        of points.

    **Optional
    ----------
    bounds = tuple. Default None.
        The four boundaries of the interpolation result are the minimum longitude (left), 
        the minimum latitude (bottom), the maximum longitude (right), and the maximum 
        latitude (top). The default (None) is to extract the range from the input coordinate points.

    resolution = float. Default None.
        The resolution of the interpolation result. The default (None) is 1/10 of the minimum 
        bounds X and Y difference.

    crs = str, int or CoordinateReferenceSystem. Default None.
        Coordinate system. Can be EPSG, WKT, Proj4, and other types of coordinate
        characters or CoordinateReferenceSystem.

    **kwargs:
        Additional keyword arguments, passed unchanged to
        scipy.spatial.cKDTree.query (e.g., workers, distance_upper_bound,
        eps, p).

    Returns
    ----------
    Type: namedtuple. 
        Contains data (data) and affine transformation (geo_transform).

    '''

    nip = Nearest(points, values, crs, **kwargs)
    res = nip.predict_region(bounds, resolution)
    return res

def idw(points, values, bounds = None, resolution = None, crs = None,
        n_neighbors = 12, power = 2, **kwargs):
    '''
    Use IDW method to interpolate points into a 2D array.

    Parameters
    ----------
    points: list, tuple or array.
        Interpolate point X (longitude), Y (latitude) coordinates. There must be at least
        4 coordinate points.

    values: array.
        The data value corresponding to the coordinate point, which is the same as the number 
        of points.

    **Optional
    ----------
    bounds = tuple. Default None.
        The four boundaries of the interpolation result are the minimum longitude (left), 
        the minimum latitude (bottom), the maximum longitude (right), and the maximum 
        latitude (top). The default (None) is to extract the range from the input coordinate points.

    resolution = float. Default None.
        The resolution of the interpolation result. The default (None) is 1/10 of the minimum 
        bounds X and Y difference.

    crs = str, int or CoordinateReferenceSystem. Default None.
        Coordinate system. Can be EPSG, WKT, Proj4, and other types of coordinate
        characters or CoordinateReferenceSystem.

    n_neighbors = int. Default 12.
        Specifies the number of nearest input sample points to use to perform interpolation.

    power = int or float. Default 2.
        The power of the inverse distance weighting.

    **kwargs:
        Additional keyword arguments, passed unchanged to
        scipy.spatial.cKDTree.query (e.g., workers, distance_upper_bound,
        eps, p).

    Returns
    ----------
    Type: namedtuple. 
        Contains data (data) and affine transformation (geo_transform).

    References
    ----------
    [1] Philip, G. M., and D. F. Watson. A Precise Method for Determining Contoured Surfaces. Australian 
    Petroleum Exploration Association Journal 22: 205-212. 1982.

    [2] Watson, D. F., and G. M. Philip. A Refinement of Inverse Distance Weighted 
    Interpolation. Geoprocessing 2:315-327. 1985.

    '''
    idw = InverseDistanceWeighting(points, values, crs, n_neighbors, power, **kwargs)
    res = idw.predict_region(bounds, resolution)
    return res

def natural_neighbor(points, values, bounds = None, resolution = None,  crs = None):
    '''
    Use Natural Neighbor method to interpolate points into a 2D array.

    Parameters
    ----------
    points: list, tuple or array.
        Interpolate point X (longitude), Y (latitude) coordinates. There must be at least
        4 coordinate points. 

    values: array.
        The data value corresponding to the coordinate point, which is the same as the number 
        of points.

    **Optional
    ----------
    bounds = tuple. Default None.
        The four boundaries of the interpolation result are the minimum longitude (left), 
        the minimum latitude (bottom), the maximum longitude (right), and the maximum 
        latitude (top). The default (None) is to extract the range from the input coordinate points.

    resolution = float. Default None.
        The resolution of the interpolation result. The default (None) is 1/10 of the minimum 
        bounds X and Y difference.

    crs = str, int or CoordinateReferenceSystem. Default None.
        Coordinate system. Can be EPSG, WKT, Proj4, and other types of coordinate
        characters or CoordinateReferenceSystem.

    Returns
    ----------
    Type: namedtuple. 
        Contains data (data) and affine transformation (geo_transform).

    References
    ----------
    [1] Sibson, R. (1981). A brief description of natural neighbor interpolation (Chapter 2). In 
    V. Barnett (ed.). Interpolating Multivariate Data. Chichester: John Wiley. pp. 21-36.
    
    [2] V.V. Belikov; V.D. Ivanov; V.K. Kontorovich; S.A. Korytnik; A.Y. Semenov (1997). The 
    non-Sibsonian interpolation: A new method of interpolation of the values of a 
    function on an arbitrary set of points. Computational mathematics and mathematical physics. 37 (1): 9-15.
    
    [3] N.H. Christ; R. Friedberg, R.; T.D. Lee (1982). weights of links and plaquettes 
    in a random lattice. Nuclear Physics B. 210 (3): 337-346.

    '''
    nn = NaturalNeighbor(points, values, crs)
    res = nn.predict_region(bounds, resolution)
    return res

def trend(points, values, bounds = None, resolution = None, order = 2,  crs = None, **kwargs):
    '''
    Use Trend method (Global Polynomial Interpolation) to interpolate points into a 2D array.

    Parameters
    ----------
    points: list, tuple or array.
        Interpolate point X (longitude), Y (latitude) coordinates. There must be at least
        4 coordinate points.

    values: array.
        The data value corresponding to the coordinate point, which is the same as the number 
        of points.

    **Optional
    ----------
    bounds = tuple. Default None.
        The four boundaries of the interpolation result are the minimum longitude (left), 
        the minimum latitude (bottom), the maximum longitude (right), and the maximum 
        latitude (top). The default (None) is to extract the range from the input coordinate points.

    resolution = float. Default None.
        The resolution of the interpolation result. The default (None) is 1/10 of the minimum 
        bounds X and Y difference.
        
    order = int. Default 2.
        Polynomial order.

    crs = str, int or CoordinateReferenceSystem. Default None.
        Coordinate system. Can be EPSG, WKT, Proj4, and other types of coordinate
        characters or CoordinateReferenceSystem.

    **kwargs:
        Additional keyword arguments, passed unchanged to
        scipy.optimize.curve_fit (e.g., p0, maxfev, method).

    Returns
    ----------
    Type: namedtuple. 
        Contains data (data), affine transformation (geo_transform) and the estimated 
        covariance (PCOV) of the polynomial coefficients.

    References
    ----------
    [1] K. Vugrin et al. Confidence region estimation techniques for nonlinear
    regression in groundwater flow: Three case studies. Water Resources
    Research, Vol. 43, W03423, doi:10.1029/2005WR004804.

    '''
    tr = Trend(points, values, crs, order, **kwargs)
    res = tr.predict_region(bounds, resolution)
    return res

def b_spline(points, values, bounds = None, resolution = None, crs = None,
             weights = 0.1, **kwargs):
    '''
    Use B-Spline method to interpolate points into a 2D array.

    Parameters
    ----------
    points: list, tuple or array.
        Interpolate point X (longitude), Y (latitude) coordinates. There must be at least
        4 coordinate points.

    values: array.
        The data value corresponding to the coordinate point, which is the same as the number 
        of points.

    **Optional
    ----------
    bounds = tuple. Default None.
        The four boundaries of the interpolation result are the minimum longitude (left), 
        the minimum latitude (bottom), the maximum longitude (right), and the maximum 
        latitude (top). The default (None) is to extract the range from the input coordinate points.

    resolution = float. Default None.
        The resolution of the interpolation result. The default (None) is 1/10 of the minimum 
        bounds X and Y difference.

    crs = str, int or CoordinateReferenceSystem. Default None.
        Coordinate system. Can be EPSG, WKT, Proj4, and other types of coordinate
        characters or CoordinateReferenceSystem. In spherical mode the points are
        projected onto a local equal-area tangent plane centered on the input
        points before the spline is fitted, the same geometry as Natural Neighbor.

    weights = float or list. Default 0.1.
        Rank-1 array of weights, one per data point.

    **kwargs:
        Additional keyword arguments, passed unchanged to
        scipy.interpolate.bisplrep (e.g., s, kx, ky, nxest, nyest). The
        weights and the spline degrees ('w', 'kx', 'ky') are filled by the
        method itself when they are not given here.

    Returns
    ----------
    Type: namedtuple.
        Contains data (data) and affine transformation (geo_transform).

    References
    ----------
    [1] Dierckx P. An algorithm for surface fitting with spline functions Ima J. Numer. Anal. 1 (1981) 267-283.

    [2] Dierckx P. An algorithm for surface fitting with spline functions report tw50, Dept. Computer Science,K.U.Leuven, 1980.

    [3] Dierckx P. Curve and surface fitting with splines, Monographs on Numerical Analysis, Oxford University Press, 1993.

    '''
    bs = BSpline(points, values, crs, weights, **kwargs)
    res = bs.predict_region(bounds, resolution)

    return res  

def kriging(points, values, bounds = None, resolution = None, crs = None,
            n_neighbors = 12, variogram_model = 'Linear', variogram_parameters = None,
            method = 'Ordinary', var_max_points = None, **kwargs):
    '''
    Use Ordinary Kriging or Universal Kriging method to interpolate points into a 2D array.

    Parameters
    ----------
    points: list, tuple or array.
        Interpolate point X (longitude), Y (latitude) coordinates. There must be at least
        4 coordinate points.

    values: array.
        The data value corresponding to the coordinate point, which is the same as the number 
        of points.

    **Optional
    ----------
    bounds = tuple. Default None.
        The four boundaries of the interpolation result are the minimum longitude (left), 
        the minimum latitude (bottom), the maximum longitude (right), and the maximum 
        latitude (top). The default (None) is to extract the range from the input coordinate points.

    resolution = float. Default None.
        The resolution of the interpolation result. The default (None) is 1/10 of the minimum 
        bounds X and Y difference.
    
    crs = str, int or CoordinateReferenceSystem. Default None.
        Coordinate system. Can be EPSG, WKT, Proj4, and other types of coordinate
        characters or CoordinateReferenceSystem.

    variogram_model = str. Default 'Linear'.
        Semivariogram model. Include 'Linear', 'Power', 'Gaussian', 'Spherical',
        'Exponential' or 'HoleEffect'.

    variogram_parameters = dict. Default None.
        Semivariogram model parameters. The default (None) fits them by least squares.
        A dict is required (a list is rejected), its keys are case-sensitive and must
        all be present; extra keys are rejected; the order is fixed by the model,
        not by the dict.

        Supported models and their parameters:

            'Linear': 'Slope' (slope per unit distance), 'Nugget'

            'Power': 'Scale', 'Exponent', 'Nugget'

            'Gaussian': 'PSill' (partial sill), 'Range', 'Nugget'

            'Spherical': 'PSill' (partial sill), 'Range', 'Nugget'

            'Exponential': 'PSill' (partial sill), 'Range', 'Nugget'

            'HoleEffect': 'PSill' (partial sill), 'Range', 'Nugget'

    n_neighbors = int. Default 12.
        Specifies the number of nearest input sample points to use to perform interpolation.

    method = str. Default 'Ordinary'.
        Kriging method. Include 'Ordinary' or 'Universal'.

    var_max_points = int. Default None.
        Upper limit of sample points used to fit the experimental variogram.
        The default (None) uses all points.

    Returns
    ----------
    Type: namedtuple. 
        Contains data (data),  variance at specified grid points or at the specified set of 
        points (sigma_sq) and affine transformation (geo_transform).

    References
    ----------
    [1] P.K. Kitanidis, Introduction to Geostatistcs: Applications in Hydrogeology, Cambridge University Press, 1997(p272).

    [2] N. Cressie, Statistics for spatial data, Wiley Series in Probability and Statistics, 1993(p137).

    '''

    if method == 'Universal':
        CKriging = UniversalKriging
    elif method == 'Ordinary':
        CKriging = OrdinaryKriging
    else:
        k_methods = ['Universal', 'Ordinary']
        raise error.SpmisError(errors = method, all_sels = k_methods)
        
    ki = CKriging(points, values, crs, variogram_model, variogram_parameters,
                  n_neighbors, var_max_points, **kwargs)
    res = ki.predict_region(bounds, resolution)

    return res


def anusplin(points, values, bounds=None, resolution=None, crs=None,
             cov_in=None, cov_out_ds=None, order=2, n_knots=None, rho=None, rho0=None,
             coord_scale='auto', x_transform=None, z_transform=None, se=False):
    '''
    Use ANUSPLIN thin plate spline method to interpolate points into a 2D array.

    Parameters
    ----------
    points: list, tuple or array.
        Interpolate point X (longitude), Y (latitude) coordinates. There must be at least
        4 coordinate points.

    values: array.
        The data value corresponding to the coordinate point, which is the same as the number
        of points.

    **Optional
    ----------
    bounds = tuple. Default None.
        The four boundaries of the interpolation result are the minimum longitude (left),
        the minimum latitude (bottom), the maximum longitude (right), and the maximum
        latitude (top). The default (None) is to extract the range from the input coordinate points.

    resolution = float. Default None.
        The resolution of the interpolation result. The default (None) is 1/10 of the minimum
        bounds X and Y difference.

    crs = str, int or CoordinateReferenceSystem. Default None.
        Coordinate system. Can be EPSG, WKT, Proj4, and other types of coordinate
        characters or CoordinateReferenceSystem.

    cov_in = array. Default None.
        Covariate at each input point, one row per point and one column per
        covariate. When it is set, the fitted model is
        ``spline(lon, lat) + cov_in @ coefficient``. It is never sampled
        automatically; without it the model has no covariate.

    cov_out_ds = Dataset or list. Default None.
        Raster covariates used to sample the covariate at output points given
        as coordinates only. All bands of all Datasets are taken in order, so
        the band count must equal the number of covariate columns. CRS and
        geotransform come from each Dataset.

    order = int. Default 2.
        Thin plate spline order. The polynomial part contains all monomials with total
        degree below this order.

    n_knots = int. Default None.
        Number of spline knots. The default (None) reads ``anusplin.n_knots`` from the
        environment and falls back to 150. If the input has fewer points, all points are used.

    rho = float. Default None.
        Smoothing parameter, in the original coordinate units of the model. The
        default (None) minimizes GCV to select rho automatically. Planar
        coordinates keep their own units, geographic coordinates are taken on
        the unit sphere. The conversion to the scaled system used internally is
        handled by coord_scale.

    rho0 = float. Default None.
        Starting rho for GCV, in the original coordinate units. The default
        (None) reads ``anusplin.rho0_2d`` in planar mode or ``anusplin.rho0_3d``
        in spherical mode from the environment, and falls back to 1.0 or 1e-3
        respectively. In planar mode the default is that value taken in the
        scaled system, i.e. ``rho0 * L ** (2 * order - 2)`` in the original units.

    coord_scale = float or 'auto'. Default 'auto'.
        Characteristic length used to normalize the planar coordinates
        (``x / L``) before fitting. It only improves the conditioning of the
        thin plate system and does not change the surface: rho and rho0 are
        converted by ``L ** (2 * order - 2)`` internally and the reported rho
        stays in the original units.

        - 'auto': the larger standard deviation of the input coordinates
        - positive number: fix L explicitly
        - 1: fit in the original coordinates

        Spherical mode is already on the unit sphere and ignores this argument.

    x_transform = int, tuple or None. Default None.
        Transform of the spline variables, given as ``(code, params)`` and
        applied to every coordinate column before fitting and to prediction
        points alike, so the surface is defined in the transformed coordinates:

        - 0, 7, 8: keep the values
        - 1: ``x / p0``
        - 2: ``x * p0``
        - 3: ``p0 * log(x + p1)``
        - 4: ``sqrt(x)``
        - 5: ``p0 * exp(p1 * x)``
        - 6: ``p0 * asinh(x / p1)``

        Codes 1 and 2 take one parameter, codes 3, 5 and 6 take two.
        The default (None) is code 0.

    z_transform = int, tuple or None. Default None.
        Dependent-variable transform and its restore, given as ``(code, msr)``:

        - 0: keep the values
        - 1: fit ``log(value)``, restore ``exp(z)``
        - 2: fit ``sqrt(value - msr)``, restore ``z ** 2 + msr``

        Prediction standard errors are scaled by the derivative of the restore.
        The default (None) is code 0.

    se = bool or str. Default False.
        Whether to compute the prediction standard error. False skips the variance
        solve and fills sigma with NaN, which is much faster for large grids.

        - False: do not compute sigma
        - True or 'observed': model variance plus data error variance
        - 'fitted': model variance only

    Returns
    ----------
    Type: namedtuple.
        Contains data (data), prediction standard error (sigma), fitted smoothing
        parameter (rho), effective degrees of freedom (edf), number of knots (n_knots)
        and affine transformation (geo_transform).

    References
    ----------
    [1] Hutchinson, M.F. ANUSPLIN Version 4.3 User Guide. Centre for Resource and
    Environmental Studies, Australian National University, 2000.

    [2] Wahba, G. Spline Models for Observational Data. SIAM, 1990.

    '''
    ip = Anusplin(points, values, crs, cov_in, cov_out_ds, order, n_knots, rho, rho0,
                  coord_scale, x_transform, z_transform, se)
    return ip.predict_region(bounds, resolution)

