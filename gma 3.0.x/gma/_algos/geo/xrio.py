# -*- coding: utf-8 -*-

'''xarray 互操作：栅格数据集与 DataArray 的双向转换。'''

from . import error, np, tools

import threading

from .crs import CoordinateReferenceSystem

## 推断维度时的候选名，按顺序命中
_X_NAMES = ('x', 'lon', 'longitude', 'long')
_Y_NAMES = ('y', 'lat', 'latitude')

## 属性里取 nodata 与坐标系统的键名，按顺序命中
_NODATA_KEYS = ('nodata', '_FillValue', 'missing_value')
_CRS_KEYS = ('crs_wkt', 'spatial_ref', 'crs', 'wkt', 'epsg')

## 读窗口用的锁，同一进程内的栅格句柄不支持并发读取
_READ_LOCK = threading.Lock()


def _import_xarray_():
    '''导入 xarray，缺失时给出安装提示。'''

    try:
        import xarray as xr
    except ImportError:
        raise error.GMAError(
            'xarray is not installed, run "pip install xarray" to enable the '
            'xarray bridge.') from None

    return xr


def _import_dask_():
    '''导入 dask 数组，缺失时给出安装提示。'''

    try:
        import dask.array as dask_array
    except ImportError:
        raise error.GMAError(
            'dask is not installed, run "pip install dask" to enable chunks '
            'in the xarray bridge.') from None

    return dask_array


def _chunk_sizes_(chunks, dims, shape):
    '''把 chunks 参数规整成每个维度的分块尺寸。'''

    if isinstance(chunks, str):
        return chunks

    if isinstance(chunks, dict):
        sizes = []
        for dim, size in zip(dims, shape):
            value = chunks.get(dim, None)
            if value is None:
                value = size
            sizes.append(int(value))
    elif isinstance(chunks, (tuple, list)):
        if len(chunks) != len(shape):
            raise error.ParameterError(
                f'chunks needs {len(shape)} values for dims {dims}, got '
                f'{len(chunks)}.')
        sizes = [int(v) for v in chunks]
    else:
        sizes = [int(chunks)] * len(shape)

    for size in sizes:
        if size <= 0:
            raise error.ParameterError(
                f'Chunk size must be positive, got {size}.')

    res = tuple(min(size, shape[i]) for i, size in enumerate(sizes))

    return res


class _WindowArray:
    '''Lazy grid whose slices are read from the raster on demand.'''

    def __init__(self, ds, band_ids, shape, dtype, mask):
        self._ds = ds
        self._band_ids = list(band_ids)
        self._mask = mask
        self.shape = tuple(int(v) for v in shape)
        self.dtype = np.dtype(dtype)
        self.ndim = len(self.shape)

    @staticmethod
    def _as_slice_(key, length):
        '''把一个索引归一成切片，并说明该轴是否被取成单值。'''

        if isinstance(key, slice):
            return key, False

        index = int(key)
        if index < 0:
            index += length

        res = (slice(index, index + 1), True)

        return res

    @staticmethod
    def _slice_range_(key, length):
        '''把一个切片换算成起点与长度。'''

        if key.step == 0:
            return 0, 0

        start, stop, step = key.indices(length)
        if step != 1:
            raise error.ParameterError(
                'Only a unit step can be read from a raster, got '
                f'{step}.')

        res = (start, stop - start)

        return res

    def __getitem__(self, key):
        '''Read one slice of the grid, as dask asks for it.'''

        if not isinstance(key, tuple):
            key = (key,)
        if self.ndim == 3:
            if len(key) != 3:
                raise error.ParameterError(
                    f'Expected 3 indices for a 3-dim grid, got {len(key)}.')
            bkey, rkey, ckey = key
        else:
            if len(key) != 2:
                raise error.ParameterError(
                    f'Expected 2 indices for a 2-dim grid, got {len(key)}.')
            bkey = slice(None)
            rkey, ckey = key

        bsl, drop_b = self._as_slice_(bkey, len(self._band_ids))
        rsl, drop_r = self._as_slice_(rkey, self.shape[-2])
        csl, drop_c = self._as_slice_(ckey, self.shape[-1])

        band_ids = self._band_ids[bsl]
        row_off, row_size = self._slice_range_(rsl, self.shape[-2])
        col_off, col_size = self._slice_range_(csl, self.shape[-1])

        # dask 探测元信息时会请求空切片，此时不必真的读文件
        empty = row_size == 0 or col_size == 0 or len(band_ids) == 0
        if empty:
            values = np.empty((len(band_ids), row_size, col_size),
                              dtype = self.dtype)
        else:
            with _READ_LOCK:
                values = self._ds.to_numpy(row_off, col_off, row_size,
                                           col_size, sel_bands = band_ids)
            if self._mask:
                nodata = self._ds.nodata
                values = values.astype('float64')
                if nodata is not None and np.isfinite(nodata):
                    values[values == nodata] = np.nan

        if self.ndim == 2:
            values = values[0]
            flags = (drop_r, drop_c)
        else:
            flags = (drop_b, drop_r, drop_c)

        axes = tuple(i for i, drop in enumerate(flags) if drop)
        if axes:
            values = np.squeeze(values, axis = axes)

        return values


def _band_ids_(bands, band_count):
    '''解析要导出的波段号。'''

    if bands is None:
        res = list(range(1, band_count + 1))
        return res

    res = [int(b) for b in tools.keep_iterable(bands)]
    wrong = [b for b in res if not 0 < b <= band_count]
    if wrong:
        raise error.ParameterError(
            f'Band {wrong[0]} is out of range, available bands are 1 to '
            f'{band_count}.')

    return res


def _pixel_coords_(geo_transform, rows, cols):
    '''按仿射变换生成像元中心的横纵坐标。'''

    if geo_transform is None:
        xs = np.arange(cols, dtype = 'float64')
        ys = np.arange(rows, dtype = 'float64')
        return xs, ys

    xmin, xres, _, ymax, _, yres = geo_transform
    xs = xmin + (np.arange(cols) + 0.5) * xres
    ys = ymax + (np.arange(rows) + 0.5) * yres

    return xs, ys


def _crs_text_(crs):
    '''把坐标系统转成 WKT 文本，无坐标系统时返回空串。'''

    if crs is None:
        return ''

    try:
        res = crs.to_str()
    except Exception:
        res = ''

    return res


def _resolve_dims_(dims, x_dim, y_dim):
    '''推断横、纵与波段维的名字，返回值中波段维可能为 None。'''

    if x_dim is None:
        for name in _X_NAMES:
            if name in dims:
                x_dim = name
                break
        else:
            x_dim = dims[-1]

    if y_dim is None:
        for name in _Y_NAMES:
            if name in dims and name != x_dim:
                y_dim = name
                break
        else:
            y_dim = [d for d in dims if d != x_dim][-1]

    if x_dim not in dims or y_dim not in dims or x_dim == y_dim:
        raise error.ParameterError(
            f'Cannot resolve the grid dimensions from {dims}, set x_dim and '
            'y_dim.')

    rest = [d for d in dims if d not in (x_dim, y_dim)]
    band_dim = rest[0] if rest else None

    res = (x_dim, y_dim, band_dim)

    return res


def _transform_from_coords_(xs, ys):
    '''由像元中心的一维坐标推算仿射变换。'''

    xs = np.asarray(xs, dtype = 'float64')
    ys = np.asarray(ys, dtype = 'float64')

    if xs.size < 2 or ys.size < 2:
        raise error.ParameterError(
            'Coordinates need at least two values to infer a geo transform.')
    if not np.allclose(np.diff(xs), xs[1] - xs[0]):
        raise error.ParameterError(
            'Coordinates of x are not evenly spaced, set geo_transform.')
    if not np.allclose(np.diff(ys), ys[1] - ys[0]):
        raise error.ParameterError(
            'Coordinates of y are not evenly spaced, set geo_transform.')

    xres, yres = xs[1] - xs[0], ys[1] - ys[0]
    if xres <= 0 or yres >= 0:
        raise error.ParameterError(
            'Coordinates must increase along x and decrease along y, reverse '
            'the axis before converting.')

    res = (float(xs[0] - xres / 2), float(xres), 0.0,
           float(ys[0] - yres / 2), 0.0, float(yres))

    return res


def _attrs_value_(attrs, keys):
    '''按候选键名取第一个非空属性值。'''

    for key in keys:
        value = attrs.get(key, None)
        if value is None or value == '':
            continue
        return value

    return None


def to_xarray(ds, bands = None, mask = False, band_dim = 'band', y_dim = 'y',
              x_dim = 'x', chunks = None):
    '''
    Convert a raster dataset into an xarray.Dataset.

    Optional
    --------
    bands = int, list or None. Default None.
        Bands to export, starting from 1. None for all bands.

    mask = bool. Default False.
        Whether to replace the nodata values with NaN.

    band_dim = str. Default 'band'.
        Name of the band dimension.

    y_dim = str. Default 'y'.
        Name of the row dimension.

    x_dim = str. Default 'x'.
        Name of the column dimension.

    chunks = int, tuple, dict, str or None. Default None.
        Chunk sizes that make the variable lazy. None reads everything into
        memory at once. An int is used for every dimension, a tuple gives one
        size per dimension in the order of the variable, a dict maps a
        dimension name to its size and leaves the others whole, and 'auto'
        lets dask decide. Values are read window by window only when the
        array is computed.

    Returns
    --------
    xarray.Dataset
        One variable named 'data'. The grid is held by the coordinates of
        x_dim and y_dim at pixel centres, the nodata value, the geo transform
        and the CRS in WKT are held by the attributes 'nodata', 'transform'
        and 'crs_wkt'.

    Note
    -----
    Without chunks all values are read into memory at once. A single band
    becomes a 2-dim variable, several bands become 3-dim with the band ids
    1..n as coordinate. A rotated geo transform cannot be held by 1-dim
    coordinates, so its terms are kept in the attribute 'transform' only.

    With chunks the variable holds a dask array whose blocks are windows read
    from the raster on demand, so the values are fetched only when the array
    is computed. dask is needed for that path only; the eager path does not
    import it.

    The blocks share one raster handle, which does not allow concurrent reads,
    so they are read one at a time even under a threaded scheduler. Everything
    around the read, and the reduction of the results, still runs in parallel.

    Examples
    --------
    >>> from gma import gio, sample_data
    >>> ds = gio.open_raster(sample_data.path('dem'))
    >>> xds = ds.to_xarray()
    >>> print(xds['data'].dims, xds['data'].shape)
    ('y', 'x') (120, 120)
    '''
    xr = _import_xarray_()

    band_count, rows, cols = ds.shape
    band_ids = _band_ids_(bands, band_count)

    geo_transform = ds.geo_transform
    xs, ys = _pixel_coords_(geo_transform, rows, cols)

    coords = {y_dim: ys, x_dim: xs}
    if len(band_ids) == 1:
        dims = (y_dim, x_dim)
        var_shape = (rows, cols)
    else:
        coords[band_dim] = np.array(band_ids, dtype = 'int32')
        dims = (band_dim, y_dim, x_dim)
        var_shape = (len(band_ids), rows, cols)

    if chunks is None:
        values = ds.to_numpy(sel_bands = band_ids)
        if mask:
            nodata = ds.nodata
            values = values.astype('float64')
            if nodata is not None and np.isfinite(nodata):
                values[values == nodata] = np.nan
        if len(band_ids) == 1:
            values = values[0]
    else:
        dask_array = _import_dask_()
        if mask:
            dtype = 'float64'
        else:
            dtype = ds.dtype.to_np_dtype()
        lazy = _WindowArray(ds, band_ids, var_shape, dtype, mask)
        sizes = _chunk_sizes_(chunks, dims, var_shape)
        values = dask_array.from_array(lazy, chunks = sizes)

    attrs = {'nodata': ds.nodata, 'driver': ds.driver.name}
    if geo_transform is not None:
        attrs['transform'] = tuple(float(v) for v in geo_transform)
    crs_text = _crs_text_(ds.crs)
    if crs_text:
        attrs['crs_wkt'] = crs_text

    var = xr.DataArray(values, dims = dims, coords = coords, name = 'data',
                       attrs = dict(attrs))
    res = xr.Dataset({'data': var}, attrs = attrs)

    return res


def read_xarray(obj, variable = None, crs = None, geo_transform = None,
                nodata = None, x_dim = None, y_dim = None):
    '''
    Read an xarray.DataArray or xarray.Dataset as a raster dataset.

    Parameters
    ----------
    obj: DataArray or Dataset.
        The object to convert.

    Optional
    --------
    variable = str or None. Default None.
        Variable to convert when obj is a Dataset. None to use the only one.

    crs = str, int, CoordinateReferenceSystem or None. Default None.
        Coordinate system of the result. None to read the attributes
        'crs_wkt', 'spatial_ref', 'crs', 'wkt' or 'epsg'.

    geo_transform = tuple or None. Default None.
        Geo transform as (x min, x res, x rot, y max, y rot, y res). None to
        infer it from the evenly spaced coordinates of the grid.

    nodata = float or None. Default None.
        Nodata value of the result. None to read the attributes 'nodata',
        '_FillValue' or 'missing_value', and then to use NaN if the values
        hold it.

    x_dim = str or None. Default None.
        Name of the column dimension. None to use x, lon, longitude or long,
        and then the last dimension.

    y_dim = str or None. Default None.
        Name of the row dimension. None to use y, lat or latitude, and then
        the dimension before x_dim.

    Returns
    --------
    Dataset
        The converted dataset, whose values are kept as they are.

    Note
    -----
    The grid must be north-up: coordinates increase along x and decrease along
    y. Reverse the axis before converting if the values are stored the other
    way. Attributes other than the ones listed above are not carried.

    Examples
    --------
    >>> import numpy as np, xarray as xr
    >>> from gma import gio
    >>> da = xr.DataArray(np.arange(12).reshape(3, 4).astype('float32'),
    ...                   dims = ('y', 'x'),
    ...                   coords = {'x': [0.5, 1.5, 2.5, 3.5],
    ...                             'y': [2.5, 1.5, 0.5]})
    >>> ds = gio.read_xarray(da)
    >>> print(ds.shape, ds.resolution)
    (1, 3, 4) (1.0, 1.0)
    '''
    xr = _import_xarray_()

    if isinstance(obj, xr.Dataset):
        names = [n for n in obj.data_vars if n != 'spatial_ref']
        if variable is None:
            if len(names) != 1:
                raise error.ParameterError(
                    'Dataset holds several variables, set variable to one of: '
                    f'{names}.')
            variable = names[0]
        if variable not in obj:
            raise error.ParameterError(
                f'Variable "{variable}" not found, available: {names}.')
        data = obj[variable]
    elif isinstance(obj, xr.DataArray):
        data = obj
    else:
        raise error.ParameterError(
            'Input must be an xarray.DataArray or xarray.Dataset, got '
            f'"{type(obj).__name__}".')

    dims = data.dims
    if len(dims) not in (2, 3):
        raise error.ParameterError(
            f'Values must be 2 or 3 dimensional, got {len(dims)}: {dims}.')

    x_dim, y_dim, band_dim = _resolve_dims_(dims, x_dim, y_dim)

    order = (y_dim, x_dim) if band_dim is None else (band_dim, y_dim, x_dim)
    values = np.asarray(data.transpose(*order).values)
    if values.dtype.kind == 'b':
        values = values.astype('uint8')
    if band_dim is None:
        values = values[None]

    if geo_transform is None and x_dim in data.coords and y_dim in data.coords:
        geo_transform = _transform_from_coords_(data[x_dim].values,
                                               data[y_dim].values)

    if crs is None:
        crs = _attrs_value_(data.attrs, _CRS_KEYS)
    if crs is not None and crs != '':
        crs = CoordinateReferenceSystem(crs)
    else:
        crs = None

    if nodata is None:
        nodata = _attrs_value_(data.attrs, _NODATA_KEYS)
    if nodata is None and values.dtype.kind == 'f' and np.isnan(values).any():
        nodata = np.nan

    from .dataset import Dataset

    res = Dataset(data = values, crs = crs, geo_transform = geo_transform)
    if nodata is not None:
        res.set_nodata(nodata)

    return res
