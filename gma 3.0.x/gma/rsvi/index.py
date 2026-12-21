# -*- coding: utf-8 -*-
'''
Remote sensing vegetation indices: the normalized difference family, the ratio family,
the enhanced vegetation family and drought indices.
'''

from .._algos.rsidx import norvi as _no
from .._algos.rsidx import recalvi as _rc


def NDVI(red, nir):
    '''
    Calculate the Normalized Difference Vegetation Index.

    Parameters
    ----------
    red: array.
        Red band reflectance.

    nir: array.
        Near-infrared band reflectance.

    Returns
    --------
    array
        The result.

    Note
    --------
    (nir - red) / (nir + red). Positions where the denominator is 0 are set to the
    nodata value (-9999).

    Examples
    --------
    >>> from gma.rsvi import index

    >>> red = [0.08, 0.12, 0.20, 0.30, 0.42]
    >>> nir = [0.32, 0.45, 0.58, 0.66, 0.71]
    >>> ndvi = index.NDVI(red, nir)
    >>> print(ndvi.round(3))
    [0.6   0.579 0.487 0.375 0.257]
    '''
    return _no.NormalizedDifference(red, nir).calculate()


def NDBI(nir, swir):
    '''
    Calculate the Normalized Difference Building Index.

    Parameters
    ----------
    nir: array.
        Near-infrared band reflectance.

    swir: array.
        Short-wave infrared band reflectance.

    Returns
    --------
    array
        The result.

    Note
    --------
    (swir - nir) / (swir + nir). Positions where the denominator is 0 are set to the
    nodata value (-9999).

    Examples
    --------
    >>> from gma.rsvi import index

    >>> nir = [0.32, 0.45, 0.58, 0.66, 0.71]
    >>> swir = [0.18, 0.22, 0.30, 0.38, 0.45]
    >>> ndbi = index.NDBI(nir, swir)
    >>> print(ndbi.round(3))
    [-0.28  -0.343 -0.318 -0.269 -0.224]
    '''
    return _no.NormalizedDifference(nir, swir).calculate()


def NDWI(green, nir):
    '''
    Calculate the Normalized Difference Water Index.

    Parameters
    ----------
    green: array.
        Green band reflectance.

    nir: array.
        Near-infrared band reflectance.

    Returns
    --------
    array
        The result.

    Note
    --------
    (green - nir) / (green + nir). Positions where the denominator is 0 are set to the
    nodata value (-9999).

    Examples
    --------
    >>> from gma.rsvi import index

    >>> green = [0.10, 0.14, 0.19, 0.24, 0.28]
    >>> nir = [0.32, 0.45, 0.58, 0.66, 0.71]
    >>> ndwi = index.NDWI(green, nir)
    >>> print(ndwi.round(3))
    [-0.524 -0.525 -0.506 -0.467 -0.434]
    '''
    return _no.NormalizedDifference(nir, green).calculate()


def MNDWI(green, swir):
    '''
    Calculate the Modified Normalized Difference Water Index.

    Parameters
    ----------
    green: array.
        Green band reflectance.

    swir: array.
        Short-wave infrared band reflectance.

    Returns
    --------
    array
        The result.

    Note
    --------
    (green - swir) / (green + swir). Positions where the denominator is 0 are set to the
    nodata value (-9999).

    Examples
    --------
    >>> from gma.rsvi import index

    >>> green = [0.10, 0.14, 0.19, 0.24, 0.28]
    >>> swir = [0.18, 0.22, 0.30, 0.38, 0.45]
    >>> mndwi = index.MNDWI(green, swir)
    >>> print(mndwi.round(3))
    [-0.286 -0.222 -0.224 -0.226 -0.233]
    '''
    return _no.NormalizedDifference(swir, green).calculate()


def NDMI(nir, swir):
    '''
    Calculate the Normalized Difference Moisture Index.

    Parameters
    ----------
    nir: array.
        Near-infrared band reflectance.

    swir: array.
        Short-wave infrared band reflectance.

    Returns
    --------
    array
        The result.

    Note
    --------
    (nir - swir) / (nir + swir). Positions where the denominator is 0 are set to the
    nodata value (-9999).

    Examples
    --------
    >>> from gma.rsvi import index

    >>> nir = [0.32, 0.45, 0.58, 0.66, 0.71]
    >>> swir = [0.18, 0.22, 0.30, 0.38, 0.45]
    >>> ndmi = index.NDMI(nir, swir)
    >>> print(ndmi.round(3))
    [0.28  0.343 0.318 0.269 0.224]
    '''
    return _no.NormalizedDifference(swir, nir).calculate()


def CIRedEdge(red_edge, red):
    '''
    Calculate the Red-Edge Chlorophyll Index.

    Parameters
    ----------
    red_edge: array.
        Red-edge band reflectance.

    red: array.
        Red band reflectance.

    Returns
    --------
    array
        The result.

    Note
    --------
    (red_edge - red) / (red_edge + red). Positions where the denominator is 0 are set to
    the nodata value (-9999).

    Examples
    --------
    >>> from gma.rsvi import index

    >>> red_edge = [0.15, 0.22, 0.34, 0.45, 0.52]
    >>> red = [0.08, 0.12, 0.20, 0.30, 0.42]
    >>> ci_re = index.CIRedEdge(red_edge, red)
    >>> print(ci_re.round(3))
    [0.304 0.294 0.259 0.2   0.106]
    '''
    return _no.NormalizedDifference(red, red_edge).calculate()


def CIGreen(green, red):
    '''
    Calculate the Green Chlorophyll Index.

    Parameters
    ----------
    green: array.
        Green band reflectance.

    red: array.
        Red band reflectance.

    Returns
    --------
    array
        The result.

    Note
    --------
    (green - red) / (green + red). Positions where the denominator is 0 are set to the
    nodata value (-9999).

    Examples
    --------
    >>> from gma.rsvi import index

    >>> green = [0.10, 0.14, 0.19, 0.24, 0.28]
    >>> red = [0.08, 0.12, 0.20, 0.30, 0.42]
    >>> ci_green = index.CIGreen(green, red)
    >>> print(ci_green.round(3))
    [ 0.111  0.077 -0.026 -0.111 -0.2  ]
    '''
    return _no.NormalizedDifference(red, green).calculate()


def CI(nir, red_edge):
    '''
    Calculate the Chlorophyll Index.

    Parameters
    ----------
    nir: array.
        Near-infrared band reflectance.

    red_edge: array.
        Red-edge band reflectance.

    Returns
    --------
    array
        The result.

    Note
    --------
    nir / red_edge - 1 (Gitelson et al., 2003). Positions where the denominator is 0 are
    set to the nodata value (-9999).

    Examples
    --------
    >>> from gma.rsvi import index

    >>> nir = [0.32, 0.45, 0.58, 0.66, 0.71]
    >>> red_edge = [0.15, 0.22, 0.34, 0.45, 0.52]
    >>> ci = index.CI(nir, red_edge)
    >>> print(ci.round(2))
    [1.13 1.05 0.71 0.47 0.37]
    '''
    return _no.ChlorophyllIndex(red_edge, nir).calculate()


def CRI(green, red_edge):
    '''
    Calculate the Chlorophyll Reflectance Index.

    Parameters
    ----------
    green: array.
        Green band reflectance.

    red_edge: array.
        Red-edge band reflectance.

    Returns
    --------
    array
        The result.

    Note
    --------
    1 / green - 1 / red_edge. Positions where either band is 0 are set to the nodata
    value (-9999).

    Examples
    --------
    >>> from gma.rsvi import index

    >>> green = [0.10, 0.14, 0.19, 0.24, 0.28]
    >>> red_edge = [0.15, 0.22, 0.34, 0.45, 0.52]
    >>> cri = index.CRI(green, red_edge)
    >>> print(cri.round(2))
    [3.33 2.6  2.32 1.94 1.65]
    '''
    return _no.ChlorophyllReflectanceIndex(red_edge, green).calculate()


def GI(green, red):
    '''
    Calculate the Greenness Index.

    Parameters
    ----------
    green: array.
        Green band reflectance.

    red: array.
        Red band reflectance.

    Returns
    --------
    array
        The result.

    Note
    --------
    green / red. Positions where the denominator is 0 are set to the nodata value
    (-9999).

    Examples
    --------
    >>> from gma.rsvi import index

    >>> green = [0.10, 0.14, 0.19, 0.24, 0.28]
    >>> red = [0.08, 0.12, 0.20, 0.30, 0.42]
    >>> gi = index.GI(green, red)
    >>> print(gi.round(2))
    [1.25 1.17 0.95 0.8  0.67]
    '''
    return _no.SimpleRatio(green, red).calculate()


def BRI(nir, red):
    '''
    Calculate the Band Ratio Index.

    Parameters
    ----------
    nir: array.
        Near-infrared band reflectance.

    red: array.
        Red band reflectance.

    Returns
    --------
    array
        The result.

    Note
    --------
    nir / red. Positions where the denominator is 0 are set to the nodata value (-9999).

    Examples
    --------
    >>> from gma.rsvi import index

    >>> nir = [0.32, 0.45, 0.58, 0.66, 0.71]
    >>> red = [0.08, 0.12, 0.20, 0.30, 0.42]
    >>> bri = index.BRI(nir, red)
    >>> print(bri.round(2))
    [4.   3.75 2.9  2.2  1.69]
    '''
    return _no.SimpleRatio(nir, red).calculate()


def SAVI(red, nir, l = 0.5):
    '''
    Calculate the Soil Adjusted Vegetation Index.

    Parameters
    ----------
    red: array.
        Red band reflectance.

    nir: array.
        Near-infrared band reflectance.

    Optional
    --------
    l = float. Default 0.5.
        Soil adjustment factor, usually 0.5 for intermediate vegetation cover.

    Returns
    --------
    array
        The result.

    Note
    --------
    (1 + l) * (nir - red) / (nir + red + l) (Huete, 1988). Positions where the
    denominator is 0 are set to the nodata value (-9999).

    Examples
    --------
    >>> from gma.rsvi import index

    >>> red = [0.08, 0.12, 0.20, 0.30, 0.42]
    >>> nir = [0.32, 0.45, 0.58, 0.66, 0.71]
    >>> savi = index.SAVI(red, nir, l = 0.25)
    >>> print(savi.round(3))
    [0.462 0.503 0.461 0.372 0.263]
    '''
    return _no.SoilAdjustedVegetation(red, nir, l).calculate()


def EVI2(nir, red):
    '''
    Calculate the Two-Band Enhanced Vegetation Index.

    Parameters
    ----------
    nir: array.
        Near-infrared band reflectance.

    red: array.
        Red band reflectance.

    Returns
    --------
    array
        The result.

    Note
    --------
    2.5 * (nir - red) / (nir + 2.4 * red + 1). Positions where the denominator is 0 are
    set to the nodata value (-9999).

    Examples
    --------
    >>> from gma.rsvi import index

    >>> nir = [0.32, 0.45, 0.58, 0.66, 0.71]
    >>> red = [0.08, 0.12, 0.20, 0.30, 0.42]
    >>> evi2 = index.EVI2(nir, red)
    >>> print(evi2.round(3))
    [0.397 0.475 0.461 0.378 0.267]
    '''
    return _no.TwoBandEnhancedVegetation(red, nir).calculate()


def EVI(blue, red, nir):
    '''
    Calculate the Enhanced Vegetation Index.

    Parameters
    ----------
    blue: array.
        Blue band reflectance.

    red: array.
        Red band reflectance.

    nir: array.
        Near-infrared band reflectance.

    Returns
    --------
    array
        The result.

    Note
    --------
    2.5 * (nir - red) / (nir + 6 * red - 7.5 * blue + 1). Positions where the
    denominator is 0 are set to the nodata value (-9999).

    Examples
    --------
    >>> from gma.rsvi import index

    >>> blue = [0.05, 0.07, 0.09, 0.11, 0.13]
    >>> red = [0.08, 0.12, 0.20, 0.30, 0.42]
    >>> nir = [0.32, 0.45, 0.58, 0.66, 0.71]
    >>> evi = index.EVI(blue, red, nir)
    >>> print(evi.round(3))
    [0.421 0.502 0.451 0.342 0.223]
    '''
    return _no.EnhancedVegetation(blue, red, nir).calculate()


def VSWI(ndvi, lst):
    '''
    Calculate the Vegetation Supply Water Index.

    Parameters
    ----------
    ndvi: array.
        Normalized difference vegetation index.

    lst: array.
        Land surface temperature (K).

    Returns
    --------
    array
        The result.

    Note
    --------
    ndvi / lst. Positions where the denominator is 0 are set to the nodata value
    (-9999).

    Examples
    --------
    >>> from gma.rsvi import index

    >>> ndvi = [0.60, 0.58, 0.49, 0.37, 0.26]
    >>> lst = [312.0, 309.5, 307.0, 305.5, 303.0]
    >>> vswi = index.VSWI(ndvi, lst)
    >>> print(vswi.round(5))
    [0.00192 0.00187 0.0016  0.00121 0.00086]
    '''
    return _rc.VegetationSupplyWaterIndex(ndvi, lst).calculate()


def CMI(ndvi, ndmi):
    '''
    Calculate the Combustible Material Index.

    Parameters
    ----------
    ndvi: array.
        Normalized difference vegetation index.

    ndmi: array.
        Normalized difference moisture index.

    Returns
    --------
    array
        The result.

    Note
    --------
    ndvi - ndmi. Missing values propagate; no division is involved.

    Examples
    --------
    >>> from gma.rsvi import index

    >>> ndvi = [0.60, 0.58, 0.49, 0.37, 0.26]
    >>> ndmi = [0.28, 0.25, 0.20, 0.15, 0.10]
    >>> cmi = index.CMI(ndvi, ndmi)
    >>> print(cmi.round(2))
    [0.32 0.33 0.29 0.22 0.16]
    '''
    return _no.IndexDifference(ndvi, ndmi).calculate()


def TVDI(vi, lst, vi_range = (0.2, 0.8), lst_range = (200.0, 350.0), delta = 0.01,
         vi_nodata = None, lst_nodata = None, out_nodata = -1.0):
    '''
    Calculate the Temperature Vegetation Drought Index.

    Parameters
    ----------
    vi: array.
        Vegetation index data.

    lst: array.
        Land surface temperature (K).

    Optional
    --------
    vi_range = tuple. Default (0.2, 0.8).
        Valid value range of vegetation index participating in wet and dry edge fitting.

    lst_range = tuple. Default (200.0, 350.0).
        Valid value range of land surface temperature participating in wet and dry edge
        fitting.

    delta = float. Default 0.01.
        The sample spacing for vegetation index sampling during wet and dry edge
        fitting.

    vi_nodata = float. Default None.
        Invalid value in vegetation index data. None marks no nodata value, so only nan
        is treated as missing.

    lst_nodata = float. Default None.
        Invalid value in land surface temperature data. None marks no nodata value, so
        only nan is treated as missing.

    out_nodata = float. Default -1.0.
        Invalid values in TVDI results. The value of the corresponding position of
        vi_nodata and lst_nodata will also be changed to out_nodata.

    Returns
    --------
    namedtuple
        The result.

        TVDI: TVDI results.

        x_vi: Vegetation index of the bin centers involved in fitting.

        wet_lst: Wet edge LST involved in fitting.

        dry_lst: Dry edge LST involved in fitting.

        wet_a: Wet side equation coefficients.

        wet_b: Wet side equation constants.

        dry_a: Dry side equation coefficients.

        dry_b: Dry side equation constants.

    Note
    --------
    The vegetation index is split into left-closed right-open bins of width delta, the
    maximum LST of each bin is taken as the dry edge and the minimum as the wet edge,
    and both edges are fitted with a straight line over the bin centers. At least 2 bins
    with samples are required, and positions where the two edges coincide are set to
    out_nodata.

    Examples
    --------
    >>> from gma.rsvi import index

    >>> vi = [0.2 + 0.06 * i for i in range(9) for j in range(9)]
    >>> lst = [296 + 0.8 * i + 2.0 * j for i in range(9) for j in range(9)]
    >>> t = index.TVDI(vi, lst)
    >>> print(t.TVDI.round(2)[:9])
    [0.01 0.13 0.26 0.38 0.51 0.63 0.76 0.88 1.01]
    '''
    return _rc.TemperatureVegetationDrought(vi, lst, vi_range, lst_range, delta,
        vi_nodata, lst_nodata, out_nodata).calculate()
