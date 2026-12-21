# -*- coding: utf-8 -*-
'''
气候诊断。
'''
from . import np, namedtuple, stats, error, axis_init

class DiagnosisBase:

    def _prepare_(self, data, axis = None):

        data, axis = axis_init(data, axis)

        # 将计算轴移动到第 1 个维度 从而方便计算
        data = np.moveaxis(data, axis, 0)

        # 缺口会让分段量失去意义，直接拦下
        if not np.isfinite(data).all():
            raise error.FieldError('Homogeneity tests require a series without '
                'missing values!')

        return data

class Homogeneity(DiagnosisBase):

    def __init__(self, data, axis = None):

        data = self._prepare_(data, axis)

        self._data = data
        self._n = data.shape[0]

        # 沿计算轴的序号，形状对齐到 (n, 1, 1, ...)
        self._numi = np.arange(1, self._n + 1).reshape((-1,) + (1,) * (data.ndim - 1))

    def Pettitt(self):
        '''
        This function checks homogeneity test using A. N. Pettitt's (1979) method.
        '''

        rd = stats.rankdata(self._data, axis = 0)

        s = rd.cumsum(axis = 0)[:-1]

        nuni = self._numi[:-1]

        u0 = np.abs(2 * s - nuni * (self._n + 1))

        umax = u0.max(axis = 0)
        loc = u0.argmax(axis = 0) + 1

        p = np.clip(2 * np.exp((-6 * umax ** 2) / (self._n ** 3 + self._n ** 2)), 0, 1)

        res = namedtuple('Pettitt', ['u_max', 'loc', 'p'])

        return res(umax, loc, p)

    def SNHT(self):
        '''
        This function checks homogeneity test using H. Alexandersson (1986) method.
        '''

        n = self._n

        s = self._data.cumsum(axis = 0)[:-1]
        rs = self._data[::-1].cumsum(axis = 0)[:-1]

        numi = self._numi[:-1]
        numir = np.arange(n - 1, 0, -1).reshape((-1,) + (1,) * (self._data.ndim - 1))

        Mean = self._data.mean(axis = 0)
        vstd = self._data.std(ddof = 1, axis = 0)

        z1 = (s - numi * Mean) / vstd / numi

        z2 = (rs[::-1] - numir * Mean) / vstd / (n - numi)

        t = numi * z1 ** 2 + (n - numi) * z2 ** 2

        t_max = t.max(axis = 0)
        loc = t.argmax(axis = 0) + 1

        res = namedtuple('SNHT', ['MAXT', 'loc'])

        return res(t_max, loc)

    def Buishand(self, method = 'Q'):
        '''
        This function checks homogeneity test using Buishand's methods proposed in T. A.
        Buishand (1982).
        '''

        all_methods = ['Q', 'Range', 'LL Ratio', 'U']

        # 旧版拼写，保留兼容
        method = 'LL Ratio' if method == 'LL Ration' else method

        if method not in all_methods:
            raise error.ParameterError(errors = method, all_sels = all_methods)

        # 四个变体共用的前置量：去均值的累积偏差，及其按总体标准差（ddof = 0）的标准化
        s = self._data.cumsum(axis = 0) - self._numi * self._data.mean(axis = 0)
        s_std = s / self._data.std(axis = 0)

        if method == 'Q':
            return self._buishand_q_(s, s_std)
        elif method == 'Range':
            return self._buishand_range_(s, s_std)
        elif method == 'LL Ratio':
            return self._buishand_llr_(s, s_std)
        else:
            return self._buishand_u_(s, s_std)

    def _buishand_q_(self, s, s_std):
        '''Buishand's Q.'''

        q0 = np.abs(s_std)

        res = namedtuple('BuishandQ', ['Q', 'loc'])

        return res(q0.max(axis = 0) / np.sqrt(self._n), q0.argmax(axis = 0) + 1)

    def _buishand_range_(self, s, s_std):
        '''Buishand's range.'''

        r = np.ptp(s_std, axis = 0) / np.sqrt(self._n)
        loc = np.abs(s).argmax(axis = 0) + 1

        res = namedtuple('BuishandRange', ['R', 'loc'])

        return res(r, loc)

    def _buishand_llr_(self, s, s_std):
        '''Buishand's likelihood ratio.'''

        numi = self._numi[:-1]

        v0 = s_std[:-1] / (numi * (self._n - numi)) ** 0.5

        v = np.abs(v0).max(axis = 0)
        loc = np.abs(s).argmax(axis = 0) + 1

        res = namedtuple('BuishandLLR', ['V', 'loc'])

        return res(v, loc)

    def _buishand_u_(self, s, s_std):
        '''Buishand's U.'''

        n = self._n

        u = (s_std[:n - 1] ** 2).sum(axis = 0) / (n * (n + 1))

        loc = np.abs(s).argmax(axis = 0) + 1

        res = namedtuple('BuishandU', ['U', 'loc'])

        return res(u, loc)


class MannKendallTest:

    def __init__(self, data, axis = None):

        data, axis = axis_init(data, axis)

        # NaN 参与 > 比较恒为 False，会被当成“最小值”静默参与统计，必须先拦下
        if not np.isfinite(data).all():
            raise error.FieldError('MannKendall requires a series without missing '
                'values!')

        # 交换维度
        self._data = np.swapaxes(data, 0, axis)
        self._axis = axis

    @staticmethod
    def _ties_term_(data):
        '''逐前缀的并列修正项 Σ t(t − 1)(2t + 5)，用排序加一次前缀和算出。'''
        n = data.shape[0]
        flat = data.reshape(n, -1)

        out = np.zeros((n - 1, flat.shape[1]))

        ## 分块，避免一次性为全部格点开临时数组
        block_size = 1024

        pos = np.arange(n)[:, None]

        for lo in range(0, flat.shape[1], block_size):

            block = flat[:, lo:lo + block_size]
            cols = block.shape[1]

            idx = np.argsort(block, axis = 0, kind = 'stable')
            srt = np.take_along_axis(block, idx, axis = 0)

            ## 同值段的首行之外都标记为“与上一个相同”
            same = np.zeros((n, cols), dtype = bool)
            same[1:] = srt[1:] == srt[:-1]

            ## 段起点向下的最大值传播，得到每个位置的段首位置，相减即段内第几个
            starts = np.maximum.accumulate(np.where(same, 0, pos), axis = 0)
            c = pos - starts + 1

            ## f(c) − f(c − 1) 是该次出现带来的并列增量
            f = lambda k: k * (k - 1) * (2 * k + 5)
            delta = f(c) - f(c - 1)

            contrib = np.zeros((n, cols))
            np.put_along_axis(contrib, idx, delta, axis = 0)

            ## 前缀长度 1 的修正恒为 0，从长度 2 开始取
            out[:, lo:lo + cols] = np.cumsum(contrib, axis = 0)[1:]

        return out.reshape((n - 1,) + data.shape[1:])

    @staticmethod
    def _divide_(stat, var):
        '''方差为零的前缀（常数段）没有趋势可言，记 0 而不是除出缺失'''
        return np.divide(stat, np.sqrt(var),
            out = np.zeros(np.shape(stat), dtype = float), where = var > 0)

    def calculate(self):

        data = self._data
        axis = self._axis

        # 生成具名元组
        res = namedtuple('MKMutationTest', ['UFk', 'UBk'])

        shp = list(data.shape)
        if shp[0] <= 2:
            return res(np.full(shp, 0), np.full(shp, 0))

        n = shp[0]

        exa = list(range(1, data.ndim))
        numi = np.arange(1, n)
        # 无并列时的方差；并列按前缀各自扣减，正反向各算一次（前缀方向相反）
        var0 = np.expand_dims((numi + 1) * numi * (2 * (numi + 1) + 5) / 18, exa)
        var_f = var0 - self._ties_term_(data) / 18
        var_b = var0 - self._ties_term_(data[::-1]) / 18

        # 填充数组
        shp[0] = 1
        full = np.full(shp, 0)

        # 正向：S 取大于数减小于数，期望为 0
        gt = np.cumsum([(data[i] > data[:i]).sum(axis = 0) for i in numi], axis = 0)
        lt = np.cumsum([(data[i] < data[:i]).sum(axis = 0) for i in numi], axis = 0)
        ufk = np.concatenate([full, self._divide_(gt - lt, var_f)])
        ufk = np.swapaxes(ufk, 0, axis)

        # 逆向
        gt_b = np.cumsum([(data[i] > data[i:]).sum(axis = 0) for i in -(numi + 1)],
            axis = 0)
        lt_b = np.cumsum([(data[i] < data[i:]).sum(axis = 0) for i in -(numi + 1)],
            axis = 0)
        ubk = np.concatenate([full, -self._divide_(gt_b - lt_b, var_b)])[::-1]
        ubk = np.swapaxes(ubk, 0, axis)

        return res(ufk, ubk)


class Permutation(DiagnosisBase):
    '''置换检验：把实测统计量放进重排样本的零分布里定 p 值'''

    ## 检验名 -> (Homogeneity 上的方法名, 统计量字段)
    _TESTS = {'Pettitt': ('Pettitt', 'u_max'),
              'SNHT': ('SNHT', 'MAXT'),
              'Buishand': ('Buishand', None)}

    def __init__(self, data, axis = None, test = 'Pettitt', method = 'Q', n_sim = 1000,
        seed = None):

        self._data = self._prepare_(data, axis)
        self._test = test
        self._method = method
        self._n_sim = n_sim
        self._seed = seed

        self._check_()

    def _check_(self):
        '''校验检验名与重排次数'''
        if self._test not in self._TESTS:
            raise error.ParameterError(
                errors = self._test, all_sels = self._TESTS.keys())

        if self._n_sim < 1:
            raise error.ParameterError(
                'The number of permutations should be a positive integer!')

    def _stat_of_(self, arr):
        '''单个样本的检验统计量及其所在位置'''
        name, field = self._TESTS[self._test]

        obj = Homogeneity(arr, 0)

        res = obj.Buishand(self._method) if self._test == 'Buishand' else getattr(obj,
            name)()

        return getattr(res, field if field else res._fields[0]), res.loc

    def calculate(self):
        '''模板：实测统计量 -> 重排零分布 -> p 值'''
        obs, loc = self._stat_of_(self._data)

        rng = np.random.default_rng(self._seed)

        count = np.zeros(np.shape(obs), dtype = int)
        for _ in range(self._n_sim):
            idx = rng.random(self._data.shape).argsort(axis = 0)
            count += self._stat_of_(
                np.take_along_axis(self._data, idx, axis = 0))[0] >= obs

        res = namedtuple('PValue', ['p', 'stat', 'loc'])

        return res((count + 1) / (self._n_sim + 1), obs, loc)


class SenSlope(DiagnosisBase):
    '''Sen 斜率（Theil-Sen）：点对斜率的中位数，并给出经验置信区间'''

    def __init__(self, data, axis = None, confidence = 0.95):

        self._data = self._prepare_(data, axis)
        self._n = self._data.shape[0]
        self._confidence = confidence

    def calculate(self):

        data = self._data
        n = self._n

        if n < 3:
            raise error.FieldError('Sen slope requires at least 3 observations!')

        ## 点对斜率 (y_j − y_i) / (j − i)，j > i，共 n(n − 1) / 2 个点对
        i, j = np.triu_indices(n, 1)

        dx = (j - i).astype(float)
        dx = dx.reshape((-1,) + (1,) * (data.ndim - 1))

        slopes = (data[j] - data[i]) / dx

        slope = np.median(slopes, axis = 0)

        ## 置信区间：按 Sen (1968)，把 S 的方差换算成有序斜率的序位偏移量
        offset = stats.norm.ppf(1 -
            (1 - self._confidence) / 2) * np.sqrt(self._var_s_())

        lower, upper = self._bounds_(np.sort(slopes, axis = 0), offset)

        res = namedtuple('SenSlope', ['slope', 'lower', 'upper'])

        return res(slope, lower, upper)

    def _var_s_(self):
        '''Kendall 的 S 统计量方差，含并列修正'''
        n = self._n
        flat = self._data.reshape(n, -1)

        var = np.empty(flat.shape[1])

        for col in range(flat.shape[1]):
            _, counts = np.unique(flat[:, col], return_counts = True)
            ties = (counts * (counts - 1) * (2 * counts + 5)).sum()
            var[col] = (n * (n - 1) * (2 * n + 5) - ties) / 18

        return var.reshape(self._data.shape[1:])

    def _bounds_(self, ordered, offset):
        '''按序位偏移量取有序斜率的上下界'''
        total = ordered.shape[0]

        lower = np.empty(ordered.shape[1:])
        upper = np.empty(ordered.shape[1:])

        for idx in np.ndindex(ordered.shape[1:]):

            ## 序位从 0 起，越界时退化为最小 / 最大斜率
            lo = int(np.floor((total - offset[idx]) / 2))
            hi = int(np.ceil((total + offset[idx]) / 2))

            lo = min(max(lo, 0), total - 1)
            hi = min(max(hi, 0), total - 1)

            col = ordered[(slice(None),) + idx]
            lower[idx] = col[lo]
            upper[idx] = col[hi]

        return lower, upper


class LinearTrend(DiagnosisBase):
    '''最小二乘线性趋势：斜率、截距与 t 检验 p 值'''

    def __init__(self, data, axis = None):

        self._data = self._prepare_(data, axis)
        self._n = self._data.shape[0]

    def calculate(self):

        data = self._data
        n = self._n

        if n < 3:
            raise error.FieldError('Linear trend requires at least 3 observations!')

        exa = (1,) * (data.ndim - 1)

        x = np.arange(n, dtype = float)
        xr = x.reshape((-1,) + exa)

        xm = x.mean()
        ym = data.mean(axis = 0)

        dx = xr - xm

        sxx = (dx ** 2).sum()
        sxy = (dx * (data - ym)).sum(axis = 0)

        slope = sxy / sxx
        intercept = ym - slope * xm

        ## 残差方差按 n − 2 个自由度估，常数列的斜率为 0 时标准误为 0，p 记缺失
        resid = data - (intercept + slope * xr)
        s2 = (resid ** 2).sum(axis = 0) / (n - 2)

        se = np.sqrt(s2 / sxx)
        t = np.divide(slope, se, out = np.full(np.shape(slope), np.nan), where = se > 0)

        p = 2 * stats.t.sf(np.abs(t), n - 2)

        res = namedtuple('LinearTrend', ['slope', 'intercept', 't', 'p'])

        return res(slope, intercept, t, p)


class MannKendallTrend(DiagnosisBase):
    '''Mann-Kendall 趋势检验：S 统计量、标准化 Z 与 p，可选预白化处理自相关'''

    ## 预白化方式：None 直接检验，'TFPW' 为 von Storch 原版，'modified' 为 Yue & Wang 修正版
    _METHODS = (None, 'TFPW', 'modified')

    def __init__(self, data, axis = None, method = None, threshold = 0.1):

        self._data = self._prepare_(data, axis)
        self._n = self._data.shape[0]

        if method not in self._METHODS:
            raise error.ParameterError(errors = method, all_sels = self._METHODS)

        if not (0 <= threshold < 1):
            raise error.ParameterError('The lag-1 autocorrelation threshold should be '
                'within 0 ~ 1!')

        self._method = method
        self._threshold = threshold

    def _sen_slope_(self, data):
        '''Sen 斜率，作为预白化时的去趋势量'''
        n = data.shape[0]
        i, j = np.triu_indices(n, 1)
        dx = (j - i).astype(float).reshape((-1,) + (1,) * (data.ndim - 1))

        return np.median((data[j] - data[i]) / dx, axis = 0)

    def _lag1_(self, data):
        '''lag-1 自相关系数，常数列记 0'''
        y = data - data.mean(axis = 0)

        num = (y[1:] * y[:-1]).sum(axis = 0)
        den = (y * y).sum(axis = 0)

        return np.divide(num, den, out = np.zeros(np.shape(num)), where = den > 0)

    def _prewhiten_(self, data):
        '''去趋势、白化、再按所选方式还原趋势；自相关不显著时原样返回'''
        n = data.shape[0]
        slope = self._sen_slope_(data)

        t = np.arange(n, dtype = float).reshape((-1,) + (1,) * (data.ndim - 1))

        detr = data - slope * t
        r1 = self._lag1_(detr)

        # 自相关低于阈值时不白化，避免无谓地损失一个样本
        if np.all(np.abs(r1) <= self._threshold):
            return data, slope, r1

        white = detr[1:] - r1 * detr[:-1]

        ## Yue & Wang (2004)：白化会把趋势幅度压缩到原来的 (1 − r1) / (1 + r1)
        if self._method == 'modified':
            slope = slope * (1 - r1) / (1 + r1)

        return white + slope * t[1:], slope, r1

    def _s_(self, data):
        '''S 统计量 Σ_{i<j} sign(x_j − x_i)，逐点累加，避免一次性构造 n² 矩阵'''
        n = data.shape[0]

        s = np.zeros(data.shape[1:], dtype = float)

        for i in range(n - 1):
            s += np.sign(data[i + 1:] - data[i]).sum(axis = 0)

        return s

    def calculate(self):

        data = self._data

        if self._n < 3:
            raise error.FieldError('Mann-Kendall trend test requires at least 3 '
                'observations!')

        t = np.arange(data.shape[0],
            dtype = float).reshape((-1,) + (1,) * (data.ndim - 1))

        if self._method is None:
            series = data
            slope = self._sen_slope_(data)

            ## 自相关一律按去趋势后的残差估，否则趋势本身会被当成序列相关
            r1 = self._lag1_(data - slope * t)
        else:
            series, slope, r1 = self._prewhiten_(data)

        n = series.shape[0]

        s = self._s_(series)

        ## 无并列时的方差，并列按 Σ t(t − 1)(2t + 5) 逐列扣减
        var = np.full(np.shape(s), n * (n - 1) * (2 * n + 5) / 18)

        flat = series.reshape(n, -1)
        for col in range(flat.shape[1]):
            _, counts = np.unique(flat[:, col], return_counts = True)
            var.flat[col] -= (counts * (counts - 1) * (2 * counts + 5)).sum() / 18

        root = np.sqrt(var)
        legal = np.where(var > 0, root, 1)

        z = np.zeros(np.shape(s))
        z = np.where((s > 0) & (var > 0), (s - 1) / legal, z)
        z = np.where((s < 0) & (var > 0), (s + 1) / legal, z)

        p = 2 * stats.norm.sf(np.abs(z))

        res = namedtuple('MannKendallTrend', ['S', 'Z', 'p', 'slope', 'lag1'])

        return res(s, z, p, slope, r1)


class MultiChangePoint(DiagnosisBase):
    '''多突变点检测：二分递归，Pettitt 定最强点，p 值决定是否继续分段'''

    def __init__(self, data, axis = None, alpha = 0.05, min_size = 10,
        max_segments = None):

        self._data = self._prepare_(data, axis)
        self._n = self._data.shape[0]

        if not (0 < alpha < 1):
            raise error.ParameterError(
                'The significance level alpha should be within 0 ~ 1!')

        if min_size < 2:
            raise error.ParameterError(
                'The minimum segment length should be at least 2!')

        if max_segments is not None and max_segments < 1:
            raise error.ParameterError(
                'The maximum number of change points should be a positive integer!')

        self._alpha = alpha
        self._min_size = int(min_size)
        self._max_segments = max_segments

    def _split_(self, arr, offset, locs, ps):
        '''在当前段上找最强突变点，满足条件则记下并向两侧递归'''
        n = arr.shape[0]

        ## 段太短、或已达段数上限，都不再往下分
        if n < 2 * self._min_size:
            return

        if self._max_segments is not None and len(locs) >= self._max_segments:
            return

        res = Homogeneity(arr, 0).Pettitt()

        if not res.p < self._alpha:
            return

        k = int(res.loc)

        ## 突变点两侧都必须满足最短段长，否则这个点位不可用
        if k < self._min_size or n - k < self._min_size:
            return

        locs.append(offset + k)
        ps.append(float(res.p))

        self._split_(arr[:k], offset, locs, ps)
        self._split_(arr[k:], offset + k, locs, ps)

    def calculate(self):

        data = self._data
        n = self._n

        if n < 2 * self._min_size:
            raise error.FieldError('Multi change point detection requires at least %d '
                'observations!' % (2 * self._min_size))

        res = namedtuple('MultiChangePoint', ['loc', 'p', 'bounds'])

        ## 单序列直接给数组，多维数据每个位置给一条序列的结果
        if data.ndim == 1:

            locs, ps = [], []
            self._split_(data, 0, locs, ps)

            order = np.argsort(locs)

            loc = np.array(locs, dtype = int)[order]
            p = np.array(ps, dtype = float)[order]

            return res(loc, p, np.concatenate(([0], loc, [n])).astype(int))

        loc = np.empty(data.shape[1:], dtype = object)
        p = np.empty(data.shape[1:], dtype = object)
        bounds = np.empty(data.shape[1:], dtype = object)

        for idx in np.ndindex(data.shape[1:]):

            locs, ps = [], []
            self._split_(data[(slice(None),) + idx], 0, locs, ps)

            ## 递归先记父级再记子级，按位置排序才是时间顺序
            order = np.argsort(locs)

            loc[idx] = np.array(locs, dtype = int)[order]
            p[idx] = np.array(ps, dtype = float)[order]
            bounds[idx] = np.concatenate(([0], loc[idx], [n])).astype(int)

        return res(loc, p, bounds)
