# -*- coding: utf-8 -*-
"""遥感植被指数：归一化差值族、比值族、增强植被族与干旱指数。"""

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
    ----------
    Type: array.

    **Note

        (nir - red) / (nir + red). Positions where the denominator is 0 are
        set to the nodata value (-9999).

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
    ----------
    Type: array.

    **Note

        (swir - nir) / (swir + nir). Positions where the denominator is 0 are
        set to the nodata value (-9999).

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
    ----------
    Type: array.

    **Note

        (green - nir) / (green + nir). Positions where the denominator is 0 are
        set to the nodata value (-9999).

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
    ----------
    Type: array.

    **Note

        (green - swir) / (green + swir). Positions where the denominator is 0
        are set to the nodata value (-9999).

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
    ----------
    Type: array.

    **Note

        (nir - swir) / (nir + swir). Positions where the denominator is 0 are
        set to the nodata value (-9999).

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
    ----------
    Type: array.

    **Note

        (red_edge - red) / (red_edge + red). Positions where the denominator
        is 0 are set to the nodata value (-9999).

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
    ----------
    Type: array.

    **Note

        (green - red) / (green + red). Positions where the denominator is 0 are
        set to the nodata value (-9999).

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
    ----------
    Type: array.

    **Note

        nir / red_edge - 1 (Gitelson et al., 2003). Positions where the
        denominator is 0 are set to the nodata value (-9999).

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
    ----------
    Type: array.

    **Note

        1 / green - 1 / red_edge. Positions where either band is 0 are set to
        the nodata value (-9999).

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
    ----------
    Type: array.

    **Note

        green / red. Positions where the denominator is 0 are set to the
        nodata value (-9999).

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
    ----------
    Type: array.

    **Note

        nir / red. Positions where the denominator is 0 are set to the nodata
        value (-9999).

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

    **Optional
    ----------
    l = float. Default 0.5.
        Soil adjustment factor, usually 0.5 for intermediate vegetation cover.

    Returns
    ----------
    Type: array.

    **Note

        (1 + l) * (nir - red) / (nir + red + l) (Huete, 1988). Positions where
        the denominator is 0 are set to the nodata value (-9999).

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
    ----------
    Type: array.

    **Note

        2.5 * (nir - red) / (nir + 2.4 * red + 1). Positions where the
        denominator is 0 are set to the nodata value (-9999).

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
    ----------
    Type: array.

    **Note

        2.5 * (nir - red) / (nir + 6 * red - 7.5 * blue + 1). Positions where
        the denominator is 0 are set to the nodata value (-9999).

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
    ----------
    Type: array.

    **Note

        ndvi / lst. Positions where the denominator is 0 are set to the nodata
        value (-9999).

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
    ----------
    Type: array.

    **Note

        ndvi - ndmi. Missing values propagate; no division is involved.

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

    **Optional
    ----------
    vi_range = tuple. Default (0.2, 0.8).
        Valid value range of vegetation index participating in wet and dry edge fitting.

    lst_range = tuple. Default (200.0, 350.0).
        Valid value range of land surface temperature participating in wet and dry edge fitting.

    delta = float. Default 0.01.
        The sample spacing for vegetation index sampling during wet and dry edge fitting.

    vi_nodata = float. Default None.
        Invalid value in vegetation index data. None marks no nodata value,
        so only nan is treated as missing.

    lst_nodata = float. Default None.
        Invalid value in land surface temperature data. None marks no nodata
        value, so only nan is treated as missing.

    out_nodata = float. Default -1.0.
        Invalid values in TVDI results. The value of the corresponding position of
        vi_nodata and lst_nodata will also be changed to out_nodata.

    Returns
    ----------
    Type: namedtuple.

        TVDI: TVDI results.

        x_vi: Vegetation index of the bin centers involved in fitting.

        wet_lst: Wet edge LST involved in fitting.

        dry_lst: Dry edge LST involved in fitting.

        wet_a: Wet side equation coefficients.

        wet_b: Wet side equation constants.

        dry_a: Dry side equation coefficients.

        dry_b: Dry side equation constants.

    **Note

        The vegetation index is split into left-closed right-open bins of width
        delta, the maximum LST of each bin is taken as the dry edge and the
        minimum as the wet edge, and both edges are fitted with a straight line
        over the bin centers. At least 2 bins with samples are required, and
        positions where the two edges coincide are set to out_nodata.

    '''
    return _rc.TemperatureVegetationDrought(vi, lst, vi_range, lst_range, delta,
                                            vi_nodata, lst_nodata, out_nodata).calculate()
