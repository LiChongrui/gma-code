# -*- coding: utf-8 -*-
'''
精度评估：误差指标与相关系数。
'''

from . import (np, namedtuple, error, stats, to_numeric_array,
    to_num_arrays_with_same_shape,
               axis_init, _unmask_values_)


class EvaluationBase:
    def __init__(self, real, pred, axis = None):
        real, self._axis = axis_init(_unmask_values_(to_numeric_array(real)), axis)
        if axis is None:
            # 与 real 同步压平，避免两者形状不一致
            pred = to_numeric_array(pred).flatten()

        pred = _unmask_values_(pred)

        self._real, self._pred = to_num_arrays_with_same_shape(real, pred)
        self._real = self._real.astype(float)
        self._pred = self._pred.astype(float)

        # 成对剔除缺失：任一侧缺失，则该位置不参与计算
        valid = np.isfinite(self._real) & np.isfinite(self._pred)
        self._real = np.where(valid, self._real, np.nan)
        self._pred = np.where(valid, self._pred, np.nan)

        self._shape = self._real.shape

    def _count_(self, data):
        '''沿计算轴的有效样本数'''
        return np.sum(np.isfinite(data), axis = self._axis)

    def _sum_(self, data):
        '''沿计算轴的缺失值相容求和'''
        return np.nansum(data, axis = self._axis)

    def _mean_(self, data):
        '''沿计算轴的缺失值相容平均'''
        count = self._count_(data)
        return self._sum_(data) / np.where(count == 0, np.nan, count)

    def _get_corr_method_(self, method = 'pearson'):

        all_method = {'pearson': 'pearsonr',
                      'kendall': 'kendalltau',
                      'spearman': 'spearmanr'}
        m = all_method.get(method, None)
        if m:
            return getattr(stats, m)
        else:
            raise error.ParameterError(
                errors = method, all_sels = list(all_method.keys()))

class Evaluation(EvaluationBase):
    '''数据评估。'''
    def __init__(self, real, pred, axis = None):
        super().__init__(real, pred, axis)

    def rmse(self):
        '''均方根误差'''
        return np.sqrt(self._mean_((self._real - self._pred)**2))

    def nrmse(self):
        '''归一化均方根误差'''
        return self.rmse() / self._mean_(self._real)

    def d(self):
        '''D指标'''
        d_up = self._sum_((self._pred - self._real)**2)
        mavg = np.expand_dims(self._mean_(self._real), self._axis)
        d_down = self._sum_(
            (np.absolute(self._pred - mavg) + np.absolute(self._real - mavg))**2)
        return 1 - d_up / d_down

    def corrcoef(self, method = 'pearson'):
        '''相关系数和显著性水平。'''
        stats_fun = self._get_corr_method_(method)

        shape = list(self._shape)
        shape[self._axis] = 1
        out_corr = np.zeros(shape)
        our_p = np.zeros(shape)

        for index in np.ndindex(*shape):
            slice_loc = list(index)
            slice_loc[self._axis] = slice(self._shape[self._axis])
            d_real = self._real[tuple(slice_loc)]
            d_pred = self._pred[tuple(slice_loc)]

            # 成对剔除缺失
            valid = np.isfinite(d_real) & np.isfinite(d_pred)
            d_real, d_pred = d_real[valid], d_pred[valid]

            if d_real.size < 2 or len(np.unique(d_real)) == 1 or len(
                np.unique(d_pred)) == 1:
                out_corr[index], our_p[index] = np.nan, np.nan
            else:
                out_corr[index], our_p[index] = stats_fun(d_real, d_pred)

        res = namedtuple('corrcoef', ['value', 'p'])

        # 沿计算轴保留维度语义，不做 squeeze
        return res(np.take(out_corr, 0, axis = self._axis),
            np.take(our_p, 0, axis = self._axis))

    def r2(self):
        '''决定系数'''
        sse = self._sum_((self._pred - self._real)**2)
        vmean = np.expand_dims(self._mean_(self._real), self._axis)

        sst = self._sum_((self._real - vmean)**2)

        # 真值恒定时总平方和为 0，按常规约定取值：完美预测记 1，否则记 0
        const = sst == 0
        res = 1 - sse / np.where(const, 1, sst)

        return np.where(const, np.where(sse == 0, 1.0, 0.0), res)

    def mae(self):
        '''平均绝对误差'''
        return self._mean_(np.absolute(self._real - self._pred))

