# -*- coding: utf-8 -*-
"""空间数据提取与分区统计，对外只做转发。"""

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

    **Optional
    ----------
    crs = str, int or CoordinateReferenceSystem. Default None.
        The coordinate system of the input points. Default (None) is the same as the dataset.
        The returned X and Y columns are the coordinates transformed to the dataset CRS.

    **Note
    ----------
    Points outside the dataset extent return the dataset nodata value. The returned table
    has one row per input point, in the input order.

    Returns
    ----------
    Type: DataFrame.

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

    **Optional
    ----------
    agg_fun = function. Default np.sum.
        Calculate functions. For Example:

        ```
        def func(in_ar):
            return in_ar.mean()

        agg_fun = func
        ```

        in_ar: Input NumPy arrays with region shape and a masked use in_ds nodata.

    **Note
    ----------
    Nodata is masked before aggregation, so every function sees valid cells only.
    An empty layer returns an empty table.

    Returns
    ----------
    Type: DataFrame.

    '''

    return _ex.zonal_statistics(in_ly, in_ds, agg_fun)
