# -*- coding: utf-8 -*-
'''薄板样条算法核心：多项式基、T 矩阵与薄板条件项。'''

import itertools

from . import np, linalg, error, spatial, optimize, namedtuple
from .static import _STPS_TABLE_N, _STPS_CHUNK, _KNOT_QUERY_K, _KNOT_REBUILD_DIVISOR


# --------------------------------------------------------------------------- #
# 距离与径向基
# --------------------------------------------------------------------------- #
def sqdist(a, b):
    '''逐对计算平方欧氏距离。'''
    return spatial.distance.cdist(a, b, metric="sqeuclidean")


def radial_basis(r2, p):
    '''当 p 为偶数时返回 r^p log(r)，否则返回 r^p。'''
    if p % 2:
        return np.power(r2, p / 2.0)
    with np.errstate(divide = 'ignore', invalid = 'ignore'):
        if p == 2:
            out = r2 * 0.5 * np.log(r2)
        elif p == 4:
            out = r2 * r2 * 0.5 * np.log(r2)
        else:
            out = np.power(r2, p / 2.0) * 0.5 * np.log(r2)
    out[r2 == 0] = 0.0
    return out


# --------------------------------------------------------------------------- #
# 球面核
# --------------------------------------------------------------------------- #
_STPS_TABLES = {}


def _stps_series_exact_(t, m = 2, lmax = 400):
    '''原始三项递推实现，仅在建表时调用。'''
    s = 3.0 / (1 * 2) ** m * t                      # l = 1 项
    p0 = np.ones_like(t)
    p1 = t.copy()
    for l in range(1, lmax):
        ll = l + 1
        p2 = ((2 * l + 1) * t * p1 - l * p0) / ll
        s = s + (2 * ll + 1) / (ll * (ll + 1)) ** m * p2
        p0, p1 = p1, p2
    return s


def _build_stps_table_(m, lmax):
    grid = np.linspace(-1.0, 1.0, _STPS_TABLE_N)
    return _stps_series_exact_(grid, m, lmax)


def stps_series(t, m = 2, lmax = 400):
    '''球面薄板样条核的级数部分，均匀表 + 线性插值实现。
    t 为两点夹角余弦，超出 [-1, 1] 时按端点取值；表按 (m, lmax) 缓存。
    按行分块并原地完成插值运算，避免为大矩阵分配多份同尺寸临时数组。
    '''
    key = (int(m), int(lmax))
    vals = _STPS_TABLES.get(key)
    if vals is None:
        vals = _build_stps_table_(key[0], key[1])
        _STPS_TABLES[key] = vals

    n = vals.size
    scale = 0.5 * (n - 1)
    shape = np.shape(t)
    flat = np.asarray(t, dtype = np.float64).ravel()
    out = np.empty(flat.size, dtype = np.float64)
    for start in range(0, flat.size, _STPS_CHUNK):
        end = min(start + _STPS_CHUNK, flat.size)
        x = np.array(flat[start:end], copy = True)
        x += 1.0
        x *= scale
        idx = x.astype(np.intp)                # x >= 0，截断等价于 floor
        np.clip(idx, 0, n - 2, out = idx)
        f = x - idx
        dest = vals[idx].copy()
        idx += 1                               # 复用为 idx+1
        delta = vals[idx]
        delta -= dest
        delta *= f
        dest += delta
        out[start:end] = dest
    return out.reshape(shape)


def spherical_kernel_matrix(x, m, knots = None, lmax = 400):
    '''球面薄板样条核 1/(4pi) * sum (2l+1)/(l(l+1))^m P_l(cos t)。
    x 与 knots 为单位球上的三维坐标，t 为两点夹角，cos t = 1 - d^2 / 2。
    点落在单位球上，d^2 直接用点积给出，省掉逐对坐标差。
    '''
    k = x if knots is None else knots
    # 1 - (2 - 2*dot)/2 恒等于 dot，直接用点积省去多次逐元素运算
    t = np.clip(x @ k.T, -1.0, 1.0)
    return stps_series(t, m, lmax) / (4.0 * np.pi)


# --------------------------------------------------------------------------- #
# 变量变换
# --------------------------------------------------------------------------- #
def make_x_transform_fun(x_transform):
    '''由 (code, params) 构造自变量变换函数，None 与原值码返回恒等函数。
    0、7、8  原值
    1        x / p0
    2        x * p0
    3        p0 * log(x + p1)
    4        sqrt(x)
    5        p0 * exp(p1 * x)
    6        p0 * asinh(x / p1)
    '''
    if x_transform is None:
        return lambda x:x
    if not isinstance(x_transform, (tuple, list)) or len(x_transform) != 2:
        raise error.ParameterError('x_transform must be a (code, params) pair')
    code, params = x_transform
    if code not in (0, 1, 2, 3, 4, 5, 6, 7, 8):
        raise error.ParameterError('illegal x_transform code %s' % code)
    p = params if isinstance(params, (tuple, list)) else (params,)
    p = tuple(p)
    need = {1:1, 2:1, 3:2, 5:2, 6:2}
    if code in need and len(p) != need[code]:
        raise error.ParameterError('x_transform code %s needs %s parameters'
                               % (code, need[code]))
    # if points is not None:
    #     if code == 3 and np.any(points + p[1] <= 0):
    #         raise error.ParameterError('x_transform log needs coordinates above -p1')
    #     if code == 4 and np.any(points < 0):
    #         raise error.ParameterError(
    #             'x_transform sqrt needs non-negative coordinates')
    if code in (0, 7, 8):
        return lambda x:x
    if code == 1:
        return lambda x:x / p[0]
    if code == 2:
        return lambda x:x * p[0]
    if code == 3:
        return lambda x:p[0] * np.log(x + p[1])
    if code == 4:
        return lambda x:np.sqrt(x)
    if code == 5:
        return lambda x:p[0] * np.exp(p[1] * x)
    return lambda x:p[0] * np.arcsinh(x / p[1])


def _parse_z_transform_(z_transform): # , values=None):
    '''把 z_transform 规范为 (code, msr)：None 视为 0，并校验码与取值域。'''
    if z_transform is None:
        return 0, 0.0
    if not isinstance(z_transform, (tuple, list)) or len(z_transform) != 2:
        raise error.ParameterError('z_transform must be a (code, msr) pair')
    code, msr = z_transform
    if code not in (0, 1, 2):
        raise error.ParameterError('z_transform code must be 0, 1 or 2')
    msr = float(msr)
    # if values is not None:
    #     if code == 1 and np.any(values <= 0):
    #         raise error.ParameterError('z_transform log needs positive values')
    #     if code == 2 and np.any(values < msr):
    #         raise error.ParameterError('z_transform sqrt needs values not below msr')
    return code, msr


def make_z_transform_and_restore_funs(z_transform):
    '''由 (code, msr) 构造因变量的正向变换函数。
    代码    变换               还原
    0       原值               原值
    1       log(y)             exp(z)
    2       sqrt(y - msr)      z ** 2 + msr
    '''
    code, msr = _parse_z_transform_(z_transform)

    if code == 1:
        def restore(values, sigma):
            out = np.exp(values)
            return out, None if sigma is None else out * sigma
        return np.log, restore
    if code == 2:
        def restore(values, sigma):
            return values ** 2 + msr, None if sigma is None else 2.0 * np.abs(
                values) * sigma
        return lambda v:np.sqrt(v - msr), restore

    return lambda v:v, lambda values, sigma:(values, sigma)


# --------------------------------------------------------------------------- #
# 节点筛选
# --------------------------------------------------------------------------- #
def select_knots(x, n_knots):
    '''逐步删除最近邻距离最小的点，保留 n_knots 个节点。
    最近邻用 cKDTree 增量维护：每轮只重查"最近邻被删掉"的点。
    并列时先删除依赖点更多的，再取依赖距离更小的，最后取离原点更近的。
    '''
    n = x.shape[0]

    if not 1 <= n_knots < n:
        raise error.ParameterError(f'n_knots must be in [1, {n - 1}], got {n_knots}')

    scale = x.std(axis = 0, ddof = 1)
    scale[scale == 0.0] = 1.0
    u = (x - x.mean(axis = 0)) / scale
    origin = np.einsum("ij,ij->i", u, u)
    index = np.arange(n)

    active = np.ones(n, dtype = bool)
    kept = index.copy()
    tree = spatial.cKDTree(u[kept])
    span = max(1, (n - n_knots) // _KNOT_REBUILD_DIVISOR)
    removed = 0

    def nearest(rows):
        '''每个点的最近 active 邻居：返回平方距离与全局索引'''
        out_d = np.full(rows.size, np.inf)
        out_j = np.zeros(rows.size, dtype = int)
        todo = np.arange(rows.size)
        kk = min(kept.size, _KNOT_QUERY_K)
        while todo.size:
            d, j = tree.query(u[rows[todo]], k = kk)
            d = d.reshape(todo.size, -1).copy()
            j = kept[j.reshape(todo.size, -1)]
            d[j == rows[todo, None]] = np.inf          # 排除自身
            d[~active[j]] = np.inf                     # 排除已删点
            best = np.argmin(d, axis = 1)
            pick = d[np.arange(todo.size), best]
            ok = np.isfinite(pick)
            out_d[todo[ok]] = pick[ok] ** 2
            out_j[todo[ok]] = j[np.arange(todo.size), best][ok]
            todo = todo[~ok]
            kk = min(kept.size, kk * 2)
        return out_d, out_j

    nd, nn = nearest(index)
    count = np.bincount(nn[active], minlength = n)

    while active.sum() > n_knots:
        pair = np.flatnonzero(active)
        mutual = nn[nn[pair]] == pair
        depend = np.full(n, np.inf)
        np.minimum.at(depend, nn[pair[~mutual]], nd[pair[~mutual]])
        depend[np.isinf(depend)] = 1.0e300 # 无穷依赖换成极大有限值，保证 lexsort 稳定

        order = np.lexsort((np.arange(pair.size), origin[pair], depend[pair],
                            -count[pair], nd[pair]))
        gone = pair[order[0]]
        active[gone] = False
        removed += 1

        users = pair[nn[pair] == gone]
        count[gone] = 0
        if users.size:
            nd[users], nn[users] = nearest(users)
            count = np.bincount(nn[active], minlength = n)

        if removed % span == 0 and active.sum() > n_knots:
            kept = np.flatnonzero(active)
            tree = spatial.cKDTree(u[kept]) # kept 变化后必须同步重建，否则 kept[j] 越界
    tree = spatial.cKDTree(u[kept])

    return np.flatnonzero(active)


# --------------------------------------------------------------------------- #
# 多项式基
# --------------------------------------------------------------------------- #
def poly_exponents(d, m):
    '''返回总次数小于 m 的所有 d 维指数，按总次数和字典序排列。'''
    exps = [e for e in itertools.product(range(m), repeat=d) if sum(e) <= m - 1]
    exps.sort(key=lambda e: (sum(e), e))
    return exps


def poly_basis(x, exps):
    '''按指数逐列计算单项式值。'''
    powers = np.array(exps, dtype=int)
    return np.prod(x[:, None, :] ** powers[None, :, :], axis=2)


# --------------------------------------------------------------------------- #
# 笛卡尔核
# --------------------------------------------------------------------------- #
def kernel_matrix(x, m, knots=None):
    '''计算所有点对的径向基，并用 1/(8π) 归一化。'''
    k = x if knots is None else knots
    d = x.shape[1]
    p = 2 * m - d
    if p <= 0:
        raise ValueError(f"order {m} too low for {d}-D splines")
    kk = radial_basis(sqdist(x, k), p)
    if (m + (d - 1) // 2) % 2:
        kk = -kk
    return kk / (8.0 * np.pi)


# --------------------------------------------------------------------------- #
# TPS 拟合与 GCV
# --------------------------------------------------------------------------- #
## GCV 结果：平滑系数、GCV 值、有效自由度、残差平方和、样本数、误差方差
GCV = namedtuple('GCV', ['rho', 'gcv', 'trace', 'rss', 'n', 'sigma2'])


class TPSFit:
    '''带节点的薄板样条模型：f(x) = Q(x)a + T(x)b。
    Q 为数据点与节点之间的径向基，T 为总次数小于 order 的多项式基。
    求解方程：

        [ Q'WQ + rho*Kqq   Q'WT   Tk ] [a]   [Q'Wz]
        [ T'WQ             T'WT   0  ] [b] = [T'Wz]
        [ Tk'              0      0  ] [c]   [0]

    cov 为附加线性协变量；weights 为残差权重；rho 为平滑系数。
    '''

    def __init__(self, order = 2, kernel = None, exps = None):
        self.m = order
        self._kernel = kernel_matrix if kernel is None else kernel
        self._exps_given = exps

    def __repr__(self):
        if hasattr(self, "n"):
            return (f"TPSFit(order={self.m}, n={self.n}, q={self.q}, d={self.d}, "
                f"rho={self._rho:.3g}, " f"edf={self.trace:.1f})")
        return f"TPSFit(order={self.m})"

    def fit(self, x, z, cov=None, weights=None, rho=1.0, knots=None, knot_cov=None):
        self.x = x
        self.n, self.d = x.shape
        self.z = z
        self.w = np.ones(self.n) if weights is None else weights
        self.knots = x.copy() if knots is None else knots
        self.q = self.knots.shape[0]

        self.cov = cov
        self.knot_cov = None if cov is None else (
            self.cov if knot_cov is None else knot_cov)

        if self._exps_given is None:
            self._exps = poly_exponents(self.d, self.m)
        else:
            self._exps = self._exps_given
        # 节点即数据点时，核与多项式基只算一次。
        same = knots is None or self.knots is x
        self.Q = self._kernel(x, self.m, knots=self.knots)
        self.K = self.Q if same else self._kernel(self.knots, self.m)
        self.T = poly_basis(x, self._exps)
        self.Tk = self.T if same else poly_basis(self.knots, self._exps)
        if self.cov is not None:
            self.T = np.hstack([self.T, self.cov])
            if same and self.knot_cov is self.cov:
                self.Tk = self.T
            else:
                self.Tk = np.hstack([self.Tk, self.knot_cov])

        # 与 rho 无关的矩阵只建一次。
        p = self.T.shape[1]
        self._p = p
        self._QW = self.Q.T * self.w                  # q x n
        QWT = self._QW @ self.T                       # q x p
        TWT = self.T.T @ (self.w[:, None] * self.T)   # p x p

        self._M_base = np.zeros((self.q + 2 * p, self.q + 2 * p))
        self._M_base[:self.q, :self.q] = self._QW @ self.Q
        self._M_base[:self.q, self.q:self.q + p] = QWT
        self._M_base[:self.q, self.q + p:] = self.Tk
        self._M_base[self.q:self.q + p, :self.q] = QWT.T
        self._M_base[self.q:self.q + p, self.q:self.q + p] = TWT
        self._M_base[self.q + p:, :self.q] = self.Tk.T

        # GCV 只需第 0 列右端项。trace 改用 tr(M^-1 C) 等价计算，
        # 避免每轮 lu_solve 解 n+1 个右端项。C 为 M_base 去掉两个 Tk 块。
        self._rhs0 = np.zeros(self.q + 2 * p)
        self._rhs0[:self.q] = self._QW @ self.z
        self._rhs0[self.q:self.q + p] = self.T.T @ (self.w * self.z)

        self._C = self._M_base.copy()
        self._C[:self.q, self.q + p:] = 0.0
        self._C[self.q + p:, :self.q] = 0.0

        self._rho = rho
        self._fit_at_(self._rho)
        return self

    # 内部计算
    def _fit_at_(self, rho):
        self._rho = rho
        p = self._p
        M = self._M_base.copy()
        M[:self.q, :self.q] += self._rho * self.K
        self.M = M

        self._lu_ok = True
        try:
            self._lu = linalg.lu_factor(M, check_finite=False)
            sol0 = linalg.lu_solve(self._lu, self._rhs0, check_finite=False)
            trace_sol = linalg.lu_solve(self._lu, self._C, check_finite=False)
        except np.linalg.LinAlgError:
            self._lu_ok = False
            self.Minv = linalg.pinv(M, rcond=1e-12)
            sol0 = self.Minv @ self._rhs0
            trace_sol = self.Minv @ self._C

        self.a = sol0[:self.q]
        self.b = sol0[self.q:self.q + p]
        self.fitted = self.Q @ self.a + self.T @ self.b
        resid = self.z - self.fitted
        self.rss = float(np.sum(self.w * resid ** 2))
        # C 的后 p 列全零，故 tr(M^-1 C) 等于原 tr(Q Ua) + tr(T Ub)
        self.trace = float(np.trace(trace_sol))
        self.sigma2 = self.rss / max(self.n - self.trace, 1e-9)

    def _solve_m_(self, rhs):
        if getattr(self, "_lu_ok", True):
            return linalg.lu_solve(self._lu, rhs, check_finite=False)
        if not hasattr(self, "Minv"):
            self.Minv = linalg.pinv(self.M, rcond=1e-12)
        return self.Minv @ rhs

    def gcv(self, rho=None):
        if rho is not None:
            self._fit_at_(rho)
        if self.trace > self.n * (1.0 - 1e-4):
            g = np.inf
        else:
            denom = (1.0 - self.trace / self.n) ** 2
            g = (self.rss / self.n) / max(denom, 1e-8)
        return GCV(self._rho, g, self.trace, self.rss, self.n, self.sigma2)

    def predict(self, x, cov=None, se=False):
        '''在 x 处计算曲面值。se='fitted' 为模型标准误，'observed' 再加数据误差方差。'''
        qnew = self._kernel(x, self.m, knots=self.knots)
        tnew = poly_basis(x, self._exps)
        if cov is not None:
            tnew = np.hstack([tnew, cov])
        values = qnew @ self.a + tnew @ self.b
        if se is False:
            return values, None

        m = x.shape[0]
        r = np.zeros((self.q + 2 * self.T.shape[1], m))
        r[:self.q, :] = qnew.T
        r[self.q:self.q + self.T.shape[1], :] = tnew.T
        v = self._solve_m_(r)
        var_fit = self.sigma2 * np.sum(r * v, axis=0)
        mode = se if isinstance(se, str) else "observed"
        if mode == "observed":
            var = var_fit + self.sigma2
        elif mode == "fitted":
            var = var_fit
        else:
            raise ValueError("se must be False, True, 'observed' or 'fitted'")
        return values, np.sqrt(np.maximum(var, 0.0))


def gcv_optimize(x, z, knots, order=2, rho0=1.0, cov=None, knot_cov=None,
                 kernel=None, exps=None):
    '''在 rho 的对数尺度上最小化 GCV 并返回拟合结果。
    所有试算复用同一个 TPSFit 的几何矩阵和右端项。
    '''
    fit = TPSFit(order, kernel=kernel, exps=exps).fit(
        x, z, knots=knots, rho=rho0, cov=cov, knot_cov=knot_cov)

    def score(log_rho):
        return fit.gcv(np.exp(log_rho)).gcv

    logs = np.arange(-40.0, 41.0, 4.0)
    vals = np.array([score(g) for g in logs])
    vals[~np.isfinite(vals)] = np.inf
    i = int(np.argmin(vals))
    res = optimize.minimize_scalar(score, method="bounded", options={"xatol": 1e-8},
        bounds=(logs[max(i - 1, 0)], logs[min(i + 1, len(logs) - 1)]))
    fit.gcv(np.exp(res.x))
    return fit


# --------------------------------------------------------------------------- #
# 曲面求值
# --------------------------------------------------------------------------- #
def surface_value(x, a, b, order, knots):
    '''用拟合系数 a、b 计算 Q(x)a + T(x)b。'''
    if x.ndim == 1:
        x = x[:, None]
    a = a.ravel()
    b = b.ravel()
    q = kernel_matrix(x, order, knots=knots)
    t = poly_basis(x, poly_exponents(x.shape[1], order))
    return q @ a + t @ b
