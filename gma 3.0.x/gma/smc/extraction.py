# -*- coding: utf-8 -*-
'''
Spatial data extraction and zonal statistics; the public layer only forwards.
'''

from .._algos.spmis import extraction as _ex


def extract_values(points, in_ds, crs = None):
    '''
    Extracting data from raster dataset based on point coordinates.

    Parameters
    ----------
    points: list, tuple or array.
        The X (longitude), Y (latitude) coordinates of the point to be extracted.

    in_ds: Dataset.
        A gma raster dataset.

    Optional
    --------
    crs = str, int or CoordinateReferenceSystem. Default None.
        The coordinate system of the input points. Default (None) is the same as the
        dataset. The returned X and Y columns repeat the input coordinates, one Band_i
        column is added per raster band.

    Returns
    --------
    DataFrame
        Columns X, Y and Band_1 to Band_n, one column per raster band.

    Note
    --------
    Points outside the dataset extent return the dataset nodata value. The returned
    table has one row per input point, in the input order.

    Examples
    --------
    >>> from gma import gio, sample_data
    >>> from gma.smc import extraction

    >>> sites = sample_data.get('sites')
    >>> pts = list(zip(sites.data['lon'], sites.data['lat']))
    >>> dem = gio.open_raster(sample_data.path('dem'))
    >>> tb = extraction.extract_values(pts, dem, crs = 'WGS84')
    >>> print(tb['Band_1'][:3].round(1).to_numpy())
    [1365.6 1379.5 1399.4]
    '''

    return _ex.extract_values(points, in_ds, crs)


def zonal_statistics(in_ly, in_ds, agg_fun = _ex.DEFAULT_AGG):
    '''
    Statistics by region according to Features.

    Parameters
    ----------
    in_ly: Layer, Feature or Geometry.
        A gma vector layer, or one or more Features or Geometries.

    in_ds: Dataset.
        A gma raster dataset.

    Optional
    --------
    agg_fun = function. Default np.sum.
        Calculate functions. For Example:

        ``` def func(in_ar):
            return in_ar.mean()

        agg_fun = func ```

        in_ar: Input NumPy arrays with region shape and a masked use in_ds nodata.

    Returns
    --------
    DataFrame
        Indexed by the feature id, with a single column statistics.

    Note
    --------
    Nodata is masked before aggregation, so every function sees valid cells only. An
    empty layer returns an empty table.

    Examples
    --------
    >>> from gma import gio, sample_data
    >>> from gma.smc import extraction

    >>> counties = gio.open_vector(sample_data.path('counties'))
    >>> lst = gio.open_raster(sample_data.path('lst'))

    >>> def mean(ar):
    ...     return ar.mean()

    >>> tb = extraction.zonal_statistics(counties, lst, agg_fun = mean)
    >>> print(tb['statistics'].round(1).to_numpy())
    [302.2 300.2 298.9 299.2 297.2 295.9]
    '''

    return _ex.zonal_statistics(in_ly, in_ds, agg_fun)
