# -*- coding: utf-8 -*-
'''植被指数与地表温度结合的干旱指数（VSWI、TVDI）的算法实现。'''

from . import np, namedtuple, error
from .utils import _safe_div_, VIDataPreparationBase


class VegetationSupplyWaterIndex(VIDataPreparationBase):
    '''植被供水指数：ndvi / lst'''

    def __init__(self, ndvi, lst):

        self._ndvi, self._lst = self._prepare_(ndvi, lst)

    def _calc_(self):
        '''植被指数与地表温度之比，地表温度为 0 的位置写缺测值。'''
        return _safe_div_(self._ndvi, self._lst)


class TemperatureVegetationDrought(VIDataPreparationBase):
    '''温度植被干旱指数：按植被指数分桶拟合干湿边，再逐像元无量纲化'''

    def __init__(self, vi, lst, vi_range = (0.2, 0.8), lst_range = (200.0, 350.0),
        delta = 0.01,
                 vi_nodata = None, lst_nodata = None, out_nodata = -1.0):

        self._vi, self._lst = self._prepare_(vi, lst)
        self._vi_range = vi_range
        self._lst_range = lst_range
        self._delta = delta
        self._vi_nodata = vi_nodata
        self._lst_nodata = lst_nodata
        self._out_nodata = out_nodata

        self._check_()

    def _check_(self):
        '''校验拟合区间与分桶步长，非法输入抛 ParameterError。'''
        if len(self._vi_range) != 2 or len(self._lst_range) != 2:
            raise error.ParameterError(f'vi_range and lst_range must each contain 2 '
                f'values! ' f'Set value: {self._vi_range}, ' f'{self._lst_range}!')

        self._vi_min, self._vi_max = [float(v) for v in self._vi_range]
        self._lst_min, self._lst_max = [float(v) for v in self._lst_range]

        if not (self._vi_min < self._vi_max and self._lst_min < self._lst_max):
            raise error.ParameterError(f'Range must be increasing! '
                f'Set value: {self._vi_range}, ' f'{self._lst_range}!')

        if not self._delta > 0:
            raise error.ParameterError(
                f'delta must be positive! Set value: {self._delta}!')

    def _fit_edges_(self, vi, lst):
        '''按分桶取干湿边并拟合直线，返回桶心、干湿边温度与两条直线的系数。'''
        # 参与干湿边拟合的样本：落在有效区间且非缺失
        fit_loc = ((vi >= self._vi_min) & (vi <= self._vi_max)
                   & (lst >= self._lst_min) & (lst <= self._lst_max)
                   & np.isfinite(vi) & np.isfinite(lst))
        fit_vi, fit_lst = vi[fit_loc], lst[fit_loc]

        # 植被指数分桶（左闭右开），每桶取最高温为干边、最低温为湿边
        n_bins = max(int(np.ceil((self._vi_max - self._vi_min) / self._delta)), 1)
        bin_idx = np.clip(
            np.floor((fit_vi - self._vi_min) / self._delta).astype(np.int64), 0,
            n_bins - 1)

        count = np.bincount(bin_idx, minlength = n_bins)
        dry_bin = np.full(n_bins, -np.inf)
        wet_bin = np.full(n_bins, np.inf)
        np.maximum.at(dry_bin, bin_idx, fit_lst)
        np.minimum.at(wet_bin, bin_idx, fit_lst)

        keep = count > 0
        if keep.sum() < 2:
            raise error.FieldError(f'At least 2 vegetation index bins require samples! '
                f'Valid bins: {int(keep.sum())}!')

        x_vi = self._vi_min + (np.arange(n_bins)[keep] + 0.5) * self._delta
        dry_lst, wet_lst = dry_bin[keep], wet_bin[keep]

        # 干湿边方程拟合
        dry_a, dry_b = np.polyfit(x_vi, dry_lst, deg = 1)
        wet_a, wet_b = np.polyfit(x_vi, wet_lst, deg = 1)

        return x_vi, wet_lst, dry_lst, wet_a, wet_b, dry_a, dry_b

    def _calc_(self):
        '''逐像元计算 TVDI，干湿边重合处写缺测值。'''
        vi = np.asarray(self._vi, dtype = float)
        lst = np.asarray(self._lst, dtype = float)

        x_vi, wet_lst, dry_lst, wet_a, wet_b, dry_a, dry_b = self._fit_edges_(vi, lst)

        loc = np.isfinite(vi) & np.isfinite(lst)
        if self._vi_nodata is not None:
            loc &= (vi != self._vi_nodata)
        if self._lst_nodata is not None:
            loc &= (lst != self._lst_nodata)

        dry_edge = dry_a * vi + dry_b
        wet_edge = wet_a * vi + wet_b
        tvdi = np.full(vi.shape, self._out_nodata, dtype = float)
        tvdi[loc] = _safe_div_(lst - wet_edge, dry_edge - wet_edge,
            self._out_nodata)[loc]

        res = namedtuple('TVDI', ['TVDI', 'x_vi', 'wet_lst', 'dry_lst',
                                  'wet_a', 'wet_b', 'dry_a', 'dry_b'])

        return res(tvdi, x_vi, wet_lst, dry_lst, wet_a, wet_b, dry_a, dry_b)
