# -*- coding: utf-8 -*-
"""气候气象指数：标准化族 SPI/SPEI/SWAP、原量纲族 PAP/PCI/RMI/CWDI 与 Palmer 族。"""

from .._algos.climet import clindex as _ci
from .._algos.climet import meindex as _mi
from .._algos.climet import palmer as _pm


def SPEI(pre, pet, axis = None, scale = 1, periodicity = 12, distribution = 'Fisk',
         fit_method = 'LMOM', calibration = None, fit_solver = 'auto'):
    '''
    Calculate the Standardized Precipitation Evapotranspiration Index. 
    
    Parameters
    ----------
    pre: array. 
        Precipitation (mm).

    pet: array. 
        Potential evapotranspiration (mm).

    **Optional
    ----------
    axis = int. Default None. 
        Calculation axis. If not set (None), multidimensional data will be expanded to 1 dimension for calculation.

    scale = int. Default 1.
        Time scale. For example: 1, 3 or others.
    
    periodicity = int. Default 12. 
        Periodicity of data. For example: the monthly scale can have a period of 12.
        
    distribution = str. Default 'Fisk'.
        Distribution fitted to the series before the normal transform. Each
        option fixes how many parameters are estimated and which sign of
        skewness it can represent:

            'Gamma': two parameters, lower-bounded and right-skewed; the
                classical choice for precipitation (SPI).

            'Fisk': three parameters (shape, scale, location); the
                three-parameter log-logistic,
                F(x) = 1 / (1 + (alpha / (x - gamma1)) ** beta), i.e. the
                generalized logistic restricted to shape k = -1 / beta, so it
                cannot represent the other sign of skewness. The former name
                'LogLogistic' is still accepted.

            'GLO': three parameters; the generalized logistic of Hosking (1997),
                which covers both signs of skewness and is the distribution used
                by the reference SPEI implementations.

            'Pearson3': three parameters; the sign of its skewness decides
                whether the distribution is bounded below, bounded above, or
                unbounded.

            'GEV': three parameters; the generalized extreme value distribution,
                with a shape-dependent lower or upper bound.

            'Weibull': three parameters; the mirrored GEV, lower-bounded and
                right-skewed, for series with a hard minimum.

            'Lognormal': three parameters; the logarithm of the series is
                normal, so it is lower-bounded and right-skewed.

            'Gumbel': two parameters; the GEV at shape 0, unbounded and
                thin-tailed.

            'Normal': two parameters; symmetric and unbounded, as a plain
                baseline.

            'Empirical': no parameters; probabilities come from the plotting
                position of each sample (Gringorten), so no shape is assumed.
            
    fit_method = str. Default 'LMOM'.
        Criterion used to estimate the parameters from the sample:

            'MLE': maximum likelihood; weights all samples equally, most
                efficient on long series, but the most sensitive to outliers and
                unreliable on short series.

            'MM': method of moments; matches the sample mean, variance and
                skewness, cheap and explicit, but can return parameters outside
                the valid range for strongly skewed data.

            'GMLE': generalized maximum likelihood; maximum likelihood with a
                Beta prior on the shape parameter, which keeps the estimate
                finite and stable on short or zero-inflated series.

            'LMOM': L-moments; matches L-location, L-scale and L-skewness instead
                of ordinary moments, so it is robust to outliers and is the
                criterion used by the Hosking reference implementations.

        Not every distribution supports every criterion; the combinations are
        listed below:

            'Gamma': 'MLE', 'MM', 'GMLE'.

            'Fisk': 'MLE', 'LMOM'.

            'GLO': 'MLE', 'LMOM'.

            'Pearson3': 'MLE', 'MM', 'LMOM'.

            'GEV': 'MLE', 'LMOM'.

            'Weibull': 'MLE', 'MM', 'LMOM'.

            'Lognormal': 'MLE', 'MM', 'LMOM'.

            'Gumbel': 'MLE', 'MM', 'LMOM'.

            'Normal': 'MLE', 'MM', 'LMOM'.

            'Empirical': no parameters, so fit_method and fit_solver are ignored.

        'LMOM' returns nan for a series whose sample L-skewness is outside the range the
        distribution can reproduce, for example a left-skewed series fitted by 'Weibull',
        rather than raising an error.

    fit_solver = str. Default 'auto'.
        Solver used by the fit criterion:

            'auto': closed-form solver when available, otherwise numerical,

            'closed': closed-form solver,

            'numerical': numerical optimisation.

        Available solvers for each distribution and criterion are:

            'Gamma': 'MLE' - 'closed', 'numerical'; 'MM' - 'closed'; 'GMLE' - 'numerical'.

            'Fisk': 'MLE' - 'numerical'; 'LMOM' - 'closed'.

            'GLO': 'MLE' - 'numerical'; 'LMOM' - 'closed'.

            'Pearson3': 'MLE' - 'numerical'; 'MM' - 'numerical'; 'LMOM' - 'closed'.

            'GEV': 'MLE' - 'numerical'; 'LMOM' - 'closed'.

            'Weibull': 'MLE' - 'numerical'; 'MM' - 'numerical'; 'LMOM' - 'closed'.

            'Lognormal': 'MLE' - 'numerical'; 'MM' - 'numerical'; 'LMOM' - 'closed'.

            'Gumbel': 'MLE' - 'numerical'; 'MM' - 'numerical'; 'LMOM' - 'closed'.

            'Normal': 'MLE' - 'numerical'; 'MM' - 'numerical'; 'LMOM' - 'closed'.

        Unavailable criterion / solver combinations are rejected.

    calibration = list, slice or None. Default None.
        Interval of the samples used to fit distribution parameters, counted along the
        calculated axis. Default(None) uses all samples.

            Fit parameters with the 1st to the 5th sample (closed interval):

                calibration = [0, 5]

            With a step, i.e. the 1st, 3rd and 5th sample:

                calibration = [0, 5, 2]

            The two-value form is a closed interval and the three-value form adds a step.
            A stop of -1 means up to the last sample, and a slice object is used as is.
            The fitted parameters are then applied to all samples.
    
    *Note: scale, periodicity, Calibration are based on calculated axis!

    Returns
    ----------
    Type: array.
    
    References
    ----------
    Vicente-Serrano S M , S Beguería, JI López-Moreno. A Multiscalar Drought Index 
    Sensitive to Global Warming: The Standardized Precipitation Evapotranspiration Index[J]. 
    Journal of Climate, 2010, 23(7):1696-1718.  
    
    '''

    return _ci.WaterBalance(pre, pet, axis, scale, periodicity, distribution, fit_method,
                            calibration, fit_solver).calculate()

def PAP(pre, axis = None, scale = 1, periodicity = 12):
    '''
    Calculate fluctuation of precipitation to multi-year averages.
    
    Parameters
    ----------
    pre: array. 
        Precipitation (mm).

    **Optional
    ----------
    axis = int. Default None. 
        Calculation axis. If not set (None), multidimensional data will be expanded to 1 dimension for calculation.

    scale = int. Default 1.
        Time scale. For example: 1, 3 or others.
    
    periodicity = int. Default 12. 
        Periodicity of data. For example: the monthly scale can have a period of 12.
    
    *Note: scale, periodicity are based on calculated axis!

    Returns
    ----------
    Type: array.
    
    References
    ----------
    https://image.data.cma.cn/staticDry/article/20170927151824947.pdf
    
    '''
    
    return _ci.Percentage(pre, axis, scale, periodicity).calculate()

def PCI(pre, axis = None, scale = 1, periodicity = 12):
    '''
    Calculate Precipitation Concentration Index.
    
    Parameters
    ----------
    pre: array. 
        Precipitation (mm).

    **Optional
    ----------
    axis = int. Default None. 
        Calculation axis. If not set (None), multidimensional data will be expanded to 1 dimension for calculation.

    scale = int. Default 1.
        Time scale. For example: 1, 3 or others.

    periodicity = int. Default 12. 
        Periodicity of data. For example: the monthly scale can have a period of 12.
    
    *Note: scale, periodicity are based on calculated axis!

    Returns
    ----------
    Type: array.
    
    *Note: 
        
        1.PCI is expressed in percent.

        2.The PCI index scales down the amount of axis data. On axis, 
    there is only one set of results per periodicity.
    
        3.Data on axis with less than one periodicity will not be computed!.
    
    References
    ----------
    De Luis M, González-Hidalgo J C, Raventós J, et al. 1997. Distribucion espacial de la 
    concentracion y agresividad de la lluvia en el territorio de la Comunidad Valenciana [J]. 
    Cuaternario y Geomorfologia, 11: 33–44.
    
    Oliver J E. 1980. Monthly precipitation distribution: A comparative index [J]. Professional
    Geographer, 32: 300–309.
    
    '''
    
    return _ci.Concentration(pre, axis, scale, periodicity).calculate()

def SPI(pre, axis = None, scale = 1, periodicity = 12, distribution = 'Gamma', 
        fit_method = 'MLE', calibration = None, fit_solver = 'auto'):   
    '''
    Calculate the Standardized Precipitation Index.
    
    Parameters
    ----------
    pre: array. 
        Precipitation (mm).

    **Optional
    ----------
    axis = int. Default None. 
        Calculation axis. If not set (None), multidimensional data will be expanded to 1 dimension for calculation.

    scale = int. Default 1.
        Time scale. For example: 1, 3 or others.
    
    periodicity = int. Default 12. 
        Periodicity of data. For example: the monthly scale can have a period of 12.
        
    distribution = str. Default 'Gamma'.
        Distribution fitted to the series before the normal transform. Each
        option fixes how many parameters are estimated and which sign of
        skewness it can represent:

            'Gamma': two parameters, lower-bounded and right-skewed; the
                classical choice for precipitation (SPI).

            'Fisk': three parameters (shape, scale, location); the
                three-parameter log-logistic,
                F(x) = 1 / (1 + (alpha / (x - gamma1)) ** beta), i.e. the
                generalized logistic restricted to shape k = -1 / beta, so it
                cannot represent the other sign of skewness. The former name
                'LogLogistic' is still accepted.

            'GLO': three parameters; the generalized logistic of Hosking (1997),
                which covers both signs of skewness and is the distribution used
                by the reference SPEI implementations.

            'Pearson3': three parameters; the sign of its skewness decides
                whether the distribution is bounded below, bounded above, or
                unbounded.

            'GEV': three parameters; the generalized extreme value distribution,
                with a shape-dependent lower or upper bound.

            'Weibull': three parameters; the mirrored GEV, lower-bounded and
                right-skewed, for series with a hard minimum.

            'Lognormal': three parameters; the logarithm of the series is
                normal, so it is lower-bounded and right-skewed.

            'Gumbel': two parameters; the GEV at shape 0, unbounded and
                thin-tailed.

            'Normal': two parameters; symmetric and unbounded, as a plain
                baseline.

            'Empirical': no parameters; probabilities come from the plotting
                position of each sample (Gringorten), so no shape is assumed.
            
    fit_method = str. Default 'MLE'.
        Criterion used to estimate the parameters from the sample:

            'MLE': maximum likelihood; weights all samples equally, most
                efficient on long series, but the most sensitive to outliers and
                unreliable on short series.

            'MM': method of moments; matches the sample mean, variance and
                skewness, cheap and explicit, but can return parameters outside
                the valid range for strongly skewed data.

            'GMLE': generalized maximum likelihood; maximum likelihood with a
                Beta prior on the shape parameter, which keeps the estimate
                finite and stable on short or zero-inflated series.

            'LMOM': L-moments; matches L-location, L-scale and L-skewness instead
                of ordinary moments, so it is robust to outliers and is the
                criterion used by the Hosking reference implementations.

        Not every distribution supports every criterion; the combinations are
        listed below:

            'Gamma': 'MLE', 'MM', 'GMLE'.

            'Fisk': 'MLE', 'LMOM'.

            'GLO': 'MLE', 'LMOM'.

            'Pearson3': 'MLE', 'MM', 'LMOM'.

            'GEV': 'MLE', 'LMOM'.

            'Weibull': 'MLE', 'MM', 'LMOM'.

            'Lognormal': 'MLE', 'MM', 'LMOM'.

            'Gumbel': 'MLE', 'MM', 'LMOM'.

            'Normal': 'MLE', 'MM', 'LMOM'.

            'Empirical': no parameters, so fit_method and fit_solver are ignored.

        'LMOM' returns nan for a series whose sample L-skewness is outside the range the
        distribution can reproduce, for example a left-skewed series fitted by 'Weibull',
        rather than raising an error.

    fit_solver = str. Default 'auto'.
        Solver used by the fit criterion:

            'auto': closed-form solver when available, otherwise numerical,

            'closed': closed-form solver,

            'numerical': numerical optimisation.

        Available solvers for each distribution and criterion are:

            'Gamma': 'MLE' - 'closed', 'numerical'; 'MM' - 'closed'; 'GMLE' - 'numerical'.

            'Fisk': 'MLE' - 'numerical'; 'LMOM' - 'closed'.

            'GLO': 'MLE' - 'numerical'; 'LMOM' - 'closed'.

            'Pearson3': 'MLE' - 'numerical'; 'MM' - 'numerical'; 'LMOM' - 'closed'.

            'GEV': 'MLE' - 'numerical'; 'LMOM' - 'closed'.

            'Weibull': 'MLE' - 'numerical'; 'MM' - 'numerical'; 'LMOM' - 'closed'.

            'Lognormal': 'MLE' - 'numerical'; 'MM' - 'numerical'; 'LMOM' - 'closed'.

            'Gumbel': 'MLE' - 'numerical'; 'MM' - 'numerical'; 'LMOM' - 'closed'.

            'Normal': 'MLE' - 'numerical'; 'MM' - 'numerical'; 'LMOM' - 'closed'.

        Unavailable criterion / solver combinations are rejected.

    calibration = list, slice or None. Default None.
        Interval of the samples used to fit distribution parameters, counted along the
        calculated axis. Default(None) uses all samples.

            Fit parameters with the 1st to the 5th sample (closed interval):

                calibration = [0, 5]

            With a step, i.e. the 1st, 3rd and 5th sample:

                calibration = [0, 5, 2]

            The two-value form is a closed interval and the three-value form adds a step.
            A stop of -1 means up to the last sample, and a slice object is used as is.
            The fitted parameters are then applied to all samples.
    
    *Note: scale, periodicity, Calibration are based on calculated axis!

    Returns
    ----------
    Type: array.
    
    References
    ----------
    McKee T B, Doesken N J, Kleis J. The relationship of drought frequency and duration to time scales[R]. 
    Eighth Conf. on Applied Climatology, Anaheim, CA: American Meteor Society, 1993.
    
    '''

    return _ci.Standardized(pre, axis, scale, periodicity, distribution, fit_method,
                            calibration, fit_solver).calculate()

def RMI(pre, pet, axis = None, scale = 1):   
    '''
    Calculate Relative Moisture Index.
    
    Parameters
    ----------
    pre: array. 
        Precipitation (mm).
        
    pet: array. 
        Potential evapotranspiration (mm).

    **Optional
    ----------
    axis = int. Default None. 
        Calculation axis. If not set (None), multidimensional data will be expanded to 1 dimension for calculation.

    scale = int. Default 1.
        Time scale. For example: 1, 3 or others.

    Returns
    ----------
    Type: array.
    
    References
    ----------
    https://image.data.cma.cn/staticDry/article/20170927151824947.pdf
    
    '''
    
    return _ci.RelativeMoisture(pre, pet, axis, scale).calculate()

def SWAP(pre, a = 0.9, n = 44, axis = None, scale = 1, periodicity = 365, distribution = 'Gamma', 
        fit_method = 'MLE', calibration = None, fit_solver = 'auto'):   
    '''
    Calculate the Standardized Weighted Average of Precipitation.
    
    Parameters
    ----------
    pre: array. 
        Precipitation (mm).

    **Optional
    ----------
    a = float. Default 0.9. 
        The parameter of weight decay over time.
        
    N = int. Default 44. 
        Days of Impact in the Early Stage.  

        *Note: n days at the head of the series are consumed by the weighted window.
        The series must therefore be longer than n + 2 * periodicity.
    
    axis = int. Default None. 
        Calculation axis. If not set (None), multidimensional data will be expanded to 1 dimension for calculation.

    scale = int. Default 1.
        Time scale. For example: 1, 3 or others.
    
    periodicity = int. Default 365. 
        periodicity of data. For example: the monthly scale can have a period of 12.
        
    distribution = str. Default 'Gamma'.
        Distribution fitted to the series before the normal transform. Each
        option fixes how many parameters are estimated and which sign of
        skewness it can represent:

            'Gamma': two parameters, lower-bounded and right-skewed; the
                classical choice for precipitation (SPI).

            'Fisk': three parameters (shape, scale, location); the
                three-parameter log-logistic,
                F(x) = 1 / (1 + (alpha / (x - gamma1)) ** beta), i.e. the
                generalized logistic restricted to shape k = -1 / beta, so it
                cannot represent the other sign of skewness. The former name
                'LogLogistic' is still accepted.

            'GLO': three parameters; the generalized logistic of Hosking (1997),
                which covers both signs of skewness and is the distribution used
                by the reference SPEI implementations.

            'Pearson3': three parameters; the sign of its skewness decides
                whether the distribution is bounded below, bounded above, or
                unbounded.

            'GEV': three parameters; the generalized extreme value distribution,
                with a shape-dependent lower or upper bound.

            'Weibull': three parameters; the mirrored GEV, lower-bounded and
                right-skewed, for series with a hard minimum.

            'Lognormal': three parameters; the logarithm of the series is
                normal, so it is lower-bounded and right-skewed.

            'Gumbel': two parameters; the GEV at shape 0, unbounded and
                thin-tailed.

            'Normal': two parameters; symmetric and unbounded, as a plain
                baseline.

            'Empirical': no parameters; probabilities come from the plotting
                position of each sample (Gringorten), so no shape is assumed.
            
    fit_method = str. Default 'MLE'.
        Criterion used to estimate the parameters from the sample:

            'MLE': maximum likelihood; weights all samples equally, most
                efficient on long series, but the most sensitive to outliers and
                unreliable on short series.

            'MM': method of moments; matches the sample mean, variance and
                skewness, cheap and explicit, but can return parameters outside
                the valid range for strongly skewed data.

            'GMLE': generalized maximum likelihood; maximum likelihood with a
                Beta prior on the shape parameter, which keeps the estimate
                finite and stable on short or zero-inflated series.

            'LMOM': L-moments; matches L-location, L-scale and L-skewness instead
                of ordinary moments, so it is robust to outliers and is the
                criterion used by the Hosking reference implementations.

        Not every distribution supports every criterion; the combinations are
        listed below:

            'Gamma': 'MLE', 'MM', 'GMLE'.

            'Fisk': 'MLE', 'LMOM'.

            'GLO': 'MLE', 'LMOM'.

            'Pearson3': 'MLE', 'MM', 'LMOM'.

            'GEV': 'MLE', 'LMOM'.

            'Weibull': 'MLE', 'MM', 'LMOM'.

            'Lognormal': 'MLE', 'MM', 'LMOM'.

            'Gumbel': 'MLE', 'MM', 'LMOM'.

            'Normal': 'MLE', 'MM', 'LMOM'.

            'Empirical': no parameters, so fit_method and fit_solver are ignored.

        'LMOM' returns nan for a series whose sample L-skewness is outside the range the
        distribution can reproduce, for example a left-skewed series fitted by 'Weibull',
        rather than raising an error.

    fit_solver = str. Default 'auto'.
        Solver used by the fit criterion:

            'auto': closed-form solver when available, otherwise numerical,

            'closed': closed-form solver,

            'numerical': numerical optimisation.

        Available solvers for each distribution and criterion are:

            'Gamma': 'MLE' - 'closed', 'numerical'; 'MM' - 'closed'; 'GMLE' - 'numerical'.

            'Fisk': 'MLE' - 'numerical'; 'LMOM' - 'closed'.

            'GLO': 'MLE' - 'numerical'; 'LMOM' - 'closed'.

            'Pearson3': 'MLE' - 'numerical'; 'MM' - 'numerical'; 'LMOM' - 'closed'.

            'GEV': 'MLE' - 'numerical'; 'LMOM' - 'closed'.

            'Weibull': 'MLE' - 'numerical'; 'MM' - 'numerical'; 'LMOM' - 'closed'.

            'Lognormal': 'MLE' - 'numerical'; 'MM' - 'numerical'; 'LMOM' - 'closed'.

            'Gumbel': 'MLE' - 'numerical'; 'MM' - 'numerical'; 'LMOM' - 'closed'.

            'Normal': 'MLE' - 'numerical'; 'MM' - 'numerical'; 'LMOM' - 'closed'.

        Unavailable criterion / solver combinations are rejected.

    calibration = list, slice or None. Default None.
        Interval of the samples used to fit distribution parameters, counted along the
        calculated axis. Default(None) uses all samples.

            Fit parameters with the 1st to the 5th sample (closed interval):

                calibration = [0, 5]

            With a step, i.e. the 1st, 3rd and 5th sample:

                calibration = [0, 5, 2]

            The two-value form is a closed interval and the three-value form adds a step.
            A stop of -1 means up to the last sample, and a slice object is used as is.
            The fitted parameters are then applied to all samples.
    
    *Note: scale, periodicity, Calibration are based on calculated axis!

    Returns
    ----------
    Type: array.
    
    References
    ----------
    J2009-Determining the start, duration, and strength of flood and drought with daily precipitation: Rational
    J2014-The day-to-day monitoring of the 2011 severe drought in China.
    GB/T 20481—201× Grades of meteorological drought.
    
    '''
    
    return _ci.Weighted(pre, a, n, axis = axis, scale = scale, periodicity = periodicity,
                        distribution = distribution, fit_method = fit_method,
                        calibration = calibration, fit_solver = fit_solver).calculate()
def CWDI(pre, etc, axis = None, weights = [0.1, 0.15, 0.2, 0.25, 0.3], duration_per_weight = 10):
    '''
    Calculate Crop Water Deficit Index.
    
    Parameters
    ----------
    pre: array. 
        Precipitation (mm).
        
    etc: array. 
        Crop water requirements (mm).

    **Optional
    ----------
    axis = int. Default None. 
        Calculation axis. If not set (None), multidimensional data will be expanded to 1 dimension for calculation.

    weights = list. Default [0.1, 0.15, 0.2, 0.25, 0.3].
        Weighting factors. The length of weights determines the number of weighting factors, and the sum of weights 
        should be 1. Date from oldest to newest.

    duration_per_weight = int. Default 10. 
        The length of water deficit corresponding to each weighting factor.
    
    *Note: The data used in calculating each CWDI is len(weights) × duration_per_weight.

    Returns
    ----------
    Type: array(%).
    
    References
    ----------
    Li Chongrui, You Songcai, Wu Yongfeng, Wang Yihao. Improved crop water deficit index for monitoring 
    drought disaster change process of spring maize in the Northeast China[J]. 
    Transactions of the Chinese Society of Agricultural Engineering (Transactions of the CSAE), 
    2019, 35(21): 175-185. DOI: 10.11975/j.issn.1002-6819.2019.21.021
    
    '''

    return _mi.CropWaterDeficit(pre, etc, axis, weights, duration_per_weight).calculate()

def Palmers(pre, pet, awc, axis = None, calibration = None):
    '''
    Calculate the four Palmer indices in one pass.

    Parameters
    ----------
    pre: array.
        Monthly precipitation (mm).

    pet: array.
        Monthly potential evapotranspiration (mm).

    awc: float or array.
        Available water capacity of the soil (mm).

    **Optional
    ----------
    axis = int. Default None.
        Calculation axis. If not set (None), the time axis is the first axis.

    calibration = list, slice or None. Default None.
        Calibration period, as a pair of whole-year indices on the folded year axis,
        both inclusive. Default(None) using all data. For example:

            Fit the coefficients on the first 30 years:

                calibration = [0, 29]

    Returns
    ----------
    Type: namedtuple, with the fields below.

    ``PDSI``: array.
        Palmer Drought Severity Index, the meteorological state line. It answers how
        far the current spell has run, and turns within a month or two of a dry spell
        starting.

    ``PHDI``: array.
        Palmer Hydrological Drought Index, the hydrological state line of the same
        recursion. It keeps the wet periods in the accounting instead of closing a
        spell at the first surplus, so it lags the recovery PDSI shows. Read this one
        when the question is about streamflow, reservoir or groundwater rather than
        about the weather of the past months.

    ``PMDI``: array.
        Palmer Modified Drought Index. It reads PDSI while a spell is changing
        direction and PHDI otherwise, which takes out the jump that PDSI and PHDI
        each show at a turn from wet to dry or back.

    ``Z``: array.
        The monthly moisture anomaly. In the recursion it is the input rather than
        the product: it carries the departure of a single month and no persistence,
        so it flags the onset and the end of a spell before either state line moves.

    Notes
    ----------
    The four fields are not four spellings of one number. PDSI, PHDI and PMDI are three
    state lines read off one recursion pass, and Z is that pass's input, so the family
    comes out of a single build of the water balance, the CAFEC coefficients and the
    Z series. Ask for the whole namedtuple rather than reaching for one field at a time;
    a separate call per index would repeat that build. Use ``_asdict()`` to get the same
    content as a dict.

    scPDSI is not among the fields. It calibrates its own duration factors on the
    calibration period and re-anchors the Z series against them, which is a separate
    pass, see ``scPDSI``.

    References
    ----------
    Palmer W C. Meteorological drought[R]. Washington D C: US Department of Commerce,
    Weather Bureau, 1965.

    '''

    return _pm.Palmers(pre, pet, awc, axis, calibration).calculate()

def scPDSI(pre, pet, awc, axis = None, calibration = None):
    '''
    Calculate the self-calibrating Palmer Drought Severity Index.

    Parameters
    ----------
    pre: array.
        Monthly precipitation (mm).

    pet: array.
        Monthly potential evapotranspiration (mm).

    awc: float or array.
        Available water capacity of the soil (mm).

    **Optional
    ----------
    axis = int. Default None.
        Calculation axis. If not set (None), the time axis is the first axis.

    calibration = list, slice or None. Default None.
        Calibration period, as a pair of whole-year indices on the folded year axis,
        both inclusive. Default(None) using all data. The duration factors are fitted
        and the index is anchored on this period, so it must end on December.

    Returns
    ----------
    Type: array.

    References
    ----------
    Wells N, Goddard S, Hayes M J. A self-calibrating Palmer Drought Severity Index[J].
    Journal of Climate, 2004, 17(12): 2335-2351.

    '''

    return _pm.Scpdsi(pre, pet, awc, axis, calibration).calculate()
