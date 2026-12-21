# -*- coding: utf-8 -*-

'''Reading, writing and editing geographic data.

Every kind of data arrives as one of three objects: a `Layer` for vector
features, a `Dataset` for rasters, and a `GeoDatabase` for a file that may
hold several layers or datasets. The three share the same shape of
interface, so a coordinate system, a bounds tuple or a field list reads the
same way on each of them.

Classes
----------
Layer                     Vector features of one type, with fields and geometry.
Dataset                   A raster of one or more bands, with a grid and a crs.
GeoDatabase               A file holding one or more layers or datasets.
Feature                   One feature of a layer: a geometry and its fields.
Geometry                  A geometry: point, line, polygon or a collection.
FieldType                 The definition of one field: name, type and width.
FieldTypes                The field definitions of one layer.
VirtualRasterDataset      Several rasters kept in memory as one mosaic.
VirtualVectorGeoDatabase  Several layers kept in memory as one database.

Functions
----------
open_file                 Open a raster or vector file as a GeoDatabase.
open_vector               Open one layer of a vector file.
open_raster               Open one raster dataset of a raster file.
read_dataframe            Read a pandas DataFrame as a Layer.
from_xarray               Create a raster dataset from an xarray object.

Examples
--------
>>> from gma import gio, sample_data
>>> ly = gio.open_vector(sample_data.path('counties'))
>>> print(type(ly).__name__, ly.gtype, len(ly))
Layer Polygon 6
>>> ds = gio.open_raster(sample_data.path('dem'))
>>> print(ds.shape, ds.dtype)
(1, 120, 120) Float32
>>> b = ly.to_crs('EPSG:4326').bounds
>>> print(tuple(round(v, 2) for v in b))
(93.98, 39.48, 94.02, 39.52)
'''

from ._algos.geo import dataset as _ds
from ._algos.geo import feature as _ft
from ._algos.geo import field as _fd
from ._algos.geo import geodatabase as _gd
from ._algos.geo import geometry as _gm
from ._algos.geo import layer as _ly
from ._algos.geo import xrio as _xr


Layer = _ly.Layer
Dataset = _ds.Dataset
GeoDatabase = _gd.GeoDatabase
Feature = _ft.Feature
Geometry = _gm.Geometry
FieldType = _fd.FieldType
FieldTypes = _fd.FieldTypes
VirtualRasterDataset = _ds.VirtualRasterDataset
VirtualVectorGeoDatabase = _gd.VirtualVectorGeoDatabase


def open_file(in_src, flag = None, allowed_drivers = [], open_options = [],
              sibling_files = []):
    '''
    Open a raster or vector file as a GeoDatabase.

    Parameters
    ----------
    in_src: str.
        Path of the file to open.

    Optional
    --------
    flag = int or None. Default None.
        Opening flag, None to choose it automatically.

    allowed_drivers = list. Default [].
        Driver names allowed to open the file.

    open_options = dict or list. Default [].
        Open options as name=value pairs.

    sibling_files = list. Default [].
        Auxiliary files that belong to the file.

    Returns
    --------
    GeoDatabase
        The opened geodatabase.

    Examples
    --------
    >>> from gma import gio, sample_data
    >>> gd = gio.open_file(sample_data.path('counties'))
    >>> print(gd.layer_count, gd.layer_names[0])
    1 vec_counties
    '''
    return _gd.open_file(in_src, flag, allowed_drivers, open_options,
                         sibling_files)


def open_vector(in_src, name_or_id = 0, allowed_drivers = [], open_options = [],
                sibling_files = []):
    '''
    Open one layer of a vector file as a Layer.

    Parameters
    ----------
    in_src: str.
        Path of the vector file.

    Optional
    --------
    name_or_id = int or str. Default 0.
        Layer id or name inside the file.

    allowed_drivers = list. Default [].
        Driver names allowed to open the file.

    open_options = dict or list. Default [].
        Open options as name=value pairs.

    sibling_files = list. Default [].
        Auxiliary files that belong to the file.

    Returns
    --------
    Layer
        The opened layer.

    Examples
    --------
    >>> from gma import gio, sample_data
    >>> ly = gio.open_vector(sample_data.path('counties'))
    >>> print(ly.gtype, len(ly), ly.crs.name)
    Polygon 6 WGS 84 / UTM zone 46N
    '''
    return _gd.open_vector(in_src, name_or_id, allowed_drivers, open_options,
                           sibling_files)


def open_raster(in_src, name_or_id = 0, allowed_drivers = [], open_options = [],
                sibling_files = []):
    '''
    Open a raster file as a Dataset.

    Parameters
    ----------
    in_src: str.
        Path of the raster file.

    Optional
    --------
    name_or_id = int or str. Default 0.
        Dataset id or name inside the file.

    allowed_drivers = list. Default [].
        Driver names allowed to open the file.

    open_options = dict or list. Default [].
        Open options as name=value pairs.

    sibling_files = list. Default [].
        Auxiliary files that belong to the file.

    Returns
    --------
    Dataset
        The opened dataset.

    Examples
    --------
    >>> from gma import gio, sample_data
    >>> ds = gio.open_raster(sample_data.path('dem'))
    >>> print(ds.shape, ds.dtype, ds.crs.name)
    (1, 120, 120) Float32 WGS 84 / UTM zone 46N
    '''
    return _gd.open_raster(in_src, name_or_id, allowed_drivers, open_options,
                           sibling_files)


def read_dataframe(df, geom_col = None, crs = 'WGS84', encoding = 'WKT',
                   gtype = None, **kwargs):
    '''
    Read pandas DataFrame as gma Layer.

    Parameters
    ----------
    df: DataFrame.
        The pandas DataFrame that needs to be read.

    Optional
    --------
    geom_col = str or None. Default None.
        Geometry field name. If None, there is no geometry.

    crs = str, int or class. Default 'WGS84'.
        The output coordinate system. Can be EPSG, WKT, Proj4, and other types of
        coordinate characters.

    encoding = str. Default 'WKT'.
        Type of geometry encoding. Can be Direct/WKT/WKB/PointFromColumns.

        If the encoding is "Direct" or not specified, then the field attribute
        must be set to the name of the source geometry field, if there are
        multiple source geometry fields. If neither encoding nor field are
        specified, it is assumed that the name of source geometry field is the
        value of the name attribute.

        If the encoding is "WKT" or "WKB" then the field attribute must be set
        to the name of the source field containing the WKT or WKB geometry.

        If the encoding is "PointFromColumns" then the x, y, z and m attributes
        must be set to the names of the columns to be used for the X, Y, Z and M
        coordinates in kwargs. The z and m attributes are optional.

    gtype = str or None. Default None.
        Output geometry type. Supported geometry type include:

            'Point', 'MultiPoint', 'Line', 'MultiLine', 'Polygon', 'MultiPolygon'.

    **kwargs
        Other parameters passed to the geometry field.

    Returns
    --------
    Layer
        The result layer.

    Examples
    --------
    >>> import pandas as pd
    >>> from gma import gio
    >>> df = pd.DataFrame({'name': ['a', 'b'],
    ...                    'wkt': ['POINT (100 30)', 'POINT (101 31)']})
    >>> ly = gio.read_dataframe(df, geom_col = 'wkt', encoding = 'WKT',
    ...                         gtype = 'Point')
    >>> print(len(ly), ly.gtype, ly.crs.name)
    2 Point WGS 84
    '''
    return _ly.read_dataframe(df, geom_col, crs, encoding, gtype, **kwargs)


def from_xarray(obj, variable = None, crs = None, geo_transform = None,
                nodata = None, x_dim = None, y_dim = None):
    '''
    Create a raster dataset from an xarray object.

    Parameters
    ----------
    obj: DataArray or Dataset.
        The xarray object to convert.

    Optional
    --------
    variable = str or None. Default None.
        Variable to convert when obj is a Dataset. None to use the only one.

    crs = str, int, CoordinateReferenceSystem or None. Default None.
        Coordinate system of the result. None to read the attributes 'crs_wkt',
        'spatial_ref', 'crs', 'wkt' or 'epsg' of the values.

    geo_transform = tuple or None. Default None.
        Geo transform as (x min, x res, x rot, y max, y rot, y res). None to infer
        it from the evenly spaced coordinates of the grid.

    nodata = float or None. Default None.
        Nodata value of the result. None to read the attributes 'nodata',
        '_FillValue' or 'missing_value', and then to use NaN if the values hold
        it.

    x_dim = str or None. Default None.
        Name of the column dimension. None to use x, lon, longitude or long, and
        then the last dimension.

    y_dim = str or None. Default None.
        Name of the row dimension. None to use y, lat or latitude, and then the
        dimension before x_dim.

    Returns
    --------
    Dataset
        The converted raster dataset.

    Note
    -----
    xarray is an optional dependency, imported only by this function and
    `Dataset.to_xarray`. The grid must be north-up: coordinates increase along x
    and decrease along y.

    Examples
    --------
    >>> import numpy as np, xarray as xr
    >>> from gma import gio
    >>> da = xr.DataArray(np.arange(12).reshape(3, 4).astype('float32'),
    ...                   dims = ('y', 'x'),
    ...                   coords = {'x': [0.5, 1.5, 2.5, 3.5],
    ...                             'y': [2.5, 1.5, 0.5]})
    >>> ds = gio.from_xarray(da)
    >>> print(ds.shape, ds.resolution)
    (1, 3, 4) (1.0, 1.0)
    '''
    return _xr.from_xarray(obj, variable, crs, geo_transform, nodata, x_dim,
                           y_dim)

