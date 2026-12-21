# -*- coding: utf-8 -*-
'''rsidx 的共用件：除零保护与植被指数数据准备底座。'''

from . import np, error, to_num_arrays_with_same_shape, _unmask_values_
from .static import NODATA


def _safe_div_(numerator, denominator, nodata = NODATA):
    '''逐元素相除，分母为 0 的位置写缺测值。'''
    numerator = np.asarray(_unmask_values_(numerator), dtype = float)
    denominator = np.asarray(_unmask_values_(denominator), dtype = float)
    numerator, denominator = np.broadcast_arrays(numerator, denominator)

    res = np.full(numerator.shape, nodata, dtype = float)
    np.divide(numerator, denominator, out = res, where = (denominator != 0))

    return res


class VIDataPreparationBase:
    '''植被指数数据准备底座：掩膜转缺测、输入对齐与模板方法。'''

    def _prepare_(self, *args):
        '''按同一形状对齐各波段输入，形状不符转成 ParameterError。'''
        try:
            datas = to_num_arrays_with_same_shape(
                *[_unmask_values_(data) for data in args])
        except error.ParameterError as E:
            raise error.ParameterError(str(E)) from E

        return [data.astype(float) for data in datas]

    def _calc_(self):
        '''核心计算，由子类实现。'''
        raise NotImplementedError

    def calculate(self):
        '''模板：核心计算。'''
        return self._calc_()
