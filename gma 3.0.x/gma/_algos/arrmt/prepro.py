# -*- coding: utf-8 -*-
"""
数据预处理：缺失值插补。
"""

from . import np, error, pd, to_numeric_array, _unmask_values_, axes_init, keep_iterable


class FillValues:
    '''缺失值插补。'''

    def __init__(self, data, nodatas = None, method = 'linear', axis = None, **kwargs):

        # 格式化填充值：默认只把 +inf 当作缺失
        if nodatas is None:
            nodatas = [np.inf]
        nodatas = np.unique(to_numeric_array(keep_iterable(nodatas)))

        data = _unmask_values_(to_numeric_array(data))
        data, axes = axes_init(data, axis)

        # 整型与复数无法承载 NaN，统一转浮点；浮点拷贝一份，避免原地改写调用方数组
        if data.dtype.kind in ('i', 'c'):
            data = data.astype(float)
        else:
            data = data.copy()
        data[np.isin(data, nodatas)] = np.nan

        self._data = data
        self._axes = axes
        self._method = method
        self._kwargs = kwargs

    def _limit_direction_(self):
        '''边缘填充方向：单侧填充时只向前补，其余两侧都补'''
        return 'forward' if self._method == 'pad' else 'both'

    def _fill_axis_(self, data, axis):
        '''沿单根轴插补缺失值。'''
        shape = data.shape

        # 插补按列进行，多维数据先把计算轴换到第 0 轴再展平
        if data.ndim >= 2:
            data = np.swapaxes(data, 0, axis)
            s0 = data.shape
            data = data.reshape((s0[0], np.prod(s0[1:])))

        # 多项式与样条插值需要阶数，未指定时取三阶
        kwargs = dict(self._kwargs)
        if self._method in ('polynomial', 'spline') and 'order' not in kwargs:
            kwargs['order'] = 3

        try:
            df = pd.DataFrame(data).interpolate(method = self._method,
                                                limit_direction = self._limit_direction_(), **kwargs)
        except Exception as E:
            raise error.ArrmtError(str(E)) from None

        # 首尾插不上的位置用最近的有效值补齐
        if df.isna().values.any():
            df = df.ffill()
            df = df.bfill()

        data = df.to_numpy(copy = True)

        if len(shape) >= 2:
            data = np.swapaxes(data.reshape(s0), 0, axis)

        return data.reshape(shape)

    def fill(self):
        '''按指定方法插补缺失值。'''
        data = self._data

        # 多轴时逐轴依次插补
        for axis in self._axes:
            data = self._fill_axis_(data, axis)

        return data
