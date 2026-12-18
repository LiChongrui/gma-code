# -*- coding: utf-8 -*-
"""
几何体相关
"""

from . import (np, spatial, combinations_with_replacement, init_points)

def order_poly(points):
    """有序多边形。按顺时针方向排列 Points 多边形的顶点!"""
    points = init_points(points)

    # 1. 计算中心点
    center = np.mean(points, axis = 0)
    angles = np.arctan2(points[:, 1] - center[1], points[:, 0] - center[0])
    sorted_indices = np.argsort(-angles)  # 负号实现降序
    
    return points[sorted_indices]

class KDTree(spatial.KDTree):

    def __init__(self, data, **kwargs):
        super().__init__(data, **kwargs)

    def query(self, x, keep_order = False, **kwargs):

        distances, indices = super().query(x, **kwargs)

        if keep_order:
            indices = np.argsort(indices, axis = 1)
            distances = np.take_along_axis(distances, indices, axis=1)

        return distances, indices
    
    def _find_far_point_(self, new_points, tol = 1e-8):
        """直接返回发生变化的顶点坐标列表"""
        distances, _ = self.query(new_points)
        return new_points[distances > tol]

class Voronoi(spatial.Voronoi):

    def __init__(self, points, **kwargs):
        super().__init__(points, **kwargs)

    def _vertex_poly_map_(self, point_region, regions, vertices):
        '''生成顶点多边形'''
        vertex_poly_map = []

        # num_loc = []
        # for i in range(len(self.points)):
        #     if i not in point_region:
        #         continue
        #     index = np.where(point_region == i)[0][0]
        #     region = regions[i] 

        #     vertex_poly_map.append(vertices[region])
        #     num_loc.append(index)

        num_loc = np.argsort(point_region)
        for loc in num_loc:
            region = regions[point_region[loc]]
            vertex_poly_map.append(vertices[region])
   
        return num_loc, vertex_poly_map

    def poly_map(self):
        '''有序化泰森多边形边界图（对应数据点序号，多边形点端点，端点数组，无限区域序号）'''
        point_region, regions, new_vertices, infinite_region = self.finite_labels()
        num_loc, vertex_poly_map = self._vertex_poly_map_(point_region, regions, new_vertices)

        return num_loc, vertex_poly_map, new_vertices, infinite_region

    def finite_labels(self):

        """
        生成泰森多边形标记（区域序号，多边形点端点位置，端点数组，无限区域序号），并使无限区域有限。
        """   
        vertices = self.vertices
        points = self.points
        ridge_points = self.ridge_points
        ridge_vertices = self.ridge_vertices

        new_vertices = vertices.copy()
        
        # 几何中心和半径
        center = points.mean(axis=0)
        radius = np.ptp(points, axis = 0).max() * 2
        
        # 构建包含给定点的所有脊    
        all_ridges = {}

        for p1, p2, v1, v2 in np.concatenate([ridge_points, ridge_vertices], axis = 1):
            all_ridges.setdefault(p1, []).append((p2,v1,v2))
            all_ridges.setdefault(p2, []).append((p1,v1,v2))
            
        # 重构无限区域
        point_region = self.point_region
        regions = self.regions[:]
        
        # 记录无限区域，方便提取边界
        infinite_region = []

        for p1, pr in enumerate(point_region):
            region = regions[pr]

            # 跳过正常区域
            if -1 not in region and len(region):
                continue

            x_vertice = np.array(region)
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
            regions[pr] = new_region
            # 记录无限区域点
            infinite_region.append(p1)

        return point_region, regions, new_vertices, infinite_region

class PolygonQuery:
    """多边形点查询类"""
    
    def __init__(self, polygon, include_boundary = True, tol = 1e-10):

        self._poly_points = init_points(polygon)
        self._include_boundary = include_boundary
        self._tol = tol
        
        # 预计算多边形属性
        self._precompute_()
    
    def _precompute_(self):
        """预计算多边形边数据，加速查询"""
        poly = self._poly_points
        n = len(poly)
        
        # 1. 边界框
        self._xmin, self._ymin = poly.min(axis=0)
        self._xmax, self._ymax = poly.max(axis=0)
        
        # 2. 边数据 (p1 -> p2)
        self._p1 = poly
        self._p2 = np.roll(poly, -1, axis=0)
        
        # 3. 边的 y 范围
        self._p1y = self._p1[:, 1]
        self._p2y = self._p2[:, 1]
        
        # 4. 边的 x 和 dx
        self._p1x = self._p1[:, 0]
        self._dx = self._p2[:, 0] - self._p1x
        self._dy = self._p2y - self._p1y
        
        # 5. 保护分母不为零
        self._dy_safe = np.where(np.abs(self._dy) < 1e-12, 1e-12, self._dy)
        
        # 6. 多边形顶点数
        self.n_vertices = n
    
    def query(self, points):

        if len(points) == 0:
            return np.array([], dtype=bool)
        
        # 1. 快速边界框过滤
        in_bbox = self._filter_by_bbox_(points)
        
        # 如果所有点都在边界框外，直接返回 False
        if not np.any(in_bbox):
            return np.zeros(len(points), dtype=bool)
        
        # 2. 对边界框内的点进行射线法判断
        pts = points[in_bbox]
        inside_pts = self._ray_cast_(pts)
        
        # 3. 处理边界点（如果需要）
        if self._include_boundary:
            on_boundary = self._on_boundary_(pts)
            inside_pts = inside_pts | on_boundary
        
        # 4. 组装结果
        result = np.zeros(len(points), dtype=bool)
        result[in_bbox] = inside_pts
        
        return result
    
    def _filter_by_bbox_(self, points):
        """边界框过滤"""
        return (points[:, 0] >= self._xmin) & (points[:, 0] <= self._xmax) & \
               (points[:, 1] >= self._ymin) & (points[:, 1] <= self._ymax)
    
    def _ray_cast_(self, points):
        """向量化射线法"""
        x = points[:, 0:1]  # (M, 1)
        y = points[:, 1:2]  # (M, 1)
        
        # 判断点的 y 是否在边的 y 范围内
        cond1 = (self._p1y > y) != (self._p2y > y)  # (M, N)
        
        # 计算交点 x 坐标
        x_intersect = self._p1x + (y - self._p1y) * self._dx / self._dy_safe
        
        # 统计交点在右侧的次数
        cond2 = x_intersect > x
        inside_count = np.sum(cond1 & cond2, axis=1)
        
        return (inside_count % 2 == 1)
    
    def _on_boundary_(self, points):
        """
        向量化判断点是否在多边形边界上
        """
        x = points[:, 0]
        y = points[:, 1]
        result = np.zeros(len(points), dtype=bool)
        
        for i in range(self.n_vertices):
            p1 = self._p1[i]
            p2 = self._p2[i]
            
            # 边界框检查
            minx, maxx = min(p1[0], p2[0]), max(p1[0], p2[0])
            miny, maxy = min(p1[1], p2[1]), max(p1[1], p2[1])
            
            in_bbox = (x >= minx - self._tol) & (x <= maxx + self._tol) & \
                      (y >= miny - self._tol) & (y <= maxy + self._tol)
            
            if not np.any(in_bbox):
                continue
            
            # 叉积判断是否在直线上
            cross = (p2[0] - p1[0]) * (y[in_bbox] - p1[1]) - \
                    (p2[1] - p1[1]) * (x[in_bbox] - p1[0])
            
            on_line = np.abs(cross) < self._tol
            result[in_bbox] = result[in_bbox] | on_line
        
        return result

def create_polynomial(order, n_vars = 2):
    """动态生成多项式公式"""

    # 变量名：x0, x1, x2, ...
    vars_list = [f'x[{i}]' for i in range(n_vars)]
    
    # 系数名
    coef_names = ['ct']
    terms = ['ct']
    
    coef_idx = 1
    
    # 遍历所有阶数
    for d in range(1, order + 1):
        # 生成所有 d 次组合（带重复）
        combos = combinations_with_replacement(range(n_vars), d)
        
        for combo in combos:
            # 构建项：x0*x1*x0 -> x0²*x1
            term_parts = {}
            for var_idx in combo:
                term_parts[var_idx] = term_parts.get(var_idx, 0) + 1
            
            # 生成变量字符串
            var_str_parts = []
            for var_idx, exp in sorted(term_parts.items()):
                if exp == 1:
                    var_str_parts.append(vars_list[var_idx])
                else:
                    var_str_parts.append(f'{vars_list[var_idx]}**{exp}')
            
            var_str = '*'.join(var_str_parts)
            
            # 系数名
            coef_name = f'a{coef_idx}'

            terms.append(f'{coef_name}*{var_str}')
            coef_names.append(coef_name)
            coef_idx += 1
    
    equation = ' + '.join(terms)
    
    return coef_names, equation



