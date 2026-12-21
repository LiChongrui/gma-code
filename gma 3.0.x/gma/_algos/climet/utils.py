# -*- coding: utf-8 -*-

from . import np, optimize, special, signal, stats, error, axis_init
from .static import (
    EULER, FIT_MAXITER, FIT_SCALE_BOUNDS, GEV_LMOM_A, GEV_LMOM_B, GEV_LMOM_C,
    GEV_LMOM_D, GMLE_BETA, LN2, LN3, P3_LMOM_C, P3_LMOM_D, P3_T3_SPLIT,
    SHAPE_EPS, SHIFT_LOWER_BOUND,
)

def is_leap(Year):
    '''判断是否为闰年。'''
    if isinstance(Year, int) is False:
        raise error.ParameterError('The year should be an integer!')
    return Year % 4 == 0 and (Year % 100 != 0 or Year % 400 == 0)

class DataPreparation:
    '''数据准备底座：计算轴初始化、类型归一与尺度累积'''

    def __init__(self, data, axis = None):

        self._data, self._axis = axis_init(data, axis)
        if self._data.dtype.kind not in ['f']:
            self._data = self._data.astype(np.float32)

    def sum_scale(self, scale = 1):
        '''对水分平衡进行尺度累积'''
        if scale == 1:
            return self._data

        shape = list(self._data.shape)
        if shape[self._axis] < scale:
            return np.full(shape, np.nan)
        else:
            shape = self._data.ndim * [1]
            shape[self._axis] = scale

        # 离散卷积求和。锁 direct：auto 在长序列上会切 FFT，而 FFT 的频谱是
        # 全序列耦合的，一个缺测会把整段输出染成缺失，而不是只影响所在窗口
        sliding_sums = signal.convolve(self._data, np.ones(shape), mode = "valid",
            method = "direct")

        p_width = self._data.ndim * [(0,0)]
        p_width[self._axis] = (scale - 1, 0)

        return np.pad(sliding_sums, p_width, mode = "constant",
            constant_values = np.nan)

    def convolve(self, con, method = 'direct', fit_constant = np.nan):
        '''对水分平衡进行尺度累积'''

        ### 可优化
        if con.ndim < self._data.ndim:
            con = np.expand_dims(con, list(range(1, self._data.ndim - con.ndim + 1)))
            con = con.swapaxes(0, self._axis)

        elif con.ndim > self._data.ndim:
            con = eval(f'con[{",".join(["0"] * (con.ndim - self._data.ndim))}]')

        # 离散卷积求和
        sliding_sums = signal.convolve(self._data, con, mode = "valid", method = method)

        p_width = self._data.ndim * [(0,0)]
        p_width[self._axis] = (con.shape[self._axis] - 1, 0)

        return np.pad(sliding_sums, p_width, mode = "constant",
            constant_values = fit_constant)

#######################################################################################
class DistributionBase:
    '''参数分布：拟合与累积概率
    新增分布只需继承本类，声明 name/criteria/scipy_name/scipy_order，并实现：
        _fit_<准则>_(solver)：该准则下的参数估计，返回 2 或 3 个参数
        cdf(x, pars, pro_of_zero)：参数 -> 累积概率
    '''

    name = None          # 对外名称，None 表示中间类，不参与名称匹配
    aliases = ()         # 兼容旧称的别名，与 name 一并注册
    criteria = {}        # {准则: (可用求解器, ...)}，None 表示无参数分布
    scipy_name = None    # scipy 分布名，None 表示无 scipy 实现
    scipy_order = ()     # scipy fit 返回的 (…, loc, scale) 在 gma 参数顺序中的位置

    def __init__(self, data, axis = None):

        self._data, self._axis = axis_init(data, axis)

        ## 数据非负化的平移量，拟合时确定，求值时复用
        self._shift = 0.0

    ## ------------------------------ 名称与准则 ------------------------------

    @classmethod
    def _registry_(cls):
        '''按定义顺序收集所有具名分布类'''
        found = {}

        def walk(node):
            for sub in node.__subclasses__():
                if sub.name is not None:
                    found.setdefault(sub.name, sub)
                    ## 别名不覆盖已注册的名称，避免两个分布争同一个名字
                    for alias in sub.aliases:
                        found.setdefault(alias, sub)
                walk(sub)

        walk(cls)

        return found

    @classmethod
    def get(cls, name):
        '''对外名称或分布类 -> 分布类'''

        ## 直接给具名分布类时原样返回，与按名称解析等价
        if isinstance(name, type):
            if issubclass(name, cls) and name.name is not None:
                return name

            raise error.ParameterError(
                f"'{getattr(name, '__name__', name)}' is not a named distribution. ",
                                    all_sels = cls._registry_().keys())

        registry = cls._registry_()

        if name in registry:
            return registry[name]

        raise error.ParameterError(errors = name, all_sels = registry.keys())

    @classmethod
    def resolve_solver(cls, criterion = 'MLE', solver = 'auto'):
        '''校验准则与求解器，并把 auto 解析为具体求解器'''
        if cls.criteria is None:
            return None

        solvers = cls.criteria.get(criterion, None)

        if solvers is None:
            raise error.ParameterError(f"Unsupported fit criterion '{criterion}' for "
                f"distribution '{cls.name}'. ", all_sels = cls.criteria.keys())

        ## 'auto' 优先使用闭式反演，该准则没有闭式解时转为数值优化
        if solver == 'auto':
            return 'closed' if 'closed' in solvers else 'numerical'

        if solver not in solvers:
            raise error.ParameterError(f"Unsupported solver '{solver}' for criterion "
                f"'{criterion}' " f"of distribution '{cls.name}'. ", all_sels = solvers)

        return solver

    ## ------------------------------ 拟合 ------------------------------

    def fit(self, criterion = 'MLE', solver = 'auto'):
        '''估计参数，统一返回三个参数（不足者补 0）'''
        solver = self.resolve_solver(criterion, solver)

        pars = self._estimate_(criterion, solver)

        if len(pars) == 3:
            return pars

        return (*pars, 0)

    def _estimate_(self, criterion, solver):
        '''准则 + 求解器 -> 参数估计，按准则分派到 _fit_<准则>_'''
        return getattr(self, f'_fit_{criterion.lower()}_')(solver)

    def _numerical_(self, criterion):
        '''scipy 数值优化，各分布共用'''
        dist = getattr(stats, self.scipy_name)

        itershape = list(self._data.shape)
        itershape[self._axis] = 1

        ## scipy 无法向量化，只能逐剖面循环
        pars = [np.full(itershape, np.nan) for _ in range(len(self.scipy_order))]

        for idx in np.ndindex(*itershape):
            idxn = list(idx)
            idxn[self._axis] = Ellipsis
            idxn = tuple(idxn)

            temp_data = self._data[idxn]

            ## 清理 nan/inf/0 数据
            temp_data = temp_data[np.isfinite(temp_data)]
            temp_data = temp_data[temp_data != 0]

            ## 样本不足以估计参数时保留 nan
            if temp_data.size < 3:
                continue

            fitted = dist.fit(temp_data, method = criterion)

            for i, j in enumerate(self.scipy_order):
                pars[i][idx] = fitted[j]

        return pars

    def _lmom_(self):
        '''样本的前三阶 L-矩！'''
        values = np.sort(self._data, axis = self._axis)

        l = values.shape[self._axis]
        vrange = np.array(np.arange(l), ndmin = values.ndim).swapaxes(-1, self._axis)

        s0 = np.nanmean(values, axis = self._axis, keepdims = True)
        s1 = np.nansum(vrange * values, axis = self._axis, keepdims = True)
        s2 = np.nansum((vrange - 1) * vrange * values, axis = self._axis,
            keepdims = True)

        il = np.count_nonzero(~np.isnan(values), axis = self._axis, keepdims = True)

        s1 = s1 / ((il - 1) * il)
        s2 = s2 / (((il - 1) * il) * (il - 2))

        s2 = s0 + 6 * (s2 - s1)
        s1 = -s0 + 2 * s1

        return np.array([s0, s1, s2 / s1])

    def _nonnegative_(self, data):
        '''平移数据使其非负，平移量记录下来供求值时复用'''
        vmin = np.nanmin(data, axis = self._axis, keepdims = True)

        if not vmin.min() < 0:
            return data

        lower_bound = SHIFT_LOWER_BOUND
        if vmin.min() < lower_bound:
            data = np.where(data < lower_bound, lower_bound, data)
            vmin = np.where(vmin < lower_bound, lower_bound, vmin)

        vmin = np.where(vmin > 0, 0, vmin)
        self._shift = np.abs(vmin) * 2

        return data + self._shift

    def _shifted_(self, data):
        '''按拟合时记录的平移量平移求值数据'''
        return data if np.all(self._shift == 0) else data + self._shift

    ## ------------------------------ 累积概率 ------------------------------

    def _finish_(self, pro, pro_of_zero = 0.0, mix = True):
        '''累积概率收尾：零值混合 + 上下边界裁剪'''
        if mix:
            pro = pro_of_zero + (1.0 - pro_of_zero) * pro

        ## 概率为 0 或 1 时 ppf 会得到 -inf / inf，按下界处理
        pro = np.where(pro <= 0.0, 0.0005, pro)
        pro = np.where(pro >= 1.0, 0.9995, pro)

        return pro

    def cdf(self, x, pars, pro_of_zero = 0.0):
        '''参数 -> 累积概率，由子类实现'''
        raise NotImplementedError

#######################################################################################
class Gamma(DistributionBase):
    '''Gamma 分布'''

    name = 'Gamma'
    criteria = {'MLE': ('closed', 'numerical'), 'MM': ('closed',), 'GMLE'
        : ('numerical',)}
    scipy_name, scipy_order = 'gamma', (0, 2, 1)

    def fit(self, criterion = 'MLE', solver = 'auto'):
        ## 零值不参与参数估计，非负化后作为拟合样本
        self._data = self._nonnegative_(np.where(self._data == 0, np.nan, self._data))

        return super().fit(criterion, solver)

    def _fit_mle_(self, solver):
        return self._thom_() if solver == 'closed' else self._numerical_('MLE')

    def _fit_mm_(self, solver):
        return self._moment_()

    def _fit_gmle_(self, solver):
        return self._gmle_()

    def _thom_(self):
        '''最大似然估计（闭式近似，Thom 近似）拟合 Alpha, Beta 参数！'''
        vmean = np.nanmean(self._data, axis = self._axis, keepdims = True)
        log_vmean = np.log(vmean)

        vlogs = np.log(self._data)
        vmean_logs = np.nanmean(vlogs, axis = self._axis, keepdims = True)
        a = log_vmean - vmean_logs
        alphas = (1 + np.sqrt(1 + 4 * a / 3)) / (4 * a)
        betas = vmean / alphas

        return alphas, betas

    def _moment_(self):
        '''矩估计（闭式反演）拟合 a, Scale, Loc 参数！'''
        # 毫米值按显式公式计算
        vmean = np.nanmean(self._data, axis = self._axis, keepdims = True)

        vvar = np.nanvar(self._data, axis = self._axis, keepdims = True)

        vmean3 = np.nanmean((self._data - vmean) ** 3, axis = self._axis,
            keepdims = True)

        scale = vmean3 / (2 * vvar)
        a = vvar / (scale ** 2)

        loc = vmean - a * scale

        return a, scale, loc

    def _gmle_(self):
        '''最大似然（形状参数带 beta 先验）的广义最大似然估计'''
        beta = GMLE_BETA

        itershape = list(self._data.shape)
        itershape[self._axis] = 1

        ## 一维优化无法向量化，只能逐剖面循环
        pars = [np.full(itershape, np.nan) for _ in range(3)]

        for idx in np.ndindex(*itershape):
            idxn = list(idx)
            idxn[self._axis] = Ellipsis
            idxn = tuple(idxn)

            temp_data = self._data[idxn]

            ## 清理 nan/inf/0 数据
            temp_data = temp_data[np.isfinite(temp_data)]
            temp_data = temp_data[temp_data > 0]

            if temp_data.size < 3:
                continue

            n = temp_data.size
            vmean = temp_data.mean()
            vsum_log = np.log(temp_data).sum()

            def nll(alpha):
                scale = vmean / alpha
                lik = n * (alpha * np.log(scale) + special.gammaln(alpha)) - (alpha -
                    1) * vsum_log + n * vmean / scale
                return lik - (beta - 1) * np.log(alpha)

            res = optimize.minimize_scalar(nll, bounds = FIT_SCALE_BOUNDS,
                                           method = 'bounded')

            if not res.success or not np.isfinite(res.x):
                continue

            pars[0][idx] = res.x
            pars[1][idx] = vmean / res.x
            pars[2][idx] = 0

        return pars

    def cdf(self, x, pars, pro_of_zero = 0.0):
        alpha, beta, loc = pars

        ## 零值是独立的离散质量，其 Gamma 部分取 0，交给零值混合给出 q；
        ## 整列无正样本时参数为 nan，此处保持 nan，不给出误导性的概率
        is_zero = (x == 0) & (pro_of_zero > 0.0)

        pro = stats.gamma.cdf(self._shifted_(x), a = alpha, scale = beta, loc = loc)

        return self._finish_(np.where(is_zero & np.isfinite(pro), 0.0, pro),
            pro_of_zero)

class Fisk(DistributionBase):
    '''Fisk 分布（三参数 Log-Logistic）
    F(x) = 1 / (1 + (alpha / (x - gamma1)) ** beta)，等价于 scipy 的 fisk，
    是广义逻辑分布 GLO 在形状参数 k = -1/beta 上的特例，无法表达另一侧偏度。
    '''

    name = 'Fisk'
    aliases = ('LogLogistic',)
    criteria = {'MLE': ('numerical',), 'LMOM': ('closed',)}
    scipy_name, scipy_order = 'fisk', (2, 0, 1)

    def _fit_mle_(self, solver):
        return self._numerical_('MLE')

    def _pwd_(self):
        '''概率加权距'''
        pwd = np.sort(self._data, axis = self._axis)

        n = np.isfinite(pwd).sum(axis = self._axis)

        i = np.ones(pwd.shape)
        i = np.cumsum(i, axis = self._axis)
        i[~np.isfinite(pwd)] = np.nan

        def _ld_(p):
            ld = (1 - (i - 0.35) / n) ** p
            new_ld = np.nanmean(ld * pwd, axis = self._axis, dtype = self._data.dtype,
                keepdims = True)
            return new_ld

        return [_ld_(p) for p in range(3)]

    def _fit_lmom_(self, solver):
        w0, w1, w2 = self._pwd_()

        beta = (2 * w1 - w0) / (6 * w1 - w0 - 6 * w2)
        alpha = (w0 -
            2 * w1) * beta / (special.gamma(1 + (1 / beta)) *
            special.gamma(1 - (1 / beta)))
        gamma1 = w0 - alpha * (special.gamma(1 + ( 1 / beta)) *
            special.gamma(1 - (1 / beta)))

        return alpha, beta, gamma1

    def cdf(self, x, pars, pro_of_zero = 0.0):
        alpha, beta, gamma1 = pars

        z = x - gamma1

        # z = 0 时 alpha / z 为 inf；z < 0 时负底数的分数次幂为 NaN
        with np.errstate(divide = 'ignore', invalid = 'ignore'):
            pro = 1 / (1 + (alpha / z) ** beta)

        # z <= 0 处 Log-Logistic 的累积概率为 0（与 stats.fisk.cdf 一致）
        pro = np.where(np.isfinite(z) & (z <= 0), 0.0, pro)

        ## 与 Gamma 不同，Log-Logistic 不做零值混合，保持原有语义
        return self._finish_(pro, pro_of_zero, mix = False)

class GLO(DistributionBase):
    '''广义逻辑分布（Generalized Logistic，Hosking 1997）
    分位数：x(F) = xi + alpha / k * (1 - ((1 - F) / F) ** k)，k = 0 时退化为 Logistic；
    Fisk 是本分布在 k = -1/beta、xi = gamma1 + alpha 上的特例，只能表达一侧偏度。
    scipy 没有本分布的实现，极大似然由本类自行优化。
    '''

    name = 'GLO'
    criteria = {'MLE': ('numerical',), 'LMOM': ('closed',)}
    scipy_name, scipy_order = None, ()

    def _fit_lmom_(self, solver):
        return self._glo_lmom_(*self._lmom_())

    @staticmethod
    def _glo_lmom_(l1, l2, t3):
        '''Hosking 的 L-矩反演 -> (shape, scale, loc)，其中 k = -t3。'''
        l1, l2, t3 = np.broadcast_arrays(np.asarray(l1, dtype = float),
                                         np.asarray(l2, dtype = float),
                                         np.asarray(t3, dtype = float))

        k = -t3

        ## k 接近 0 时 sin(pi k) / (pi k) -> 1，1 / k - pi / sin(pi k) -> -pi^2 k / 6
        small = np.abs(k) < 1e-6
        safe = np.where(small, 1.0, k)
        u = np.pi * safe

        with np.errstate(divide = 'ignore', invalid = 'ignore'):
            ratio = np.where(small, 1.0, np.sin(u) / u)
            offset = np.where(small, -np.pi ** 2 * k / 6, 1 / safe - np.pi / np.sin(u))

            alpha = l2 * ratio
            xi = l1 - alpha * offset

        ## L-矩无效、或形状参数不在 (-1, 1) 内时分布无定义
        invalid = (l2 <= 0) | (np.abs(k) >= 1) | ~np.isfinite(alpha) | ~np.isfinite(xi)

        return (np.where(invalid, np.nan, k),
                np.where(invalid, np.nan, alpha),
                np.where(invalid, np.nan, xi))

    def _fit_mle_(self, solver):
        '''以 L-矩反演为初值的逐剖面极大似然，返回 (shape, scale, loc)'''
        init = self._glo_lmom_(*self._lmom_())

        itershape = list(self._data.shape)
        itershape[self._axis] = 1

        pars = [np.full(itershape, np.nan) for _ in range(3)]

        for idx in np.ndindex(*itershape):
            idxn = list(idx)
            idxn[self._axis] = Ellipsis
            idxn = tuple(idxn)

            temp_data = self._data[idxn]
            temp_data = temp_data[np.isfinite(temp_data)]

            if temp_data.size < 3:
                continue

            start = [float(p[idx]) for p in init]

            ## L-矩初值不可用时无法给出可信的起点
            if not np.all(np.isfinite(start)):
                continue

            def nll(theta):
                shape, scale, loc = theta

                if not -1 < shape < 1 or scale <= 0:
                    return np.inf

                z = (temp_data - loc) / scale
                base = 1 - shape * z

                if np.any(base <= 0):
                    return np.inf

                if abs(shape) < SHAPE_EPS:
                    log_pdf = -np.log(scale) - z - 2 * np.log1p(np.exp(-z))
                else:
                    log_pdf = -np.log(scale) + (1 / shape - 1) * np.log(base) \
                              - 2 * np.log1p(base ** (1 / shape))

                return -np.sum(log_pdf)

            res = optimize.minimize(nll, start, method = 'Nelder-Mead',
                                    options = {'maxiter': FIT_MAXITER,
                                               'xatol': 1e-8, 'fatol': 1e-10})

            if not res.success or not np.all(np.isfinite(res.x)):
                continue

            for i in range(3):
                pars[i][idx] = res.x[i]

        return pars

    def cdf(self, x, pars, pro_of_zero = 0.0):
        shape, scale, loc = pars

        z = (self._shifted_(x) - loc) / scale

        small = np.abs(shape) < SHAPE_EPS
        safe = np.where(small, 1.0, shape)

        ## 支撑区间由 1 - shape * z 判定，形状接近 0 时该式恒为 1，不构成约束
        eff = np.where(small, 0.0, shape)
        base = 1 - eff * z

        with np.errstate(divide = 'ignore', invalid = 'ignore'):
            y = np.where(small, z, -np.log(base) / safe)

        pro = 1 / (1 + np.exp(-y))

        ## 超出支撑区间：k > 0 有上界，k < 0 有下界
        pro = np.where(base <= 0, np.where(shape > 0, 1.0, 0.0), pro)

        ## 与 Fisk 一致，GLO 不做零值混合，保持原有语义
        return self._finish_(pro, pro_of_zero, mix = False)

class Pearson3(DistributionBase):
    '''Pearson III 分布'''

    name = 'Pearson3'
    criteria = {'MLE': ('numerical',), 'MM': ('numerical',), 'LMOM': ('closed',)}
    scipy_name, scipy_order = 'pearson3', (2, 0, 1)

    def fit(self, criterion = 'MLE', solver = 'auto'):
        self._data = self._nonnegative_(self._data)

        return super().fit(criterion, solver)

    def _fit_mle_(self, solver):
        return self._numerical_('MLE')

    def _fit_mm_(self, solver):
        return self._numerical_('MM')

    def _fit_lmom_(self, solver):
        '''L-矩比的有理逼近反演，返回 (scale, skew, loc)'''
        C1, C2, C3 = P3_LMOM_C
        D1, D2, D3, D4, D5, D6 = P3_LMOM_D

        lm_fits = self._lmom_()

        loc = lm_fits[0]

        scale = np.full(lm_fits[1].shape, np.nan)
        skew = scale.copy()

        t3 = np.abs(lm_fits[2])

        ## 第一组
        l1 = t3 < 1e-6
        scale[l1] = lm_fits[1][l1] * np.sqrt(np.pi)
        skew[l1] = 0

        ## 第二组
        alpha = scale.copy()
        l2 = (t3 >= 1e-6) & (t3 < P3_T3_SPLIT)
        t_l2 = np.pi * 3 * t3[l2] ** 2
        alpha[l2] = (1.0 + (C1 * t_l2)) / (t_l2 * (1.0 + (t_l2 * (C2 + (t_l2 * C3)))))

        l3 = t3 >= P3_T3_SPLIT
        t_l3 = 1 - t3[l3]
        alpha[l3] = t_l3 * (D1 + (t_l3 * (D2 + (t_l3 * D3)))) / (1.0 +
            (t_l3 * (D4 + (t_l3 * (D5 + (t_l3 * D6))))))

        l = t3 >= 1e-6
        alpha_root = np.sqrt(alpha[l])
        beta = np.sqrt(np.pi) * lm_fits[1][l] * np.exp(special.loggamma(alpha[l]) -
            special.loggamma(alpha[l] + 0.5))
        scale[l] = beta * alpha_root
        skew[l] = 2.0 / alpha_root
        skew[lm_fits[2] < 0] = -skew[lm_fits[2] < 0]

        return scale, skew, loc

    def cdf(self, x, pars, pro_of_zero = 0.0):
        scale, skew, loc = pars

        x = self._shifted_(x)

        ## 偏度为 0 时分布无下界，alpha 为 inf，比较恒为 False
        alpha = 4.0 / (skew ** 2)
        min_possible = loc - ((alpha * scale * skew) / 2.0)

        pro = stats.pearson3.cdf(x, skew, loc, scale)

        pro = np.where((x < 0.0005) & (pro_of_zero > 0.0), 0.0, pro)
        pro = np.where((x < 0.0005) & (pro_of_zero <= 0.0), 0.0005, pro)
        pro = np.where((x <= min_possible) & (skew >= 0), 0.0005, pro)
        pro = np.where((x >= min_possible) & (skew < 0), 0.9995, pro)

        return self._finish_(pro, pro_of_zero)

class GEV(DistributionBase):
    '''Generalized Extreme Value 分布'''

    name = 'GEV'
    criteria = {'MLE': ('numerical',), 'LMOM': ('closed',)}
    scipy_name, scipy_order = 'genextreme', (0, 2, 1)

    def _fit_mle_(self, solver):
        return self._numerical_('MLE')

    def _fit_lmom_(self, solver):
        l1, l2, t3 = self._lmom_()

        return self._gev_lmom_(l1, l2, t3)

    def _gev_lmom_(self, l1, l2, t3):
        '''GEV 的 L-矩反演，返回 (shape, scale, loc)，输入可为任意形状的数组'''
        A0, A1, A2, A3, A4 = GEV_LMOM_A
        B1, B2, B3 = GEV_LMOM_B
        C1, C2, C3 = GEV_LMOM_C
        D1, D2 = GEV_LMOM_D

        eps = 1e-6

        l1, l2, t3 = np.broadcast_arrays(np.asarray(l1, dtype = float),
                                         np.asarray(l2, dtype = float),
                                         np.asarray(t3, dtype = float))

        ## t3 <= 0 的分支：有理逼近给初值，-0.97 以下用闭式
        shape = (A0 + t3 * (A1 + t3 * (A2 + t3 * (A3 + t3 * A4)))) / \
                (1 + t3 * (B1 + t3 * (B2 + t3 * B3)))
        shape = np.where(t3 <= -0.97, 1 - np.log1p(np.clip(t3, -0.999999, None)) / LN2,
            shape)

        ## -0.97 < t3 < -0.8 之间需要牛顿迭代
        need = (t3 <= 0) & (t3 < -0.8) & (t3 > -0.97)
        target = (t3 + 3) * 0.5

        for _ in range(20):
            if not np.any(need):
                break

            x2 = 2.0 ** (-shape)
            x3 = 3.0 ** (-shape)
            xx2 = 1 - x2
            xx3 = 1 - x3
            ratio = xx3 / xx2
            deriv = (xx2 * x3 * LN3 - xx3 * x2 * LN2) / xx2 ** 2
            step = (ratio - target) / deriv

            step = np.where(np.isfinite(step), step, 0.0)
            shape = np.where(need, shape - step, shape)

            if not np.any(need & (np.abs(step) > eps * np.abs(shape))):
                break

        ## t3 > 0 的分支：另一支有理逼近，接近 0 时退化为 Gumbel
        z = 1 - t3
        shape_pos = (-1 + z * (C1 + z * (C2 + z * C3))) / (1 + z * (D1 + z * D2))
        shape_pos = np.where(np.abs(shape_pos) < 1e-5, 0.0, shape_pos)

        shape = np.where(t3 <= 0, shape, shape_pos)

        ## 由形状参数反算尺度与位置，形状接近 0 时取 Gumbel 极限
        small = np.abs(shape) < SHAPE_EPS
        safe = np.where(small, 1.0, shape)
        gam = np.exp(special.gammaln(1 + safe))

        scale = l2 * safe / (gam * (1 - 2.0 ** (-safe)))
        loc = l1 - scale * (1 - gam) / safe

        scale = np.where(small, l2 / LN2, scale)
        loc = np.where(small, l1 - EULER * scale, loc)
        shape = np.where(small, 0.0, shape)

        ## L-矩无效时返回 nan，不抛错打断整批计算
        ## GEV 的形状参数须大于 -1，否则分布无定义
        invalid = (l2 <= 0) | (np.abs(t3) >= 1) | (shape <= -1)
        shape = np.where(invalid, np.nan, shape)
        scale = np.where(invalid, np.nan, scale)
        loc = np.where(invalid, np.nan, loc)

        return shape, scale, loc

    def cdf(self, x, pars, pro_of_zero = 0.0):
        shape, scale, loc = pars

        return self._finish_(stats.genextreme.cdf(x, shape, loc, scale), pro_of_zero)

class Weibull(GEV):
    '''Weibull 分布：GEV 的镜像，L-矩反演复用 GEV 的实现'''

    name = 'Weibull'
    criteria = {'MLE': ('numerical',), 'MM': ('numerical',), 'LMOM': ('closed',)}
    scipy_name, scipy_order = 'weibull_min', (0, 2, 1)

    def _fit_mm_(self, solver):
        return self._numerical_('MM')

    def _fit_lmom_(self, solver):
        '''借助 GEV 的镜像变换：把样本取负后按 GEV 反演，再换回 Weibull 参数'''
        l1, l2, t3 = self._lmom_()

        shape, scale, loc = self._gev_lmom_(-l1, l2, -t3)

        ## 形状参数须为正：为 0 对应 Gumbel 极限（Weibull 无此情形），
        ## 为负说明样本左偏，Weibull 分布无法匹配
        valid = (np.abs(shape) > SHAPE_EPS) & (shape > 0)
        safe = np.where(valid, shape, 1.0)

        c = 1.0 / safe
        beta = scale / safe
        gamma1 = -loc - beta

        return np.where(valid, c, np.nan), np.where(valid, beta,
            np.nan), np.where(valid, gamma1, np.nan)

    def cdf(self, x, pars, pro_of_zero = 0.0):
        shape, scale, loc = pars

        return self._finish_(stats.weibull_min.cdf(x, shape, loc, scale), pro_of_zero)

class Lognormal(DistributionBase):
    '''Lognormal 分布'''

    name = 'Lognormal'
    criteria = {'MLE': ('numerical',), 'MM': ('numerical',), 'LMOM': ('closed',)}
    scipy_name, scipy_order = 'lognorm', (0, 2, 1)

    def _fit_mle_(self, solver):
        return self._numerical_('MLE')

    def _fit_mm_(self, solver):
        return self._numerical_('MM')

    @staticmethod
    def _ln3_tau3_(sig, nodes, weights):
        '''对数正态的 L-偏度 tau3(sigma)！'''
        ## 用 E[e^{sZ}g(Z)] = e^{s^2/2} E[g(Z + s)] 把权重并进指数，
        ## 剩下的被积函数 Phi(s + z)^2 有界光滑，正态权重下高斯积分即可精确求解
        phi = special.ndtr(sig[..., None] + nodes)
        a = np.sum(phi ** 2 * weights, axis = -1)
        c = special.ndtr(sig / np.sqrt(2))

        return (6 * a - 6 * c + 1) / (2 * c - 1)

    def _ln3_sigma_(self, t3):
        '''由样本 L-偏度二分反演对数标准差！'''
        nodes, weights = np.polynomial.hermite_e.hermegauss(64)
        weights = weights / np.sqrt(2 * np.pi)

        ## tau3 在 (0, 1) 上单调增，sigma 到 8 时已饱和到 1
        lo = np.full(np.shape(t3), 1e-6)
        hi = np.full(np.shape(t3), 8.0)

        for _ in range(48):
            mid = 0.5 * (lo + hi)
            low = self._ln3_tau3_(mid, nodes, weights) < t3
            lo = np.where(low, mid, lo)
            hi = np.where(low, hi, mid)

        ## 左偏（tau3 <= 0）或 tau3 触到上界 1，lognormal 都无法匹配
        valid = np.isfinite(t3) & (t3 > 0) & (t3 <
            self._ln3_tau3_(np.array([8.0]), nodes, weights))

        return np.where(valid, 0.5 * (lo + hi), np.nan)

    def _fit_lmom_(self, solver):
        '''闭式反演：tau3 -> 对数标准差，再由一、二阶 L-矩定尺度与位置'''
        l1, l2, t3 = self._lmom_()

        sig = self._ln3_sigma_(t3)
        valid = np.isfinite(sig)
        safe = np.where(valid, sig, 1.0)

        e = np.exp(safe ** 2 / 2)
        beta = e * special.erf(safe / 2)

        scale = l2 / beta
        loc = l1 - scale * e

        return (np.where(valid, safe, np.nan),
                np.where(valid, scale, np.nan),
                np.where(valid, loc, np.nan))

    def cdf(self, x, pars, pro_of_zero = 0.0):
        shape, scale, loc = pars

        return self._finish_(stats.lognorm.cdf(x, shape, loc, scale), pro_of_zero)

class Gumbel(DistributionBase):
    '''Gumbel 分布'''

    name = 'Gumbel'
    criteria = {'MLE': ('numerical',), 'MM': ('numerical',), 'LMOM': ('closed',)}
    scipy_name, scipy_order = 'gumbel_r', (1, 0)

    def _fit_mle_(self, solver):
        return self._numerical_('MLE')

    def _fit_mm_(self, solver):
        return self._numerical_('MM')

    def _fit_lmom_(self, solver):
        l1, l2, _ = self._lmom_()

        scale = l2 / LN2
        loc = l1 - EULER * scale

        return scale, loc

    def cdf(self, x, pars, pro_of_zero = 0.0):
        scale, loc = pars[:2]

        return self._finish_(stats.gumbel_r.cdf(x, loc, scale), pro_of_zero)

class Normal(DistributionBase):
    '''Normal 分布'''

    name = 'Normal'
    criteria = {'MLE': ('numerical',), 'MM': ('numerical',), 'LMOM': ('closed',)}
    scipy_name, scipy_order = 'norm', (1, 0)

    def _fit_mle_(self, solver):
        return self._numerical_('MLE')

    def _fit_mm_(self, solver):
        return self._numerical_('MM')

    def _fit_lmom_(self, solver):
        l1, l2, _ = self._lmom_()

        return l2 * np.sqrt(np.pi), l1

    def cdf(self, x, pars, pro_of_zero = 0.0):
        scale, loc = pars[:2]

        return self._finish_(stats.norm.cdf(x, loc, scale), pro_of_zero)

class Empirical(DistributionBase):
    '''经验分布（Gringorten 绘图位置），无参数'''

    name = 'Empirical'
    criteria = None

    def fit(self, criterion = None, solver = None):
        return None

    def cdf(self, x, pars = None, pro_of_zero = 0.0):
        moved = np.moveaxis(x, self._axis, 0)

        pro = np.full(moved.shape, np.nan)

        for idx in np.ndindex(*moved.shape[1:]):

            values = moved[(slice(None),) + idx]

            valid = np.isfinite(values)
            count = int(valid.sum())

            if count < 2:
                continue

            ## 相同值取平均秩，零值因此得到一致的概率
            ranks = stats.rankdata(values[valid], method = 'average')

            pro[(slice(None),) + idx][valid] = (ranks - 0.44) / (count + 0.12)

        return np.moveaxis(pro, 0, self._axis)