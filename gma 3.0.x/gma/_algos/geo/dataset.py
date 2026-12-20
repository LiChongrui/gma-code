# -*- coding: utf-8 -*-

from .base import (error, dtypes, gdata, tools, ggdal, env, np, GIOTemporary, get_link,
                   contour_generate, dataset_io_numpy, band_io_numpy, open_numpy_array, 
                   call_gdal_fun, mem_temp_path, get_xy_resolution, get_info, get_name, 
                   dataset_close)

from .crs import CoordinateReferenceSystem, CoordinateTransformation
from .driver import RasterDriver
from .warp import GeoTranslate

get_data_type_name = ggdal.GetDataTypeName

def raster_translate(in_src, out_dst = None, driver = None, optional = {},
                     tr_type = 'translate', **kwargs):
    
    if 'callback' not in kwargs:
        kwargs['callback'] = env.GeoCallBack

    for k, v in kwargs.items():
        if 'crs' in k:
            spat = CoordinateReferenceSystem(v)
            kwargs[k] = spat.to_str()

    in_bds = []
    def get_inputs(in_src):     
        if tools.is_iterable(in_src):
            for in_s in in_src:
                get_inputs(in_s)        
        else:
            ds = _to_dataset_shadow_(in_src)
            if ds is not None:
                in_bds.append(ds)
            else:
                in_bds.append(in_src)

    get_inputs(in_src)
                
    linput = len(in_bds)

    if tr_type not in ['warp', 'vrt']:
        if linput > 1:
            raise error.TranslateError('Only "warp" and "vrt" support multiple ({linput}) inputs.')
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
        out_bds = mem_temp_path(ra_driver.extension) if out_dst is None else out_dst

    return_result = optional.pop('return_result', True)

    gtr = GeoTranslate(f'raster_{tr_type}', **kwargs)
    new_bds = gtr.tran(in_bds, out_bds, **optional)

    if not return_result:
        dataset_close(new_bds)
        return

    return Dataset(new_bds)

def _to_dataset_shadow_(data, exact = False):

    this = getattr(data, '_dataset', None)
    if this:
        data = this
    if 'GDALDatasetShadow *' in data.__repr__():
        return data
    else:
        this = getattr(data, 'this', None)
        if this:
            if 'GDALDatasetShadow *' in this.__repr__():
                return this
    if exact:
        raise error.GMAError(f'"{data}" is not a dataset!')

def _to_gma_dataset_(data, exact = False):

    if isinstance(data, Dataset):
        return data
    else:
        this = getattr(data, '_dataset', None)
        if this:
            data = this

        elif 'GDALDatasetShadow *' in data.__repr__():
            return Dataset(data)
        else:
            this = getattr(data, 'this', None)
            if this:
                if 'GDALDatasetShadow *' in this.__repr__():
                    return Dataset(this)
        if exact:
            raise error.GMAError(f'"{data}" is not a Dataset!')
        
def mask_array_nodata(ar, nodata = None):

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
    if not isinstance(ar, np.ndarray):
        ar = np.array(ar)

    ndim = ar.ndim
    if ndim not in (0, 1, 2, 3):
        raise error.GeomError('Calculation result must be 0, 1, 2, or 3 dimensional! '
                              f'Current result is {ndim}.')
    elif ndim == 0:
        ar = np.atleast_3d(ar)
    elif ndim == 1:
        ar = ar[None, None, :]
    elif ndim == 2:
        ar = ar[None, :, :]

    return ar

def inin_nodata(nodata, np_dt):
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

class DatasetAlgebraic:

    def _group_table_(self, block = (None, 256, 256), sel_bands = None):

        ### 初始化参数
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
        
        overlap_b, overlap_r, overlap_c = (0, 0, 0) # tools.resize_items(Overlap, 3)

        ### 生成分组表
        def get_group(l, block, overlap, all_sels):
            sl_g = []
            for s in range(0, l, block):
                if s == 0:
                    st, en = s, s + block
                else:
                    st, en = s - overlap, s - overlap + block
                sl_g.append(all_sels[st:en])
                
            return sl_g
            
        sl_b = get_group(len(sel_band), block_b, overlap_b, sel_band)
        sl_r = [st if st == 0 else st - overlap_r for st in range(0, rows, block_r)]
        sl_c = [st if st == 0 else st - overlap_c for st in range(0, columns, block_c)]

        return (sl_b, sl_r, sl_c), (block_b, block_r, block_c), (sel_band, bands, rows, columns)
    
    def _iter_array_(self, block = (None, 256, 256), sel_bands = None):
        
        (sl_b, sl_r, sl_c), (block_b, block_r, block_c) = self._group_table_(block, sel_bands)
        # 迭代循环
        import itertools
        for bands_list, ir, ic in itertools.product(sl_b, sl_r, sl_c):
            ar = self.to_numpy(ir, ic, block_r, block_c, sel_bands = bands_list)
            yield ar

    def algebraic(self, agg_fun, block = (None, 2048, 2048), sel_bands = None, 
                  scr_nodata = None, dst_nodata = None, **kwargs):
        
        '''
        Perform algebraic operations on Dataset.
        
        Parameters
        ----------
        agg_fun: def.
            Calculate functions. For Example:

            ```  
            def func(in_ar):
                return in_ar[0] * 2.1
                
            agg_fun = func
            ```
            
            in_ar: Input NumPy arrays with block`s shape.
            
        **Optional
        ----------
        block = tuple. Default (None, 2048, 2048).
            Block sizes for bands, rows, and columns. Use None to represent all.
           
        sel_bands = list or None. Default None.
           Extract band numbers. Selecting a subset of bands can reduce memory usage. 
           The default (None) is all bands.

        scr_nodata = float. Default None.
            Input nodata value. The default is not specified (None).
           
        dst_nodata = float. Default None.
            Output nodata value. The default is scr_nodata (None).
            
        **kwargs:
            Other parameters passed to driver.RasterDriver.create.

        Returns
        ----------
        Type: Dataset.        
        '''
        
        if scr_nodata is None:
            scr_nodata = self.nodata
        dst_nodata = scr_nodata if dst_nodata is None else dst_nodata
        
        (sl_b, sl_r, sl_c), (block_b, block_r, block_c), infos = self._group_table_(block, sel_bands)
        sel_band, bands, rows, columns = infos
        
        ### 标准化计算函数
        def ajd_agg_fun(ar):   
            res = agg_fun(ar)
            res = to_ds_array(res)
            return res

        def predict_ds(ar, res):
            b, r, c = ar.shape
            b0, r0, c0 = res.shape
    
            ##### 2.1 模板仿射变换
            if r == r0 and c == c0:
                new_geot = self.geo_transform
            else:
                new_geot = list(self.geo_transform)
                new_geot[1] = new_geot[1] * c / c0
                new_geot[-1] = new_geot[-1] * c / r0
    
            ##### 2.2 模板形状（bands, rows, columns）    
            if b == b0:
                res_b = [list(range(b, b + block_b)) for b in range(1, len(sel_band) + 1, block_b)]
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
            if 'driver' in kwargs:
                driver = kwargs['driver']
            else:

                dtype = dtypes.get_raster_dtype(res.dtype)
                driver = env.RasterConfig.get('exchange.format', 'GTiff')   
            ra_driver = RasterDriver(driver)

            out_dst = kwargs.get('out_dst', None)
            dataset_shadow = ra_driver._create_(out_dst, res_band_size, res_r_size, res_c_size, dtype)
            gdataset = Dataset(dataset_shadow)

            gdataset.set_nodata(dst_nodata)
            gdataset.set_crs(self.crs)
            gdataset.set_geo_transform(new_geot)

            return gdataset, (res_b, res_r, res_c)

        # 迭代循环
        import itertools
        for b, r, c in itertools.product(range(len(sl_b)), range(len(sl_r)), range(len(sl_c))):
            in_bands_list, ir, ic = sl_b[b], sl_r[r], sl_c[c]
            
            ar = self.to_numpy(ir, ic, block_r, block_c, sel_bands = in_bands_list)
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
        Clip off areas that are not covered by the method layer.
        
        Parameters
        ----------
        layer: Layer, Feature, Geometry or str.
            A GMA item use for cliping!
            
        **kwargs:
            Other parameters passed to _algos.geo.dataset.raster_translate
               
        Returns
        ----------
        Type: Dataset.  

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
        The extent of a geometry is the bounding rectangle.
        
        **Optional
        ----------     
        **kwargs:
            Other parameters passed to _aio.Layer.Layer.

        Returns
        ----------
        Type: Layer.
        '''
        from .layer import Layer
        from .base import create_bou

        left, bottom, right, top = self.bounds
        bou = create_bou(left, bottom, right, top)
        
        kwargs['gtype'] = 'Polygon'
        kwargs['crs'] = self.crs
        glayer = Layer([bou], **kwargs) 

        return glayer
    
    def gen_lonlat(self, **kwargs):
        '''
        Generate latitude and longitude raster. 
        
        Returns
        ----------
        Type: Dataset. 
            Band 1 is longitude, Band 2 is latitude.

        '''

        geot = self.geo_transform
        crs = self.crs
        _, rows, columns = self.shape

        res_ar = np.zeros((2, rows, columns), dtype = np.float32)
        res_ar[0] = np.atleast_2d(np.arange(columns) * geot[1] + geot[0]).repeat(rows, axis = 0)
        res_ar[1] = np.atleast_2d(np.arange(rows) * geot[5] + geot[3]).T.repeat(columns, axis = 1)
        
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
        Generate a smooth curve formed by connecting points with equal quantity index values.

        **Optional
        ----------
        interval = float. Default 50.0.
            Isopleth interval.

        base = float. Default 0.0.
            The offset from the zero point of the start of the interval.

        band = int. Default 1.
            The number of the band to be calculated starts from 1.

        **kwargs:
            Other parameters passed to _aio.layer.Layer.
            
        Returns
        ----------
        Type: Layer.

        '''

        iband = self._get_band_(band)
        from .layer import Layer

        glayer = Layer(name = self.name, crs = self.crs, gtype = 'MultiLine', 
                       ftypes = [["ID", 0], ["ELEV", 2]], **kwargs)

        nodata = self.nodata
        if nodata is None:
            nodata = self.dtype.default

        contour_generate(iband._band, interval, base, [], 1, nodata, glayer._layer, 0, 1, 
                         callback = env.GeoCallBack) 
        
        return glayer

    def reclassify(self, remap, method = 'Range', **kwargs):
        '''
        Reclassifies (or changes) the values in a raster.

        Parameters
        ----------
        remap: dict.
            Remap object. Used to remap an input value or range definition to a new value. 
            The format is {mapping1: value1, mapping2: value2, ...}.
            
            Note: Items containing NAN will be rejected directly.
            
        **Optional
        ----------
        method = str. Default 'Range'.
            Specifies how to reclassify the values of the input raster. May be: 'Range' or 'Unique'.
            
            'Range': The data in the range will be mapped.
                
            'Unique': Mapped strictly on a one-to-one basis.
            
            For example:
                Remap = {1000: 1, 2000: 2, 3000: 3}
 
                1. ReClaMethod = 'Range'.
                    Data <= 1000: --> 1
                    1000 < Data <= 1000: --> 2
                    2000 < Data <= 3000: --> 3
                    Data > 3000: --> NoData
                
                2. ReClaMethod = 'Unique'.
                    Data == 1000: --> 1
                    Data == 2000: --> 2   
                    Data == 3000: --> 3 
                    Other values: --> NoData

        **kwargs:
            Other parameters passed to _algos.geo.dataset.raster_translate
            
        Returns
        ----------
        Type: Dataset.

        '''
        def remap_range(remap, method):
            '''生成分段函数'''

            if method == 'Range':
                symbol = '<='
            elif method == 'Unique':
                symbol = '=='
            else:
                raise error.ParameterError(error =[method], all_sels = ['Range', 'Unique'])
            
            if isinstance(remap, (list, tuple, np.ndarray)):
                mappings = np.array(remap)
                m_values = np.arange(1, len(mappings) + 1)
            elif isinstance(remap, dict):
                mappings, m_values = np.array(list(remap.keys())), np.array(list(remap.values()))
            else:
                raise error.ParameterError('Remap must be a dict, list, tuple, or ndarray!')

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
        
        cond_list, values, _ = remap_range(remap, method)

        nodata = kwargs.get('dst_nodata', None)
        if nodata is None:
            nodata = self.nodata
            if nodata is None:
                nodata = self.dtype.default
            kwargs['dst_nodata'] = nodata

        s_nodata = str(nodata) if np.isfinite(nodata) else f'np.{nodata}'
        
        x_str = f'np.select([{",".join(cond_list)}], [{",".join(values)}], {s_nodata})'

        def fun(in_ar):
            res = eval(x_str)
            return res 
        
        gdataset = self.algebraic(fun, **kwargs)
        
        return gdataset
    
    def resample(self, resolution, method = 'Nearest', **kwargs):       
        '''
        Change the spatial resolution of the Dataset.

        Parameters
        ----------
        resolution: float or list.
            Resampling resolution(X, Y).
    
        **Optional
        ----------
        method = str. Default 'Nearest'.
            Resampling method. Supported resampling methods include: 
                
            'Nearest', 'Bilinear', 'Cubic', 'CubicSpline', 'Lanczos',
            'Average', 'RMS', 'Mode'.    
            
        **kwargs:
            Other parameters passed to _algos.geo.dataset.raster_translate
    
        Returns
        ----------
        Type: Dataset.        

        '''
        kwargs['xy_res'] = get_xy_resolution(resolution)
        kwargs['resample_alg'] = dtypes.get_resample_method_name(method)

        gdataset = raster_translate(self, tr_type = 'warp', **kwargs) 
        
        return gdataset

    def shift(self, distance = 1):
        '''
        Shift a distance of the dataset.
        
        **Warining: This method will modify the original data.
        
        Parameters
        ----------
        distance = float or list. Default 1.
            X, Y shift distance. If a single value is provided, it is assumed that X = Y.
            
        Returns
        ----------
        Type: Dataset.
        '''
        
        dis_x, dis_y = tools.resize_items(distance, 2)

        geot = list(self.geo_transform)
        geot[0] = geot[0] + dis_x
        geot[3] = geot[3] + dis_y
        
        self.set_geo_transform(tuple(geot))

        return self
    
    def to_crs(self, crs, **kwargs):   
        '''
        Reproject to another coordinate system.
        
        Parameters
        ----------
        crs: str or int.
            The output coordinate system. Can be EPSG, WKT, Proj4, and other types of coordinate
            characters.
               
        **Optional
        ----------
        **kwargs:
            Other parameters passed to _algos.geo.dataset.raster_translate

        Returns
        ----------
        Type: Dataset.
        
        '''     

        if self.crs == '' or self.geo_transform == (0.0, 1.0, 0.0, 0.0, 0.0, 1.0):
            kwargs['transformer_options'] = ['SRC_METHOD=NO_GEOTRANSFORM']

        kwargs['dst_crs'] = crs
        gdataset = raster_translate(self, tr_type = 'warp', **kwargs)   

        return gdataset
    
    def to_dtype(self, dtype, **kwargs):
        '''
        Convert the data type of raster.

        Parameters
        ----------
        dtype: str.
            A code or string tag for the output raster data type. 
            Supported data types include:

            'Unknown', 'Byte', 'UInt16', 'Int16', 'UInt32', 'Int32','Float32',
            'Float64', 'CInt16', 'CInt32', 'CFloat32', 'CFloat64', ...

            for more, see const.RaDT_*.

        **Optional
        ----------
        **kwargs:
            Other parameters passed to _algos.geo.dataset.raster_translate

        Returns
        ----------
        Type: Dataset.  
            
        '''
        kwargs['output_dtype'] = dtypes.get_raster_dtype(dtype).code
        
        gdataset = raster_translate(self, tr_type = 'warp', **kwargs)
        return gdataset
    
    def to_layer(self, field = None, band = 1, gtype = 'Polygon', mask = False, **kwargs):
        '''
        Translate Dataset to Layer!
        
        **Optional
        ----------
        field = str. Default None.
            The name of the output vector field. None for band.
    
        band = int. Default 1.
            Number of the element calculation band. Start with 1.
            
        gtype = str. Default 'Polygon'.
            Geometry type! Can be 'Point', 'MultiPoint', 'Line', 'MultiLine', 
            'MultiPolygon' or 'Polygon'. The default (None) is the automatic geometry type.

        mask = bool. Default False.
            Whether to build mask layer(nodata:0, other:1).
            
        **kwargs:
            Other parameters passed to _algos.geo.layer.Layer.
        
        Returns
        ----------
        Type: Layer.          

        '''
        if mask:
            def agg_fun(in_ar):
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

class DatasetAnalysis:

    def _clear_cache_(self):
        '''清空点位采样的读取缓存'''
        self._read_cache = []

    def _read_block_(self, row_off, col_off, row_size, col_size):
        '''按窗口读取数据，已缓存且覆盖该窗口的大块直接切出子块'''
        if not hasattr(self, '_read_cache'):
            self._read_cache = []
        cache = self._read_cache
        for i, (r0, c0, h, w, data) in enumerate(cache):
            if (r0 <= row_off and c0 <= col_off and
                    row_off + row_size <= r0 + h and col_off + col_size <= c0 + w):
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
        Extracting data from raster dataset based on point coordinates.

        Parameters
        ----------
        points: list, tuple or array.
            The X (longitude), Y (latitude) coordinates of the point to be transformed. 

        **Optional
        ----------
        crs = str, int or None. Default None.
            The output coordinate system. Can be EPSG, WKT, Proj4, and other types of coordinate
            characters. Default(None) is self's crs.
            
        Returns
        ----------
        Type: np.array.

        '''
        geot = self.geo_transform
        from ..spmis.meatran import SpatialMeasure
        from ..spmis.prepare import init_points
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
        lon_min, lat_max = geot[0] + 0.5 * lon_res, geot[3] + lat_res * 0.5 # 格点的中心坐标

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

class Dataset(DatasetAlgebraic, DatasetAnalysis):

    '''A gma Dataset object.'''

    def __init__(self, data = None, shape = None, crs = None, geo_transform = None, dtype = None, nodata = None, metadata = {}, **kwargs):
        '''
        Create a Dataset object!

        **Optional
        ----------
        data = Dataset, ndarray, list, tuple or None. Default None.
            Input data source. Can be a Dataset object, or a NumPy ndarray, list, tuple.
            If data is None, a new Dataset will be created according to the shape parameter.  

        shape = tuple or None. Default None.
            Shape of the new Dataset. If shape is a 2-tuple, it represents (rows, columns), 
            and the number of bands is 1. If shape is a 3-tuple, it represents (bands, rows, columns).
            If shape is None, data must be set.

        crs = str, int or None. Default None.
            The output coordinate system. Can be EPSG, WKT, Proj4, and other types of coordinate
            characters. Default(None) no coordinate system!    

        geo_transform = tuple or None. Default None.
            Geo transformation of the output raster. The affine transformation is not 
            specified by default (None).  

        dtype = str or None. Default None.
            A code or string tag for the output raster data type. 

            Supported data types include:
                'Unknown', 'Byte', 'UInt16', 'Int16', 'UInt32', 'Int32','Float32',
                'Float64', 'CInt16', 'CInt32', 'CFloat32', 'CFloat64', ...

            For more, see const.RaDT_*.

            If dtype is None, the data type is determined by the data parameter.    

        nodata = float or None. Default None.
            Invalid value for output raster. The default is not specified (None).    

        metadata = dict. Default {}.
            Metadata to be added.

        **kwargs:
            Other parameters passed to _algos.geo.dataset.raster_translate.
        
        '''

        if shape is None and data is None:
            raise error.TranslateError('data, shape must be set one!')
        if data is None:
            driver = kwargs.get('driver', None)
            out_dst = kwargs.get('out_dst', None)
            if driver is None:
                driver = env.RasterConfig.get("exchange.format", 'GPKG')  
            ra_driver = RasterDriver(driver)

            if len(shape) == 2:
                bands, ysize, xsize = 1, shape[0], shape[1]
            if len(shape) == 3:
                bands, ysize, xsize = shape
            else:
                raise error.TranslateError("shape must be a 2, 3 int tuple!")
            
            if dtype is None:
                dtype = 'Float32'
                
            self._dataset = ra_driver._create_(out_dst, bands, ysize, xsize, dtype)
        else:
            self._dataset = _to_dataset_shadow_(data, False)
            if self._dataset:
                if crs or geo_transform or dtype or nodata or metadata:
                    raise error.TranslateError('If data is a Dataset, crs, geo_transform, dtype, nodata and metadata can not be set!')
            else:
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
                    raise error.GMAError('NaData must be a number.')
                else:
                    vmin, vmax = dtypes.get_raster_dtype(data.dtype).v_range
                    if not (vmin <= nodata <= vmax):
                        nodata = np.clip(nodata, vmin, vmax)

                ds = open_numpy_array(data, True)

                # kwargs['transformer_options'] = ['SRC_METHOD=NO_GEOTRANSFORM']
                # ds = raster_translate(ds, tr_type = 'warp', **kwargs)
                ds = raster_translate(ds, **kwargs)
                self._dataset = ds._dataset

        if crs:
            self.set_crs(crs)
        if geo_transform:
            self.set_geo_transform(geo_transform)
        if nodata:
            self.set_nodata(nodata)
        if metadata:
            self.set_metadata(metadata)
        self._giot = GIOTemporary(self)

    def __del__(self):
        self._giot.close_opened()

    def __getitem__(self, indices):
        '''Sclice[Bands, Rows, Columns] Dataset. -> Dataset'''
        if isinstance(indices, int):
            return self._get_band_(indices + 1)

        sel_bands, win = self._get_slice_(indices)
        gdataset = raster_translate(self, band_list = sel_bands, src_win = win)

        return gdataset

    def __iter__(self):
        for i in range(len(self)):
            band = ggdal.Dataset_GetRasterBand(self._dataset, i + 1)
            yield Band(band, self._dataset)

    def __len__(self):
        return ggdal.Dataset_RasterCount_get(self._dataset)

    def __repr__(self):
        return f'<Dataset:{self.name}({id(self)})>'

    def __str__(self):  
        return f'<Dataset:{self.name}({id(self)})>'
     
    def __setitem__(self, indices, value):
        '''Update [Bands, Rows, Columns] Dataset. -> Dataset'''
        sel_bands, [x_off, y_off, c_size, r_size] = self._get_slice_(indices)

        if not isinstance(value, np.ndarray):
            value = np.array(value)
        dim = value.ndim
        if dim == 2:
            value = value[None, :, :]
        elif dim <= 1:
            value = np.full((len(sel_bands), r_size, c_size), value.flatten()[0], dtype = value.dtype)
        elif dim > 3:
            raise ValueError(f'Too many dimensions({dim}). The maximum allowed is 3.')
        
        shape = value.shape
        if shape != (len(sel_bands), r_size, c_size):
            if shape[0] > len(sel_bands) or shape[1] > r_size or shape[2] > c_size:
                raise error.GMAError('Data shape to be written is larger than the slice shape!')

            shape = value.shape
            pad_b = (0, len(sel_bands)-shape[0])
            pad_r = (0, r_size-shape[1])
            pad_c = (0, c_size-shape[2])

            if not (pad_b == pad_r == pad_c == (0, 0)):
                value = np.pad(value, (pad_b, pad_r, pad_c), mode = 'edge')

        self.write_array(value, y_off, x_off, sel_bands = sel_bands) 

    def _close_(self):
        ## 走引用计数托管释放，避免与析构重复关闭同一句柄
        self._giot.close_opened()

    def _flush_(self):
        self._dfun_(ggdal.Dataset_FlushCache)

    def _dfun_(self, func, *args, **kwargs):
        res = call_gdal_fun(func, self._dataset, *args, **kwargs)
        return res
    
    def _dfun_to_dataset_(self, func, *args, **kwargs):
        res = self._dfun_(func, *args, **kwargs)  
        res = Dataset(res) 
        return res
    
    def _dfun_to_band_(self, func, *args, **kwargs):
        res = self._dfun_(func, *args, **kwargs)  
        res = Band(res, self._dataset) 
        return res

    def _get_band_(self, bid = 1):
        band = self._dfun_to_band_(ggdal.Dataset_GetRasterBand, bid)
        return band

    def _get_sel_bands_(self, sel_bands, all_bands = None):

        if all_bands is None:
            all_bands = self.shape[0]

        if sel_bands is None:
            band_list_n = list(range(1, all_bands + 1))
        else:   
            sel_bands = tools.keep_iterable(sel_bands) 
            band_list_n = [b for b in sel_bands if (1 <= b <= all_bands)]
            if band_list_n == []:
                raise error.ParameterError(f'All values are not in the allowed '
                                           f'frequency band 1~{all_bands}!')
        return band_list_n
    
    def _get_slice_(self, indices):
        indices = tools.keep_iterable(indices)
        l = len(indices)
        if not (3 >= l >= 1):
            raise error.ParameterError(f'Slice error! ({indices})')
        
        bands, rows, columns = self.shape
        
        sel_bands = np.atleast_1d(np.arange(1, bands + 1)[indices[0]]).tolist()

        def get_s(sli, l):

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
        return self.link.lower().startswith(('/vsi', '/vsicurl', 
                                             '/vsizip', '/vsimem', 
                                             '/vsigzip', '/vsitar'))

    @property
    def _info(self):
        '''info.--> dict'''
        return get_info(self._dataset)
    
    @property
    def _jupyter_info(self):
        
        crs = self.crs
        crs_name = crs.name
            
        return [self.dtype, "%s (Bands) × %s (Rows) × %s (Columns)" % self.shape,
                crs_name, '', '']
        
    def _repr_html_(self):
        '''HTML style for Jupyter NoteBook.'''

        table = gdata.GMAHTMLTable(1, 1, 0, False) 

        base_infos = {'Coordinate Reference System':self.crs.name, 'Driver': self.driver.name, 'Bounds': self.bounds}
        table.set_base_info(base_infos)
        table.add_head(['Items', 'Values'])

        b, r, c = self.shape
        table.add_text(f'{b} Bands × {r} Rows × {c} Columns')

        table.add_row(['Data Type', self.dtype])
        table.add_row(['Nodata', self.nodata])
        table.add_row(['Resolution', self.resolution])

        table.add_row(['Geo Transform', self.geo_transform])
        table.add_row(['Compression', self.compression])
        table.add_row(['Palette', True if self[0]._get_colortable_() else False])  

        return table.to_html()
    
    def _to_data_exts_(self, row_off = 0, column_off = 0, row_size = None, column_size = None, sel_bands = None):
        bands, rows, columns = self.shape

        row_off = min([row_off, rows])
        column_off = min([column_off, columns])
        
        row_size = rows - row_off if row_size is None else row_size
        row_size = min([row_size, rows - row_off])  
            
        column_size = columns - column_off if column_size is None else column_size
        column_size = min([column_size, columns - column_off])
               
        sel_bands = self._get_sel_bands_(sel_bands, bands)

        if (len(sel_bands) <= 0) or (row_size <= 0) or (column_size <= 0):
            raise error.ParameterError('Result size is 0!')

        return column_off, row_off, column_size, row_size, sel_bands
    
    def _to_plot_data_(self):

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
        all_bands, rows, columns = self.shape
        pixel_zoom_limit = env.Carto.get('raster', {}).get('pixel.zoom_limit', 8000000)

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
                raise error.PlotError('Only support 1, 3, 4 bands!')

        if kwargs:
            plot_ds = raster_translate(self, tr_type = 'warp', **kwargs)
        else:
            plot_ds = self

        return plot_ds

    @property
    def bounds(self):
        '''Bounds.--> tuple'''
        geot = self.geo_transform
        _, r, c = self.shape
        bounds = (geot[0], geot[3] + geot[-1] * r,
                  geot[0] + geot[1] * c, geot[3])
        
        return bounds
    
    @property
    def blocks(self):
        '''Fetch the natural block size of this band. --> list(x and y dimensions of block)'''
        return {f'Band{i}':band.block for i, band in enumerate(self, 1)}
    
    @property
    def compression(self):
        '''Raster compression.--> str'''
        infos = self._info
        comp = infos.get('metadata', {}).get('IMAGE_STRUCTURE', {}).get('COMPRESSION', '')
        return comp
    
    @property
    def crs(self):
        '''Raster coordinate reference system. -> CoordinateReferenceSystem'''
        spat = self._dfun_(ggdal.Dataset_GetSpatialRef) 
        return CoordinateReferenceSystem(spat)

    @property
    def driver(self):
        '''Raster driver.--> RasterDriver'''
        dr = self._dfun_(ggdal.Dataset_GetDriver)
        if dr:
            return RasterDriver(dr)
        else:
            return RasterDriver('memory')

    @property
    def dtype(self):
        '''Raster data type.--> str'''
        band = self._get_band_(1)
        return band.dtype
  
    @property
    def gcps(self):  
        '''Raster GCPs.--> tuple'''
        def _get_gcp_(gcp):
            return (ggdal.GDAL_GCP_GCPX_get(gcp),
                    ggdal.GDAL_GCP_GCPY_get(gcp),
                    ggdal.GDAL_GCP_GCPZ_get(gcp),
                    ggdal.GDAL_GCP_GCPPixel_get(gcp),
                    ggdal.GDAL_GCP_GCPLine_get(gcp),
                    ggdal.GDAL_GCP_Info_get(gcp),
                    ggdal.GDAL_GCP_Id_get(gcp))

        gcps_res = [_get_gcp_(gcp) for gcp in self._dfun_(ggdal.Dataset_GetGCPs)]

        return gcps_res

    @property
    def geo_transform(self):
        '''Raster geo transform.--> tuple'''
        return self._dfun_(ggdal.Dataset_GetGeoTransform)
    
    def get_palette(self, bid = 1):
        '''
        Get palette of the band.
    
        **Optional
        ----------
        bid = int. Default 1.
            Number of the element calculation band. Start with 1.
        
        Returns
        ----------
        Type: matplotlib.colors.ListedColormap or None.     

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
    
    @property
    def link(self):
        '''Layer path link.--> str'''
        path = get_link(self._dataset)
        return path
    
    @property
    def metadata(self):
        '''metadata.--> dict'''
        # return self._dfun_(ggdal.MajorObject_GetMetadata_Dict)
        return self._info.get('metadata', {})
     
    @property
    def name(self):
        '''Raster Name.--> str'''
        des = self.link.replace('"', '')
        return get_name(des)

    @property
    def nodata(self):
        '''Raster nodata values.--> float'''
        if len(self) == 0:
            return self.dtype.default
        band = self._get_band_(1)

        return band.nodata
    
    def plot(self, ax = None, bands = None, **kwargs):
        '''
        Make plots of Dataset.

        **Optional
        ----------
        ax = None or matplotlib.~.AxesSubplot. Default None.
            A matplotlib subplot. If None, a default axes will be created. 

        bands = int, list or None. Default None.
            The band ID to be plotted. For multi-band data, only 1, 3 (RGB), and 4 (RGBA) bands are
            supported for selection. Duplicate bands will only keep one. Default is the first four bands.

        **kwargs:
            Other parameters passed to matplotlib.image.AxesImage.
                  
        Returns
        -------
        matplotlib.~.AxesSubplot

        '''
        from ..carto import utils
        if ax is None:
            ax = utils.init_axes()

        plot_ds = self._to_plot_ds_(bands)
        extent, plot_data = plot_ds._to_plot_data_()

        base_pars = {'interpolation': 'none', 'resample': False, 
                     'extent': extent}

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
        '''X, Y resolution.--> tuple'''
        geo_transform = self.geo_transform
        return geo_transform[1], abs(geo_transform[-1])
    
    @property
    def shape(self):
        '''Raster shape.--> tuple(band, rows, columns)'''
        b = self._dfun_(ggdal.Dataset_RasterCount_get)
        c = self._dfun_(ggdal.Dataset_RasterXSize_get)
        r = self._dfun_(ggdal.Dataset_RasterYSize_get)   
        return b, r, c
    
    def set_crs(self, crs):
        '''
        Set dataset's crs!
        
        Parameters
        ----------
        crs: str, int or None.
            The output coordinate system. Can be EPSG, WKT, Proj4, and other types of coordinate
            characters.  Default(None) no coordinate system!   

        '''
        spat = CoordinateReferenceSystem(crs)
        self._dfun_(ggdal.Dataset_SetSpatialRef, spat._crs)
              
    def set_gcps(self, gcps = [(0, 0, 0, 0, 0, '', '')], crs = None):  
        '''
        Set GCPs.

        **Optional
        ----------
        gcps = list[tuple]. Default [(0, 0, 0, 0, 0, '', '')].
            list(4 foloat + 2str) of gcps values. 
            format:
                [(x(float), y(float), z(float), pixel(float), line(float), info(str, opt), id(str, opt)), ...]
        
        crs = str, int or None. Default None.
            The gcps' coordinate system. Can be EPSG, WKT, Proj4, and other types of coordinate
            characters.  Default(None) no coordinate system!    
                
        '''

        def _create_gcp_(gcp):
            gcp = tools.keep_iterable(gcp)
            gcp[:5] = [float(g) for g in gcp[:5]]
            gcp[5:] = [str(g) for g in gcp[5:]]

            return ggdal.new_GCP(*gcp)
        gcps = [_create_gcp_(gcp) for gcp in gcps]
        if crs is None:
            crs = self.crs
        else:
            crs = CoordinateReferenceSystem(crs)

        self._dfun_(ggdal.Dataset__SetGCPs2, gcps, crs._crs)
    
    def set_geo_transform(self, geo_transform):
        '''
        Set dataset's geo transform!
           
        Parameters
        ----------
        geo_transform: tuple.
            Geo transformation of the output raster(6 float of tuple). format:
                [x min, x resolution, x rotation, y max, y rotation, y resolution]

        '''
        self._dfun_(ggdal.Dataset_SetGeoTransform, geo_transform) 

    def set_metadata(self, metadata):
        '''
        Set dataset's metadata!

        Parameters
        ----------  
        metadata: dict. 
            Metadata to be added. 

        '''
        if isinstance(metadata, dict) is False:
            metadata = {'': metadata}
        for k, v in metadata.items():
            self._dfun_(ggdal.MajorObject_SetMetadata, v, k)

    def set_nodata(self, nodata, bids = None):
        '''
        Set dataset's nodata value of band!
        
        Parameters
        ----------  
        nodata: float. 
            Invalid value for output raster.

        **Optional
        ----------
        bids = int, lint of int or None. Default None.
            Number of the element calculation band. Start with 1. None for all bands.

        '''
        bids = self._get_sel_bands_(None)
        nodatas = tools.resize_items(nodata, len(bids))

        for nodata, bid in zip(nodatas, bids):
            iband = self[bid - 1]
            iband.set_nodata(nodata)  

    def set_palette(self, palette):
        '''
        Set dataset's palette of band!
        
        Parameters
        ---------- 
        palette: dict, matplotlib.~.cmap or a list of them.
            Palette(color table) of raster bands.

            For example:
                1.dict({value: (R,G,B,A)}): 
                    palette = {10:(200,50,100,255), 20:(200,50,100,255)}. 

                2.camp: 
                    import matplotlib.colors as cor
                    palette = cor.ListedColormap(['r', 'g', 'b'], N = 256)
    
        ''' 
        # **Optional
        # ----------
        # bids = int, lint of int or None. Default None.
        #     Number of the element calculation band. Start with 1. None for all bands.
        
        bids = self._get_sel_bands_(None)
        palettes = tools.resize_items(palette, len(bids))

        for palette, bid in zip(palettes, bids):
            iband = self[bid - 1]
            if not isinstance(palette, dict):
                vid = range(palette.N)
                palette = dict(zip(vid, (palette(vid) * 255).astype(int).tolist()))

            iband.set_colortable(palette) 

    def set_statistics(self, statistics, bids = None):
        '''
        Set dataset's statistics of band!

        Parameters
        ----------    
        statistics: None or list of tuple(vmin, vmax, vmean, vstddev).
            Statistics values. None for automatically compute statistics.

        **Optional
        ----------
        bids = int, lint of int or None. Default None.
            Number of the element calculation band. Start with 1. None for all bands.

        '''
        bids = self._get_sel_bands_(bids)
        statistics = tools.resize_items(statistics, len(bids))

        for stats, bid in zip(statistics, bids):
            iband = self[bid - 1]
            if stats is None:
                stats = iband.get_statistics(False)

            iband.set_statistics(*stats)

    @property
    def stats(self):
        '''Get stats of all bands. --> dict'''
        return {f'Band{i+1}': band.get_statistics() for i, band in enumerate(self)}

    def to_numpy(self, row_off = 0, column_off = 0, row_size = None, column_size = None, sel_bands = None, mask_nodata = False):
        '''
        Reads the raster dataset as a 3-ndim Numpy array.
        
        **Optional
        ----------
        row_off = int. Default 0.
            The starting row of the data to be read.
        
        column_off = int. Default 0.
            The starting column of the data to be read.
        
        row_size = int. Default None.
            The number of rows to read from the start row (the row width of the data window). The default (None) is all rows from the start row.
        
        column_size = int. Default None.
            The number of columns to read from the start column (the column width of the data window). Default (None) All columns from the start column.
        
        sel_bands = int or list. Default None.
            The band number or list of band numbers to be read. Default (None) All bands (numbering starts from 1).

        mask_nodata = bool. Default False.
            Whether to mask array with nodata value.
   
        Returns
        ----------
        Type: array.
        
        '''
        column_off, row_off, column_size, row_size, sel_bands = self._to_data_exts_(row_off, column_off, row_size, column_size, sel_bands)
              
        dtype = self.dtype              
        np_dt, buf_type = dtype.to_np_dtype(), dtype.code
        buf_array = np.empty((len(sel_bands), row_size, column_size), dtype = np_dt)
        
        dataset_io_numpy(self._dataset, 0, column_off, row_off, column_size, 
                         row_size, buf_array, buf_type, 0, 1, band_list = sel_bands)
        
        if mask_nodata:
            buf_array = mask_array_nodata(buf_array, self.nodata)

        return buf_array
    
    def to_bytearray(self, row_off = 0, column_off = 0, row_size = None, column_size = None, sel_bands = None):
        '''
        Reads the raster dataset as a bytearray.
        
        **Optional
        ----------
        row_off = int. Default 0.
            The starting row of the data to be read.
        
        column_off = int. Default 0.
            The starting column of the data to be read.
        
        row_size = int. Default None.
            The number of rows to read from the start row (the row width of the data window). The default (None) is all rows from the start row.
        
        column_size = int. Default None.
            The number of columns to read from the start column (the column width of the data window). Default (None) All columns from the start column.
        
        sel_bands = int or list. Default None.
            The band number or list of band numbers to be read. Default (None) All bands (numbering starts from 1).

        Returns
        ----------
        Type: bytearray.
        
        '''             
        column_off, row_off, column_size, row_size, sel_bands = self._to_data_exts_(row_off, column_off, row_size, column_size, sel_bands)
           
        buf_type = self.dtype.code

        return self._dfun_(ggdal.Dataset_ReadRaster1, column_off, row_off, column_size, row_size,
                           column_size, row_size, buf_type, sel_bands)
    
    def to_file(self, out_dst, driver = 'GTiff', **kwargs):
        '''
        Save Dataset as a raster file.

        Parameters
        ----------
        out_dst: str.
            The output raster file path.
            
        **Optional
        ----------
        driver = str. Default 'GTiff'.
            Output file driver. For other drivers, see gft.RasterSummary().CreatableFormats.    
            
        **kwargs:
            Other parameters passed to _algos.geo.dataset.raster_translate.

        '''
        raster_translate(self, out_dst, driver, optional = {'return_result': False}, 
                         **kwargs)  

    def write_array(self, ar, row_off = 0, column_off = 0, sel_bands = None):
        '''
        Write array to dataset.
        
        Parameters
        ----------
        ar: np.ndarray.
            The NumPy array that needs to be set.

        **Optional
        ----------
        row_off = int. Default 0.
            The starting row of the data to be read.
        
        column_off = int. Default 0.
            The starting column of the data to be read.
        
        sel_bands = int or list. Default None.
            The band number or list of band numbers to be read. Default (None) All bands (numbering starts from 1).

        '''

        sel_bands = self._get_sel_bands_(sel_bands)

        ar = to_ds_array(ar)

        dtype = self.dtype              
        np_dt, buf_type = dtype.to_np_dtype(), dtype.code

        if np_dt != ar.dtype:
            ar = ar.astype(np_dt)
        
        y_size, x_size = ar.shape[1:]

        self._dfun_(dataset_io_numpy, 1, column_off, row_off, x_size, y_size,
                    ar, buf_type, 0, 1, band_list = sel_bands)#, **kwargs)
        
        self._flush_()
       
class VirtualRasterDataset(Dataset):
    '''
    Virtual raster Dataset object for raster data.
    '''
    def __init__(self, gma_dses, **kwargs):
        '''
        Create a VRT Dataset object!

        Parameters
        ----------
        gma_dses: str or list[str/Dataset].
            Datasets or raster file paths.

        **Optional
        ----------
        **kwargs:
            Other parameters passed to _algos.geo.dataset.raster_translate.
        
        '''
        kwargs['separate'] = True
        kwargs['driver'] = 'VRT'
        gdataset = raster_translate(gma_dses, tr_type = 'vrt', **kwargs)
        
        super().__init__(gdataset)  

###############################################################################################
def _to_band_shadow_(data, exact = False):

    this = getattr(data, '_band', None)

    if this:
        data = this
    if 'GDALRasterBandShadow *' in data.__repr__():
        return data
    else:
        this = getattr(data, 'this', None)
        if this:
            if 'GDALRasterBandShadow *' in this.__repr__():
                return this
    if exact:
        raise error.GMAError(f'"{data}" is not a band!')
    
def to_band_array(ar):
    if not isinstance(ar, np.ndarray):
        ar = np.array(ar)

    ndim = ar.ndim
    if ndim not in (0, 1, 2):
        raise error.GeomError(f'Calculation result must be 0, 1, 2 dimensional! Current result is {ndim}.')
    elif ndim == 0:
        ar = np.atleast_2d(ar)
    elif ndim == 1:
        ar = ar[None, :]

    return ar

class Band:
    '''A gma Band object.'''

    def __init__(self, data, dataset = None):
        '''
        Create a Dataset object!

        Parameters
        ----------
        data: Band or GDALRasterBandShadow.
            A gma Band object.

        '''
        self._band = _to_band_shadow_(data, False)
        if self._band is None:
            self._dataset = ggdal.Band_GetDataset(self._band)
        else:
            self._dataset = dataset

        self._giot = GIOTemporary(self)

    def __del__(self):
        self._giot.close_opened()

    def __repr__(self):
        return f'<Band:{self.shape}>'  
    
    def __str__(self):  
        return f'<Band:{self.shape}>'
    
    def _bfun_(self, func, *args, **kwargs):

        res = call_gdal_fun(func, self._band, *args, **kwargs)
        return res
    
    def _bfun_to_band_(self, func, *args, **kwargs):

        res = self._bfun_(func, *args, **kwargs)  
        res = Band(res, self._dataset) 
        return res
    
    def _get_colortable_(self):
        return self._bfun_(ggdal.Band_GetColorTable) 
    
    def _repr_html_(self):
        
        dl = gdata.GMAHTMLDetails()

        base_info = {'Band ID': self.bid, 'DataType': self.dtype, 'Nodata': self.nodata}
        dl.set_base_info(base_info)

        data = {'Metadata': self.metadata}
        dl.add_details(data)

        dl.add_text('%s Rows × %s Columns' % self.shape)

        return dl.to_html()

    @property
    def bid(self):
        '''Band ID. -> int'''
        return self._bfun_(ggdal.Band_GetBand)
    
    @property
    def block(self):
        '''Fetch the natural block size. --> list(x and y dimensions of block)'''
        return self._bfun_(ggdal.Band_GetBlockSize)
    
    @property
    def crs(self):
        '''Band coordinate reference system. -> CoordinateReferenceSystem'''
        bds = Dataset(self._dataset)
        return bds.crs

    @property
    def dtype(self):
        '''Band data type.--> GMADataType'''
        code = self._bfun_(ggdal.Band_DataType_get)
        return dtypes.get_raster_dtype(code)
    
    def get_colortable(self):
        '''
        Get color table of the band.
    
        Returns
        ----------
        Type: dict({value:(r, g, b, /a)}).     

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
        Get mask band of the band.
    
        Returns
        ----------
        Type: Band.     

        '''

        mask_band = self._bfun_to_band_(ggdal.Band_GetMaskBand)
        if mask_band._dataset is None:
            mask_band._dataset = self._dataset
        return mask_band
    
    def get_statistics(self, approx_ok = True):
        '''
        Get statistics of the band.

        **Optional
        ----------
        approx_ok = bool. Default True.
            Whether to compute precisely.
    
        Returns
        ----------
        Type: dict({'min': vmin, 'max': vmax, 'mean': vmean, 'std': vstd}).     

        '''
        stats = self._bfun_(ggdal.Band_ComputeStatistics, approx_ok) 
        if stats is None:
            stats = [0, 0, 0, 0]
        return dict(zip(['min', 'max', 'mean', 'std'], stats))
    
    @property
    def is_mask(self):
        '''Whether it is a mask. -> bool'''
        return self._bfun_(ggdal.Band_IsMaskBand)

    @property
    def link(self):
        '''Layer path link.--> str'''
        path = get_link(self._dataset)
        return path
    
    @property    
    def metadata(self):
        '''Band metadata.--> dict'''
        return self._bfun_(ggdal.MajorObject_GetMetadata_Dict)
    
    @property    
    def nodata(self):
        '''Band nodata.--> float'''
        return self._bfun_(ggdal.Band_GetNoDataValue)
    
    def set_colortable(self, ct, *args):
        '''
        Set color table of the band.
    
        Parameters
        ----------
        ct: dict.
            Colortable like {value:(r, g, b, /a)}.    

        '''
        cor_tb = ColorTable()
        
        new_ct = self.get_colortable()
        new_ct.update(ct)
        for k, v in new_ct.items():
            cor_tb.set_color_entry(k, tuple(v))

        self._bfun_(ggdal.Band_SetColorTable, cor_tb._ct, *args)
        self._bfun_(ggdal.Band_SetRasterColorInterpretation, 2)

    def set_nodata(self, nodata):  
        '''
        Set nodata of the band.
    
        Parameters
        ----------
        nodata: float.
            Nodata value.    

        ''' 
        if nodata is None:
            self._bfun_(ggdal.Band_DeleteNoDataValue)
        else:
            self._bfun_(ggdal.Band_SetNoDataValue, nodata)    
        
    def set_statistics(self, vmin, vmax, vmean, vstddev):  
        '''
        Set statistics of the band.
    
        Parameters
        ----------
        vmin: float.
            Min value.  

        vmax: float.
            Max value.    

        vmean: float.
            Mean value.    

        vstddev: float.
            Std value.    

        '''
        self._bfun_(ggdal.Band_SetStatistics, vmin, vmax, vmean, vstddev)

    @property    
    def shape(self):
        '''Shape of band. -> tuple'''
        columns = self._bfun_(ggdal.Band_XSize_get)
        rows = self._bfun_(ggdal.Band_YSize_get)
        return (rows, columns)

    def to_layer(self, field = 'Value', gtype = 'Polygon', **kwargs):
        '''
        Translate Dataset to Layer!
        
        **Optional
        ----------
        field = str. Default 'Value'.
            The name of the output vector field.
            
        gtype = str. Default 'Polygon'.
            Geometry type! Can be 'Point', 'MultiPoint', 'Line', 'MultiLine', 
            'MultiPolygon' or 'Polygon'. The default (None) is the automatic geometry type.
            
        **kwargs:
            Other parameters passed to _algos.dataio.create.create_layer.
        
        Returns
        ----------
        Type: Layer.          

        '''
        if self.is_mask:
            mask_band = self
        else:
            mask_band = self.get_mask_band()

        from .layer import Layer
        from .base import polygonize
        glayer = Layer(crs = self.crs, gtype = gtype, ftypes = [[field, self.dtype]],
                       **kwargs)

        polygonize(self._band, mask_band._band, glayer._layer, 0)
        
        return glayer
    
    def to_numpy(self, row_off = 0, column_off = 0, row_size = None, column_size = None, 
                 mask_nodata = False):
        '''
        Reads the band as a 2-ndim Numpy array.
        
        **Optional
        ----------
        row_off = int. Default 0.
            The starting row of the data to be read.
        
        column_off = int. Default 0.
            The starting column of the data to be read.
        
        row_size = int. Default None.
            The number of rows to read from the start row (the row width of the data window). The default (None) is all rows from the start row.
        
        column_size = int. Default None.
            The number of columns to read from the start column (the column width of the data window). Default (None) All columns from the start column.

        mask_nodata = bool. Default False.
            Whether to mask array with nodata value.
   
        Returns
        ----------
        Type: array.
        
        '''

        rows, columns = self.shape

        row_off = min([row_off, rows])
        column_off = min([column_off, columns])
        
        row_size = rows - row_off if row_size is None else row_size
        row_size = min([row_size, rows - row_off])  
            
        column_size = columns - column_off if column_size is None else column_size
        column_size = min([column_size, columns - column_off])

        if  (row_size <= 0) or (column_size <= 0):
            raise error.ParameterError('NumPy array size is 0!')

        dtype = self.dtype

        np_dt = dtype.to_np_dtype()
        buf_array = np.empty((row_size, column_size), dtype = np_dt)

        buf_type = dtype.code
        band_io_numpy(self._band, 0, column_off, row_off, column_size, row_size, buf_array, 
                      buf_type, 0)
        
        if mask_nodata:
            buf_array = mask_array_nodata(buf_array, self.nodata)

        return buf_array
    
    def write_array(self, ar, row_off = 0, column_off = 0):
        '''
        Write array to band.
        
        Parameters
        ----------
        ar: np.ndarray.
            The NumPy array that needs to be set.

        **Optional
        ----------
        row_off = int. Default 0.
            The starting row of the data to be read.
        
        column_off = int. Default 0.
            The starting column of the data to be read.

        '''
        ar = to_band_array(ar)

        dtype = self.dtype
        npdt = dtype.to_np_dtype()
        if npdt != ar.dtype:
            ar = ar.astype(npdt)
 
        y_size, x_size = ar.shape[1:]
        band_io_numpy(self._band, 1, column_off, row_off, x_size, y_size, ar[0],  
                      dtype.code, 0)

class ColorTable:
    """Base Color Table."""

    def __init__(self, data = None):
        if data is None:
            self._ct = ggdal.new_ColorTable()
        else:
            self._ct = data

    @property
    def color_count(self, *args):
        return ggdal.ColorTable_GetCount(self._ct, *args)

    def get_color_entry(self, *args):
        return ggdal.ColorTable_GetColorEntry(self._ct, *args)

    def set_color_entry(self, *args):
        ggdal.ColorTable_SetColorEntry(self._ct, *args)

    def create_color_ramp(self, *args):
        ggdal.ColorTable_CreateColorRamp(self._ct, *args)


