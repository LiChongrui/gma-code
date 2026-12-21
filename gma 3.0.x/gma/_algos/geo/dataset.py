# -*- coding: utf-8 -*-

'''栅格数据集：波段、网格、数值读写与虚拟镶嵌。'''

import itertools

from . import (error, dtypes, gdata, tools, env, np)
from ._ffi import (ColorTableFfi, BandFfi, DatasetFfi, read_gcp, new_gcp,
                   contour_generate, dataset_io_numpy, band_io_numpy,
                   open_numpy_array, dataset_close)
from .base import (GIOTemporary, mem_temp_path, get_xy_resolution, get_name)

from .crs import CoordinateReferenceSystem, CoordinateTransformation
from .driver import RasterDriver
from .warp import GeoTranslate


def raster_translate(in_src, out_dst = None, driver = None, optional = None,
                     tr_type = 'translate', **kwargs):

    '''
    Translate a raster dataset into another dataset.

    Parameters
    ----------
    in_src: Dataset, str or list.
        Source dataset or file, or a list of them.

    Optional
    --------
    out_dst = Dataset, str or None. Default None.
        Destination of the result. None for a temporary file.

    driver = str, RasterDriver or None. Default None.
        Driver of the output file.

    optional = dict. Default {}.
        Other options of the translation.

    tr_type = str. Default 'translate'.
        Translation type: 'translate', 'warp' or 'vrt'.

    **kwargs
        Other options of the translation.

    Returns
    --------
    Dataset
        The result dataset.
    '''
    optional = {} if optional is None else optional
    if 'callback' not in kwargs:
        kwargs['callback'] = env.GeoCallBack

    for k, v in kwargs.items():
        if 'crs' in k:
            spat = CoordinateReferenceSystem(v)
            kwargs[k] = spat.to_str()

    in_bds = []
    def get_inputs(in_src):
        '''Collect the source items into the list in_bds.'''
        if tools.is_iterable(in_src):
            for in_s in in_src:
                get_inputs(in_s)
        else:
            ds = DatasetFfi(in_src)._h_
            if ds is not None:
                in_bds.append(ds)
            else:
                in_bds.append(in_src)

    get_inputs(in_src)

    linput = len(in_bds)

    if tr_type not in ['warp', 'vrt']:
        if linput > 1:
            raise error.ParameterError(
                f'Only "warp" and "vrt" support {linput} inputs.')
        in_bds = in_bds[0]

    if tr_type == 'vrt':
        out_bds = mem_temp_path('.vrt') if out_dst is None else out_dst
    else:
        if not isinstance(driver, RasterDriver):
            if driver is None:
                driver = env.RasterConfig.get('exchange.format', 'GTiff')
            ra_driver = RasterDriver(driver)
        else:
            ra_driver = driver
        dr_name = ra_driver.name
        creation_options = env.RasterConfig.get('creation.options', {}).get(dr_name, {})

        kwargs['driver'] = dr_name
        if 'creation_options' not in kwargs:
            kwargs['creation_options'] = ra_driver.creation_options

        kwargs['creation_options'].update(creation_options)
        if out_dst is None:
            out_bds = mem_temp_path(ra_driver.extension)
        else:
            out_bds = out_dst

    return_result = optional.pop('return_result', True)

    gtr = GeoTranslate(f'raster_{tr_type}', **kwargs)
    new_bds = gtr.tran(in_bds, out_bds, **optional)

    if not return_result:
        dataset_close(new_bds)
        return

    return Dataset(new_bds)

def mask_array_nodata(ar, nodata = None):

    '''Mask the nodata values of one array.'''
    if nodata is None: # 空
        return np.ma.masked_array(ar)

    np_dt = ar.dtype
    if not np.isfinite(nodata): # 特殊值
        if np_dt.kind not in ['c', 'f']: # 非浮点数类型
            return np.ma.masked_array(ar)
        if np.isnan(nodata):
            ar = np.ma.masked_where(np.isnan(ar), ar)
        else:
            ar = np.ma.masked_where(np.isinf(ar), ar)
    else: # 实数
        dtype = dtypes.get_raster_dtype(np_dt)
        dvmin, dvmax = dtype.v_range
        if (dvmin <= nodata <= dvmax):
            ar = np.ma.masked_values(ar, nodata)
        else:
            ar = np.ma.masked_array(ar)

    return ar

def to_ds_array(ar):
    '''Reshape one array to a 3-dim band-row-col array.'''
    if not isinstance(ar, np.ndarray):
        ar = np.array(ar)

    ndim = ar.ndim
    if ndim not in (0, 1, 2, 3):
        raise error.GeomError(
            'Calculation result must be 0, 1, 2, or 3 dimensional! '
            f'Current result is {ndim}.')
    elif ndim == 0:
        ar = np.atleast_3d(ar)
    elif ndim == 1:
        ar = ar[None, None, :]
    elif ndim == 2:
        ar = ar[None, :, :]

    return ar

def inin_nodata(nodata, np_dt):
    '''Get the nodata value used by a raster source.'''
    dtype = dtypes.get_raster_dtype(np_dt)
    if nodata is None:
        return nodata
    if not np.isfinite(nodata):
        if np_dt.kind in ['f', 'c']:
            return nodata
        else:
            return abs(dtype.default)
    vmin, vmax = dtype.v_range
    if (vmin <= nodata <= vmax):
        return nodata
    else:
        return abs(dtype.default)

class AlgebraicMixin:

    '''Mixin of the operations that change a raster dataset.'''
    def _group_table_(self, block = (None, 2048, 2048), sel_bands = None):

        ### 初始化参数
        '''把分块选择表的行窗口与列窗口合并成读窗口。'''
        bands, rows, columns = self.shape
        if sel_bands is None:
            sel_band = range(1, bands + 1)
        else:
            sel_band = [b for b in tools.keep_iterable(sel_bands) if (0 < b <= bands)]

        ### 切块配置
        block_b, block_r, block_c = tools.resize_items(block, 3)
        block_b = len(sel_band) if block_b is None else int(block_b)
        block_r = rows if block_r is None else int(block_r)
        block_c = columns if block_c is None else int(block_c)

        ### 生成分组表
        def get_group(l, block, all_sels):
            '''Group one selection into windows of blocks.'''
            sl_g = []
            for s in range(0, l, block):
                sl_g.append(all_sels[s:s + block])

            return sl_g

        sl_b = get_group(len(sel_band), block_b, sel_band)
        sl_r = [st for st in range(0, rows, block_r)]
        sl_c = [st for st in range(0, columns, block_c)]

        return (
            (sl_b, sl_r, sl_c), (block_b, block_r, block_c),
            (sel_band, bands, rows, columns))

    def _iter_blocks_(self, grid, block_sizes, mask_nodata = False):
        '''按已切好的块网格逐块产出块索引与数据'''

        sl_b, sl_r, sl_c = grid
        _, block_r, block_c = block_sizes

        positions = itertools.product(
            range(len(sl_b)), range(len(sl_r)), range(len(sl_c)))

        for b, r, c in positions:
            ar = self.to_numpy(sl_r[r], sl_c[c], block_r, block_c,
                               sel_bands = sl_b[b], mask_nodata = mask_nodata)
            res = (b, r, c), ar
            yield res

    def _iter_array_(self, block = (None, 2048, 2048), sel_bands = None,
                     mask_nodata = False, with_window = False):

        '''按分块逐块产出数组，可选带上读窗口供对齐其他数据源。'''

        grid, block_sizes, _ = self._group_table_(block, sel_bands)
        _, sl_r, sl_c = grid

        # 迭代循环
        for index, ar in self._iter_blocks_(grid, block_sizes, mask_nodata):
            if not with_window:
                yield ar
                continue

            row_off, column_off = sl_r[index[1]], sl_c[index[2]]
            rows, columns = ar.shape[-2:]
            window = (row_off, column_off, rows, columns)
            res = window, ar
            yield res

    def algebraic(self, agg_fun, block = (None, 2048, 2048), sel_bands = None,
                  scr_nodata = None, dst_nodata = None, **kwargs):

        '''
        Apply an aggregate function to the blocks of this dataset.

        Parameters
        ----------
        agg_fun: def.
            Function applied to the arrays of one block, e.g.

            def func(in_ar):
                return in_ar[0] * 2.1

            Its input in_ar holds the arrays of the block.

        Optional
        --------
        block = tuple. Default (None, 2048, 2048).
            Block sizes of bands, rows and columns. None for all of them.

        sel_bands = list or None. Default None.
            Bands to calculate. None for all bands.

        scr_nodata = float or None. Default None.
            Nodata value of the source data.

        dst_nodata = float or None. Default None.
            Nodata value of the result. None for scr_nodata.

        **kwargs
            Other parameters passed to the creation of the result.

        Returns
        --------
        Dataset
            The dataset holding the results.
        '''

        if scr_nodata is None:
            scr_nodata = self.nodata
        dst_nodata = scr_nodata if dst_nodata is None else dst_nodata

        grid, block_sizes, infos = self._group_table_(block, sel_bands)
        sl_b, sl_r, sl_c = grid
        block_b = block_sizes[0]
        sel_band, bands, rows, columns = infos

        ### 标准化计算函数
        def ajd_agg_fun(ar):
            '''Adjust the dtype and the nodata of one block.'''
            res = agg_fun(ar)
            res = to_ds_array(res)
            return res

        def predict_ds(ar, res):
            '''Create a dataset from the shape and the dtype of one block.'''
            b, r, c = ar.shape
            b0, r0, c0 = res.shape

            ##### 2.1 模板仿射变换
            if r == r0 and c == c0:
                new_geot = self.geo_transform
            else:
                new_geot = list(self.geo_transform)
                new_geot[1] = new_geot[1] * c / c0
                new_geot[-1] = new_geot[-1] * r / r0

            ##### 2.2 模板形状（bands, rows, columns）
            if b == b0:
                res_b = [
                    list(range(b, b + block_b))
                    for b in range(1, len(sel_band) + 1, block_b)]
                res_band_size = len(sel_band)
            else:
                res_b = [list(range(tb, tb + b0)) for tb in range(1, len(sl_b) + 1)]
                res_band_size = b0 * len(sl_b)

            if r == r0:
                res_r, res_r_size = sl_r, rows
            else:
                res_r = [i * r0 for i in range(len(sl_r))]
                res_r_size = int((r0 / r) * rows)

            if c == c0:
                res_c, res_c_size = sl_c, columns
            else:
                res_c = [i * c0 for i in range(len(sl_c))]
                res_c_size = int((c0 / c) * columns)

            ##### 2.3 创建一个输出文件
            driver = kwargs.get(
                'driver', env.RasterConfig.get('exchange.format', 'GTiff'))
            dtype = dtypes.get_raster_dtype(res.dtype)
            ra_driver = RasterDriver(driver)

            out_dst = kwargs.get('out_dst', None)
            dataset_shadow = ra_driver._create_(
                out_dst, res_band_size, res_r_size, res_c_size, dtype)
            gdataset = Dataset(dataset_shadow)

            gdataset.set_nodata(dst_nodata)
            gdataset.set_crs(self.crs)
            gdataset.set_geo_transform(new_geot)

            return gdataset, (res_b, res_r, res_c)

        # 迭代循环
        for (b, r, c), ar in self._iter_blocks_(grid, block_sizes):

            ar = mask_array_nodata(ar, scr_nodata)
            mask = ar.mask.copy()

            res = ajd_agg_fun(ar)

            if b == r == c == 0:
                #### 1.判断 nodata 值是否超范围，并重新生成掩膜数组
                if dst_nodata is not None:
                    np_dt = res.dtype
                    dst_nodata = inin_nodata(dst_nodata, np_dt)

                #### 2.创建输出文件，并写入模版数据
                gdataset, (res_b, res_r, res_c) = predict_ds(ar, res)

            #### 将掩膜区域设置为 dst_nodata
            if dst_nodata is not None:
                if res.shape == ar.shape:
                    res[mask] = dst_nodata

            res_bands_list, rr, rc = res_b[b], res_r[r], res_c[c]
            gdataset.write_array(res, rr, rc, sel_bands = res_bands_list)

        return gdataset

    def clip(self, layer, **kwargs):
        '''
        Clip this dataset by the area of another item.

        Parameters
        ----------
        layer: Layer, Feature, Geometry or str.
            The item whose area is kept.

        **kwargs
            Other parameters of the clipping translation.

        Returns
        --------
        Dataset
            The clipped dataset.
        '''
        from .layer import Layer
        from .feature import Feature
        from .geometry import Geometry

        if isinstance(layer, Layer):
            kwargs['cutline'] = layer.link
            kwargs['cutline_layer'] = layer.name
        elif isinstance(layer, str):
            kwargs['cutline'] = layer
        else:
            if isinstance(layer, Feature):
                geom = layer.geom
            elif isinstance(layer, Geometry):
                geom = layer
            else:
                geom = Geometry(layer)

            if geom.crs != self.crs:
                geom = geom.to_crs(self.crs)

            if not geom.is_valid():
                geom = geom.make_valid()

            kwargs['cutline'] = geom.to_str()

        src_nodata = self.nodata
        if 'src_nodata' not in kwargs:
            kwargs['src_nodata'] = src_nodata

        if 'dst_nodata' not in kwargs:
            if src_nodata is None:
                kwargs['dst_nodata'] = self.dtype.default
            else:
                kwargs['dst_nodata'] = src_nodata

        if 'crop_to_cutline' not in kwargs:
            kwargs['crop_to_cutline'] = True

        gdataset = raster_translate(self, tr_type = 'warp', **kwargs)

        return gdataset

    def extent(self, **kwargs):
        '''
        Bounding rectangle of this dataset as a layer.

        Optional
        --------
        **kwargs
            Other parameters passed to the Layer.

        Returns
        --------
        Layer
            The rectangle as a polygon layer.
        '''
        from .layer import Layer
        from .base import (create_bou)

        left, bottom, right, top = self.bounds
        bou = create_bou(left, bottom, right, top)

        kwargs['gtype'] = 'Polygon'
        kwargs['crs'] = self.crs
        glayer = Layer([bou], **kwargs)

        return glayer

    def gen_lonlat(self, **kwargs):
        '''
        Generate the longitude and latitude raster of this dataset.

        Optional
        --------
        **kwargs
            Other parameters of the translation.

        Returns
        --------
        Dataset
            Two bands: longitude and latitude.
        '''

        geot = self.geo_transform
        crs = self.crs
        _, rows, columns = self.shape

        res_ar = np.zeros((2, rows, columns), dtype = np.float32)
        res_ar[0] = np.atleast_2d(
            np.arange(columns) * geot[1] + geot[0]).repeat(rows, axis = 0)
        res_ar[1] = np.atleast_2d(
            np.arange(rows) * geot[5] + geot[3]).T.repeat(columns, axis = 1)

        if 'geographic' in crs.type:
            pass
        else: # 进行坐标转换
            res_ar = res_ar.reshape(2, (rows * columns)).T
            tran = CoordinateTransformation(crs, 'WGS84')
            res_ar = np.array(tran.transform_points(res_ar))[:, :2]
            res_ar = res_ar.T.reshape(2, rows, columns)

        gdataset = Dataset(res_ar, **kwargs)
        gdataset.set_crs(self.crs)
        gdataset.set_geo_transform(geot)

        return gdataset

    def isopleth(self, interval = 50, base = 0, band = 1, **kwargs):
        '''
        Generate isopleths of equal value from one band.

        Optional
        --------
        interval = float. Default 50.0.
            Interval between two isopleths.

        base = float. Default 0.0.
            Offset of the first isopleth from zero.

        band = int. Default 1.
            Band used for the calculation, starting from 1.

        **kwargs
            Other parameters passed to the Layer.

        Returns
        --------
        Layer
            The isopleths as a line layer.
        '''

        iband = self._get_band_(band)
        from .layer import Layer

        glayer = Layer(name = self.name, crs = self.crs, gtype = 'MultiLine',
                       ftypes = [["ID", 0], ["ELEV", 2]], **kwargs)

        nodata = self.nodata
        if nodata is None:
            nodata = self.dtype.default

        contour_generate(
            iband._ffi._h_, interval, base, [], 1, nodata, glayer._ffi._h_, 0, 1,
            callback = env.GeoCallBack)

        return glayer

    def reclassify(self, remap, method = 'Range', **kwargs):
        '''
        Reclassify the values of this dataset.

        Parameters
        ----------
        remap: dict.
            Mapping of the old values or ranges to the new values, e.g. {1000: 1, 2000:
            2, 3000: 3}. Keys holding nan are rejected.

        Optional
        --------
        method = str. Default 'Range'.
            How values are matched: - 'Range': a value maps by the range whose upper
            bound it falls in. - 'Unique': only values equal to a key are mapped. Values
            without a mapping become the nodata value.

        **kwargs
            Other parameters of the translation.

        Returns
        --------
        Dataset
            The reclassified dataset.
        '''
        def _remap_range_(remap, method):
            '''生成分段函数'''

            if method == 'Range':
                symbol = '<='
            elif method == 'Unique':
                symbol = '=='
            else:
                raise error.ParameterError(
                    error = [method], all_sels = ['Range', 'Unique'])

            if isinstance(remap, (list, tuple, np.ndarray)):
                mappings = np.array(remap)
                m_values = np.arange(1, len(mappings) + 1)
            elif isinstance(remap, dict):
                mappings = np.array(list(remap.keys()))
                m_values = np.array(list(remap.values()))
            else:
                raise error.ParameterError(
                    'Remap must be a dict, list, tuple, or ndarray!')

            asel = mappings.argsort()
            cond_list, values = [], []
            for i in asel:
                r, v = mappings[i], m_values[i]
                if np.isfinite(r):
                    cond = f'in_ar{symbol}{r}'
                else:
                    cond = f'np.is{r}(in_ar)'
                if np.isfinite(v):
                    value = str(v)
                else:
                    value = f'np.{v}'

                cond_list.append(cond)
                values.append(value)

            return cond_list, values, m_values.dtype

        cond_list, values, _ = _remap_range_(remap, method)

        nodata = kwargs.get('dst_nodata', None)
        if nodata is None:
            nodata = self.nodata
            if nodata is None:
                nodata = self.dtype.default
            kwargs['dst_nodata'] = nodata

        s_nodata = str(nodata) if np.isfinite(nodata) else f'np.{nodata}'

        cond_str, value_str = ','.join(cond_list), ','.join(values)
        x_str = f'np.select([{cond_str}], [{value_str}], {s_nodata})'

        def fun(in_ar):
            '''Map the values of one block by the conditions.'''
            res = eval(x_str)
            return res

        gdataset = self.algebraic(fun, **kwargs)

        return gdataset

    def resample(self, resolution, method = 'Nearest', **kwargs):
        '''
        Change the resolution of this dataset.

        Parameters
        ----------
        resolution: float or list.
            Target resolution as (x, y), or one value for both.

        Optional
        --------
        method = str. Default 'Nearest'.
            Resampling method: 'Nearest', 'Bilinear', 'Cubic', 'CubicSpline', 'Lanczos',
            'Average', 'RMS' or 'Mode'.

        **kwargs
            Other parameters of the translation.

        Returns
        --------
        Dataset
            The resampled dataset.
        '''
        kwargs['xy_res'] = get_xy_resolution(resolution)
        kwargs['resample_alg'] = dtypes.get_resample_method_name(method)

        gdataset = raster_translate(self, tr_type = 'warp', **kwargs)

        return gdataset

    def shift(self, distance = 1):
        '''
        Shift this dataset by a distance.

        Warning: this method changes the data in place.

        Optional
        --------
        distance = float or list. Default 1.
            Shift distance as (x, y), or one value for both.
        '''

        dis_x, dis_y = tools.resize_items(distance, 2)

        geot = list(self.geo_transform)
        geot[0] = geot[0] + dis_x
        geot[3] = geot[3] + dis_y

        self.set_geo_transform(tuple(geot))

        return self

    def to_crs(self, crs, **kwargs):
        '''
        Reproject this dataset to another coordinate system.

        Parameters
        ----------
        crs: str, int or CoordinateReferenceSystem.
            The target coordinate system.

        **kwargs
            Other parameters of the translation.

        Returns
        --------
        Dataset
            The reprojected dataset.
        '''

        if (self.crs == '' or self.geo_transform == (0.0, 1.0, 0.0, 0.0, 0.0, 1.0)):
            kwargs['transformer_options'] = ['SRC_METHOD=NO_GEOTRANSFORM']

        kwargs['dst_crs'] = crs
        gdataset = raster_translate(self, tr_type = 'warp', **kwargs)

        return gdataset

    def to_dtype(self, dtype, **kwargs):
        '''
        Convert the data type of this dataset.

        Parameters
        ----------
        dtype: str.
            Data type of the result, e.g. 'Byte', 'Int16', 'Float32'.

        **kwargs
            Other parameters of the translation.

        Returns
        --------
        Dataset
            The converted dataset.
        '''
        kwargs['output_dtype'] = dtypes.get_raster_dtype(dtype).code

        gdataset = raster_translate(self, tr_type = 'warp', **kwargs)
        return gdataset

    def to_layer(self, field = None, band = 1, gtype = 'Polygon',
                 mask = False, **kwargs):
        '''
        Convert this dataset into a vector layer.

        Optional
        --------
        field = str or None. Default None.
            Field name of the values. None for band.

        band = int. Default 1.
            Band used for the values, starting from 1.

        gtype = str. Default 'Polygon'.
            Geometry type: 'Point', 'Line', 'Polygon' or a multi type.

        mask = bool. Default False.
            Whether to build a mask layer (nodata 0, other 1).

        **kwargs
            Other parameters passed to the Layer.

        Returns
        --------
        Layer
            The values as a vector layer.
        '''
        if mask:
            def agg_fun(in_ar):
                '''Turn the valid values of one block into 1.0.'''
                in_ar[:] = 1.0
                return in_ar
            gdataset = self.algebraic(agg_fun, sel_bands = band, dst_nodata = 0)
            tran_band = gdataset._get_band_(1)
        else:
            tran_band = self._get_band_(band)
        if field is None:
            field = f'Band-{band}'

        glayer = tran_band.to_layer(field, gtype, **kwargs)

        return glayer

class AnalysisMixin:

    '''Mixin of the analysis of a raster dataset.'''
    def _clear_cache_(self):
        '''清空点位采样的读取缓存'''
        self._ffi.read_cache.clear()

    def _read_block_(self, row_off, col_off, row_size, col_size):
        '''按窗口读取数据，已缓存且覆盖该窗口的大块直接切出子块'''
        cache = self._ffi.read_cache
        for i, (r0, c0, h, w, data) in enumerate(cache):
            if (r0 <= row_off and c0 <= col_off and
                row_off + row_size <= r0 + h
                and col_off + col_size <= c0 + w):
                if i:
                    cache.insert(0, cache.pop(i))
                return data[:, row_off - r0:row_off - r0 + row_size,
                            col_off - c0:col_off - c0 + col_size]

        data = self.to_numpy(row_off, col_off, row_size, col_size)
        bands = data.shape[0]
        limit = 16 * env.MaxPT
        if row_size * col_size * bands <= limit:
            cache.insert(0, (row_off, col_off, row_size, col_size, data))
            total, cut = 0, len(cache)
            for i, (_, _, h, w, _) in enumerate(cache):
                total += h * w * bands
                if total > limit:
                    cut = i
                    break
            del cache[cut:]

        return data

    def extract_values(self, points, crs = None):
        '''
        Extract the values of this dataset at the given points.

        Parameters
        ----------
        points: list, tuple or array.
            Coordinates of the points as (x, y) pairs.

        Optional
        --------
        crs = str, int or None. Default None.
            Coordinate system of the points. None for the one of this dataset.

        Rotated geotransforms are currently not supported.

        Returns
        --------
        np.ndarray The value of each point on each band.
        '''
        geot = self.geo_transform
        if geot[2] != 0 or geot[4] != 0:
            raise error.ParameterError(
                'Point sampling on rotated datasets is not supported yet!')

        from ..spmis import SpatialMeasure
        from ..spmis import init_points
        points = init_points(points)

        if crs is not None:
            points = SpatialMeasure(points, crs).transform_points(self.crs)

        bands, rows, columns = self.shape
        dtype = self.dtype
        x_nodata = dtype.default if self.nodata is None else self.nodata

        out = np.full((len(points), bands), x_nodata, dtype = dtype.to_np_dtype())
        if len(points) == 0:
            return out

        lon_res, lat_res = geot[1], geot[5]
        # 网格节点的中心坐标
        lon_min = geot[0] + 0.5 * lon_res
        lat_max = geot[3] + lat_res * 0.5

        column = np.rint((points[:, 0] - lon_min) / lon_res).astype(np.int64)
        row = np.rint((points[:, 1] - lat_max) / lat_res).astype(np.int64)
        ids = np.flatnonzero((column >= 0) & (row >= 0) &
                             (column < columns) & (row < rows))
        if ids.size == 0:
            return out

        col, lin = column[ids], row[ids]
        row_off, col_off = int(lin.min()), int(col.min())
        row_size = int(lin.max()) - row_off + 1
        col_size = int(col.max()) - col_off + 1
        budget = env.MaxPT

        if row_size * col_size * bands <= budget:
            data = self._read_block_(row_off, col_off, row_size, col_size)
            out[ids] = data[:, lin - row_off, col - col_off].T
            return out

        ## 覆盖范围超出单次预算：整幅仍在缓存容量内时整幅读一次，否则按行切块
        if rows * columns * bands <= 16 * budget:
            data = self._read_block_(0, 0, rows, columns)
            out[ids] = data[:, lin, col].T
            return out

        ## 点分布超出单次预算：按行序切成若干块，块窗口逐次读入
        order = ids[np.lexsort((col, lin))]
        lin_o, col_o = row[order], column[order]
        start = np.flatnonzero(np.r_[True, lin_o[1:] != lin_o[:-1]])
        stop = np.r_[start[1:], order.size]
        row_min = lin_o[start]
        col_min = np.minimum.reduceat(col_o, start)
        col_max = np.maximum.reduceat(col_o, start) + 1

        i = 0
        while i < row_min.size:
            r0 = r1 = int(row_min[i])
            c0, c1 = int(col_min[i]), int(col_max[i])
            j = i + 1
            while j < row_min.size:
                nr0 = min(r0, int(row_min[j]))
                nr1 = max(r1, int(row_min[j]))
                nc0 = min(c0, int(col_min[j]))
                nc1 = max(c1, int(col_max[j]))
                if (nr1 - nr0 + 1) * (nc1 - nc0 + 1) * bands > budget:
                    break
                r0, r1, c0, c1 = nr0, nr1, nc0, nc1
                j += 1
            sel = order[start[i]:stop[j - 1]]
            data = self._read_block_(r0, c0, r1 - r0 + 1, c1 - c0 + 1)
            out[sel] = data[:, row[sel] - r0, column[sel] - c0].T
            i = j

        return out

class Dataset(AlgebraicMixin, AnalysisMixin):

    '''Raster dataset: bands of one grid with a coordinate system.'''

    def __init__(self, data = None, shape = None, crs = None,
                 geo_transform = None, dtype = None, nodata = None,
                 metadata = None, **kwargs):
        '''
        Create a Dataset object.

        Optional
        --------
        data = Dataset, np.ndarray, list, tuple or None. Default None.
            Input data: an existing dataset, or an array of values. None for a new
            dataset built from shape.

        shape = tuple or None. Default None.
            Shape of a new dataset: (rows, columns) for one band, or (bands, rows,
            columns). Required when data is None.

        crs = str, int or None. Default None.
            Coordinate system of the dataset. None for no coordinate system.

        geo_transform = tuple or None. Default None.
            Geo transform as (x min, x res, x rot, y max, y rot, y res). None for no geo
            transform.

        dtype = str or None. Default None.
            Data type of the raster, e.g. 'Byte', 'Int16' or 'Float32'. None for the
            type of data.

        nodata = float or None. Default None.
            Nodata value of the raster.

        metadata = dict. Default {}.
            Metadata to add.

        **kwargs
            Other parameters of the dataset translation.

        Examples
        --------
        >>> from gma import gio, sample_data
        >>> ds = gio.open_raster(sample_data.path('lst'))
        >>> print(ds.name, ds.shape, ds.driver.category)
        grid_lst (1, 120, 120) Raster
        '''

        metadata = {} if metadata is None else metadata
        if shape is None and data is None:
            raise error.ParameterError('Either data or shape must be set.')

        temp_ds = None
        if data is None:
            self._ffi = self._init_new_(shape, dtype, kwargs)
        else:
            self._ffi, temp_ds = self._init_data_(
                data, crs, geo_transform, dtype, nodata, metadata, kwargs)

        ## 句柄按文件计数释放，临时数据集必须活到本对象的登记表建好之后，
        ## 否则它析构时会把两边共享的句柄一并关掉
        self._giot = GIOTemporary(self)

        if crs:
            self.set_crs(crs)
        if geo_transform:
            self.set_geo_transform(geo_transform)
        if nodata:
            self.set_nodata(nodata)
        if metadata:
            self.set_metadata(metadata)

    def _init_new_(self, shape, dtype, kwargs):
        '''按形状新建空数据集，返回转发层'''

        driver = kwargs.get('driver', None)
        out_dst = kwargs.get('out_dst', None)
        if driver is None:
            driver = env.RasterConfig.get("exchange.format", 'GPKG')
        ra_driver = RasterDriver(driver)

        if len(shape) == 2:
            bands, ysize, xsize = 1, shape[0], shape[1]
        elif len(shape) == 3:
            bands, ysize, xsize = shape
        else:
            raise error.ParameterError("shape must be a 2, 3 int tuple!")

        if dtype is None:
            dtype = 'Float32'

        this = ra_driver._create_(out_dst, bands, ysize, xsize, dtype)
        res = DatasetFfi(this)

        return res

    def _init_data_(self, data, crs, geo_transform, dtype, nodata, metadata,
                    kwargs):
        '''由已有数据集或数组建立转发层'''

        res = DatasetFfi(data)
        if res._h_:
            if crs or geo_transform or dtype or nodata or metadata:
                raise error.ParameterError(
                    'Cannot set crs, geo_transform, dtype, nodata or '
                    'metadata, since data is a Dataset!')
            ret = res, None
            return ret

        data = to_ds_array(data)

        if dtype is not None:
            dtype = dtypes.get_raster_dtype(dtype)
        else:
            dtype = dtypes.get_raster_dtype(data.dtype)

        ra_np_dt = dtype.to_np_dtype()
        np_dt = data.dtype
        if np_dt != ra_np_dt:
            data = data.astype(ra_np_dt)

        if nodata is None:
            pass
        elif not isinstance(nodata, (float, int, complex)):
            raise error.ParameterError('NaData must be a number.')
        else:
            vmin, vmax = dtypes.get_raster_dtype(data.dtype).v_range
            if not (vmin <= nodata <= vmax):
                nodata = np.clip(nodata, vmin, vmax)

        ds = open_numpy_array(data, True)
        ds = raster_translate(ds, **kwargs)
        res = DatasetFfi(ds)
        ret = res, ds

        return ret

    def __del__(self):
        '''Close the dataset when it is deleted.'''
        giot = getattr(self, '_giot', None)
        if giot is not None:
            giot.close_opened()

    def __getitem__(self, indices):
        '''Get one slice of the dataset as a Dataset.'''
        if isinstance(indices, int):
            return self._get_band_(indices + 1)

        sel_bands, win = self._get_slice_(indices)
        gdataset = raster_translate(self, band_list = sel_bands, src_win = win)

        return gdataset

    def __iter__(self):
        '''Iterate over the bands of this dataset.'''
        for i in range(len(self)):
            band = self._ffi.band(i + 1)
            yield Band(band, self._ffi)

    def __len__(self):
        '''Number of bands.'''
        return self._ffi.band_count()

    def __repr__(self):
        '''Readable text of this dataset.'''
        return f'<Dataset:{self.name}({id(self)})>'

    def __str__(self):
        '''Readable text of this dataset.'''
        return f'<Dataset:{self.name}({id(self)})>'

    def __setitem__(self, indices, value):
        '''Write one slice of the dataset.'''
        sel_bands, [x_off, y_off, c_size, r_size] = self._get_slice_(indices)

        if not isinstance(value, np.ndarray):
            value = np.array(value)
        dim = value.ndim
        if dim == 2:
            value = value[None, :, :]
        elif dim <= 1:
            value = np.full(
                (len(sel_bands), r_size, c_size), value.flatten()[0],
                dtype = value.dtype)
        elif dim > 3:
            raise ValueError(f'Too many dimensions({dim}). The maximum allowed is 3.')

        shape = value.shape
        if shape != (len(sel_bands), r_size, c_size):
            if (shape[0] > len(sel_bands) or shape[1] > r_size or shape[2] > c_size):
                raise error.ParameterError(
                    'Data shape to be written is larger than the slice!')

            shape = value.shape
            pad_b = (0, len(sel_bands)-shape[0])
            pad_r = (0, r_size-shape[1])
            pad_c = (0, c_size-shape[2])

            if not (pad_b == pad_r == pad_c == (0, 0)):
                value = np.pad(value, (pad_b, pad_r, pad_c), mode = 'edge')

        self.write_array(value, y_off, x_off, sel_bands = sel_bands)

    def _close_(self):
        ## 走引用计数托管释放，避免与析构重复关闭同一句柄
        '''关闭底层数据集。'''
        self._giot.close_opened()

    def _flush_(self):
        '''把数据集的待写改动写盘。'''
        self._ffi.flush()


    def _get_band_(self, bid = 1):
        '''按波段号取一个波段。'''
        band = self._ffi.band(bid)
        band = Band(band, self._ffi)
        return band

    def _get_sel_bands_(self, sel_bands, all_bands = None):

        '''把波段选择展开成波段号列表。'''
        if all_bands is None:
            all_bands = self.shape[0]

        if sel_bands is None:
            band_list_n = list(range(1, all_bands + 1))
        else:
            sel_bands = tools.keep_iterable(sel_bands)
            band_list_n = [b for b in sel_bands if (1 <= b <= all_bands)]
            if band_list_n == []:
                raise error.ParameterError(
                    'All values are not in the allowed '
                    f'frequency band 1~{all_bands}!')
        return band_list_n

    def _get_slice_(self, indices):
        '''把一维索引拆成波段、行、列的切片。'''
        indices = tools.keep_iterable(indices)
        l = len(indices)
        if not (3 >= l >= 1):
            raise error.ParameterError(f'Slice error! ({indices})')

        bands, rows, columns = self.shape

        sel_bands = np.atleast_1d(np.arange(1, bands + 1)[indices[0]]).tolist()

        def get_s(sli, l):
            '''Convert one index to a slice of the axis l.'''

            if isinstance(sli, slice) is False:
                raise error.ParameterError(f'{sli} must be slice!')

            st = sli.start
            st = 0 if st is None else st

            if st < 0:
                st = l - st

            en = sli.stop
            step = sli.step
            if step not in (None, 1):
                raise error.ParameterError(f'{sli} step must be 1!')

            start = 0 if st is None else min([st, l])
            stop = l if en is None else min([en, l])
            width = stop - start

            return start, width

        if l > 1:
            y_set, height = get_s(indices[1], rows)
        else:
            y_set, height = 0, rows

        if l > 2:
            x_set, width = get_s(indices[2], columns)
        else:
            x_set, width = 0, columns

        return sel_bands, [x_set, y_set, width, height]

    def _is_vsi_(self):
        '''链接是否为虚拟文件路径。'''
        return self.link.lower().startswith(
            ('/vsi', '/vsicurl', '/vsizip', '/vsimem', '/vsigzip', '/vsitar'))

    @property
    def _info(self):
        '''本数据集的来源信息。'''
        return self._ffi.info()

    @property
    def _jupyter_info(self):

        '''HTML 视图展示的信息表。'''
        crs = self.crs
        crs_name = crs.name

        shape_str = '%s (Bands) × %s (Rows) × %s (Columns)' % self.shape
        return [self.dtype, shape_str, crs_name, '', '']

    def _repr_html_(self):
        '''主要信息的 HTML 表与数据集预览图。'''

        table = gdata.GMAHTMLTable(1, 1, 0, False)

        base_infos = {
            'Coordinate Reference System': self.crs.name,
            'Driver': self.driver.name, 'Bounds': self.bounds}
        table.set_base_info(base_infos)
        table.add_head(['Items', 'Values'])

        b, r, c = self.shape
        table.add_text(f'{b} Bands × {r} Rows × {c} Columns')

        table.add_row(['Data Type', self.dtype])
        table.add_row(['Nodata', self.nodata])
        table.add_row(['Resolution', self.resolution])

        table.add_row(['Geo Transform', self.geo_transform])
        table.add_row(['Compression', self.compression])
        has_palette = True if self[0]._get_colortable_() else False
        table.add_row(['Palette', has_palette])

        return table.to_html()

    def _to_data_exts_(self, row_off = 0, column_off = 0, row_size = None,
                       column_size = None, sel_bands = None):
        '''出图所用的数据范围。'''
        bands = self.shape[0]
        extent = _clip_window_(self.shape, row_off, column_off, row_size,
                               column_size)
        column_off, row_off, column_size, row_size = extent
        sel_bands = self._get_sel_bands_(sel_bands, bands)

        if (len(sel_bands) <= 0) or (row_size <= 0) or (column_size <= 0):
            raise error.ParameterError('Result size is 0!')

        res = column_off, row_off, column_size, row_size, sel_bands
        return res

    def _to_plot_data_(self):

        '''出图所用的数据。'''
        plot_data = self.to_numpy(mask_nodata = True)
        plot_data = np.transpose(plot_data, [1, 2, 0])

        plot_shape = plot_data.shape[-1]
        if plot_shape in [3, 4]: # for RGB/RGBA data, convert to uint8

            if plot_data.dtype != np.uint8:
                plot_data = plot_data.astype(np.uint8)

            if plot_shape == 3:  # add alpha channel
                mask_value = plot_data.fill_value
                plot_data = plot_data.data
                shape = list(plot_data.shape)[:2] + [1]
                alpha = np.zeros(shape, dtype = np.uint8)
                alpha[plot_data[:, :, [0]] != mask_value] = 255
                plot_data = np.concatenate((plot_data, alpha), axis = 2)

        bou = self.bounds
        extent = [bou[0], bou[2], bou[1], bou[3]]

        return extent, plot_data

    def _to_plot_ds_(self, bands = None, **kwargs):
        '''出图所用的数据集或波段。'''
        all_bands, rows, columns = self.shape
        raster_cfg = env.Carto.get('raster', {})
        pixel_zoom_limit = raster_cfg.get('pixel.zoom_limit', 8000000)

        if columns * rows <= pixel_zoom_limit:
            if 'xy_size' in kwargs:
                kwargs.pop('xy_size')
        else:
            scace = columns / rows
            new_size_y = int((pixel_zoom_limit / scace) ** 0.5)
            new_size_x = int(new_size_y * scace)
            kwargs['xy_size'] = [new_size_x, new_size_y]

        if bands is None:
            if all_bands not in [1, 3, 4]:
                kwargs['src_bands'] = [1]
        else:
            sel_bands = self._get_sel_bands_(bands)
            kwargs['src_bands'] = sel_bands
            if len(sel_bands) not in [1, 3, 4]:
                raise error.ParameterError('Only support 1, 3, 4 bands!')

        if kwargs:
            plot_ds = raster_translate(self, tr_type = 'warp', **kwargs)
        else:
            plot_ds = self

        return plot_ds

    @property
    def bounds(self):
        '''Bounding box as (minx, miny, maxx, maxy).'''
        geot = self.geo_transform
        _, r, c = self.shape
        bounds = (geot[0], geot[3] + geot[-1] * r, geot[0] + geot[1] * c, geot[3])

        return bounds

    @property
    def blocks(self):
        '''Natural block size as (rows, columns).'''
        return {f'Band{i}':band.block for i, band in enumerate(self, 1)}

    @property
    def compression(self):
        '''Compression of the raster file.'''
        infos = self._info
        meta = infos.get('metadata', {})
        comp = meta.get('IMAGE_STRUCTURE', {}).get('COMPRESSION', '')
        return comp

    @property
    def crs(self):
        '''Coordinate system of this dataset.'''
        spat = self._ffi.crs()
        return CoordinateReferenceSystem(spat)

    @property
    def driver(self):
        '''Driver of this dataset.'''
        dr = self._ffi.driver()
        if dr:
            return RasterDriver(dr)
        else:
            return RasterDriver('memory')

    @property
    def dtype(self):
        '''Data type of the raster.'''
        band = self._get_band_(1)
        return band.dtype

    @property
    def gcps(self):
        '''Ground control points as a tuple.'''
        gcps = self._ffi.gcps()
        gcps_res = [read_gcp(gcp) for gcp in gcps]

        return gcps_res

    @property
    def geo_transform(self):
        '''Geo transform as a tuple of 6 values.'''
        return self._ffi.geo_transform()

    def get_palette(self, bid = 1):
        '''
        Get the palette of one band.

        Optional
        --------
        bid = int. Default 1.
            Band of the palette, starting from 1.

        Returns
        --------
        matplotlib.colors.ListedColormap or dict The palette, an empty dict when the
        dataset has no band or the band carries no color table.
        '''
        if len(self) == 0:
            return {}

        bid = self._get_sel_bands_(bid)[0]
        bband = self._get_band_(bid)
        color_table = bband.get_colortable()

        from ..carto import utils

        if color_table:
            palette = utils.colortable_to_cmap(color_table)
            return palette

        return {}

    @property
    def link(self):
        '''Path of this dataset.'''
        path = self._ffi.path()
        return path

    @property
    def metadata(self):
        '''Metadata of this dataset.'''
        return self._info.get('metadata', {})

    @property
    def name(self):
        '''Name of this dataset.'''
        des = self.link.replace('"', '')
        return get_name(des)

    @property
    def nodata(self):
        '''Nodata value of the bands.'''
        if len(self) == 0:
            return self.dtype.default
        band = self._get_band_(1)

        return band.nodata

    def plot(self, ax = None, bands = None, **kwargs):
        '''
        Plot this dataset.

        Optional
        --------
        ax = matplotlib.axes.Axes or None. Default None.
            Axes to draw on. None for a new one.

        bands = int, list or None. Default None.
            Bands to show: one band, or 3 (RGB) and 4 (RGBA) bands. None for the first
            four bands.

        **kwargs
            Other parameters passed to matplotlib.image.AxesImage.

        Returns
        --------
        matplotlib.axes.Axes The axes with the raster drawn on it.
        '''
        from ..carto import utils
        # 交由 init_axes 统一校验：传入非 Axes 时给 ParameterError，而不是拖到 imshow
        ax = utils.init_axes(ax)

        plot_ds = self._to_plot_ds_(bands)
        extent, plot_data = plot_ds._to_plot_data_()

        base_pars = {'interpolation': 'none', 'resample': False, 'extent': extent}

        # 2.处理绘制范围
        if len(plot_ds) == 1:
            palette = self.get_palette()
            if palette:
                vmin, vmax = dtypes.get_raster_dtype(plot_data.dtype).v_range
                base_pars['vmin'] = vmin
                base_pars['vmax'] = vmax
                ## 添加色带
                base_pars['cmap'] = palette

        if 'vmin' not in base_pars:
            vmin, vmax = np.nanmin(plot_data), np.nanmax(plot_data)
            base_pars['vmin'] = vmin
            base_pars['vmax'] = vmax

        base_pars.update(kwargs)
        ax.imshow(plot_data, **base_pars)
        ax.autoscale(tight = True)

        return ax

    @property
    def resolution(self):
        '''Resolution as (x, y).'''
        geo_transform = self.geo_transform
        return geo_transform[1], abs(geo_transform[-1])

    @property
    def shape(self):
        '''Shape as (bands, rows, columns).'''
        b = self._ffi.band_count()
        c = self._ffi.x_size()
        r = self._ffi.y_size()
        shape = (b, r, c)
        return shape

    def set_crs(self, crs):
        '''
        Set the coordinate system of this dataset.

        Parameters
        ----------
        crs: str, int or CoordinateReferenceSystem.
            The coordinate system to assign.
        '''

        crs = CoordinateReferenceSystem(crs) if crs is not None else crs
        self._ffi.set_crs(crs)

    def set_gcps(self, gcps = None, crs = None):
        '''
        Set the ground control points of this dataset.

        Optional
        --------
        gcps = list of tuple or None. Default None.
            Control points, each as (x, y, z, pixel, line, info, id).

        crs = str, int or None. Default None.
            Coordinate system of the control points. None for no coordinate system.
        '''

        gcps = [(0, 0, 0, 0, 0, '', '')] if gcps is None else gcps
        def _create_gcp_(gcp):
            '''把一个控制点转成来源需要的格式。'''
            gcp = tools.keep_iterable(gcp)
            gcp[:5] = [float(g) for g in gcp[:5]]
            gcp[5:] = [str(g) for g in gcp[5:]]

            return new_gcp(*gcp)
        gcps = [_create_gcp_(gcp) for gcp in gcps]
        if crs is None:
            crs = self.crs
        else:
            crs = CoordinateReferenceSystem(crs)

        self._ffi.set_gcps(gcps, crs)

    def set_geo_transform(self, geo_transform):
        '''
        Set the geo transform of this dataset.

        Parameters
        ----------
        geo_transform: tuple.
            Geo transform as (x min, x res, x rot, y max, y rot, y res).
        '''
        self._ffi.set_geo_transform(geo_transform)

    def set_metadata(self, metadata):
        '''
        Set the metadata of this dataset.

        Parameters
        ----------
        metadata: dict.
            Metadata to set, as {name: value} for the default domain, or as
            {domain: {name: value}} to write into a named domain. An existing name
            is replaced and the others are kept.

        Examples
        --------
        >>> from gma import gio, sample_data
        >>> ds = gio.open_raster(sample_data.path('dem'))
        >>> ds.set_metadata({'GMA_UNIT': 'meter'})
        >>> print(ds.metadata['']['GMA_UNIT'])
        meter
        '''
        if isinstance(metadata, dict) is False:
            raise error.ParameterError(
                f'Metadata must be a dict! Set value: {metadata!r}')

        domains = {}
        for name, value in metadata.items():
            if isinstance(value, dict):
                domains.setdefault(name, {}).update(
                    {str(k): str(v) for k, v in value.items()})
            else:
                domains.setdefault('', {})[str(name)] = str(value)

        for domain, values in domains.items():
            olds = dict(self._info.get('metadata', {}).get(domain, {}))
            olds.update(values)
            self._ffi.set_metadata(olds, domain)

    def set_nodata(self, nodata, bids = None):
        '''
        Set the nodata value of the bands.

        Parameters
        ----------
        nodata: float.
            Nodata value of the raster.

        Optional
        --------
        bids = int, list of int or None. Default None.
            Bands to set, starting from 1. None for all bands.
        '''
        bids = self._get_sel_bands_(None)
        nodatas = tools.resize_items(nodata, len(bids))

        for nodata, bid in zip(nodatas, bids):
            iband = self[bid - 1]
            iband.set_nodata(nodata)

    def set_palette(self, palette, bids = None):
        '''
        Set the palette of the bands.

        Parameters
        ----------
        palette: dict, matplotlib.colors.Colormap or list of them.
            Palette of each band, as {value: (R, G, B, A)} or a colormap.

        Optional
        --------
        bids = int, list of int or None. Default None.
            Bands to set, starting from 1. None for the first band, since a color table
            can only be set on the first band of most formats.
        '''
        bids = [1] if bids is None else self._get_sel_bands_(bids)
        palettes = tools.resize_items(palette, len(bids))

        for palette, bid in zip(palettes, bids):
            iband = self[bid - 1]
            if not isinstance(palette, dict):
                vid = range(palette.N)
                colors = (palette(vid) * 255).astype(int).tolist()
                palette = dict(zip(vid, colors))

            iband.set_colortable(palette)

    def set_statistics(self, statistics, bids = None):
        '''
        Set the statistics of the bands.

        Parameters
        ----------
        statistics: None or list of tuple.
            Statistics of each band as (min, max, mean, std). None for statistics
            computed from the data.

        Optional
        --------
        bids = int, list of int or None. Default None.
            Bands to set, starting from 1. None for all bands.
        '''
        bids = self._get_sel_bands_(bids)
        statistics = tools.resize_items(statistics, len(bids))

        for stats, bid in zip(statistics, bids):
            iband = self[bid - 1]
            if stats is None:
                stats = iband.statistics(False)

            iband.set_statistics(*stats)

    @property
    def statistics(self):
        '''Statistics of the bands as a dict.'''
        res = {f'Band{i+1}': band.statistics() for i, band in enumerate(self)}
        return res

    def to_numpy(self, row_off = 0, column_off = 0, row_size = None,
                 column_size = None, sel_bands = None, mask_nodata = False):
        '''
        Read the raster as a 3-dim array.

        Optional
        --------
        row_off = int. Default 0.
            First row of the window to read.

        column_off = int. Default 0.
            First column of the window to read.

        row_size = int or None. Default None.
            Number of rows of the window. None for all rows from row_off.

        column_size = int or None. Default None.
            Number of columns of the window. None for all columns from column_off.

        sel_bands = int, list or None. Default None.
            Bands to read, starting from 1. None for all bands.

        mask_nodata = bool. Default False.
            Whether to mask the nodata values.

        Returns
        --------
        np.ndarray The values as (bands, rows, columns).
        '''
        column_off, row_off, column_size, row_size, sel_bands = (
            self._to_data_exts_(
                                row_off, column_off, row_size, column_size, sel_bands))

        np_dt = self.dtype.to_np_dtype()
        buf_array = np.empty((len(sel_bands), row_size, column_size), dtype = np_dt)

        self._ffi.read_into(buf_array, column_off, row_off, column_size,
                            row_size, band_list = sel_bands)

        if mask_nodata:
            buf_array = mask_array_nodata(buf_array, self.nodata)

        return buf_array

    def to_xarray(self, bands = None, mask = False, band_dim = 'band',
                  y_dim = 'y', x_dim = 'x', chunks = None):
        '''
        Export this dataset as an xarray.Dataset.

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
            memory at once. An int is used for every dimension, a tuple gives
            one size per dimension in the order of the variable, a dict maps a
            dimension name to its size and leaves the others whole, and 'auto'
            lets dask decide.

        Returns
        --------
        xarray.Dataset
            One variable named 'data', with the grid at pixel centres as
            coordinates, and the attributes 'nodata', 'transform' and 'crs_wkt'.

        Note
        -----
        Without chunks all values are read into memory at once. A single band
        becomes a 2-dim variable, several bands become 3-dim with the band ids
        1..n as coordinate.

        With chunks the variable holds a dask array read window by window on
        demand, so only one block is in memory at a time. dask is imported for
        that path only.

        Examples
        --------
        >>> from gma import gio, sample_data
        >>> ds = gio.open_raster(sample_data.path('dem'))
        >>> xds = ds.to_xarray()
        >>> print(xds['data'].dims, xds['data'].shape)
        ('y', 'x') (120, 120)
        '''
        from . import xrio

        res = xrio.to_xarray(self, bands, mask, band_dim, y_dim, x_dim, chunks)

        return res

    def to_bytearray(self, row_off = 0, column_off = 0, row_size = None,
                     column_size = None, sel_bands = None):
        '''
        Read the raster as bytes.

        Optional
        --------
        row_off = int. Default 0.
            First row of the window to read.

        column_off = int. Default 0.
            First column of the window to read.

        row_size = int or None. Default None.
            Number of rows of the window. None for all rows from row_off.

        column_size = int or None. Default None.
            Number of columns of the window. None for all columns from column_off.

        sel_bands = int, list or None. Default None.
            Bands to read, starting from 1. None for all bands.

        Returns
        --------
        bytearray
            The values as bytes.
        '''
        column_off, row_off, column_size, row_size, sel_bands = (
            self._to_data_exts_(
                                row_off, column_off, row_size, column_size, sel_bands))

        ar = self.to_numpy(row_off, column_off, row_size, column_size, sel_bands)

        return bytearray(ar.tobytes())

    def to_file(self, out_dst, driver = 'GTiff', **kwargs):
        '''
        Save this dataset as a raster file.

        Parameters
        ----------
        out_dst: str.
            Path of the output file.

        Optional
        --------
        driver = str. Default 'GTiff'.
            Driver of the output file.

        **kwargs
            Other parameters of the translation.
        '''
        raster_translate(
            self, out_dst, driver, optional = {'return_result': False},
            **kwargs)

    def write_array(self, ar, row_off = 0, column_off = 0, sel_bands = None):
        '''
        Write an array into this dataset.

        Parameters
        ----------
        ar: np.ndarray.
            Values to write, as (bands, rows, columns).

        Optional
        --------
        row_off = int. Default 0.
            First row of the window to write.

        column_off = int. Default 0.
            First column of the window to write.

        sel_bands = int, list or None. Default None.
            Bands to write, starting from 1. None for all bands.
        '''

        sel_bands = self._get_sel_bands_(sel_bands)

        ar = to_ds_array(ar)

        dtype = self.dtype
        np_dt, buf_type = dtype.to_np_dtype(), dtype.code

        if np_dt != ar.dtype:
            ar = ar.astype(np_dt)

        y_size, x_size = ar.shape[1:]

        self._ffi.call_(dataset_io_numpy, 1, column_off, row_off, x_size, y_size,
                        ar, buf_type, 0, 1, band_list = sel_bands)

        self._flush_()
        self._clear_cache_()

class VirtualRasterDataset(Dataset):
    '''Several raster datasets kept in memory as one dataset.'''
    def __init__(self, gma_dses, **kwargs):
        '''
        Create a virtual dataset that stacks several raster files.

        Parameters
        ----------
        gma_dses: str or list[str/Dataset].
            Datasets or raster file paths.

        Optional
        --------
        **kwargs
            Other parameters passed to _algos.geo.dataset.raster_translate.

        Examples
        --------
        >>> from gma import gio, sample_data
        >>> ds = gio.open_raster(sample_data.path('lst'))
        >>> vrt = gio.VirtualRasterDataset([ds, ds])
        >>> print(type(vrt).__name__, vrt.shape)
        VirtualRasterDataset (2, 120, 120)
        '''
        kwargs['separate'] = True
        kwargs['driver'] = 'VRT'
        gdataset = raster_translate(gma_dses, tr_type = 'vrt', **kwargs)

        super().__init__(gdataset)

def _clip_window_(shape, row_off = 0, column_off = 0, row_size = None,
                  column_size = None):
    '''把读取窗口裁剪到数据范围内。'''
    rows, columns = shape[-2], shape[-1]

    row_off = min([row_off, rows])
    column_off = min([column_off, columns])

    row_size = rows - row_off if row_size is None else row_size
    row_size = min([row_size, rows - row_off])

    if column_size is None:
        column_size = columns - column_off
    column_size = min([column_size, columns - column_off])

    res = column_off, row_off, column_size, row_size
    return res

def to_band_array(ar):
    '''Convert one array to the type of a band.'''
    if not isinstance(ar, np.ndarray):
        ar = np.array(ar)

    ndim = ar.ndim
    if ndim not in (0, 1, 2):
        raise error.GeomError(
            'Calculation result must be 0, 1, 2 dimensional! '
            f'Current result is {ndim}.')
    elif ndim == 0:
        ar = np.atleast_2d(ar)
    elif ndim == 1:
        ar = ar[None, :]

    return ar

class Band:
    '''One band of a raster dataset.'''

    def __init__(self, data, dataset = None):
        '''
        Create a Band object.

        Parameters
        ----------
        dataset: Dataset.
            Dataset holding the band.

        bid: int. Default 1.
            Id of the band, starting from 1.
        '''
        self._ffi = BandFfi(data, dataset)

        self._giot = GIOTemporary(self)

    def __del__(self):
        '''Close the band when it is deleted.'''
        giot = getattr(self, '_giot', None)
        if giot is not None:
            giot.close_opened()

    def __repr__(self):
        '''Readable text of this band.'''
        return f'<Band:{self.shape}>'

    def __str__(self):
        '''Readable text of this band.'''
        return f'<Band:{self.shape}>'


    def _get_colortable_(self):
        '''波段的调色板。'''
        return self._ffi.colortable()

    def _repr_html_(self):

        '''主要信息的 HTML 表与波段预览图。'''
        dl = gdata.GMAHTMLDetails()

        base_info = {'Band ID': self.bid, 'DataType': self.dtype, 'Nodata': self.nodata}
        dl.set_base_info(base_info)

        data = {'Metadata': self.metadata}
        dl.add_details(data)

        dl.add_text('%s Rows × %s Columns' % self.shape)

        return dl.to_html()

    @property
    def bid(self):
        '''Id of this band.'''
        return self._ffi.bid()

    @property
    def block(self):
        '''Natural block size as (rows, columns).'''
        return self._ffi.block()

    @property
    def crs(self):
        '''Coordinate system of this band.'''
        bds = Dataset(self._ffi.ds)
        return bds.crs

    @property
    def dtype(self):
        '''Data type of this band.'''
        code = self._ffi.type_code()
        return dtypes.get_raster_dtype(code)

    def get_colortable(self):
        '''
        Get the palette of this band.

        Returns
        --------
        dict
            Palette as {index: (R, G, B, A)}, empty when the band has none.
        '''

        c_table = self._get_colortable_()
        if c_table is None:
            return {}
        c_table = ColorTable(c_table)
        count = c_table.color_count
        table = {i:tuple(c_table.get_color_entry(i)) for i in range(count)}

        return table

    def get_mask_band(self):
        '''
        Get the mask band of this band.

        Returns
        --------
        Band
            The mask band.
        '''

        mask_sh = self._ffi.mask_band()
        mask_band = Band(mask_sh, self._ffi.ds)

        return mask_band

    def statistics(self, approx_ok = True):
        '''
        Statistics of this band.

        Optional
        --------
        approx_ok = bool. Default True.
            Whether the statistics can be computed from a sample of the data.

        Returns
        --------
        dict
            Statistics as {'min': .., 'max': .., 'mean': .., 'std': ..}.
        '''
        stats = self._ffi.statistics(approx_ok)
        if stats is None:
            stats = [0, 0, 0, 0]
        res = dict(zip(['min', 'max', 'mean', 'std'], stats))
        return res

    @property
    def is_mask(self):
        '''Whether this band is a mask band.'''
        return self._ffi.is_mask()

    @property
    def link(self):
        '''Path of the dataset of this band.'''
        path = self._ffi.path()
        return path

    @property
    def metadata(self):
        '''Metadata of this band.'''
        return self._ffi.metadata()

    @property
    def nodata(self):
        '''Nodata value of this band.'''
        return self._ffi.nodata()

    def set_colortable(self, ct, *args):
        '''
        Set the palette of this band.

        Parameters
        ----------
        ct: dict.
            Palette to add to the current one, as {index: (R, G, B, A)}.

        *args
            Other arguments of the band function.
        '''
        cor_tb = ColorTable()

        new_ct = self.get_colortable()
        new_ct.update(ct)
        for k, v in new_ct.items():
            cor_tb.set_color_entry(k, tuple(v))

        self._ffi.set_colortable(cor_tb, *args)
        self._ffi.set_color_interpretation(2)

    def set_nodata(self, nodata):
        '''
        Set the nodata value of this band.

        Parameters
        ----------
        nodata: float.
            Nodata value to assign.
        '''
        if nodata is None:
            self._ffi.delete_nodata()
        else:
            self._ffi.set_nodata(nodata)

    def set_statistics(self, vmin, vmax, vmean, vstddev):
        '''
        Set the statistics of this band.

        Parameters
        ----------
        statistics: tuple or None.
            Statistics as (min, max, mean, std). None for statistics computed from the
            data.
        '''
        self._ffi.set_statistics(vmin, vmax, vmean, vstddev)

    @property
    def shape(self):
        '''Shape of this band as (rows, columns).'''
        columns = self._ffi.x_size()
        rows = self._ffi.y_size()
        shape = (rows, columns)
        return shape

    def to_layer(self, field = 'Value', gtype = 'Polygon', **kwargs):
        '''
        Convert this band into a vector layer.

        **kwargs
            Other parameters passed to Layer.

        Returns
        --------
        Layer
            The values as a vector layer.
        '''
        if self.is_mask:
            mask_band = self
        else:
            mask_band = self.get_mask_band()

        from .layer import Layer
        from ._ffi import (polygonize)
        glayer = Layer(
            crs = self.crs, gtype = gtype, ftypes = [[field, self.dtype]],
            **kwargs)

        polygonize(self._ffi._h_, mask_band._ffi._h_, glayer._ffi._h_, 0)

        return glayer

    def to_numpy(self, row_off = 0, column_off = 0, row_size = None,
                 column_size = None, mask_nodata = False):
        '''
        Read the band as a 2-dim array.

        **kwargs
            Other parameters of the reading.

        Returns
        --------
        np.ndarray The values as (rows, columns).
        '''

        extent = _clip_window_(self.shape, row_off, column_off, row_size,
                               column_size)
        column_off, row_off, column_size, row_size = extent

        if (row_size <= 0) or (column_size <= 0):
            raise error.ParameterError('NumPy array size is 0!')

        np_dt = self.dtype.to_np_dtype()
        buf_array = np.empty((row_size, column_size), dtype = np_dt)

        self._ffi.read_into(buf_array, column_off, row_off, column_size,
                            row_size)

        if mask_nodata:
            buf_array = mask_array_nodata(buf_array, self.nodata)

        return buf_array

    def write_array(self, ar, row_off = 0, column_off = 0):
        '''
        Write an array into this band.

        Parameters
        ----------
        ar: np.ndarray.
            Values to write.
        '''
        ar = np.asarray(ar)
        if ar.ndim == 3: # 多波段的输入只取本波段那一层
            ar = ar[0]
        elif ar.ndim != 2:
            ar = to_band_array(ar)

        dtype = self.dtype
        npdt = dtype.to_np_dtype()
        if npdt != ar.dtype:
            ar = ar.astype(npdt)

        y_size, x_size = ar.shape
        band_io_numpy(
            self._ffi._h_, 1, column_off, row_off, x_size, y_size, ar,
            dtype.code, 0, 1)

        self._ffi.flush()

    def _flush_(self):
        '''把波段的待写改动写盘。'''

        self._ffi.flush()

class ColorTable:
    '''Color table of a raster band.'''

    def __init__(self, data = None):
        '''Create a ColorTable object.'''
        self._ffi = ColorTableFfi(data)

    @property
    def color_count(self):
        '''Number of colors.'''
        return self._ffi.color_count()

    def get_color_entry(self, *args):
        '''Get the color entry of one index.'''
        return self._ffi.get_color_entry(*args)

    def set_color_entry(self, *args):
        '''Set the color entry of one index.'''
        self._ffi.set_color_entry(*args)

    def create_color_ramp(self, *args):
        '''Fill the table with a ramp between two colors.'''
        self._ffi.create_color_ramp(*args)
