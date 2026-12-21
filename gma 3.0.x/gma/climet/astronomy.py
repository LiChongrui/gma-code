# -*- coding: utf-8 -*-
'''
Calendar conversion and astronomical quantities: day of year, declination, Earth-Sun
relative distance, hour angle, extraterrestrial solar radiation and daylight hours,
after FAO-56.
'''

from .._algos.climet import astronomy as _as


def declination(day):
    '''
    Calculate declination (red) based on the method recommended by FAO-56.

    Parameters
    ----------
    day: int or array.
        Day of year. 1-365 (normal year) or 366 (leap year).

    Returns
    --------
    array
        The result.

    Examples
    --------
    >>> from gma.climet import astronomy

    >>> day = [15, 46, 74, 105, 135]
    >>> print(astronomy.declination(day).round(3))
    [-0.37  -0.23  -0.047  0.166  0.329]
    '''
    return _as.SolarPosition(day).declination()

def earth_sun_relative_distance(day):
    '''
    Calculate the Sun-Earth relative distance (AU) after FAO-56.

    Parameters
    ----------
    day: int or array.
        Day of year. 1-365 (normal year) or 366 (leap year).

    Returns
    --------
    array
        The result.

    Examples
    --------
    >>> from gma.climet import astronomy

    >>> day = [15, 46, 74, 105, 135]
    >>> print(astronomy.earth_sun_relative_distance(day).round(3))
    [0.969 0.977 0.99  1.008 1.023]
    '''
    return _as.SolarPosition(day).earth_sun_relative_distance() ** -1

def time_angle(day, lat):
    '''
    Calculate hour angle based on the method recommended by FAO-56 (t).

    Parameters
    ----------
    day: int or array.
        Day of year. 1-365 (normal year) or 366 (leap year).

    lat: float or array.
        Latitude (°).

    Returns
    --------
    array
        The result.

    Examples
    --------
    >>> from gma.climet import astronomy

    >>> day = [15, 46, 74, 105, 135]
    >>> print(astronomy.time_angle(day, 39.5).ravel().round(2))
    [1.25 1.38 1.53 1.71 1.86]
    '''
    return _as.SolarPositionGrid(day, lat).time_angle()

def solar_radiation_flux_oa(day, lat):
    '''
    Calculate the extraterrestrial radiation flux (MJ/m2) after FAO-56.

    Parameters
    ----------
    day: int or array.
        Day of year. 1-365 (normal year) or 366 (leap year).

    lat: float or array.
        Latitude (°).

    Returns
    --------
    array
        The result.

    Examples
    --------
    >>> from gma.climet import astronomy

    >>> day = [15, 46, 74, 105, 135]
    >>> print(astronomy.solar_radiation_flux_oa(day, 39.5).ravel().round(2))
    [15.32 20.66 27.48 34.81 39.75]
    '''
    return _as.SolarPositionGrid(day, lat).solar_radiation_flux_oa()

def day_light_hours(day, lat):
    '''
    Calculate daylight hours (h) based on the method recommended by FAO-56.

    Parameters
    ----------
    day: int or array.
        Day of year. 1-365 (normal year) or 366 (leap year).

    lat: float or array.
        Latitude (°).

    Returns
    --------
    array
        The result.

    Examples
    --------
    >>> from gma.climet import astronomy

    >>> day = [15, 46, 74, 105, 135]
    >>> print(astronomy.day_light_hours(day, 39.5).ravel().round(2))
    [ 9.51 10.51 11.7  13.06 14.18]
    '''
    return _as.SolarPositionGrid(day, lat).day_light_hours()
