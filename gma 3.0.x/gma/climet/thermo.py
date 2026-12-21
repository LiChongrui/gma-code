# -*- coding: utf-8 -*-
'''
Thermodynamic diagnostics of moist air: saturation and actual vapor pressure, dew point,
relative humidity, wet bulb temperature, potential temperature and the lifting
condensation level.
'''

from .._algos.climet import thermo as _th


def SaturationVaporPressure(tem):
    '''
    Calculate the saturation vapor pressure after the Tetens equation of FAO-56.

    Parameters
    ----------
    tem: float or array.
        Air temperature (℃).

    Returns
    --------
    float or array
        Saturation vapor pressure (kPa).

    Examples
    --------
    >>> from gma.climet import thermo

    >>> tem = [-5, 0, 10, 20, 30]
    >>> print(thermo.SaturationVaporPressure(tem).round(3))
    [0.421 0.611 1.228 2.338 4.243]
    '''

    return _th._saturation_vapor_pressure_(tem)

def VaporPressure(tem, rhu):
    '''
    Calculate the actual vapor pressure.

    Parameters
    ----------
    tem: float or array.
        Air temperature (℃).

    rhu: float or array.
        Relative humidity (%). Broadcast against tem.

    Returns
    --------
    float or array
        Actual vapor pressure (kPa).

    Examples
    --------
    >>> from gma.climet import thermo

    >>> print(round(thermo.VaporPressure(25.0, 60.0), 3))
    1.901
    '''

    return _th._vapor_pressure_(tem, rhu)

def DewPoint(tem, rhu):
    '''
    Calculate the dew point temperature by inverting the Tetens equation.

    Parameters
    ----------
    tem: float or array.
        Air temperature (℃).

    rhu: float or array.
        Relative humidity (%). Broadcast against tem.

    Returns
    --------
    float or array
        Dew point temperature (℃).

    Notes
    -----
    rhu of 0 gives nan because the actual vapor pressure vanishes.

    Examples
    --------
    >>> from gma.climet import thermo

    >>> print(round(thermo.DewPoint(25.0, 60.0), 3))
    16.696
    '''

    return _th._dew_point_(tem, rhu)

def RelativeHumidity(tem, dpt):
    '''
    Calculate the relative humidity from the air temperature and the dew point.

    Parameters
    ----------
    tem: float or array.
        Air temperature (℃).

    dpt: float or array.
        Dew point temperature (℃). Broadcast against tem.

    Returns
    --------
    float or array
        Relative humidity (%).

    Examples
    --------
    >>> from gma.climet import thermo

    >>> print(round(thermo.RelativeHumidity(15.0, 8.0), 3))
    62.906
    '''

    return _th._relative_humidity_(tem, dpt)

def WetBulbTemperature(tem, rhu, prs = None):
    '''
    Calculate the wet bulb temperature by solving the psychrometric equation.

    Parameters
    ----------
    tem: float or array.
        Air temperature (℃).

    rhu: float or array.
        Relative humidity (%). Broadcast against tem.

    Optional
    --------
    prs = float or array or None. Default None.
        Air pressure (hPa). None for the standard 1013.25 hPa.

    Returns
    --------
    float or array
        Wet bulb temperature (℃).

    Notes
    -----
    The approximation of Stull (2011) seeds a Newton iteration on
    ``es(Tw) - ea = gamma * (T - Tw)``, so the result is the psychrometric solution
    rather than the fit itself. Six steps are enough, the seed being within about 1 ℃.

    Examples
    --------
    >>> from gma.climet import thermo

    >>> print(round(thermo.WetBulbTemperature(25.0, 60.0), 3))
    19.547
    '''

    return _th._wet_bulb_temperature_(tem, rhu, prs)

def PotentialTemperature(tem, prs):
    '''
    Calculate the potential temperature by the Poisson equation.

    Parameters
    ----------
    tem: float or array.
        Air temperature (℃).

    prs: float or array.
        Air pressure (hPa). Broadcast against tem.

    Returns
    --------
    float or array
        Potential temperature (K).

    Notes
    -----
    The reference pressure is 1000 hPa.

    Examples
    --------
    >>> from gma.climet import thermo

    >>> print(round(thermo.PotentialTemperature(25.0, 850.0), 3))
    312.305
    '''

    return _th._potential_temperature_(tem, prs)

def LCL(tem, dpt, prs = None):
    '''
    Calculate the lifting condensation level after Bolton (1980).

    Parameters
    ----------
    tem: float or array.
        Air temperature (℃).

    dpt: float or array.
        Dew point temperature (℃). Broadcast against tem.

    Optional
    --------
    prs = float or array or None. Default None.
        Air pressure of the starting level (hPa). None for the standard 1013.25 hPa.

    Returns
    --------
    tuple
        Temperature (℃) and pressure (hPa) of the lifting condensation level.

    Notes
    -----
    The height of that level is not returned. Convert the pressure with the hypsometric
    equation if a height in meters is needed.

    Examples
    --------
    >>> from gma.climet import thermo

    >>> tl, pl = thermo.LCL(25.0, 16.7)
    >>> print(round(tl, 3), round(pl, 2))
    14.786 896.75
    '''

    tl, pl = _th._lifting_condensation_level_(tem, dpt, prs)
    res = tl - 273.15, pl
    return res
