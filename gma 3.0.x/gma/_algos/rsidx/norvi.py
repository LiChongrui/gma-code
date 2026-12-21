# -*- coding: utf-8 -*-
'''归一化差值、比值与增强植被指数的算法实现。'''

from . import np
from .utils import _safe_div_, VIDataPreparationBase
from .static import (
    NODATA,
    EVI_GAIN, EVI_RED, EVI_BLUE, EVI_OFFSET,
    EVI2_GAIN, EVI2_RED, EVI2_OFFSET, SAVI_L,
)


class NormalizedDifference(VIDataPreparationBase):
    '''两波段归一化差值：(data1 - data0) / (data1 + data0)'''

    def __init__(self, data0, data1):

        self._data0, self._data1 = self._prepare_(data0, data1)

    def _calc_(self):
        '''归一化差值，分母为 0 的位置写缺测值。'''
        return _safe_div_(self._data1 - self._data0, self._data1 + self._data0)


class SimpleRatio(VIDataPreparationBase):
    '''两波段比值：numerator / denominator'''

    def __init__(self, numerator, denominator):

        self._numerator, self._denominator = self._prepare_(numerator, denominator)

    def _calc_(self):
        '''简单比值，分母为 0 的位置写缺测值。'''
        return _safe_div_(self._numerator, self._denominator)


class IndexDifference(VIDataPreparationBase):
    '''两个已算好的指数相减：data0 - data1'''

    def __init__(self, data0, data1):

        self._data0, self._data1 = self._prepare_(data0, data1)

    def _calc_(self):
        '''差值，缺失自然传播。'''
        return self._data0 - self._data1


class SoilAdjustedVegetation(VIDataPreparationBase):
    '''土壤调整植被指数：(1 + l) * (nir - red) / (nir + red + l)'''

    def __init__(self, red, nir, l = SAVI_L):

        self._red, self._nir = self._prepare_(red, nir)
        self._l = l

    def _calc_(self):
        '''土壤调整植被指数，分母为 0 的位置写缺测值。'''
        denominator = self._nir + self._red + self._l

        return _safe_div_((1 + self._l) * (self._nir - self._red), denominator)


class TwoBandEnhancedVegetation(VIDataPreparationBase):
    '''两波段增强植被指数：2.5 * (nir - red) / (nir + 2.4 * red + 1)'''

    def __init__(self, red, nir):

        self._red, self._nir = self._prepare_(red, nir)

    def _calc_(self):
        '''两波段增强植被指数，分母为 0 的位置写缺测值。'''
        numerator = EVI2_GAIN * (self._nir - self._red)
        denominator = self._nir + EVI2_RED * self._red + EVI2_OFFSET

        return _safe_div_(numerator, denominator)


class EnhancedVegetation(VIDataPreparationBase):
    '''三波段增强植被指数：2.5 * (nir - red) / (nir + 6 * red - 7.5 * blue + 1)'''

    def __init__(self, blue, red, nir):

        self._blue, self._red, self._nir = self._prepare_(blue, red, nir)

    def _calc_(self):
        '''增强植被指数，分母为 0 的位置写缺测值。'''
        numerator = EVI_GAIN * (self._nir - self._red)
        denominator = (self._nir + EVI_RED * self._red - EVI_BLUE * self._blue
                       + EVI_OFFSET)

        return _safe_div_(numerator, denominator)


class ChlorophyllIndex(VIDataPreparationBase):
    '''叶绿素指数：nir / red_edge - 1'''

    def __init__(self, red_edge, nir):

        self._red_edge, self._nir = self._prepare_(red_edge, nir)

    def _calc_(self):
        '''近红外与红边比值减 1，红边为 0 的位置写缺测值。'''
        res = np.full(self._red_edge.shape, NODATA, dtype = float)
        loc = self._red_edge != 0
        res[loc] = self._nir[loc] / self._red_edge[loc] - 1

        return res


class ChlorophyllReflectanceIndex(VIDataPreparationBase):
    '''叶绿素反射率指数：1 / green - 1 / red_edge'''

    def __init__(self, red_edge, green):

        self._red_edge, self._green = self._prepare_(red_edge, green)

    def _calc_(self):
        '''两个波段的倒数之差，任一波段为 0 的位置写缺测值。'''
        res = np.full(self._red_edge.shape, NODATA, dtype = float)
        loc = (self._green != 0) & (self._red_edge != 0)
        res[loc] = 1 / self._green[loc] - 1 / self._red_edge[loc]

        return res
