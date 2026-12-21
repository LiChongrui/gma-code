# -*- coding: utf-8 -*-
'''
Potential evapotranspiration.
'''

from .._algos.climet import et0 as _et


def PenmanMonteith(prs, win, tmax, tmin, rhu, ssh, lat, Day, ele):
    '''
    Calculate daily reference evapotranspiration by Penman-Monteith.

    Parameters
    ----------
    prs: float or array.
        Daily mean air pressure (hPa).

    win: float or array.
        Average daily wind speed of 10m (m/s).

    tmax: float or array.
        Daily maximum temperature (℃).

    tmin: float or array.
        Daily minimum temperature (℃).

    rhu: float or array.
        Average daily relative humidity (%).

    ssh: float or array.
        Hours of sunshine (hr).

    lat: float or array.
        Latitude (°).

    Day: int or array.
        Day of year. 1-365 (normal year) or 366 (leap year).

    ele: float or array.
        Altitude (m).

    Returns
    --------
    float or array The result.

    Examples
    --------
    >>> from gma import sample_data
    >>> from gma.climet import et0

    >>> d = sample_data.get('daily')
    >>> site = d.meta['site']
    >>> lat = site['lat']
    >>> ele = site['ele']
    >>> pres = d.data['pres']
    >>> wind = d.data['wind']
    >>> tmax = d.data['tmax']
    >>> tmin = d.data['tmin']
    >>> rh = d.data['rh']
    >>> ssh = d.data['ssh']
    >>> day = d.data['date'] - d.data['date'].astype('datetime64[Y]')
    >>> day = day.astype('int') + 1
    >>> pm = et0.PenmanMonteith(pres, wind, tmax, tmin,
    ...                         rh, ssh, lat, day, ele)
    >>> print(pm.round(2)[:5])
    [0.67 1.17 0.89 1.17 0.9 ]
    >>> print('mean %.3f mm/d' % pm.mean())
    mean 2.936 mm/d
    '''

    return _et.ETPenmanMonteith(prs, win, tmax, tmin, rhu, ssh, lat, Day,
        ele).calculate()

def Thornthwaite(tem, lat = 34.6, axis = None, start_year = 1992, start_month = 1):
    '''
    Calculate monthly reference evapotranspiration by Thornthwaite.

    Parameters
    ----------
    tem: array.

        Monthly mean temperature (℃).

    Optional
    --------
    lat = float or array. Default 34.6° N.
        Data latitude value (°).

    axis = int. Default None.
        Calculation axis. If not set (None), multidimensional data will be expanded to 1
        dimension for calculation.

    start_year = int. Default 1992.
        Data start year.

    start_month = int. Defaults 1.
        Data start month of year.

    Returns
    --------
    array
        The result.

    Note
    --------
    If lat is an array, it should have the same shape as the input data on the
    non-computed axis! start_year, start_month are based on calculated axis!

    References
    ----------
    Thornthwaite, C.W. (1948) An approach toward a rational classification of climate.
    Geographical Review, Vol. 38, 55-94.

    Examples
    --------
    >>> from gma import sample_data
    >>> from gma.climet import et0

    >>> d = sample_data.get('monthly')
    >>> site = d.meta['site']
    >>> lat = site['lat']
    >>> tmean = d.data['tmean']
    >>> th = et0.Thornthwaite(tmean, lat, start_year = 1992)
    >>> print(th.round(2)[6:10])
    [124.53 108.36  70.26  33.48]
    >>> print('annual %.1f mm' % th[:12].sum())
    annual 582.6 mm
    '''

    return _et.ETThornthwaite(tem, lat, axis, start_year, start_month).calculate()

def Hargreaves(tmax, tmin, lat = 34.6, TMean = None, axis = None, start_year = 1992,
    start_day_of_year = 1):
    '''
    Calculate daily reference evapotranspiration by Hargreaves.

    Parameters
    ----------
    tmax: float or array.
        Daily maximum temperature (℃).

    tmin: float or array.
        Daily minimum temperature (℃).

    Optional
    --------
    lat = float or array. Default 34.6° N.
        Data latitude value (°).

    TMean = float or array. Default None.
        Daily mean temperature (℃). The default (None) is (tmax + tmin) * 0.5.

    axis = int. Default None.
        Calculation axis. If not set (None), multidimensional data will be expanded to 1
        dimension for calculation.

    start_year = int. Default 1992.
        Data start year.

    start_day_of_year = int. Default 1.
        Data start day of year.

    Returns
    --------
    array
        The result.

    Note
    --------
    If lat is an array, it should have the same shape as the input data on the
    non-computed axis! start_year, start_month are based on calculated axis!

    References
    ----------
    Allen, Richard et al (1998) Crop evapotranspiration - Guidelines for computing crop
    water requirements - FAO Irrigation and drainage paper 56 ISBN 92-5-104219-5

    Examples
    --------
    >>> from gma import sample_data
    >>> from gma.climet import et0

    >>> d = sample_data.get('daily')
    >>> site = d.meta['site']
    >>> lat = site['lat']
    >>> tmax = d.data['tmax']
    >>> tmin = d.data['tmin']
    >>> hg = et0.Hargreaves(tmax, tmin, lat)
    >>> print(hg.round(2)[:5])
    [0.57 0.6  0.53 0.43 0.53]
    >>> print('mean %.3f mm/d' % hg.mean())
    mean 2.727 mm/d
    '''

    return _et.ETHargreaves(tmax, tmin, lat, TMean, axis, start_year,
        start_day_of_year).calculate()

def PriestleyTaylor(prs, tmax, tmin, ssh, lat, Day, ele, rhu = None, alpha = 1.26):
    '''
    Calculate daily reference evapotranspiration by Priestley-Taylor.

    Parameters
    ----------
    prs: float or array.
        Daily mean air pressure (hPa).

    tmax: float or array.
        Daily maximum temperature (℃).

    tmin: float or array.
        Daily minimum temperature (℃).

    ssh: float or array.
        Hours of sunshine (hr).

    lat: float or array.
        Latitude (°).

    Day: int or array.
        Day of year. 1-365 (normal year) or 366 (leap year).

    ele: float or array.
        Altitude (m).

    Optional
    --------
    rhu = float or array. Default None.
        Average daily relative humidity (%). When not given, the actual vapour pressure
        is taken as the saturation vapour pressure at the minimum temperature, following
        FAO-56.

    alpha = float. Default 1.26.
        Priestley-Taylor coefficient, which stands for the advective term. Should be
        within 0.5 ~ 2.0 for routine use.

    Returns
    --------
    float or array The result.

    References
    ----------
    Priestley, C.H.B. and Taylor, R.J. (1972) On the assessment of surface heat flux and
    evaporation using large-scale parameters. Monthly Weather Review, Vol. 100, 81-92.

    Examples
    --------
    >>> from gma import sample_data
    >>> from gma.climet import et0

    >>> d = sample_data.get('daily')
    >>> site = d.meta['site']
    >>> lat = site['lat']
    >>> ele = site['ele']
    >>> pres = d.data['pres']
    >>> tmax = d.data['tmax']
    >>> tmin = d.data['tmin']
    >>> ssh = d.data['ssh']
    >>> day = d.data['date'] - d.data['date'].astype('datetime64[Y]')
    >>> day = day.astype('int') + 1
    >>> pt = et0.PriestleyTaylor(pres, tmax, tmin, ssh,
    ...                          lat, day, ele)
    >>> print(pt.round(2)[:5])
    [0.35 0.37 0.35 0.33 0.36]
    >>> print('mean %.3f mm/d' % pt.mean())
    mean 2.586 mm/d
    '''

    return _et.ETPriestleyTaylor(prs, tmax, tmin, ssh, lat, Day, ele, rhu,
        alpha).calculate()

def Makkink(prs, tmax, tmin, ssh, lat, Day, ele, a = 0.61, b = 0.12):
    '''
    Calculate daily reference evapotranspiration by Makkink.

    Parameters
    ----------
    prs: float or array.
        Daily mean air pressure (hPa).

    tmax: float or array.
        Daily maximum temperature (℃).

    tmin: float or array.
        Daily minimum temperature (℃).

    ssh: float or array.
        Hours of sunshine (hr).

    lat: float or array.
        Latitude (°).

    Day: int or array.
        Day of year. 1-365 (normal year) or 366 (leap year).

    ele: float or array.
        Altitude (m).

    Optional
    --------
    a = float. Default 0.61.
        Empirical coefficient of the radiation term. The default comes from Dutch
        conditions; a drier climate generally needs a larger value.

    b = float. Default 0.12.
        Empirical intercept (mm/day).

    Returns
    --------
    float or array The result.

    References
    ----------
    Makkink, G.F. (1957) Testing the Penman formula by means of lysimeters. Journal of
    the Institution of Water Engineers, Vol. 11, 277-288.

    Examples
    --------
    >>> from gma import sample_data
    >>> from gma.climet import et0

    >>> d = sample_data.get('daily')
    >>> site = d.meta['site']
    >>> lat = site['lat']
    >>> ele = site['ele']
    >>> pres = d.data['pres']
    >>> tmax = d.data['tmax']
    >>> tmin = d.data['tmin']
    >>> ssh = d.data['ssh']
    >>> day = d.data['date'] - d.data['date'].astype('datetime64[Y]')
    >>> day = day.astype('int') + 1
    >>> mk = et0.Makkink(pres, tmax, tmin, ssh,
    ...                  lat, day, ele)
    >>> print(mk.round(2)[:5])
    [0.77 0.74 0.71 0.62 0.73]
    >>> print('mean %.3f mm/d' % mk.mean())
    mean 2.240 mm/d
    '''

    return _et.ETMakkink(prs, tmax, tmin, ssh, lat, Day, ele, a, b).calculate()
