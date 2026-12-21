# -*- coding: utf-8 -*-
'''
Climate and meteorological indices: the standardized family SPI/SPEI/SWAP, the raw-scale
family PAP/PCI/RMI/CWDI, and the Palmer family.
'''

from .._algos.climet import clindex as _ci
from .._algos.climet import composite as _co
from .._algos.climet import meindex as _mi
from .._algos.climet import palmer as _pm


def SPEI(pre, pet, axis = None, scale = 1, periodicity = 12,
         distribution = 'Fisk', fit_method = 'LMOM', calibration = None,
         fit_solver = 'auto'):
    '''
    Calculates the Standardized Precipitation Evapotranspiration Index.

    Parameters
    ----------
    pre: array.
        Precipitation (mm).

    pet: array.
        Potential evapotranspiration (mm), same shape as pre.

    Optional
    --------
    axis = int. Default None.
        Calculation axis. If not set (None), multidimensional data is expanded to 1
        dimension for calculation. The scale, periodicity and calibration below are
        counted along this axis.

    scale = int. Default 1.
        Accumulation window along the axis, e.g. 1, 3 or 12.

    periodicity = int. Default 12.
        Periodicity of the data, e.g. 12 for a monthly series.

    distribution = str. Default 'Fisk'.
        Distribution fitted to the accumulated series before the normal transform. Each
        option fixes how many parameters are estimated and which sign of skewness it can
        represent:

            'Gamma': two parameters, lower-bounded and right-skewed, the classical
            choice for precipitation.

            'Fisk': three parameters, the three-parameter log-logistic restricted to one
            sign of skewness. The former name 'LogLogistic' is still accepted.

            'GLO': three parameters, the generalized logistic, which covers both signs
            of skewness.

            'Pearson3': three parameters, its skewness deciding whether the distribution
            is bounded below, above or neither.

            'GEV': three parameters, with a shape-dependent lower or upper bound.

            'Weibull': three parameters, the mirrored GEV, lower-bounded and
            right-skewed.

            'Lognormal': three parameters, the logarithm of the series being normal.

            'Gumbel': two parameters, the GEV at shape 0, unbounded and thin-tailed.

            'Normal': two parameters, symmetric and unbounded.

            'Empirical': no parameters, probabilities come from the plotting position of
            each sample (Gringorten).

    fit_method = str. Default 'LMOM'.
        Criterion used to estimate the parameters from the sample:

            'MLE': maximum likelihood, the most efficient on long series and the most
            sensitive to outliers.

            'MM': method of moments, cheap and explicit, but it can leave the valid
            range on strongly skewed data.

            'GMLE': generalized maximum likelihood, maximum likelihood with a Beta prior
            on the shape, stable on short or zero-inflated series.

            'LMOM': L-moments, robust to outliers.

        Not every distribution supports every criterion: 'Gamma' takes 'MLE', 'MM' and
        'GMLE'; 'Fisk', 'GLO' and 'GEV' take 'MLE' and 'LMOM'; 'Pearson3', 'Weibull',
        'Lognormal', 'Gumbel' and 'Normal' take 'MLE', 'MM' and 'LMOM'. 'Empirical'
        estimates no parameter, so fit_method and fit_solver are ignored.

        'LMOM' returns nan instead of raising when the sample L-skewness lies outside
        the range the distribution can reproduce.

    fit_solver = str. Default 'auto'.
        Solver used by the fit criterion:

            'auto': closed form where the distribution and the criterion have one,
            numerical otherwise.

            'closed': closed-form solver only.

            'numerical': numerical optimisation only.

        Closed forms exist for 'Gamma' with 'MLE' and 'MM', and for the 'LMOM' criterion
        of every distribution; the other combinations are numerical. Unavailable
        combinations are rejected.

    calibration = list, slice or None. Default None.
        Interval of the samples used to fit the distribution parameters, counted along
        the axis. Default(None) uses all samples.

        A two-value list is a closed interval, so [0, 5] fits with the 1st to the 5th
        sample; a three-value list adds a step, so [0, 5, 2] uses the 1st, 3rd and 5th
        sample. A stop of -1 means up to the last sample, and a slice object is used as
        is. The fitted parameters are then applied to all samples.

    Returns
    --------
    array
        Standard normal variate, same shape as the input.

    References
    ----------
    Vicente-Serrano S M, Beguería S, López-Moreno J I. A multiscalar drought index
    sensitive to global warming: the Standardized Precipitation Evapotranspiration
    Index[J]. Journal of Climate, 2010, 23(7): 1696-1718.

    Examples
    --------
    >>> from gma import sample_data
    >>> from gma.climet import index

    >>> d = sample_data.get('monthly')
    >>> pre = d.data['pr']
    >>> pet = d.data['et0_fao']
    >>> spei = index.SPEI(pre, pet, scale = 3)
    >>> print(spei.round(2)[12:20])
    [-1.35 -0.4   0.06 -3.29  2.3   2.98  2.08  1.54]
    >>> print('min %.3f  max %.3f' % (spei[12:].min(), spei[12:].max()))
    min -3.683  max 2.976
    '''

    return _ci.WaterBalance(pre, pet, axis, scale, periodicity, distribution,
                            fit_method, calibration, fit_solver).calculate()


def PAP(pre, axis = None, scale = 1, periodicity = 12):
    '''
    Calculates the fluctuation of precipitation to multi-year averages.

    Parameters
    ----------
    pre: array.
        Precipitation (mm).

    Optional
    --------
    axis = int. Default None.
        Calculation axis. If not set (None), multidimensional data is expanded to 1
        dimension for calculation.

    scale = int. Default 1.
        Accumulation window along the axis, e.g. 1, 3 or 12.

    periodicity = int. Default 12.
        Periodicity of the data, e.g. 12 for a monthly series.

    Returns
    --------
    array
        The result, as a ratio: 0 at the long-term mean of the period, positive wetter
        and negative drier.

    References
    ----------
    GB/T 20481-2017. Grades of meteorological drought, Appendix A. Beijing: Standards
    Press of China, 2017.

    Examples
    --------
    >>> from gma import sample_data
    >>> from gma.climet import index

    >>> d = sample_data.get('monthly')
    >>> pre = d.data['pr']
    >>> pap = index.PAP(pre)
    >>> print(pap.round(2)[:6])
    [-0.03 -0.38  0.55 -0.75  1.45  0.11]
    >>> print('mean %.3f' % pap.mean())
    mean 0.000
    '''

    return _ci.Percentage(pre, axis, scale, periodicity).calculate()


def PCI(pre, axis = None, scale = 1, periodicity = 12):
    '''
    Calculates the Precipitation Concentration Index.

    Parameters
    ----------
    pre: array.
        Precipitation (mm).

    Optional
    --------
    axis = int. Default None.
        Calculation axis. If not set (None), multidimensional data is expanded to 1
        dimension for calculation.

    scale = int. Default 1.
        Accumulation window along the axis, e.g. 1, 3 or 12.

    periodicity = int. Default 12.
        Periodicity of the data, e.g. 12 for a monthly series.

    Returns
    --------
    array
        The result, in percent. The index scales down the data on the axis, so there is
        one value per periodicity and data shorter than one periodicity is not computed.

    References
    ----------
    De Luis M, González-Hidalgo J C, Raventós J, et al. Distribución espacial de la
    concentración y agresividad de la lluvia en el territorio de la Comunidad
    Valenciana[J]. Cuaternario y Geomorfología, 1997, 11: 33-44.

    Oliver J E. Monthly precipitation distribution: a comparative index[J]. Professional
    Geographer, 1980, 32: 300-309.

    Examples
    --------
    >>> from gma import sample_data
    >>> from gma.climet import index

    >>> d = sample_data.get('monthly')
    >>> pre = d.data['pr']
    >>> pci = index.PCI(pre)
    >>> print(pci.round(2)[:5])
    [12.96 13.57 13.52 11.24 12.48]
    >>> print('mean %.2f' % pci.mean())
    mean 11.95
    '''

    return _ci.Concentration(pre, axis, scale, periodicity).calculate()


def SPI(pre, axis = None, scale = 1, periodicity = 12, distribution = 'Gamma',
    fit_method = 'MLE', calibration = None, fit_solver = 'auto'):
    '''
    Calculates the Standardized Precipitation Index.

    Parameters
    ----------
    pre: array.
        Precipitation (mm).

    Optional
    --------
    axis = int. Default None.
        Calculation axis. If not set (None), multidimensional data is expanded to 1
        dimension for calculation. The scale, periodicity and calibration below are
        counted along this axis.

    scale = int. Default 1.
        Accumulation window along the axis, e.g. 1, 3 or 12.

    periodicity = int. Default 12.
        Periodicity of the data, e.g. 12 for a monthly series.

    distribution = str. Default 'Gamma'.
        Distribution fitted to the accumulated series before the normal transform. Each
        option fixes how many parameters are estimated and which sign of skewness it can
        represent:

            'Gamma': two parameters, lower-bounded and right-skewed, the classical
            choice for precipitation.

            'Fisk': three parameters, the three-parameter log-logistic restricted to one
            sign of skewness. The former name 'LogLogistic' is still accepted.

            'GLO': three parameters, the generalized logistic, which covers both signs
            of skewness.

            'Pearson3': three parameters, its skewness deciding whether the distribution
            is bounded below, above or neither.

            'GEV': three parameters, with a shape-dependent lower or upper bound.

            'Weibull': three parameters, the mirrored GEV, lower-bounded and
            right-skewed.

            'Lognormal': three parameters, the logarithm of the series being normal.

            'Gumbel': two parameters, the GEV at shape 0, unbounded and thin-tailed.

            'Normal': two parameters, symmetric and unbounded.

            'Empirical': no parameters, probabilities come from the plotting position of
            each sample (Gringorten).

    fit_method = str. Default 'MLE'.
        Criterion used to estimate the parameters from the sample:

            'MLE': maximum likelihood, the most efficient on long series and the most
            sensitive to outliers.

            'MM': method of moments, cheap and explicit, but it can leave the valid
            range on strongly skewed data.

            'GMLE': generalized maximum likelihood, maximum likelihood with a Beta prior
            on the shape, stable on short or zero-inflated series.

            'LMOM': L-moments, robust to outliers.

        Not every distribution supports every criterion: 'Gamma' takes 'MLE', 'MM' and
        'GMLE'; 'Fisk', 'GLO' and 'GEV' take 'MLE' and 'LMOM'; 'Pearson3', 'Weibull',
        'Lognormal', 'Gumbel' and 'Normal' take 'MLE', 'MM' and 'LMOM'. 'Empirical'
        estimates no parameter, so fit_method and fit_solver are ignored.

        'LMOM' returns nan instead of raising when the sample L-skewness lies outside
        the range the distribution can reproduce.

    fit_solver = str. Default 'auto'.
        Solver used by the fit criterion:

            'auto': closed form where the distribution and the criterion have one,
            numerical otherwise.

            'closed': closed-form solver only.

            'numerical': numerical optimisation only.

        Closed forms exist for 'Gamma' with 'MLE' and 'MM', and for the 'LMOM' criterion
        of every distribution; the other combinations are numerical. Unavailable
        combinations are rejected.

    calibration = list, slice or None. Default None.
        Interval of the samples used to fit the distribution parameters, counted along
        the axis. Default(None) uses all samples.

        A two-value list is a closed interval, so [0, 5] fits with the 1st to the 5th
        sample; a three-value list adds a step, so [0, 5, 2] uses the 1st, 3rd and 5th
        sample. A stop of -1 means up to the last sample, and a slice object is used as
        is. The fitted parameters are then applied to all samples.

    Returns
    --------
    array
        Standard normal variate, same shape as the input.

    References
    ----------
    McKee T B, Doesken N J, Kleis J. The relationship of drought frequency and duration
    to time scales[R]. Eighth Conf. on Applied Climatology, Anaheim, CA: American Meteor
    Society, 1993.

    Examples
    --------
    >>> from gma import sample_data
    >>> from gma.climet import index

    >>> d = sample_data.get('monthly')
    >>> pre = d.data['pr']
    >>> spi = index.SPI(pre)
    >>> print(spi.round(2)[:8])
    [ 0.24 -0.36  0.95 -1.93  1.94  0.38 -1.1  -0.73]
    >>> print('min %.3f  max %.3f' % (spi.min(), spi.max()))
    min -3.154  max 2.828
    '''

    return _ci.Standardized(pre, axis, scale, periodicity, distribution,
                            fit_method, calibration, fit_solver).calculate()


def RMI(pre, pet, axis = None, scale = 1):
    '''
    Calculates the Relative Moisture Index.

    Parameters
    ----------
    pre: array.
        Precipitation (mm).

    pet: array.
        Potential evapotranspiration (mm), same shape as pre.

    Optional
    --------
    axis = int. Default None.
        Calculation axis. If not set (None), multidimensional data is expanded to 1
        dimension for calculation.

    scale = int. Default 1.
        Accumulation window along the axis, e.g. 1, 3 or 12.

    Returns
    --------
    array
        The result, same shape as the input.

    References
    ----------
    GB/T 20481-2017. Grades of meteorological drought, Appendix A. Beijing: Standards
    Press of China, 2017.

    Examples
    --------
    >>> from gma import sample_data
    >>> from gma.climet import index

    >>> d = sample_data.get('monthly')
    >>> pre = d.data['pr']
    >>> pet = d.data['et0_fao']
    >>> rmi = index.RMI(pre, pet)
    >>> print(rmi.round(2)[:6])
    [-0.63 -0.85 -0.49 -0.95 -0.53 -0.76]
    >>> print('mean %.3f' % rmi.mean())
    mean -0.714
    '''

    return _ci.RelativeMoisture(pre, pet, axis, scale).calculate()


def SWAP(pre, a = 0.9, n = 44, axis = None, scale = 1, periodicity = 365,
         distribution = 'Gamma', fit_method = 'MLE', calibration = None,
         fit_solver = 'auto'):
    '''
    Calculates the Standardized Weighted Average of Precipitation.

    Parameters
    ----------
    pre: array.
        Precipitation (mm).

    Optional
    --------
    a = float. Default 0.9.
        Decay parameter of the weights over time.

    n = int. Default 44.
        Days of the impact in the early stage. The n days at the head of the series are
        consumed by the weighted window, so the series must be longer than n + 2 *
        periodicity.

    axis = int. Default None.
        Calculation axis. If not set (None), multidimensional data is expanded to 1
        dimension for calculation. The scale, periodicity and calibration below are
        counted along this axis.

    scale = int. Default 1.
        Accumulation window along the axis, e.g. 1, 3 or 12.

    periodicity = int. Default 365.
        Periodicity of the data, e.g. 365 for a daily series.

    distribution = str. Default 'Gamma'.
        Distribution fitted to the accumulated series before the normal transform. Each
        option fixes how many parameters are estimated and which sign of skewness it can
        represent:

            'Gamma': two parameters, lower-bounded and right-skewed, the classical
            choice for precipitation.

            'Fisk': three parameters, the three-parameter log-logistic restricted to one
            sign of skewness. The former name 'LogLogistic' is still accepted.

            'GLO': three parameters, the generalized logistic, which covers both signs
            of skewness.

            'Pearson3': three parameters, its skewness deciding whether the distribution
            is bounded below, above or neither.

            'GEV': three parameters, with a shape-dependent lower or upper bound.

            'Weibull': three parameters, the mirrored GEV, lower-bounded and
            right-skewed.

            'Lognormal': three parameters, the logarithm of the series being normal.

            'Gumbel': two parameters, the GEV at shape 0, unbounded and thin-tailed.

            'Normal': two parameters, symmetric and unbounded.

            'Empirical': no parameters, probabilities come from the plotting position of
            each sample (Gringorten).

    fit_method = str. Default 'MLE'.
        Criterion used to estimate the parameters from the sample:

            'MLE': maximum likelihood, the most efficient on long series and the most
            sensitive to outliers.

            'MM': method of moments, cheap and explicit, but it can leave the valid
            range on strongly skewed data.

            'GMLE': generalized maximum likelihood, maximum likelihood with a Beta prior
            on the shape, stable on short or zero-inflated series.

            'LMOM': L-moments, robust to outliers.

        Not every distribution supports every criterion: 'Gamma' takes 'MLE', 'MM' and
        'GMLE'; 'Fisk', 'GLO' and 'GEV' take 'MLE' and 'LMOM'; 'Pearson3', 'Weibull',
        'Lognormal', 'Gumbel' and 'Normal' take 'MLE', 'MM' and 'LMOM'. 'Empirical'
        estimates no parameter, so fit_method and fit_solver are ignored.

        'LMOM' returns nan instead of raising when the sample L-skewness lies outside
        the range the distribution can reproduce.

    fit_solver = str. Default 'auto'.
        Solver used by the fit criterion:

            'auto': closed form where the distribution and the criterion have one,
            numerical otherwise.

            'closed': closed-form solver only.

            'numerical': numerical optimisation only.

        Closed forms exist for 'Gamma' with 'MLE' and 'MM', and for the 'LMOM' criterion
        of every distribution; the other combinations are numerical. Unavailable
        combinations are rejected.

    calibration = list, slice or None. Default None.
        Interval of the samples used to fit the distribution parameters, counted along
        the axis. Default(None) uses all samples.

        A two-value list is a closed interval, so [0, 5] fits with the 1st to the 5th
        sample; a three-value list adds a step, so [0, 5, 2] uses the 1st, 3rd and 5th
        sample. A stop of -1 means up to the last sample, and a slice object is used as
        is. The fitted parameters are then applied to all samples.

    Returns
    --------
    array
        Standard normal variate, same shape as the input.

    References
    ----------
    Zhang C J, Zhang C, Liu Y Y, et al. Grades of meteorological drought[S]. Beijing:
    Standards Press of China, 2017.

    Examples
    --------
    >>> from gma import sample_data
    >>> from gma.climet import index

    >>> d = sample_data.get('daily')
    >>> pre = d.data['pr']
    >>> swap = index.SWAP(pre)
    >>> print(swap.round(2)[365:371])
    [1.47 1.35 1.05 0.95 0.78 0.75]
    >>> print('min %.2f  max %.2f' % (swap.min(), swap.max()))
    min -3.63  max 3.33
    '''

    return _ci.Weighted(pre, a, n, axis = axis, scale = scale,
                        periodicity = periodicity, distribution = distribution,
                        fit_method = fit_method, calibration = calibration,
                        fit_solver = fit_solver).calculate()


def SPIW(pre, a = 0.95, n = 60, axis = None, periodicity = 365,
         distribution = 'Gamma', fit_method = 'MLE', calibration = None,
         fit_solver = 'auto'):
    '''
    Calculates the Standardized Precipitation Weighted Index (SPIW).

    The weighted accumulated precipitation WAP = Σ a^n · P_n is standardized the same
    way as SPI, where n is the number of days before the current day and a is the
    contribution factor of the exponential decay. It is the short-term term of the
    meteorological drought composite index.

    Parameters
    ----------
    pre: array.
        Daily precipitation (mm).

    Optional
    --------
    a = float. Default 0.95.
        Contribution factor of the exponential decay. The standard text calibrates it
        locally; for a 60-day window both 0.95 and 0.85 are reported in practice.

    n = int. Default 60.
        Length of the backward window (days). The first n days have no complete window
        and are returned as NaN instead of being treated as zero precipitation.

    axis = int. Default None.
        Calculation axis. If not set (None), multidimensional data is expanded to 1
        dimension for calculation.

    periodicity = int. Default 365.
        Periodicity of the data, e.g. 365 for a daily series.

    distribution = str. Default 'Gamma'.
        Distribution fitted to the accumulated series before the normal transform. Each
        option fixes how many parameters are estimated and which sign of skewness it can
        represent:

            'Gamma': two parameters, lower-bounded and right-skewed, the classical
            choice for precipitation.

            'Fisk': three parameters, the three-parameter log-logistic restricted to one
            sign of skewness. The former name 'LogLogistic' is still accepted.

            'GLO': three parameters, the generalized logistic, which covers both signs
            of skewness.

            'Pearson3': three parameters, its skewness deciding whether the distribution
            is bounded below, above or neither.

            'GEV': three parameters, with a shape-dependent lower or upper bound.

            'Weibull': three parameters, the mirrored GEV, lower-bounded and
            right-skewed.

            'Lognormal': three parameters, the logarithm of the series being normal.

            'Gumbel': two parameters, the GEV at shape 0, unbounded and thin-tailed.

            'Normal': two parameters, symmetric and unbounded.

            'Empirical': no parameters, probabilities come from the plotting position of
            each sample (Gringorten).

    fit_method = str. Default 'MLE'.
        Criterion used to estimate the parameters from the sample:

            'MLE': maximum likelihood, the most efficient on long series and the most
            sensitive to outliers.

            'MM': method of moments, cheap and explicit, but it can leave the valid
            range on strongly skewed data.

            'GMLE': generalized maximum likelihood, maximum likelihood with a Beta prior
            on the shape, stable on short or zero-inflated series.

            'LMOM': L-moments, robust to outliers.

        Not every distribution supports every criterion: 'Gamma' takes 'MLE', 'MM' and
        'GMLE'; 'Fisk', 'GLO' and 'GEV' take 'MLE' and 'LMOM'; 'Pearson3', 'Weibull',
        'Lognormal', 'Gumbel' and 'Normal' take 'MLE', 'MM' and 'LMOM'. 'Empirical'
        estimates no parameter, so fit_method and fit_solver are ignored.

        'LMOM' returns nan instead of raising when the sample L-skewness lies outside
        the range the distribution can reproduce.

    fit_solver = str. Default 'auto'.
        Solver used by the fit criterion:

            'auto': closed form where the distribution and the criterion have one,
            numerical otherwise.

            'closed': closed-form solver only.

            'numerical': numerical optimisation only.

        Closed forms exist for 'Gamma' with 'MLE' and 'MM', and for the 'LMOM' criterion
        of every distribution; the other combinations are numerical. Unavailable
        combinations are rejected.

    calibration = list, slice or None. Default None.
        Calibration period, as whole-year indices on the folded year axis, both
        inclusive. Default(None) uses all data.

    At least 2 complete years are needed, since every phase of the annual cycle must
    provide 2 valid samples for the distribution fit.

    Returns
    --------
    array
        Standard normal variate, same shape as the input.

    References
    ----------
    Zhang C J, Zhang C, Liu Y Y, et al. Grades of meteorological drought[S]. Beijing:
    Standards Press of China, 2017.

    Examples
    --------
    >>> from gma import sample_data
    >>> from gma.climet import index

    >>> d = sample_data.get('daily')
    >>> pre = d.data['pr']
    >>> # the first 60 days carry the weight warm-up, read after it
    >>> spiw = index.SPIW(pre)
    >>> print(spiw.round(2)[730:736])
    [-1.3  -1.38 -1.44 -1.51 -1.54 -1.63]
    >>> print('min %.2f  max %.2f' % (spiw[60:].min(), spiw[60:].max()))
    min -3.74  max 3.21
    '''

    return _ci.WeightedAccumulated(pre, a, n, axis = axis, scale = 1,
                                   periodicity = periodicity,
                                   distribution = distribution,
                                   fit_method = fit_method,
                                   calibration = calibration,
                                   fit_solver = fit_solver).calculate()


def MCI(pre, pet, month = None, ka = None, coefficients = None,
        region = 'north', axis = None, periodicity = 365,
        distribution = 'Gamma', fit_method = 'MLE', calibration = None,
        fit_solver = 'auto'):
    '''
    Calculates the Meteorological Drought Composite Index (MCI).

    MCI = Ka * (a * SPIW60 + b * MI30 + c * SPI90 + d * SPI150). SPIW60 marks the short
    term (weighted precipitation of the last 60 days), MI30 the mid-term relative
    moisture of the last 30 days, and SPI90 / SPI150 the long-term precipitation
    anomalies. Ka is a seasonal adjustment coefficient tied to the crop growing season.

    Parameters
    ----------
    pre: array.
        Daily precipitation (mm).

    pet: array.
        Daily potential evapotranspiration (mm), same shape as pre.

    Optional
    --------
    month = array. Default None.
        Month of each sample (1-12), same shape as pre. Required when ka or the
        coefficients vary by month; not needed for a whole-year constant weighting.

    ka = array. Default None.
        Seasonal adjustment coefficient. A length-12 sequence is read month by month
        through the month series, other shapes are used point by point. Default(None)
        means no adjustment (Ka = 1).

    coefficients = sequence. Default None.
        Combination weights (a, b, c, d). A length-4 sequence applies to the whole
        series, a (12, 4) table is read month by month.

    region = str. Default 'north'.
        Default coefficients used when coefficients is None: 'north' (north and west
        China) or 'south'.

    axis = int. Default None.
        Calculation axis. If not set (None), multidimensional data is expanded to 1
        dimension for calculation.

    periodicity = int. Default 365.
        Periodicity of the data, e.g. 365 for a daily series.

    distribution = str. Default 'Gamma'.
        Distribution fitted to the accumulated series before the normal transform. Each
        option fixes how many parameters are estimated and which sign of skewness it can
        represent:

            'Gamma': two parameters, lower-bounded and right-skewed, the classical
            choice for precipitation.

            'Fisk': three parameters, the three-parameter log-logistic restricted to one
            sign of skewness. The former name 'LogLogistic' is still accepted.

            'GLO': three parameters, the generalized logistic, which covers both signs
            of skewness.

            'Pearson3': three parameters, its skewness deciding whether the distribution
            is bounded below, above or neither.

            'GEV': three parameters, with a shape-dependent lower or upper bound.

            'Weibull': three parameters, the mirrored GEV, lower-bounded and
            right-skewed.

            'Lognormal': three parameters, the logarithm of the series being normal.

            'Gumbel': two parameters, the GEV at shape 0, unbounded and thin-tailed.

            'Normal': two parameters, symmetric and unbounded.

            'Empirical': no parameters, probabilities come from the plotting position of
            each sample (Gringorten).

    fit_method = str. Default 'MLE'.
        Criterion used to estimate the parameters from the sample:

            'MLE': maximum likelihood, the most efficient on long series and the most
            sensitive to outliers.

            'MM': method of moments, cheap and explicit, but it can leave the valid
            range on strongly skewed data.

            'GMLE': generalized maximum likelihood, maximum likelihood with a Beta prior
            on the shape, stable on short or zero-inflated series.

            'LMOM': L-moments, robust to outliers.

        Not every distribution supports every criterion: 'Gamma' takes 'MLE', 'MM' and
        'GMLE'; 'Fisk', 'GLO' and 'GEV' take 'MLE' and 'LMOM'; 'Pearson3', 'Weibull',
        'Lognormal', 'Gumbel' and 'Normal' take 'MLE', 'MM' and 'LMOM'. 'Empirical'
        estimates no parameter, so fit_method and fit_solver are ignored.

        'LMOM' returns nan instead of raising when the sample L-skewness lies outside
        the range the distribution can reproduce.

    fit_solver = str. Default 'auto'.
        Solver used by the fit criterion:

            'auto': closed form where the distribution and the criterion have one,
            numerical otherwise.

            'closed': closed-form solver only.

            'numerical': numerical optimisation only.

        Closed forms exist for 'Gamma' with 'MLE' and 'MM', and for the 'LMOM' criterion
        of every distribution; the other combinations are numerical. Unavailable
        combinations are rejected.

    calibration = list, slice or None. Default None.
        Calibration period, as whole-year indices on the folded year axis, both
        inclusive. Default(None) uses all data.

    Ka is not a national constant, so no preset table is shipped. GB/T 20481-2017 leaves
    it to be derived from the crop growing season of the region, and published tables
    differ widely, e.g. by month Xinjiang 0, 0, 0, 0.6, 1.0, 1.2, 1.2, 1.0, 0.9, 0.4, 0,
    0 and Jiangxi 0.6, 0.7, 0.8, 0.9, 1.0, 1.0, 1.1, 1.1, 1.1, 0.9, 0.8, 0.7. Pass the
    locally calibrated table explicitly.

    The first 149 days have no complete 150-day window and are returned as NaN.

    Returns
    --------
    array
        MCI, same shape as the input. Negative values indicate drought.

    References
    ----------
    GB/T 20481-2017. Grades of meteorological drought, Appendixes F and H. Beijing:
    Standards Press of China, 2017.

    Examples
    --------
    >>> from gma import sample_data
    >>> from gma.climet import index

    >>> d = sample_data.get('daily')
    >>> pre = d.data['pr']
    >>> pet = d.data['et0_fao']
    >>> mci = index.MCI(pre, pet)
    >>> print(mci.round(2)[400:406])
    [-0.45 -0.59 -0.6  -0.6  -0.39 -0.5 ]
    >>> print('min %.2f  max %.2f' % (mci[150:].min(), mci[150:].max()))
    min -2.60  max 2.51
    '''

    return _co.MeteorologicalDrought(pre, pet, month = month, ka = ka,
                                     coefficients = coefficients,
                                     region = region, axis = axis,
                                     periodicity = periodicity,
                                     distribution = distribution,
                                     fit_method = fit_method,
                                     calibration = calibration,
                                     fit_solver = fit_solver).calculate()


def CWDI(pre, etc, axis = None, weights = None, duration_per_weight = 10):
    '''
    Calculates the Crop Water Deficit Index.

    Parameters
    ----------
    pre: array.
        Precipitation (mm).

    etc: array.
        Crop water requirements (mm).

    Optional
    --------
    axis = int. Default None.
        Calculation axis. If not set (None), multidimensional data is expanded to 1
        dimension for calculation.

    weights = list or None. Default None.
        Weighting factors, from the oldest period to the newest. Their length sets how
        many periods are weighted and the sum should be 1. Default(None) is [0.1, 0.15,
        0.2, 0.25, 0.3].

    duration_per_weight = int. Default 10.
        Length of the water deficit behind each weighting factor.

    The series behind one CWDI value is len(weights) * duration_per_weight long.

    Returns
    --------
    array
        The result, in percent.

    References
    ----------
    Li C R, You S C, Wu Y F, et al. Improved crop water deficit index for monitoring
    drought disaster change process of spring maize in the Northeast China[J].
    Transactions of the CSAE, 2019, 35(21): 175-185.

    Examples
    --------
    >>> from gma import sample_data
    >>> from gma.climet import index

    >>> d = sample_data.get('daily')
    >>> pre = d.data['pr']
    >>> pet = d.data['et0_fao']
    >>> cwdi = index.CWDI(pre, pet)
    >>> print(cwdi.round(1)[60:66])
    [68.6 68.8 69.9 70.1 73.4 78.6]
    >>> print('mean %.1f %%' % cwdi[49:].mean())
    mean 72.0 %
    '''

    if weights is None:
        weights = [0.1, 0.15, 0.2, 0.25, 0.3]

    return _mi.CropWaterDeficit(pre, etc, axis, weights,
                                duration_per_weight).calculate()


def Palmers(pre, pet, awc, axis = None, calibration = None):
    '''
    Calculates the four Palmer indices of one water balance pass.

    Parameters
    ----------
    pre: array.
        Monthly precipitation (mm).

    pet: array.
        Monthly potential evapotranspiration (mm).

    awc: float or array.
        Available water capacity of the soil (mm).

    Optional
    --------
    axis = int. Default None.
        Calculation axis. If not set (None), the time axis is the first axis.

    calibration = list, slice or None. Default None.
        Calibration period, as a pair of whole-year indices on the folded year axis,
        both inclusive, e.g. [0, 29] fits the coefficients on the first 30 years.
        Default(None) uses all data.

    Returns
    --------
    namedtuple
        The four indices of one pass, in the fields below.

            PDSI: array.
                Palmer Drought Severity Index, the meteorological state line. It answers
                how far the current spell has run, and turns within a month or two of a
                dry spell starting.

            PHDI: array.
                Palmer Hydrological Drought Index, the hydrological state line of the
                same recursion. It keeps the wet periods in the accounting instead of
                closing a spell at the first surplus, so it lags the recovery PDSI
                shows. Read this one when the question is about streamflow, reservoir or
                groundwater rather than the weather of the past months.

            PMDI: array.
                Palmer Modified Drought Index. It reads PDSI while a spell is changing
                direction and PHDI otherwise, which takes out the jump that PDSI and
                PHDI each show at a turn from wet to dry or back.

            Z: array.
                The monthly moisture anomaly. In the recursion it is the input rather
                than the product: it carries the departure of a single month and no
                persistence, so it flags the onset and the end of a spell before either
                state line moves.

    References
    ----------
    Palmer W C. Meteorological drought[R]. Washington D C: US Department of Commerce,
    Weather Bureau, 1965.

    Examples
    --------
    >>> from gma import sample_data
    >>> from gma.climet import index

    >>> d = sample_data.get('monthly')
    >>> pre = d.data['pr']
    >>> pet = d.data['et0_fao']
    >>> p = index.Palmers(pre, pet, awc = 60)
    >>> print(p.PDSI.round(2)[:6])
    [1.   1.87 2.72 2.2  3.83 3.63]
    >>> print('min %.2f  max %.2f' % (p.PDSI.min(), p.PDSI.max()))
    min -4.12  max 5.70
    '''

    return _pm.Palmers(pre, pet, awc, axis, calibration).calculate()


def scPDSI(pre, pet, awc, axis = None, calibration = None):
    '''
    Calculates the self-calibrating Palmer Drought Severity Index.

    Parameters
    ----------
    pre: array.
        Monthly precipitation (mm).

    pet: array.
        Monthly potential evapotranspiration (mm).

    awc: float or array.
        Available water capacity of the soil (mm).

    Optional
    --------
    axis = int. Default None.
        Calculation axis. If not set (None), the time axis is the first axis.

    calibration = list, slice or None. Default None.
        Calibration period, as a pair of whole-year indices on the folded year axis,
        both inclusive. Default(None) uses all data.

    The duration factors are fitted and the index is anchored on the calibration period,
    so that period has to end on December.

    Returns
    --------
    array
        The result.

    References
    ----------
    Wells N, Goddard S, Hayes M J. A self-calibrating Palmer Drought Severity Index[J].
    Journal of Climate, 2004, 17(12): 2335-2351.

    Examples
    --------
    >>> from gma import sample_data
    >>> from gma.climet import index

    >>> d = sample_data.get('monthly')
    >>> pre = d.data['pr']
    >>> pet = d.data['et0_fao']
    >>> sc = index.scPDSI(pre, pet, awc = 60)
    >>> print(sc.round(2)[:6])
    [0.65 1.25 1.86 1.61 2.73 2.72]
    >>> print('mean %.2f' % sc.mean())
    mean -0.38
    '''

    return _pm.Scpdsi(pre, pet, awc, axis, calibration).calculate()


## ---------------------------------------------------------------------------
## 工具函数：非指数，供标准化指数内部与用户自定义指数复用
## ---------------------------------------------------------------------------


def Standardize(data, axis = None, scale = 1, periodicity = 12,
                distribution = 'Gamma', fit_method = 'MLE', calibration = None,
                fit_solver = 'auto'):
    '''
    Standardizes a series into a standard normal variate.

    Not an index: this is the transformation behind the standardized indices, and it
    carries no physical meaning of its own. Naming the input is what turns the output
    into SPI (precipitation), SSI (runoff) or STI (temperature).

    The series is accumulated over scale steps, a distribution is fitted for each phase
    of the annual cycle, and the cumulative probability is mapped onto the standard
    normal quantile.

    Parameters
    ----------
    data: array.
        Series to be standardized, in any unit, e.g. mm for precipitation or runoff.

    Optional
    --------
    axis = int. Default None.
        Calculation axis. If not set (None), multidimensional data is expanded to 1
        dimension for calculation. The scale, periodicity and calibration below are
        counted along this axis.

    scale = int. Default 1.
        Accumulation window along the axis, e.g. 1, 3, 6 or 12.

    periodicity = int. Default 12.
        Periodicity of the data, e.g. 12 for a monthly series or 365 for a daily one.

    distribution = str. Default 'Gamma'.
        Distribution fitted to the accumulated series before the normal transform. Each
        option fixes how many parameters are estimated and which sign of skewness it can
        represent:

            'Gamma': two parameters, lower-bounded and right-skewed, the classical
            choice for precipitation.

            'Fisk': three parameters, the three-parameter log-logistic restricted to one
            sign of skewness. The former name 'LogLogistic' is still accepted.

            'GLO': three parameters, the generalized logistic, which covers both signs
            of skewness.

            'Pearson3': three parameters, its skewness deciding whether the distribution
            is bounded below, above or neither.

            'GEV': three parameters, with a shape-dependent lower or upper bound.

            'Weibull': three parameters, the mirrored GEV, lower-bounded and
            right-skewed.

            'Lognormal': three parameters, the logarithm of the series being normal.

            'Gumbel': two parameters, the GEV at shape 0, unbounded and thin-tailed.

            'Normal': two parameters, symmetric and unbounded.

            'Empirical': no parameters, probabilities come from the plotting position of
            each sample (Gringorten).

    fit_method = str. Default 'MLE'.
        Criterion used to estimate the parameters from the sample:

            'MLE': maximum likelihood, the most efficient on long series and the most
            sensitive to outliers.

            'MM': method of moments, cheap and explicit, but it can leave the valid
            range on strongly skewed data.

            'GMLE': generalized maximum likelihood, maximum likelihood with a Beta prior
            on the shape, stable on short or zero-inflated series.

            'LMOM': L-moments, robust to outliers.

        Not every distribution supports every criterion: 'Gamma' takes 'MLE', 'MM' and
        'GMLE'; 'Fisk', 'GLO' and 'GEV' take 'MLE' and 'LMOM'; 'Pearson3', 'Weibull',
        'Lognormal', 'Gumbel' and 'Normal' take 'MLE', 'MM' and 'LMOM'. 'Empirical'
        estimates no parameter, so fit_method and fit_solver are ignored.

        'LMOM' returns nan instead of raising when the sample L-skewness lies outside
        the range the distribution can reproduce.

    fit_solver = str. Default 'auto'.
        Solver used by the fit criterion:

            'auto': closed form where the distribution and the criterion have one,
            numerical otherwise.

            'closed': closed-form solver only.

            'numerical': numerical optimisation only.

        Closed forms exist for 'Gamma' with 'MLE' and 'MM', and for the 'LMOM' criterion
        of every distribution; the other combinations are numerical. Unavailable
        combinations are rejected.

    calibration = list, slice or None. Default None.
        Calibration period, as whole-year indices on the folded year axis, both
        inclusive. Default(None) uses all data.

    Zeros are handled as a point mass at the lower tail, the same way as SPI, and at
    least 2 valid samples are needed for every phase of the annual cycle.

    Returns
    --------
    array
        Standard normal variate, with the same shape as the input on the calculation
        axis.

    References
    ----------
    McKee T B, Doesken N J, Kleist J. The relationship of drought frequency and duration
    to time scales[C]. Proceedings of the 8th Conference on Applied Climatology, 1993:
    179-184.

    Examples
    --------
    >>> from gma import sample_data
    >>> from gma.climet import index

    >>> d = sample_data.get('monthly')
    >>> tmean = d.data['tmean']
    >>> z = index.Standardize(tmean)
    >>> print(z.round(2)[:6])
    [-0.93  0.46 -1.26  0.28  0.42  0.03]
    >>> print('mean %.3f  std %.3f' % (z.mean(), z.std()))
    mean 0.000  std 1.000
    '''

    return _ci.Standardized(data, axis, scale, periodicity, distribution,
                            fit_method, calibration, fit_solver).calculate()


def EDDI(pet, axis = None, scale = 30, periodicity = 365,
         distribution = 'Empirical', fit_method = 'MLE', calibration = None,
         fit_solver = 'auto'):
    '''
    Calculates the Evaporative Demand Drought Index (EDDI).

    The cumulative atmospheric evaporative demand over a moving window is standardized,
    which is the counterpart of SPI on the demand side: it responds to how much water
    the atmosphere asks for rather than how much it receives.

    Parameters
    ----------
    pet: array.
        Potential evapotranspiration, or reference evapotranspiration (mm).

    Optional
    --------
    axis = int. Default None.
        Calculation axis. If not set (None), multidimensional data is expanded to 1
        dimension for calculation.

    scale = int. Default 30.
        Length of the accumulation window (days). 30, 60 and 90 days are the usual
        choices.

    periodicity = int. Default 365.
        Periodicity of the data, e.g. 365 for a daily series.

    distribution = str. Default 'Empirical'.
        Distribution fitted to the accumulated series before the normal transform. Each
        option fixes how many parameters are estimated and which sign of skewness it can
        represent:

            'Gamma': two parameters, lower-bounded and right-skewed, the classical
            choice for precipitation.

            'Fisk': three parameters, the three-parameter log-logistic restricted to one
            sign of skewness. The former name 'LogLogistic' is still accepted.

            'GLO': three parameters, the generalized logistic, which covers both signs
            of skewness.

            'Pearson3': three parameters, its skewness deciding whether the distribution
            is bounded below, above or neither.

            'GEV': three parameters, with a shape-dependent lower or upper bound.

            'Weibull': three parameters, the mirrored GEV, lower-bounded and
            right-skewed.

            'Lognormal': three parameters, the logarithm of the series being normal.

            'Gumbel': two parameters, the GEV at shape 0, unbounded and thin-tailed.

            'Normal': two parameters, symmetric and unbounded.

            'Empirical': no parameters, probabilities come from the plotting position of
            each sample (Gringorten).

    fit_method = str. Default 'MLE'.
        Criterion used to estimate the parameters from the sample:

            'MLE': maximum likelihood, the most efficient on long series and the most
            sensitive to outliers.

            'MM': method of moments, cheap and explicit, but it can leave the valid
            range on strongly skewed data.

            'GMLE': generalized maximum likelihood, maximum likelihood with a Beta prior
            on the shape, stable on short or zero-inflated series.

            'LMOM': L-moments, robust to outliers.

        Not every distribution supports every criterion: 'Gamma' takes 'MLE', 'MM' and
        'GMLE'; 'Fisk', 'GLO' and 'GEV' take 'MLE' and 'LMOM'; 'Pearson3', 'Weibull',
        'Lognormal', 'Gumbel' and 'Normal' take 'MLE', 'MM' and 'LMOM'. 'Empirical'
        estimates no parameter, so fit_method and fit_solver are ignored.

        'LMOM' returns nan instead of raising when the sample L-skewness lies outside
        the range the distribution can reproduce.

    fit_solver = str. Default 'auto'.
        Solver used by the fit criterion:

            'auto': closed form where the distribution and the criterion have one,
            numerical otherwise.

            'closed': closed-form solver only.

            'numerical': numerical optimisation only.

        Closed forms exist for 'Gamma' with 'MLE' and 'MM', and for the 'LMOM' criterion
        of every distribution; the other combinations are numerical. Unavailable
        combinations are rejected.

    calibration = list, slice or None. Default None.
        Calibration period, as whole-year indices on the folded year axis, both
        inclusive. Default(None) uses all data.

    Returns
    --------
    array
        Standard normal variate, same shape as the input; the first scale - 1 samples
        are NaN.

    References
    ----------
    Hobbins M T, Wood A, McEvoy D J, et al. The Evaporative Demand Drought Index. Part
    I: linking drought evolution to variations in evaporative demand[J]. Journal of
    Hydrometeorology, 2016, 17(6): 1745-1761.

    Examples
    --------
    >>> from gma import sample_data
    >>> from gma.climet import index

    >>> d = sample_data.get('daily')
    >>> pet = d.data['et0_fao']
    >>> eddi = index.EDDI(pet)
    >>> print(eddi.round(2)[60:66])
    [0.78 0.9  0.57 0.67 0.78 0.78]
    >>> print('min %.2f  max %.2f' % (eddi[30:].min(), eddi[30:].max()))
    min -2.08  max 2.08
    '''

    return _ci.EvaporativeDemand(pet, axis, scale, periodicity, distribution,
                                 fit_method, calibration,
                                 fit_solver).calculate()


def RDI(pre, pet, axis = None, scale = 1, periodicity = 12,
        distribution = 'Gamma', fit_method = 'MLE', calibration = None,
        fit_solver = 'auto'):
    '''
    Calculates the Reconnaissance Drought Index (RDI).

    The index is built on alpha = ΣP / ΣPET over a moving window, which is then
    standardized. The accumulation is done on precipitation and demand separately and
    only then divided, since the ratio of window sums is not the sum of pointwise
    ratios. Because alpha can be exactly zero in a rainless window, the point mass at
    zero is handled the same way as in SPI.

    Parameters
    ----------
    pre: array.
        Precipitation (mm).

    pet: array.
        Potential evapotranspiration (mm), same shape as pre.

    Optional
    --------
    axis = int. Default None.
        Calculation axis. If not set (None), multidimensional data is expanded to 1
        dimension for calculation. The scale, periodicity and calibration below are
        counted along this axis.

    scale = int. Default 1.
        Length of the accumulation window (months). 3, 6 and 12 are the usual choices.

    periodicity = int. Default 12.
        Periodicity of the data, e.g. 12 for a monthly series.

    distribution = str. Default 'Gamma'.
        Distribution fitted to the accumulated series before the normal transform. Each
        option fixes how many parameters are estimated and which sign of skewness it can
        represent:

            'Gamma': two parameters, lower-bounded and right-skewed, the classical
            choice for precipitation.

            'Fisk': three parameters, the three-parameter log-logistic restricted to one
            sign of skewness. The former name 'LogLogistic' is still accepted.

            'GLO': three parameters, the generalized logistic, which covers both signs
            of skewness.

            'Pearson3': three parameters, its skewness deciding whether the distribution
            is bounded below, above or neither.

            'GEV': three parameters, with a shape-dependent lower or upper bound.

            'Weibull': three parameters, the mirrored GEV, lower-bounded and
            right-skewed.

            'Lognormal': three parameters, the logarithm of the series being normal.

            'Gumbel': two parameters, the GEV at shape 0, unbounded and thin-tailed.

            'Normal': two parameters, symmetric and unbounded.

            'Empirical': no parameters, probabilities come from the plotting position of
            each sample (Gringorten).

    fit_method = str. Default 'MLE'.
        Criterion used to estimate the parameters from the sample:

            'MLE': maximum likelihood, the most efficient on long series and the most
            sensitive to outliers.

            'MM': method of moments, cheap and explicit, but it can leave the valid
            range on strongly skewed data.

            'GMLE': generalized maximum likelihood, maximum likelihood with a Beta prior
            on the shape, stable on short or zero-inflated series.

            'LMOM': L-moments, robust to outliers.

        Not every distribution supports every criterion: 'Gamma' takes 'MLE', 'MM' and
        'GMLE'; 'Fisk', 'GLO' and 'GEV' take 'MLE' and 'LMOM'; 'Pearson3', 'Weibull',
        'Lognormal', 'Gumbel' and 'Normal' take 'MLE', 'MM' and 'LMOM'. 'Empirical'
        estimates no parameter, so fit_method and fit_solver are ignored.

        'LMOM' returns nan instead of raising when the sample L-skewness lies outside
        the range the distribution can reproduce.

    fit_solver = str. Default 'auto'.
        Solver used by the fit criterion:

            'auto': closed form where the distribution and the criterion have one,
            numerical otherwise.

            'closed': closed-form solver only.

            'numerical': numerical optimisation only.

        Closed forms exist for 'Gamma' with 'MLE' and 'MM', and for the 'LMOM' criterion
        of every distribution; the other combinations are numerical. Unavailable
        combinations are rejected.

    calibration = list, slice or None. Default None.
        Calibration period, as whole-year indices on the folded year axis, both
        inclusive. Default(None) uses all data.

    Returns
    --------
    array
        Standard normal variate, same shape as the input; windows with no demand are
        NaN.

    References
    ----------
    Tsakiris G, Vangelis H. Establishing a drought index incorporating
    evapotranspiration[J]. European Water, 2005, 9(10): 3-11.

    Examples
    --------
    >>> from gma import sample_data
    >>> from gma.climet import index

    >>> d = sample_data.get('monthly')
    >>> pre = d.data['pr']
    >>> pet = d.data['et0_fao']
    >>> rdi = index.RDI(pre, pet)
    >>> print(rdi.round(2)[:6])
    [ 0.27 -0.44  0.93 -1.94  1.79  0.37]
    >>> print('min %.2f  max %.2f' % (rdi.min(), rdi.max()))
    min -3.03  max 2.68
    '''

    return _ci.ReconnaissanceDrought(pre, pet, axis, scale, periodicity,
                                     distribution, fit_method, calibration,
                                     fit_solver).calculate()


def SESR(et, pet, axis = None, scale = 1, periodicity = 12,
         distribution = 'Empirical', fit_method = 'MLE', calibration = None,
         fit_solver = 'auto'):
    '''
    Calculates the Standardized Evapotranspiration Stress Ratio (SESR).

    The ratio of actual to potential evapotranspiration is standardized. A low value
    means the surface cannot meet the atmospheric demand, which is the signature of an
    evapotranspiration-driven drought.

    Parameters
    ----------
    et: array.
        Actual evapotranspiration (mm). The source is left to the caller; gma does not
        derive actual evapotranspiration from other variables.

    pet: array.
        Potential evapotranspiration (mm), same shape as et.

    Optional
    --------
    axis = int. Default None.
        Calculation axis. If not set (None), multidimensional data is expanded to 1
        dimension for calculation.

    scale = int. Default 1.
        Length of the accumulation window. Both series are accumulated before dividing.

    periodicity = int. Default 12.
        Periodicity of the data, e.g. 12 for a monthly series.

    distribution = str. Default 'Empirical'.
        Distribution fitted to the accumulated series before the normal transform. Each
        option fixes how many parameters are estimated and which sign of skewness it can
        represent:

            'Gamma': two parameters, lower-bounded and right-skewed, the classical
            choice for precipitation.

            'Fisk': three parameters, the three-parameter log-logistic restricted to one
            sign of skewness. The former name 'LogLogistic' is still accepted.

            'GLO': three parameters, the generalized logistic, which covers both signs
            of skewness.

            'Pearson3': three parameters, its skewness deciding whether the distribution
            is bounded below, above or neither.

            'GEV': three parameters, with a shape-dependent lower or upper bound.

            'Weibull': three parameters, the mirrored GEV, lower-bounded and
            right-skewed.

            'Lognormal': three parameters, the logarithm of the series being normal.

            'Gumbel': two parameters, the GEV at shape 0, unbounded and thin-tailed.

            'Normal': two parameters, symmetric and unbounded.

            'Empirical': no parameters, probabilities come from the plotting position of
            each sample (Gringorten).

    fit_method = str. Default 'MLE'.
        Criterion used to estimate the parameters from the sample:

            'MLE': maximum likelihood, the most efficient on long series and the most
            sensitive to outliers.

            'MM': method of moments, cheap and explicit, but it can leave the valid
            range on strongly skewed data.

            'GMLE': generalized maximum likelihood, maximum likelihood with a Beta prior
            on the shape, stable on short or zero-inflated series.

            'LMOM': L-moments, robust to outliers.

        Not every distribution supports every criterion: 'Gamma' takes 'MLE', 'MM' and
        'GMLE'; 'Fisk', 'GLO' and 'GEV' take 'MLE' and 'LMOM'; 'Pearson3', 'Weibull',
        'Lognormal', 'Gumbel' and 'Normal' take 'MLE', 'MM' and 'LMOM'. 'Empirical'
        estimates no parameter, so fit_method and fit_solver are ignored.

        'LMOM' returns nan instead of raising when the sample L-skewness lies outside
        the range the distribution can reproduce.

    fit_solver = str. Default 'auto'.
        Solver used by the fit criterion:

            'auto': closed form where the distribution and the criterion have one,
            numerical otherwise.

            'closed': closed-form solver only.

            'numerical': numerical optimisation only.

        Closed forms exist for 'Gamma' with 'MLE' and 'MM', and for the 'LMOM' criterion
        of every distribution; the other combinations are numerical. Unavailable
        combinations are rejected.

    calibration = list, slice or None. Default None.
        Calibration period, as whole-year indices on the folded year axis, both
        inclusive. Default(None) uses all data.

    The ratio is bounded in 0-1 and a Beta distribution is not among the supported ones,
    so the empirical transform is the safer default.

    Returns
    --------
    array
        Standard normal variate, same shape as the input; windows with no demand are
        NaN.

    References
    ----------
    Vicente-Serrano S M, Miralles D G, Domínguez-Castro F, et al. Global drought
    identification, monitoring and assessment with multiple indicators[M]//Hydrological
    Drought. Elsevier, 2021: 31-56.

    Examples
    --------
    >>> from gma import sample_data
    >>> from gma.climet import index

    >>> d = sample_data.get('monthly')
    >>> pre = d.data['pr']
    >>> pet = d.data['et0_fao']
    >>> sesr = index.SESR(pre, pet)
    >>> print(sesr.round(2)[1:7])
    [-0.78  0.9  -2.08  2.08  0.3  -1.18]
    >>> print('min %.2f  max %.2f' % (sesr[1:].min(), sesr[1:].max()))
    min -2.08  max 2.08
    '''

    return _ci.EvapotranspirationStress(et, pet, axis, scale, periodicity,
                                        distribution, fit_method, calibration,
                                        fit_solver).calculate()
