# -*- coding: utf-8 -*-
"""
气候诊断。
"""
from . import np, namedtuple, stats, error, axis_init

class DiagnosisBase:

    def _prepare_(self, data, axis = None):

        data, axis = axis_init(data, axis)

        # 将计算轴移动到第 1 个维度 从而方便计算
        data = np.moveaxis(data, axis, 0)

        # 缺口会让分段量失去意义，直接拦下
        if not np.isfinite(data).all():
            raise error.ClimetError('Homogeneity tests require a series without missing values!')

        return data

class Homogeneity(DiagnosisBase):

    def __init__(self, data, axis = None):

        data = self._prepare_(data, axis)

        self._data = data
        self._n = data.shape[0]

        # 沿计算轴的序号，形状对齐到 (n, 1, 1, ...)
        self._numi = np.arange(1, self._n + 1).reshape((-1,) + (1,) * (data.ndim - 1))

    def Pettitt(self):
        """This function checks homogeneity test using A. N. Pettitt's (1979) method."""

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
        '''This function checks homogeneity test using H. Alexandersson (1986) method.'''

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
        """This function checks homogeneity test using Buishand's methods proposed in T. A. Buishand (1982)."""

        all_methods = ['Q', 'Range', 'LL Ratio', 'U']

        # 旧版拼写，保留兼容
        method = 'LL Ratio' if method == 'LL Ration' else method

        if method not in all_methods:
            raise error.ClimetError(errors = method, all_sels = all_methods)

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
            raise error.ClimetError('MannKendall requires a series without missing values!')

        # 交换维度
        self._data = np.swapaxes(data, 0, axis)
        self._axis = axis

    @staticmethod
    def _ties_term_(data):
        '''逐前缀的并列修正项 Σ t(t − 1)(2t + 5)

        并列既不算大于也不算小于，却会让 S 的真实方差变小。逐前缀维护每个取值
        的出现次数，即可在 O(n) 内把这个修正量累出来，不必回到 O(n²) 的直方图。
        '''
        n = data.shape[0]
        flat = data.reshape(n, -1)
        out = np.zeros((n - 1, flat.shape[1]))

        for j in range(flat.shape[1]):
            counts = {}
            term = 0
            column = flat[:, j].tolist()

            ## 首元素先入账，此后每加一个就更新一次，out[i − 1] 才对应长度 i + 1 的前缀
            counts[column[0]] = 1

            for i in range(1, n):
                value = column[i]
                c = counts.get(value, 0)

                if c:
                    term -= c * (c - 1) * (2 * c + 5)

                c += 1
                counts[value] = c

                term += c * (c - 1) * (2 * c + 5)
                out[i - 1, j] = term

        return out.reshape((n - 1,) + data.shape[1:])

    @staticmethod
    def _divide_(stat, var):
        '''方差为零的前缀（常数段）没有趋势可言，记 0 而不是除出缺失'''
        return np.divide(stat, np.sqrt(var), out = np.zeros(np.shape(stat), dtype = float), where = var > 0)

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
        gt_b = np.cumsum([(data[i] > data[i:]).sum(axis = 0) for i in -(numi + 1)], axis = 0)
        lt_b = np.cumsum([(data[i] < data[i:]).sum(axis = 0) for i in -(numi + 1)], axis = 0)
        ubk = np.concatenate([full, -self._divide_(gt_b - lt_b, var_b)])[::-1]
        ubk = np.swapaxes(ubk, 0, axis)

        return res(ufk, ubk)


class Permutation(DiagnosisBase):
    '''置换检验：把实测统计量放进重排样本的零分布里定 p 值'''

    ## 检验名 -> (Homogeneity 上的方法名, 统计量字段)
    _TESTS = {'Pettitt': ('Pettitt', 'u_max'),
              'SNHT': ('SNHT', 'MAXT'),
              'Buishand': ('Buishand', None)}

    def __init__(self, data, axis = None, test = 'Pettitt', method = 'Q', n_sim = 1000, seed = None):

        self._data = self._prepare_(data, axis)
        self._test = test
        self._method = method
        self._n_sim = n_sim
        self._seed = seed

        self._check_()

    def _check_(self):
        '''校验检验名与重排次数'''
        if self._test not in self._TESTS:
            raise error.ClimetError(errors = self._test, all_sels = self._TESTS.keys())

        if self._n_sim < 1:
            raise error.ClimetError('The number of permutations should be a positive integer!')

    def _stat_of_(self, arr):
        '''单个样本的检验统计量及其所在位置'''
        name, field = self._TESTS[self._test]

        obj = Homogeneity(arr, 0)

        res = obj.Buishand(self._method) if self._test == 'Buishand' else getattr(obj, name)()

        return getattr(res, field if field else res._fields[0]), res.loc

    def calculate(self):
        '''模板：实测统计量 -> 重排零分布 -> p 值'''
        obs, loc = self._stat_of_(self._data)

        rng = np.random.default_rng(self._seed)

        count = np.zeros(np.shape(obs), dtype = int)
        for _ in range(self._n_sim):
            idx = rng.random(self._data.shape).argsort(axis = 0)
            count += self._stat_of_(np.take_along_axis(self._data, idx, axis = 0))[0] >= obs

        res = namedtuple('PValue', ['p', 'stat', 'loc'])

        return res((count + 1) / (self._n_sim + 1), obs, loc)
