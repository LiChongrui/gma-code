# -*- coding: utf-8 -*-
'''
数据增强：拉伸与数据矫正。
'''

from . import np, error

class EnhanceBase:

    def __init__(self, data, ignore_value = None):

        if ignore_value is None:
            self._data = np.ma.masked_array(data)
            self._ignore_value = None
        else:
            if not np.isfinite(ignore_value):
                self._data = np.ma.masked_invalid(data)
            else:
                self._data = np.ma.masked_values(data, ignore_value)

            self._ignore_value = ignore_value

        self._dtype = self._data.dtype

    def _valid_data_(self):
        '''有效值（排除被屏蔽的值）'''
        return self._data.data[~np.ma.getmaskarray(self._data)]

    def _minmax_(self):
        '''有效值的最小值与最大值'''
        valid = self._valid_data_()
        if valid.size == 0:
            return np.nan, np.nan
        return np.nanmin(valid), np.nanmax(valid)

    def _restore_(self, data):
        '''还原缺失值：缺失位置保持原值（NaN 或 ignore_value）'''
        out = np.ma.getdata(data).copy()
        mask = np.ma.getmaskarray(self._data)
        if mask.any():
            out[mask] = self._data.data[mask]
        return out

class Stretch(EnhanceBase):
    '''数据拉伸'''
    def __init__(self, data, min_label = None, max_label = None, ignore_value = None):

        super().__init__(data, ignore_value)

        vmin, vmax = self._minmax_()

        if max_label is None:
            self._max_label = vmax
        else:
            self._max_label = max_label

        if min_label is None:
            self._min_label = vmin
        else:
            self._min_label = min_label

    def _linear_(self, vmin, vmax):
        '''线性拉伸'''
        # 拉伸端点无效（如全部缺失）或退化（常量影像）时保持原值
        if not (np.isfinite(vmin) and np.isfinite(vmax)) or vmax == vmin:
            return self._data.data.copy().astype(self._dtype)

        out = (self._data - vmin) / (vmax - vmin) * (self._max_label -
            self._min_label) + self._min_label

        out = np.clip(out, self._min_label, self._max_label)

        return self._restore_(out).astype(self._dtype)

    def percentage(self, min_per = 5, max_per = 95):
        '''百分比截断。'''

        if not 0 <= min_per <= max_per <= 100:
            raise error.ParameterError(f'The percentage must satisfy 0 <= min_per <= '
                f'max_per <= 100! Set value: ' f'{min_per}, {max_per}!')

        sel_d = self._valid_data_()

        if sel_d.size == 0:
            return self._data.data.copy().astype(self._dtype)

        vmin = np.nanpercentile(sel_d, min_per)
        vmax = np.nanpercentile(sel_d, max_per)

        return self._linear_(vmin, vmax)

    def std(self, num_of_std = 2):
        '''标准差拉伸'''
        if isinstance(num_of_std,
            (int, float, np.integer, np.floating)) is False or num_of_std < 0:
            raise error.ParameterError(f'The number of standard deviations must be a '
                f'non-negative real number! Set ' f'value: {num_of_std}!')

        valid = self._valid_data_()
        if valid.size == 0:
            return self._data.data.copy().astype(self._dtype)

        vmean = np.nanmean(valid)
        vstd = np.nanstd(valid)

        return self._linear_(vmean - vstd * num_of_std, vmean + vstd * num_of_std)

    def max_min(self, vmin = None, vmax = None):
        '''最大值最小值。'''
        dmin, dmax = self._minmax_()
        vmin = dmin if vmin is None else vmin

        vmax = dmax if vmax is None else vmax

        return self._linear_(vmin, vmax)

    def hist_equalize(self, bins = 256):
        '''直方图均衡化。'''
        if isinstance(bins, (int, np.integer)) is False or bins < 1:
            raise error.ParameterError(
                f'The histogram bins must be a positive integer! '
                f'Set value: {bins}!')

        mask = np.ma.getmaskarray(self._data)
        data = self._data.data[~mask]
        data = data[np.isfinite(data)]

        if data.size == 0:
            return self._data.data.copy().astype(self._dtype)

        hist, bin_edges = np.histogram(data, bins)
        # 计算归一化累积直方图
        data_cdf = hist.cumsum()
        data_cdf = data_cdf / data_cdf[-1]

        # 计算直方图中心
        bin_centers = bin_edges[:-1] + (bin_edges[1] - bin_edges[0]) * 0.5
        out_temp = np.interp(self._data.data.ravel(), bin_centers, data_cdf)

        # 缩放数据到指定范围
        out_temp = out_temp * (self._max_label - self._min_label) + self._min_label
        out_temp = out_temp.reshape(self._data.shape)

        out = self._data.data.copy()
        out[~mask] = out_temp[~mask]

        return out.astype(self._dtype)

class Correction(EnhanceBase):
    '''数据矫正。'''

    def __init__(self, data, constant = 1, ignore_value = None):

        super().__init__(data, ignore_value)

        self._constant = constant

        self._vmin, self._vmax = self._minmax_()

        self._vrange = self._vmax - self._vmin

    def gamma(self, gamma_v = 1):
        '''伽马变换。'''

        if self._dtype == np.uint8:
            # uint8 走 0 ~ 255 的查表路径，超出部分截断
            lut = (255 * self._constant * (np.linspace(0, 1, 256) ** gamma_v))
            lut = np.minimum(lut, 255).astype('uint8')
            out = lut[np.ma.getdata(self._data)]
        else:
            out = (self._constant *
                np.power((self._data - self._vmin) / self._vrange, gamma_v) *
                self._vrange + self._vmin)

        return self._restore_(out).astype(self._dtype)

    def log(self, inverse = False):
        '''对数变换。'''

        if inverse:
            # 前向变换的解析反函数
            out = (2 ** ((self._data - self._vmin) / (self._vrange * self._constant)) -
                1) * self._vrange + self._vmin
        else:
            out = np.log2(1 +
                (self._data - self._vmin) /
                self._vrange) * self._vrange * self._constant + self._vmin

        return self._restore_(out).astype(self._dtype)

    def sigmoid(self, inverse = False, cutoff = 0.5):
        '''S型曲线函数变换。'''

        if inverse:
            # 前向变换的解析反函数
            y = np.clip((self._data - self._vmin) / self._vrange, 1e-12, 1 - 1e-12)
            out = (cutoff -
                np.log(1 / y - 1) / self._constant) * self._vrange + self._vmin
        else:
            out = (1 /
                (1 +
                np.exp(self._constant *
                (cutoff -
                (self._data - self._vmin) / self._vrange)))) * self._vrange + self._vmin

        return self._restore_(out).astype(self._dtype)
