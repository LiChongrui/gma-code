# -*- coding: utf-8 -*-
'''
Climate diagnosis: homogeneity and change point tests.
'''

from .._algos.climet import cmana as _cm


def MannKendall(data, axis = None):
    '''
    Mutation test for time series data based on Mann-Kendall method.

    Parameters
    ----------
    data: array.
        data to be tested.

    Optional
    --------
    axis = int. Default None.
        Calculation axis. If not set (None), multidimensional data will be expanded to 1
        dimension for calculation.

    Returns
    --------
    namedtuple
        Contains both forward (UFk) and reverse (UBk) results.

    Note
    --------
    Missing values (NaN or inf) are rejected. They would otherwise be compared as the
    smallest value, which changes UFk/UBk without any warning.

    Examples
    --------
    >>> from gma import sample_data
    >>> from gma.climet import diagnosis

    >>> d = sample_data.get('monthly')
    >>> pre = d.data['pr']
    >>> ann = pre.reshape(30, 12).sum(axis = 1)
    >>> res = diagnosis.MannKendall(ann)
    >>> print(res.UFk.round(2)[-3:])
    [-2.53 -2.89 -3.19]
    >>> print(res.UBk.round(2)[-3:])
    [-0.52  1.    0.  ]
    '''


    return _cm.MannKendallTest(data, axis).calculate()

def Buishand(data, axis = None, method = 'Q'):
    '''
    Checks homogeneity test using Buishand's methods proposed in T. A. Buishand (1982).

    Parameters
    ----------
    data: array.
        Data to be tested.

    Optional
    --------
    axis = int. Default None.
        Calculation axis. If not set (None), multidimensional data will be expanded to 1
        dimension for calculation.

    method = str. Default 'Q'.
        Buishand's method. Supported methods include:

        'Q', 'Range', 'LL Ratio', 'U'.

    Returns
    --------
    namedtuple
        Statistic:
            R('Range'): Buishand's Q Statistics range divided by squire root of sample
            size [R/sqrt(n)].

            Q('Q'): Maximum of absolute Buishand's Q Statistics divided by squire root
            of sample size [Q/sqrt(n)].

            V('LL Ratio'): Maximum of absolute Buishand's weighted adjusted partial sum
            S.

            U('U'): Buishand's U Statistics.

        loc: Probable change point location index (Start from 1). For every method it is
        estimated from the maximum of the absolute adjusted partial sum S, not from the
        peak of the reported statistic.

    Note
    --------
    Statistics are standardized by the population standard deviation (ddof = 0).

    Examples
    --------
    >>> from gma import sample_data
    >>> from gma.climet import diagnosis

    >>> d = sample_data.get('monthly')
    >>> pre = d.data['pr']
    >>> ann = pre.reshape(30, 12).sum(axis = 1)
    >>> res = diagnosis.Buishand(ann)
    >>> print('Q %.3f  loc %d' % (res.Q, res.loc))
    Q 1.530  loc 10
    '''


    return _cm.Homogeneity(data, axis).Buishand(method)

def SNHT(data, axis = None):
    '''
    Checks homogeneity test using H. Alexandersson (1986) method.

    Parameters
    ----------
    data: array.
        Data to be tested.

    Optional
    --------
    axis = int. Default None.
        Calculation axis. If not set (None), multidimensional data will be expanded to 1
        dimension for calculation.

    Returns
    --------
    namedtuple
        MAXT: Maximum of SNHT T Statistics.

        loc: Probable change point location index (Start from 1).

    Note
    --------
    The statistic is standardized by the sample standard deviation (ddof = 1).

    Examples
    --------
    >>> from gma import sample_data
    >>> from gma.climet import diagnosis

    >>> d = sample_data.get('monthly')
    >>> pre = d.data['pr']
    >>> ann = pre.reshape(30, 12).sum(axis = 1)
    >>> res = diagnosis.SNHT(ann)
    >>> print('MAXT %.3f  loc %d' % (res.MAXT, res.loc))
    MAXT 10.176  loc 10
    '''


    return _cm.Homogeneity(data, axis).SNHT()

def Pettitt(data, axis = None):
    '''
    Checks homogeneity test using A. N. Pettitt's (1979) method.

    Parameters
    ----------
    data: array.
        Data to be tested.

    Optional
    --------
    axis = int. Default None.
        Calculation axis. If not set (None), multidimensional data will be expanded to 1
        dimension for calculation.

    Returns
    --------
    namedtuple
        u_max: Maximum of absolute Pettitt's U Statistics.

        loc: Probable change point location index (Start from 1).

        p: p-value of the significance test.

    Examples
    --------
    >>> from gma import sample_data
    >>> from gma.climet import diagnosis

    >>> d = sample_data.get('monthly')
    >>> pre = d.data['pr']
    >>> ann = pre.reshape(30, 12).sum(axis = 1)
    >>> res = diagnosis.Pettitt(ann)
    >>> print('u_max %.1f  loc %d  p %.4f' % (res.u_max, res.loc, res.p))
    u_max 136.0  loc 10  p 0.0375
    '''


    return _cm.Homogeneity(data, axis).Pettitt()

def PValue(data, test = 'Pettitt', axis = None, method = 'Q', n_sim = 1000,
    seed = None):
    '''
    Monte-Carlo (permutation) p value for homogeneity tests.

    Parameters
    ----------
    data: array.
        Data to be tested.

    Optional
    --------
    test = str. Default 'Pettitt'.
        Test to be evaluated. Supported tests include:

        'Pettitt', 'SNHT', 'Buishand'.

    axis = int. Default None.
        Calculation axis. If not set (None), multidimensional data will be expanded to 1
        dimension for calculation.

    method = str. Default 'Q'.
        Buishand's method, used when test = 'Buishand'. Supported methods include:

        'Q', 'Range', 'LL Ratio', 'U'.

    n_sim = int. Default 1000.
        Number of permutations.

    seed = int. Default None.
        Random seed for reproducible permutations.

    Returns
    --------
    namedtuple
        p: Permutation p value.

        stat: Observed statistic.

        loc: Probable change point location index (Start from 1).

    Note
    --------
    The null hypothesis is that the series is exchangeable, so the p value does not
    assume a distribution. Serial correlation is destroyed by permutation, which makes
    the p value anti-conservative for strongly autocorrelated series.

    Examples
    --------
    >>> from gma import sample_data
    >>> from gma.climet import diagnosis

    >>> d = sample_data.get('monthly')
    >>> pre = d.data['pr']
    >>> ann = pre.reshape(30, 12).sum(axis = 1)
    >>> res = diagnosis.PValue(ann, test = 'Pettitt', seed = 2026)
    >>> print('p %.4f  loc %d' % (res.p, res.loc))
    p 0.0240  loc 10
    '''


    return _cm.Permutation(data, axis, test, method, n_sim, seed).calculate()

def SenSlope(data, axis = None, confidence = 0.95):
    '''
    Calculate the Sen's slope (Theil-Sen estimator) of a series.

    Parameters
    ----------
    data: array.
        Data to be tested.

    Optional
    --------
    axis = int. Default None.
        Calculation axis. If not set (None), multidimensional data will be expanded to 1
        dimension for calculation.

    confidence = float. Default 0.95.
        Confidence level of the interval, built from the variance of Kendall's S.

    Returns
    --------
    namedtuple
        slope: Median of all pairwise slopes, in unit per step.

        lower: Lower bound of the confidence interval.

        upper: Upper bound of the confidence interval.

    Note:

        1. The estimator evaluates n(n − 1) / 2 pairwise slopes, so memory grows
        quadratically with the series length. It is meant for series of a few thousand
        points at most.

        2. Use it together with MannKendallTrend: the slope gives the magnitude of the
        trend, S and Z give its significance. MannKendall is a different test, its UFk /
        UBk curves locate a change point rather than measuring a trend.

    References
    ----------
    Sen P K. Estimates of the regression coefficient based on Kendall's tau[J]. Journal
    of the American Statistical Association, 1968, 63(324): 1379-1389.

    Gilbert R O. Statistical methods for environmental pollution monitoring[M]. New
    York: Van Nostrand Reinhold, 1987.

    Examples
    --------
    >>> from gma import sample_data
    >>> from gma.climet import diagnosis

    >>> d = sample_data.get('monthly')
    >>> pre = d.data['pr']
    >>> ann = pre.reshape(30, 12).sum(axis = 1)
    >>> sen = diagnosis.SenSlope(ann)
    >>> print('slope %.3f mm/yr' % sen.slope)
    slope -3.242 mm/yr
    >>> print('CI %.3f ~ %.3f' % (float(sen.lower), float(sen.upper)))
    CI -5.510 ~ -1.405
    '''


    return _cm.SenSlope(data, axis, confidence).calculate()

def LinearTrend(data, axis = None):
    '''
    Calculate the ordinary least squares trend of a series.

    Parameters
    ----------
    data: array.
        Data to be tested.

    Optional
    --------
    axis = int. Default None.
        Calculation axis. If not set (None), multidimensional data will be expanded to 1
        dimension for calculation.

    Returns
    --------
    namedtuple
        slope: Least squares slope, in unit per step.

        intercept: Intercept of the fitted line.

        t: t statistic of the slope.

        p: Two-sided p value under the null hypothesis of a zero slope.

    Note
    --------
    The p value assumes independent residuals. For strongly autocorrelated series it is
    anti-conservative, the same caveat as an ordinary regression on autocorrelated data.

    Examples
    --------
    >>> from gma import sample_data
    >>> from gma.climet import diagnosis

    >>> d = sample_data.get('monthly')
    >>> pre = d.data['pr']
    >>> ann = pre.reshape(30, 12).sum(axis = 1)
    >>> res = diagnosis.LinearTrend(ann)
    >>> print('slope %.3f  p %.4f' % (res.slope, res.p))
    slope -3.250  p 0.0026
    '''


    return _cm.LinearTrend(data, axis).calculate()

def MannKendallTrend(data, axis = None, method = None, threshold = 0.1):
    '''
    Calculate the Mann-Kendall trend test of a series.

    Parameters
    ----------
    data: array.
        Data to be tested.

    Optional
    --------
    axis = int. Default None.
        Calculation axis. If not set (None), multidimensional data will be expanded to 1
        dimension for calculation.

    method = str or None. Default None.
        Pre-whitening scheme against serial correlation. None tests the series as given;
        'TFPW' applies the trend-free pre-whitening of von Storch (1995); 'modified'
        applies the Yue & Wang (2004) correction, which restores the trend with a slope
        reduced by (1 - r1) / (1 + r1). Pre-whitening drops the first observation and
        only runs when the lag-1 autocorrelation exceeds the threshold.

    threshold = float. Default 0.1.
        Absolute lag-1 autocorrelation below which pre-whitening is skipped.

    Returns
    --------
    namedtuple
        S: Mann-Kendall S statistic.

        Z: Standardized statistic, zero for a constant series.

        p: Two-sided p value under the null hypothesis of no trend.

        slope: Sen slope, in unit per step.

        lag1: Lag-1 autocorrelation of the detrended series.

    Note
    --------
    Use this for trend, and MannKendall for the mutation test whose UFk / UBk curves
    locate a change point. They answer different questions and are not interchangeable.

    References
    ----------
    Mann H B. Nonparametric tests against trend[J]. Econometrica, 1945, 13(3): 245-259.

    Kendall M G. Rank correlation methods[M]. 4th ed. London: Charles Griffin, 1975.

    von Storch H. Misuses of statistical analysis in climate research[M]//Analysis of
    climate variability. Berlin: Springer, 1995: 11-26.

    Yue S, Wang C Y. The Mann-Kendall test modified by effective sample size to detect
    trend in serially correlated hydrological series[J]. Water Resources Management,
    2004, 18(3): 201-218.

    Examples
    --------
    >>> from gma import sample_data
    >>> from gma.climet import diagnosis

    >>> d = sample_data.get('monthly')
    >>> pre = d.data['pr']
    >>> ann = pre.reshape(30, 12).sum(axis = 1)
    >>> trend = diagnosis.MannKendallTrend(ann)
    >>> print('Z %.3f  p %.4f' % (float(trend.Z), trend.p))
    Z -3.176  p 0.0015
    >>> print('slope %.2f mm/yr' % trend.slope)
    slope -3.24 mm/yr
    '''

    return _cm.MannKendallTrend(data, axis, method, threshold).calculate()

def MultiChangePoint(data, axis = None, alpha = 0.05, min_size = 10,
    max_segments = None):
    '''
    Detect multiple change points in a series by binary segmentation.

    Parameters
    ----------
    data: array.
        Data to be tested.

    Optional
    --------
    axis = int. Default None.
        Calculation axis. If not set (None), multidimensional data will be expanded to 1
        dimension for calculation.

    alpha = float. Default 0.05.
        Significance level. A segment is split only when the Pettitt test on it gives p
        < alpha.

    min_size = int. Default 10.
        Minimum length of a segment. A candidate point is rejected when either side is
        shorter than this, which is what keeps the recursion from cutting noise into
        pieces.

    max_segments = int. Default None.
        Upper limit of the number of change points. None means no limit.

    Returns
    --------
    namedtuple, each field holding one object per series loc: Index of the change
    points, starting from 1, in time order. Each value is the position of the last
    observation of the segment before the break, which is also where the next segment
    starts.

        p: Pettitt p value at each change point.

        bounds: Segment boundaries, from 0 through the length of the series.

    Note
    --------
    The method assumes a piecewise constant series, that is, breaks in the mean. A
    series carrying a persistent trend has a significant Pettitt point inside almost
    every segment, so binary segmentation of it returns a run of spurious change points;
    check with MannKendallTrend first, and treat the segments with care when a trend is
    present. For a single series the fields hold arrays directly; for multidimensional
    data each element holds the array of one series. The three controls upstream -
    alpha, min_size and max_segments - are what make the result reproducible: with a
    loose criterion the recursion will happily split an ordinary noisy series into many
    segments.

    References
    ----------
    Pettitt A N. A non-parametric approach to the change-point problem[J]. Journal of
    the Royal Statistical Society: Series C, 1979, 28(2): 126-135.

    Examples
    --------
    >>> from gma import sample_data
    >>> from gma.climet import diagnosis

    >>> d = sample_data.get('monthly')
    >>> pre = d.data['pr']
    >>> ann = pre.reshape(30, 12).sum(axis = 1)
    >>> res = diagnosis.MultiChangePoint(ann)
    >>> print(res.loc)
    [10]
    >>> print(res.bounds)
    [ 0 10 30]
    '''

    return _cm.MultiChangePoint(data, axis, alpha, min_size, max_segments).calculate()
