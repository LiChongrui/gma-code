# -*- coding: utf-8 -*-

from ..core import np, error
from .clindex import Standardized, RelativeMoisture, WeightedAccumulated

## GB/T 20481—2017 附录 F 的分区权重系数 (a, b, c, d)
## 实际业务中各省常按季节另行标定，故此处仅作默认值，可整体覆盖
COEFFICIENTS = {'north': (0.3, 0.5, 0.3, 0.2), 'south': (0.5, 0.6, 0.2, 0.1),}

class MeteorologicalDrought:
    '''气象干旱综合指数（MCI）
    MCI = Ka · (a · SPIW60 + b · MI30 + c · SPI90 + d · SPI150)
    '''

    def __init__(self, pre, pet, month = None, ka = None, coefficients = None,
                 region = 'north', axis = None, periodicity = 365,
                 distribution = 'Gamma', fit_method = 'MLE', calibration = None,
                 fit_solver = 'auto'):

        self._pre = np.asarray(pre, dtype = np.float64)
        self._pet = np.asarray(pet, dtype = np.float64)

        if self._pre.shape != self._pet.shape:
            raise error.ParameterError('Pre and PET must have the same shape.')

        self._axis = axis
        self._periodicity = periodicity
        self._distribution = distribution
        self._fit_method = fit_method
        self._calibration = calibration
        self._fit_solver = fit_solver

        ## 组合权重：一维长度 4 为全年统一，二维 (12, 4) 为逐月标定
        if coefficients is None:
            coefficients = COEFFICIENTS.get(region)
            if coefficients is None:
                raise error.ParameterError('Region must be one of ' + ', '
                    .join(COEFFICIENTS) + '.')

        coefficients = np.asarray(coefficients, dtype = np.float64)

        if coefficients.ndim == 1 and coefficients.size == 4:
            weights = [coefficients[i] for i in range(4)]
        elif coefficients.ndim == 2 and coefficients.shape[1] == 4:
            month = self._month(month)
            weights = [np.take(coefficients[:, i], month - 1) for i in range(4)]
        else:
            raise error.ParameterError('Coefficients must be a length-4 sequence or a '
                '(12, 4) table.')

        self._weights = weights

        ## 季节调节系数：缺省不调节，长度 12 按月取，其余形状逐点取
        if ka is None:
            self._ka = 1.0
        else:
            ka = np.asarray(ka, dtype = np.float64)
            if ka.size == 12:
                month = self._month(month)
                self._ka = np.take(ka.ravel(), month - 1)
            else:
                self._ka = ka

    def _month(self, month):
        '''校验并返回逐点月份序列'''

        if month is None:
            raise error.ParameterError(
                'Month series is required when coefficients or Ka vary by month.')

        month = np.asarray(month)
        if month.shape != self._pre.shape:
            raise error.ParameterError('Month must have the same shape as pre.')

        return month.astype(np.int64)

    def calculate(self):

        spiw = WeightedAccumulated(self._pre, 0.95, 60, axis = self._axis, scale = 1,
                                   periodicity = self._periodicity,
                                   distribution = self._distribution,
                                   fit_method = self._fit_method,
                                   calibration = self._calibration,
                                   fit_solver = self._fit_solver).calculate()

        mi = RelativeMoisture(self._pre, self._pet, axis = self._axis,
            scale = 30).calculate()

        spis = [Standardized(self._pre, axis = self._axis, scale = scale,
                             periodicity = self._periodicity,
                             distribution = self._distribution,
                             fit_method = self._fit_method,
                             calibration = self._calibration,
                             fit_solver = self._fit_solver).calculate()
                for scale in (90, 150)]

        a, b, c, d = self._weights

        return self._ka * (a * spiw + b * mi + c * spis[0] + d * spis[1])
