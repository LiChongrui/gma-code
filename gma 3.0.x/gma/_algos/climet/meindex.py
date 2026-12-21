# -*- coding: utf-8 -*-
'''
气象指数。
'''

from . import np, to_numeric_array, to_num_arrays_with_same_shape, error

class MoistureIndexBase:
    ''' 降水-蒸散 指数的公共框架：降水与蒸散的对齐、计算轴处理 '''

    def _prepare_(self, pre, et0, axis = None):
        '''对齐降水与蒸散，并把计算轴移到第 1 维'''
        pre, et0 = to_num_arrays_with_same_shape(pre, et0)

        if axis is None:
            pre, et0 = pre.flatten(), et0.flatten()
            base_axis = 0
        else:
            pre, et0 = pre.swapaxes(0, axis), et0.swapaxes(0, axis)
            base_axis = axis

        return pre, et0, base_axis

    def _calc_(self):
        '''核心计算，由子类实现！'''
        raise NotImplementedError

    def calculate(self):
        '''模板：核心计算，并把结果的计算轴还原'''
        return self._calc_().swapaxes(0, self._base_axis)

class CropWaterDeficit(MoistureIndexBase):
    ''' 作物缺水指数（CWDI） '''

    def __init__(self, pre, et0, axis = None, weights = [0.1, 0.15, 0.2, 0.25, 0.3],
        duration_per_weight = 10):

        self._pre, self._et0, self._base_axis = self._prepare_(pre, et0, axis)
        self._shape = self._pre.shape

        self._weights = to_numeric_array(weights).flatten()
        self._duration_per_weight = duration_per_weight

        self._check_()

    def _check_(self):
        '''检查权重与统计时长，并确定每个计算单元所需的数据长度'''
        if isinstance(self._duration_per_weight,
            (int, np.integer)) is False or self._duration_per_weight < 1:
            raise error.ParameterError('The duration per weight should be a positive '
                'integer!')

        if self._weights.size == 0:
            raise error.ParameterError('At least one weight is required!')

        if not np.isfinite(self._weights).all():
            raise error.ParameterError('The weights should be finite numbers!')

        if (self._weights < 0).any():
            raise error.ParameterError('The weights should not be negative!')

        if not np.isclose(self._weights.sum(), 1):
            raise error.ParameterError(
                'The sum of weights should be 1, but %s was given!'
                % self._weights.sum())

        ## 每个计算单元所需的数据长度（0轴上）
        self._x_len = self._weights.size * self._duration_per_weight

        # 一个计算单元都用不满时全部结果都是缺口，直接拦下而不是静默返回空值
        if self._x_len > self._shape[0]:
            raise error.FieldError('CWDI requires at least %d values along the '
                'calculated axis, but only %d were provided!' % (self._x_len,
                                                                 self._shape[0]))

    def _group_sum_(self, arr, i, d_end):
        '''把 [i, d_end) 段按统计时长分组求和'''
        seg = arr[i:d_end]
        shp = (seg.shape[0] // self._duration_per_weight, self._duration_per_weight,
            *seg.shape[1:])

        return seg.reshape(shp).sum(axis = 1)

    def _deficit_(self, c_pre, c_et0):
        '''单组缺水率（%），负值（降水超出需求）截断为 0'''
        res = (1 - c_pre / c_et0) * 100
        res[res < 0] = 0

        return res

    def _weighted_(self, i_cwdi):
        '''按权重合成 CWDI'''
        nw = self._weights.size
        shp = (i_cwdi.shape[0] // nw, nw, *i_cwdi.shape[1:])

        i_cwdi = i_cwdi.reshape(shp)
        d_weights = self._weights[None, :, *([None] * (i_cwdi.ndim - 2))]

        return (i_cwdi * d_weights).sum(axis = 1)

    def _calc_(self):
        '''计算 CWDI！'''
        x_len = self._x_len

        ## 输出数组
        res = np.full(self._shape, np.nan)

        ## 循环 x_len 次，计算每个位置的结果
        for i in range(x_len):

            ## 每 x_len 个数据为一组，末尾不足 x_len 的数据本轮计算时被丢弃
            d_num = (self._shape[0] - i) % x_len
            d_end = self._shape[0] - d_num

            ## 每 duration_per_weight 个数据为一组，计算累加值
            c_pre = self._group_sum_(self._pre, i, d_end)
            c_et0 = self._group_sum_(self._et0, i, d_end)

            ## 单组缺水率，再每 len(weights) 个数据为一组计算 cwdi
            res[(i + x_len - 1)::x_len] = self._weighted_(self._deficit_(c_pre, c_et0))

        return res
