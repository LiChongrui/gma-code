# -*- coding: utf-8 -*-
from ..core import dtype

from .base import (BaseDataSet, dataset_io_numpy, open_numpy_array, read_json_from_text, 
                   error, np, env, tools, gformat, gdata, build_overviews, contour_generate)
from .utils import _mem_temp_path, get_xy_resolution
from .spatref import SpatialReference, CoordinateTransformation
from .warp import GeoTranslate

def GMARasterTranslate(inputs, output = None, format = None, optional = {},
                       tr_type = 'translate', **kwargs):
    
    if 'callback' not in kwargs:
        kwargs['callback'] = env.CallBack

    for k, v in kwargs.items():
        if 'srs' in k:
            spat = SpatialReference(v)
            kwargs[k] = spat.Export()

    in_bds = []
    def get_inputs(in_src):
        if tools.is_iterable(in_src):
            for in_s in in_src:
                get_inputs(in_s)        
        elif isinstance(in_src, DataSet):
            in_bds.append(in_src._dataset)
        else:
            in_bds.append(in_src)
    get_inputs(inputs)
                
    linput = len(in_bds)

    if tr_type not in ['warp', 'vrt']:
        if linput > 1:
            raise error.TranslateError('Only "warp" and "vrt" support multiple ({linput}) inputs.')
        in_bds = in_bds[0]

    if tr_type == 'vrt':
        out_bds = _mem_temp_path('.vrt') if output is None else output
    else:
        if format is None:
            format = env.GeoConfig.get('RaFormat', 'GTiff')
            
        ra_format = gformat.GetRasterFormat(format)
        kwargs['format'] = ra_format.Name

        if 'creation_options' not in kwargs:
            kwargs['creation_options'] = ra_format.RCOptions
        out_bds = _mem_temp_path(ra_format.Extension) if output is None else output

    return_result = optional.pop('return_result', True)

    gtr = GeoTranslate(f'raster_{tr_type}', **kwargs)
    new_bds = gtr.tran(in_bds, out_bds, **optional)

    if not return_result:
        return
  
    return DataSet(new_bds)

class RasterAlgebraic:

    def AlgebraicCalculus(self, AggFun, Block = (None, 256, 256), SelBands = None, 
                          Overlap = (0, 0, 0), OutNoData = None, **kwargs):
        
        '''
        Perform algebraic operations on DataSet.
        
        AggFun: def.
            Calculate functions. For Example:
                
            def calFun(in_ar):
                return in_ar[0] * 2.1
                
            AggFun = calFun
            
            in_ar: Input NumPy arrays with block`s shape.
            
        **Optional
        ----------
        Block = tuple. Default (None, 256, 256).
            Block sizes for bands, rows, and columns. Use None to represent all.
           
        SelBands = list or None. Default None.
           Extract band numbers. Selecting a subset of bands can reduce memory usage. 
           The default (None) is all bands.

        Overlap = tuple. Default (0, 0, 0).
            Overlap amount with previous extraction range for each block.
           
        OutNoData = float. Default None.
            Output nodata value. The default is not specified (None).
            
        **kwargs:
            Other parameters passed to _algos.dataio.utils.create_raster.

        Returns
        ----------
        Type: DataSet.        
        '''

        # vds = VRTDataSet() 
        # vds.add_VRTDerivedRasterBand(AggFun, [self, SelBands], dataType = DataType)
        # NewDataSet = vds.open_vrt(**kwargs)

        in_nodata = self.NoData
        
        ### 标准化计算函数
        def ajd_agg_fun(ar, re_mask = True):
            if in_nodata is not None:    
                if np.isfinite(in_nodata):
                    ar = np.ma.masked_values(ar, in_nodata)
                else:
                    ar = np.ma.masked_invalid(ar)

            res = AggFun(ar)
            if not isinstance(res, np.ndarray):
                res = np.array(res)

            if re_mask:
                if not np.ma.is_masked(res):
                    if res.shape == ar.shape and in_nodata is not None: 
                        res[ar.mask] = nodata

            ndim = res.ndim
            if ndim not in (0, 1, 2, 3):
                raise error.GeomError(f'Calculation result must be 0, 2, or 3 dimensional! Current result is {ndim}.')
            elif ndim in (0, 1):
                res = np.atleast_3d(res)
            elif ndim == 2:
                res = res[None, :, :]

            return res
    
        ### 初始化参数
        if SelBands is None:
            sel_band = range(1, self.Bands + 1)
        else:
            sel_band = [b for b in tools.keep_iterable(SelBands) if (0 < b <= self.Bands)]

        if OutNoData is not None:
            if not isinstance(OutNoData, (float, int, complex)):
                raise error.GMAError('NaData must be a number.')
            
        nodata = in_nodata if OutNoData is None else OutNoData
        
        ### 切块配置
        block_b, block_r, block_c = tools.resize_items(Block, 3)
        block_b = len(sel_band) if block_b is None else int(block_b)
        block_r = self.Rows if block_r is None else int(block_r)
        block_c = self.Columns if block_c is None else int(block_c)

        overlap_b, overlap_r, overlap_c = (0, 0, 0)# tools.resize_items(Overlap, 3)
        ### 生成分组表
        def get_group(l, block, overlap, all_sels):
            sl_g = []
            for s in range(0, l, block):
                if s == 0:
                    st, en = s, s + block
                else:
                    st, en = s - overlap, s - overlap + block_b
                sl_g.append(all_sels[st:en])
            return sl_g
        sl_b = get_group(len(sel_band), block_b, overlap_b, sel_band)
        sl_r = [st if st == 0 else st + overlap_r for st in range(0, self.Rows, block_r)]
        sl_c = [st if st == 0 else st + overlap_c for st in range(0, self.Columns, block_c)]

        ## 模版，用来推测生成结果的大小
        sl_b0, sl_r0, sl_c0 = sl_b[0], sl_r[0], sl_c[0]
        ar = self.ToArray(sl_r0, sl_c0, block_r, block_c, BandList = sl_b0)

        res0 = ajd_agg_fun(ar, re_mask = False)

        #### 1.判断 nodata 值是否超范围，并重新生成掩膜数组
        def init_nodata(nodata, res):
            if nodata is not None and not np.ma.is_masked(res):
                np_dt = res.dtype
                if np_dt.kind in ['f', 'c']:
                    if not np.isfinite(nodata):
                        if np.isnan(nodata):
                            mask = np.isnan(ar)
                        else:
                            mask = np.isinf(ar)
                        res[mask] = nodata
                        return nodata, res    
                def_v = abs(dtype.get_default_nodata_value(res.dtype))
                if (-def_v <= nodata < def_v):
                    res[ar == nodata] = nodata
                    return nodata, res
                else:
                    res[ar == nodata] = def_v
                    return def_v, res
            else:
                return nodata, res
             
        nodata, res0 = init_nodata(nodata, res0)

        #### 2.创建输出文件，并写入模版数据
        b, r, c = ar.shape
        b0, r0, c0 = res0.shape

        ##### 2.1 模板仿射变换
        if r == r0 and c == c0:
            new_geot = self.GeoTransform
        else:
            new_geot = list(self.GeoTransform)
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
            res_r, res_r_size = sl_r, self.Rows
        else:
            res_r = [i * r0 for i in range(len(sl_r))]
            res_r_size = int((r0 / r) * self.Rows)

        if c == c0:
            res_c, res_c_size = sl_c, self.Columns
        else:
            res_c = [i * c0 for i in range(len(sl_c))]
            res_c_size = int((c0 / c) * self.Columns)

        ##### 2.3 创建一个输出文件
        from .utils import create_raster
        kwargs['dtype'] = dtype.get_raster_dtype_name(res0.dtype.name)
        bds = create_raster((res_band_size, res_r_size, res_c_size), **kwargs)
        bds.write_array(res0, res_c[0], res_r[0], band_list = res_b[0])

        # 迭代循环
        import itertools
        for b, r, c in itertools.product(range(len(sl_b)), range(len(sl_r)), range(len(sl_c))):
            if b == r == c == 0:
                continue
            in_band_list, res_band_list = sl_b[b], res_b[b]
            ir, rr = sl_r[r], res_r[r]
            ic, rc = sl_c[c], res_c[c]
            ar = self.ToArray(ir, ic, block_r, block_c, BandList = in_band_list)
            res = ajd_agg_fun(ar)
            bds.write_array(res, rc, rr, band_list = res_band_list)
    
        gdataset = self.__class__(bds)
        gdataset.Set(NoData = nodata, Projection = self.Projection, GeoTransform = new_geot)
            
        return gdataset
    
    def Clip(self, MLayer, **kwargs):
        '''
        Clip off areas that are not covered by the method layer.
        
        Parameters
        ----------
        MLayer: Layer.
            A GMA Layer!
            
        **kwargs:
            Other parameters passed to _algos.dataio.rads.GMARasterTranslate.
               
        Returns
        ----------
        Type: DataSet.  

        '''
        from .veds import Layer, Feature
        if isinstance(MLayer, Layer):
            kwargs['cutline'] = MLayer._dataset_link
            kwargs['cutline_layer'] = MLayer.Name
        elif isinstance(MLayer, Feature):
            if MLayer.Projection != self.Projection:
                MLayer = MLayer.Reproject(self.Projection)
            kwargs['cutline'] = MLayer.ExportGeom()
        elif isinstance(MLayer, str):
            kwargs['cutline'] = MLayer
        else:
            from .base import creat_base_geometry
            mgeom = creat_base_geometry(MLayer)
            kwargs['cutline'] = mgeom.export()
            # raise error.GeomError(f'{MLayer} is not a GMA Layer!')
        
        src_nodata = self.NoData
        if 'src_nodata' not in kwargs:
            kwargs['src_nodata'] = src_nodata
        
        if 'dst_nodata' not in kwargs:
            if src_nodata is None:
                kwargs['dst_nodata'] = dtype.get_default_nodata_value(self.DataType)
            else:
                kwargs['dst_nodata'] = src_nodata

        if 'crop_to_cutline' not in kwargs:
            kwargs['crop_to_cutline'] = True

        gdataset = GMARasterTranslate(self, tr_type = 'warp', **kwargs)
        
        return gdataset
    
    def GenLonLat(self):
        '''
        Generate latitude and longitude raster. 
        
        *Band 1 is longitude, Band 2 is latitude.
        
        Returns
        ----------
        Type: DataSet. 
        '''

        geot = self.GeoTransform
        rows, columns = self.Rows, self.Columns

        res_ar = np.zeros((2, rows, columns), dtype = np.float32)
        res_ar[0] = np.atleast_2d(np.arange(columns) * geot[1] + geot[0]).repeat(rows, axis = 0)
        res_ar[1] = np.atleast_2d(np.arange(rows) * geot[5] + geot[3]).T.repeat(columns, axis = 1)
        
        if self.SpatRef.Type == 'Geographic':
            pass
        else: # 进行坐标转换
            res_ar = res_ar.reshape(2, (rows * columns)).T
            tran = CoordinateTransformation(self.SpatRef, 'WGS84')
            res_ar = np.array(tran.TransformPoints(res_ar))[:, :2]
            res_ar = res_ar.T.reshape(2, rows, columns)
    
        bds = open_numpy_array(res_ar, True) 
        
        bds.set_spat_ref(self.SpatRef._spat_ref)
        bds.set_geo_transform(geot)
        
        gdataset = DataSet(bds)

        return gdataset
    
    def GenMaskLayer(self, IgnoreNoData = True, Band = 1, **kwargs):
        '''
        Generate raster mask layer. 
        
        **Optional
        ----------
        IgnoreNoData = bool. Default True.
            Whether to ignore NoData values.
            
        Band = int. Default 1.
            Number of the element calculation band. Start with 1.
            
        **kwargs:
            Other parameters passed to ToLayer.
            
        Returns
        ----------
        Type: Layer. 
        
        '''
        if IgnoreNoData or self.NoData is None:
            ext_ft = self._extent_()  
            glayer = ext_ft.ToLayer(**kwargs)
        else:   
            ar = self.ToArray(BandList = Band) 
            if np.isfinite(self.NoData):
                ar = np.where(ar == self.NoData, 0, 1)
            else:
                ar = np.where(np.isfinite(ar), 1, 0)
            ar = ar.astype(np.int8)
        
            bds = open_numpy_array(ar, True) 
            bds.set_spat_ref(self.SpatRef._spat_ref)
            bds.set_geo_transform(self.GeoTransform)
            band = bds.get_band(1)
            band.set_nodata(0) 
            gdataset = DataSet(bds)
            glayer = gdataset.ToLayer(**kwargs)

        return glayer
    
    def ToOtherDataType(self, NewDataType, **kwargs):
        '''
        Convert the data type of raster.

        Parameters
        ----------
        NewDataType: str.
            A code or string tag for the output raster data type. 
            Supported data types include:

            'Unknown', 'Byte', 'UInt16', 'Int16', 'UInt32', 'Int32','Float32',
            'Float64', 'CInt16', 'CInt32', 'CFloat32', 'CFloat64', ...

            for more, see const.RaDT_*.

        **Optional
        ----------
        **kwargs:
            Other parameters passed to _algos.dataio.rads.GMARasterTranslate.

        Returns
        ----------
        Type: DataSet.  
            
        '''
        kwargs['output_dtype'] = dtype.get_raster_dtype_code(NewDataType)
        gdataset = GMARasterTranslate(self, **kwargs)
        return gdataset
    
    def Reclassify(self, Remap, ReMethod = 'Range', **kwargs):
        '''
        Reclassifies (or changes) the values in a raster.

        Parameters
        ----------
        Remap: dict.
            Remap object. Used to remap an input value or range definition to a new value. 
            The format is {mapping1: value1, mapping2: value2, ...}.
            
            Note: Items containing NAN will be rejected directly.
            
        **Optional
        ----------
        ReMethod = str. Default 'Range'.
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
            Other parameters passed to _algos.dataio.rads.GMARasterTranslate.
            
        Returns
        ----------
        Type: DataSet.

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
        
        cond_list, values, v_type = remap_range(Remap, ReMethod)

        nodata = kwargs.get('dst_nodata', None)
        if nodata is None:
            nodata = self.NoData
            if nodata is None:
                nodata = dtype.get_default_nodata_value(v_type)
            kwargs['dst_nodata'] = nodata

        s_nodata = str(nodata) if np.isfinite(nodata) else f'np.{nodata}'
        
        x_str = f'np.select([{",".join(cond_list)}], [{",".join(values)}], {s_nodata})'

        def fun(in_ar):
            res = eval(x_str)
            return res 
        gdataset = self.AlgebraicCalculus(fun, **kwargs)
        
        return gdataset

    def Reproject(self, NewProj, **kwargs):   
        '''
        Reproject to another coordinate system.
        
        Parameters
        ----------
        NewProj: str or int.
            The output coordinate system. Can be EPSG, WKT, Proj4, and other types of coordinate
            characters.
               
        **Optional
        ----------
        **kwargs:
            Other parameters passed to _algos.dataio.rads.GMARasterTranslate.

        Returns
        ----------
        Type: DataSet.
        
        '''     

        if self.Projection == '':
            kwargs['transformer_options'] = ['SRC_METHOD=NO_GEOTRANSFORM']
        kwargs['dst_srs'] = NewProj
        gdataset = GMARasterTranslate(self, tr_type = 'warp', **kwargs)   
        return gdataset
    
    def Resample(self, Resolution, Method = 'Nearest', **kwargs):       
        '''
        Change the spatial resolution of the DataSet.

        Parameters
        ----------
        Resolution: float or list.
            Resampling resolution(X, Y).
    
        **Optional
        ----------
        Method = str. Default 'Nearest'.
            Resampling method. Supported resampling methods include: 
                
            'Nearest', 'Bilinear', 'Cubic', 'CubicSpline', 'Lanczos',
            'Average', 'RMS', 'Mode'.    
            
        **kwargs:
            Other parameters passed to _algos.dataio.rads.GMARasterTranslate.
    
        Returns
        ----------
        Type: DataSet.        

        '''
        kwargs['xy_res'] = get_xy_resolution(Resolution)
        kwargs['resample_alg'] = dtype.get_resample_method_name(Method)

        gdataset = GMARasterTranslate(self, **kwargs)
        
        return gdataset 
    
    def Isopleth(self, Interval = 50, Base = 0, Band = 1, **kwargs):
        '''
        Generate a smooth curve formed by connecting points with equal quantity index values.

        **Optional
        ----------
        Interval = float. Default 50.0.
            Isopleth interval.

        Base = float. Default 0.0.
            The offset from the zero point of the start of the interval.

        Band = int. Default 0.
            The number of the band to be calculated starts from 1.

        **kwargs:
            Other parameters passed to _algos.dataio.create.create_layer.
            
        Returns
        ----------
        Type: Layer.

        '''

        bband = self._dataset.get_band(Band)
        
        from .create import create_layer
        glayer = create_layer(name = f"{self.Name}", proj = self.SpatRef, gtype = 'MultiLine', **kwargs)
        blayer = glayer._layer

        blayer.create_new_field("ID", 0)
        blayer.create_new_field("ELEV", 2)

        nodata = self.NoData
        if nodata is None:
            nodata = dtype.get_default_nodata_value(self.DataType)

        contour_generate(bband, Interval, Base, [], 1, nodata, blayer, 0, 1, 
                         callback = env.CallBack) 
        
        return glayer

class DataSet(RasterAlgebraic): 
    '''Raster data set.'''

    def __init__(self, gdataset):
        
        if isinstance(gdataset, DataSet):
            self._dataset = gdataset._dataset
        elif isinstance(gdataset, BaseDataSet):
            self._dataset = gdataset
        else:
            raise error.GMAError(f'Does not support {gdataset} to DataSet!')
        
    @property
    def Bands(self):
        '''The number of raster bands.--> int'''
        return self._dataset.bands
    
    @property
    def Boundary(self):
        '''Boundary.--> tuple'''
        
        geot = self.GeoTransform
        columns = self.Columns
        rows = self.Rows
        boundary = (geot[0], geot[3] + geot[-1] * rows,
                    geot[0] + geot[1] * columns, geot[3])
        
        return boundary
    
    def BuildOverviews(self, Resample = "Nearest", OverviewList = None, Compress = 'LZW', **kwargs):
        '''
        Build .ovr pyramids for raster dataset.

        **Optional
        ----------   
        Resample = str. Default 'Nearest'.
            The resampling method to use. Support:
                
            'Nearest', 'Bilinear', 'Cubic', 'CubicSpline', 'Lanczos',
            'Average', ...

            for more, see const.RspM_*.

        OverviewList = list or None. Default None.
            A list of overview levels (decimation factors) to build, or an empty list to clear existing overviews.
            If it is None, automatically determine the pyramid level.

        Compress = str. Default 'LZW'.
            Compressed mode. Support:

            'NONE', 'LZW', 'PACKBITS', 'JPEG', 'CCITTRLE', 'CCITTFAX3', 'CCITTFAX4', 'DEFLATE', 
            'LZMA', 'ZSTD', 'WEBP', 'LERC', 'LERC_DEFLATE', 'LERC_ZSTD', ...

            for more, see gft.Rasters.GTiff.CompressModes.
        
        '''
                         
        if OverviewList is None:
            rows = self.Rows
            columns = self.Columns
            vmin = min(rows, columns)
            vmax = max(rows, columns)
            level = int(np.log2(vmin / 128)  + (vmax // vmin) // 5)
            ov_list = [int(2 ** i) for i in range(1, level + 1)]
        else:
            ov_list = OverviewList

        kwargs['overviewlist'] = ov_list
        kwargs['resampling'] = dtype.get_resample_method_name(Resample)

        dr = gformat.GetRasterFormat('GTiff')
        cp_modes = dr.CompressModes

        compress = str(Compress).upper()
        if compress not in cp_modes:
            raise error.TranslateError(errors = Compress, all_sels = cp_modes) 
            
        dr.SetCreationOptions(COMPRESS = compress)
        kwargs['options'] = dr.RCOptions
        build_overviews(self._dataset, **kwargs)
        
    @property
    def Columns(self):
        '''Raster columns (X).--> int'''
        return self._dataset.columns
    
    def ComputeStatistics(self):
        '''
        Calculate statistics.
        
        Includes Max, Min, Mean, and Std Deviation (NoData is not counted).
    
        Returns
        ----------
        Type: DataFrame.        

        '''
        import pandas as pd

        c_name = ['Min', 'Max', 'Mean', 'Std']

        index, statistics = [], []
        for b in range(1, self.Bands + 1): 
            band = self._dataset.get_band(b)
            statistics.append(band.get_statistics(False))
            index.append(f'Band_{b}')
   
        stats = pd.DataFrame(statistics, index = index, columns = c_name)

        return stats     
    
    @property
    def DataType(self):
        '''Raster data type.--> str'''
        if self.Bands == 0:
            return 'Byte'
        band = self._dataset.get_band(1)
        return band.datatype
    
    @property
    def Driver(self):
        '''Raster format.--> str'''
        return self._dataset.driver

    @property
    def GeoTransform(self):
        '''Affine transformation.--> tuple'''
        return self._dataset.geo_transform
    
    def GetColorTable(self, Band = 1):
        '''
        Get color table of the band.
    
        **Optional
        ----------
        Band = int. Default 1.
            Number of the element calculation band. Start with 1.
        
        Returns
        ----------
        Type: dict({Value:[R, G, B, A]}).        

        '''
        if self.Bands == 0:
            return {}
        
        if isinstance(Band, np.ndarray): 
            Band = int(Band.flatten()[0])
    
        bband = self._dataset.get_band(Band) 
        color_table = bband.get_color_table()
        return color_table
    
    @property
    def Metadata(self):
        '''Metadata.--> dict'''
        return self._dataset.metadata

    @property
    def Name(self):
        '''Raster Name.--> str'''
        return self._dataset.name
    
    @property
    def NoData(self):
        '''Raster nodata values.--> float'''
        if self.Bands == 0:
            return dtype.get_default_nodata_value(self.DataType) 
        Band = self._dataset.get_band(1)

        return Band.nodata
    
    def Preview(self, **kwargs):
        '''
        Preview DataSet.
        
        **Optional
        ----------    
        **kwargs:
            Optional parameter inherited from gma.map.plot.MapFrame.AddDataSetDiscrete.
        
        Returns
        ----------
        Type: <gma.map.dataset.PlotDataSet>.         
        
        '''
        
        from ...map import plot

        mf = plot.MapFrame()#BaseMapProj = self.SpatRef)

        md = mf.AddDataSetDiscrete(self, OnlyForPreview = True, **kwargs)
 
        return md   
    
    @property
    def Projection(self):
        '''Raster coordinate system/projection.--> str'''
        return self.SpatRef.Export() 
    
    @property
    def Resolution(self):  
        '''X, Y resolution.--> tuple'''
        geot = self.GeoTransform
        return geot[1], abs(geot[-1])
    
    @property
    def Rows(self):
        '''Raster rows (Y).--> int'''
        return self._dataset.rows

    def SaveAs(self, Output, Format = 'GTiff', **kwargs):
        '''
        Save DataSet as a raster file.

        Parameters
        ----------
        Output: str.
            The output raster file path.
            
        **Optional
        ----------
        Format = str. Default 'GTiff'.
            Output file format. For other formats, see gft.RasterSummary().CreatableFormats.    
            
        **kwargs:
            Other parameters passed to _algos.dataio.rads.GMARasterTranslate.

        '''
        
        GMARasterTranslate(self, Output, format = Format, optional = {'return_result': False}, 
                           **kwargs)
    
    
    def Set(self, Projection = None, GeoTransform = None, NoData = None, ComputeStatistics = False, 
            Metadata = {}, ColorTable = {}):
        '''
        Set basic information to the dataset!
        
        **Warining: This method will modify the original data.
        
        **Optional
        ----------
        Projection = str, int or None. Default None.
            The output coordinate system. Can be EPSG, WKT, Proj4, and other types of coordinate
            characters. The default is no coordinate system!
            
        GeoTransform = tuple. Default None.
            Affine transformation of the output raster. The affine transformation is not 
            specified by default (None).        
              
        DataType = str or None. Default None.
            A code or string tag for the output raster data type. The default (None) is determined 
            according to the data type of the written array. For other types, see rasp.ChangeDataType.
        
        NoData = float. Default None.
            Invalid value for output raster. The default is not specified (None).
            
        ComputeStatistics = bool. Default True.
            Whether to calculate statistics.
            
        Metadata = dict. Default {}.
            Metadata to be added. 

        ColorTable = dict. Default None.
            Color table. The format is {value: (R,G,B,A)}. Default is not set (None).

            For example: ColorTable = {10:(200,50,100,255), 20:(200,50,100,255)}. 

            If ColorTable is set, then:

            1. If TemplateFile is not set (None), use ColorTable to update the color table
            of the input raster.

            2. If TemplateFile is set, use the TemplateFile color table as the basis, and use
            ColorTable to update the Basic color table, and then add the updated color table
            to the input raster.

        '''

        if Projection is not None:
            spat = SpatialReference(Projection)
            self._dataset.set_spat_ref(spat._spat_ref) 
            
        if GeoTransform is not None:   
            self._dataset.set_geo_transform(GeoTransform)  
        
        if isinstance(Metadata, dict):
            self._dataset.set_metadata(Metadata)
    
        for i in range(self.Bands):
            bband = self._dataset.get_band(i + 1)
            if ComputeStatistics:
                statistics = bband.get_statistics(False)
                bband.set_statistics(*statistics)
                
            if NoData is not None:
                bband.set_nodata(NoData)  

            if ColorTable:
                bband.set_color_table(ColorTable)

    def Shift(self, Distance = 1):
        '''
        Shift a distance of the dataset.
        
        **Warining: This method will modify the original data.
        
        Parameters
        ----------
        Distance = float or list. Default 1.
            X, Y shift distance. If a single value is provided, it is assumed that X = Y.
            
        Returns
        ----------
        Type: DataSet.
        '''
        
        dis_x, dis_y = tools.resize_items(Distance, 2)

        geot = list(self.GeoTransform)
        geot[0] = geot[0] + dis_x
        geot[3] = geot[3] + dis_y
        
        self._dataset.set_geo_transform(tuple(geot))

        return self      
 
    @property
    def SpatRef(self):
        '''Spatial Reference. -> SpatRef'''
        from ..spat import exspat
        return exspat.SpatRef(self._dataset.spat_ref)
    
    def ToArray(self, TopRow = 0, LeftColumn = 0, RowSize = None, ColumnSize = None, BandList = None):
        '''
        Reads the raster dataset as a 3-ndim Numpy array.
        
        **Optional
        ----------
        TopRow = int. Default 0.
            The starting row of the data to be read.
        
        LeftColumn = int. Default 0.
            The starting column of the data to be read.
        
        RowSize = int. Default None.
            The number of rows to read from the start row (the row width of the data window). The default (None) is all rows from the start row.
        
        ColumnSize = int. Default None.
            The number of columns to read from the start column (the column width of the data window). Default (None) All columns from the start column.
        
        BandList = int or list. Default None.
            The band number or list of band numbers to be read. Default (None) All bands (numbering starts from 1).
   
        Returns
        ----------
        Type: array.
        
        '''
        
        rows = self.Rows
        columns = self.Columns

        top_row = min([TopRow, rows])
        left_column = min([LeftColumn, columns])
        
        row_size = rows - top_row if RowSize is None else RowSize
        row_size = min([row_size, rows - top_row])  
            
        column_size = columns - left_column if ColumnSize is None else ColumnSize
        column_size = min([column_size, columns - left_column])
               
        if BandList is None:
            band_list_n = list(range(1, self.Bands + 1))
        else:   
            BandList = tools.keep_iterable(BandList) 
            band_list_n = [b for b in BandList if (1 <= b <= self.Bands)]
            if band_list_n == []:
                raise error.ParameterError(f'All values are not in the allowed '
                                           f'frequency band 1~{self.Bands}!')
                     
        if (len(band_list_n) <= 0) or (row_size <= 0) or (column_size <= 0):
            raise error.ParameterError('NumPy array size is 0!')
                        
        np_dt = dtype.raster_to_numpy_dtype(self.DataType)
        buf_array = np.empty((len(band_list_n), row_size, column_size), dtype = np_dt)
        buf_type = dtype.get_raster_dtype_code(self.DataType)

        dataset_io_numpy(self._dataset, 0, left_column, top_row, column_size, 
                         row_size, buf_array, buf_type, 0, band_list = band_list_n)

        return buf_array
                
    def ToLayer(self, FieldName = 'Value', TranBand = 1, GeomType = 'Polygon', **kwargs):
        '''
        Translate DataSet to Layer!
        
        **Optional
        ----------
        FieldName = str. Default 'Value'.
            The name of the output vector field.
    
        TranBand = int. Default 1.
            Number of the element calculation band. Start with 1.
            
        GeomType = str. Default 'Polygon'.
            Geometry type! Can be 'Point', 'MultiPoint', 'Line', 'MultiLine', 
            'MultiPolygon' or 'Polygon'. The default (None) is the automatic geometry type.
            
        **kwargs:
            Other parameters passed to _algos.dataio.create.create_layer.
        
        Returns
        ----------
        Type: Layer.          

        '''
        
        from .create import create_layer
        from .base import polygonize, create_base_field_defn
        
        if not (self.Bands >= TranBand >= 1):
            raise error.ParameterError(f'The maximum value of the conversion band is {self.Bands}!')
        
        field_n = str(FieldName)
        f_tc = dtype.get_field_dtype_code(self.DataType)

        gds = create_layer(proj = self.SpatRef, gtype = GeomType, **kwargs)

        tran_band = self._dataset.get_band(TranBand)
        mask_band = tran_band.get_mask_band()

        field_defn = create_base_field_defn(field_n, f_tc)
        gds._layer.set_field(field_defn)

        polygonize(tran_band, mask_band, gds._layer, 0)
        
        return gds
    
    @property
    def _dataset_link(self):
        '''DataSet path link.--> str'''
        return self._dataset.linked_path
    
    def _extent_(self):
        left, bottom, right, top = self.Boundary
        p_number = 500
        bou = np.linspace([[left, top], [left, bottom], [right, bottom], [right, top]], 
                            [[left, bottom], [right, bottom], [right, top], [left, top]], 
                            p_number, 
                            endpoint = False, axis = 1)
        
        from .create import create_feature
        ext_ft = create_feature(np.concatenate(bou), 'Polygon', self.SpatRef)
        return ext_ft
    
    def _unlink_(self):
        self._dataset.un_link()

    @property        
    def _shape(self):
        '''Shape of DataSet!''' 
        return (self.Bands, self.Rows, self.Columns)
    
    def _math_(self, mds_or_real, method = '+',  **kwargs):
        '''math exp.'''
        def cal_fun_ar(in_ar):
            return eval(f'in_ar {method} {mds_or_real}')
        
        def cal_fun_ds(in_ar): 
            res = eval(f'in_ar[:{l}] {method} in_ar[{l}:]')
            return res
        
        nodata = self.NoData
        if isinstance(mds_or_real, (int, float, np.ndarray)):
            return self.AlgebraicCalculus(cal_fun_ar)
        else:
            if not isinstance(mds_or_real, DataSet):
                raise error.ParameterError(f'Only real or DataSets can be added.')
            from .create import build_virtual_raster_ds

            l0 = self.Bands
            l1 = mds_or_real.Bands
            l = l1 if l0 > l1 else l0
            nds = build_virtual_raster_ds([self, mds_or_real])

            return nds.AlgebraicCalculus(cal_fun_ds)

    def __add__(self, mds_or_real):
        return self._math_(mds_or_real, method = '+')
    
    def __sub__(self, mds_or_real):
        return self._math_(mds_or_real, method = '-')
    
    def __mul__(self, mds_or_real):
        return self._math_(mds_or_real, method = '*')
    
    def __truediv__(self, mds_or_real):
        return self._math_(mds_or_real, method = '/')   
    
    def __floordiv__(self, mds_or_real):
        return self._math_(mds_or_real, method = '//')        

    def __mod__(self, mds_or_real):
        return self._math_(mds_or_real, method = '%')  

    def __pow__(self, mds_or_real):
        return self._math_(mds_or_real, method = '**')  
    
    def __lshift__(self, mds_or_real):
        return self._math_(mds_or_real, method = '<<')  

    def __rshift__(self, mds_or_real):
        return self._math_(mds_or_real, method = '>>')      

    def __and__(self, mds_or_real):
        return self._math_(mds_or_real, method = '&')  
    
    def __xor__(self, mds_or_real):
        return self._math_(mds_or_real, method = '^')  
    
    def __or__(self, mds_or_real):
        return self._math_(mds_or_real, method = '|')  

    def __lt__(self, mds_or_real):
        return self._math_(mds_or_real, method = '<')  
    
    def __le__(self, mds_or_real):
        return self._math_(mds_or_real, method = '<=')  

    def __eq__(self, mds_or_real):
        return self._math_(mds_or_real, method = '==')  
    
    def __ne__(self, mds_or_real):
        return self._math_(mds_or_real, method = '!=')  
    
    def __gt__(self, mds_or_real):
        return self._math_(mds_or_real, method = '>')  
    
    def __ge__(self, mds_or_real):
        return self._math_(mds_or_real, method = '>=')  
    
    def __iter__(self):
        for i in range(self.Bands):
            yield self[i]
            
    def __len__(self):
        '''Len of DataSet. -> int'''
        return self.Bands
    
    def _get_slice_(self, indices):
        indices = tools.keep_iterable(indices)
        l = len(indices)
        if not (3 >= l >= 1):
            raise error.ParameterError(f'Slice error! ({indices})')
        
        sel_bands = np.atleast_1d(np.arange(1, self.Bands + 1)[indices[0]]).tolist()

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
            y_set, height = get_s(indices[1], self.Rows)
        else:
            y_set, height = 0, self.Rows

        if l > 2:
            x_set, width = get_s(indices[2], self.Columns)
        else:
            x_set, width = 0, self.Columns

        return sel_bands, [x_set, y_set, width, height]

    def __getitem__(self, indices):
        '''Sclice[Bands, Rows, Columns] DataSet. -> DataSet'''
        sel_bands, win = self._get_slice_(indices)
        gdataset = GMARasterTranslate(self, band_list = sel_bands, src_win = win)

        return gdataset
            
    def __setitem__(self, indices, value):
        '''Update [Bands, Rows, Columns] DataSet. -> DataSet'''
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
                raise error.GMAError(f'Data shape to be written is larger than the slice shape!')

            shape = value.shape
            pad_b = (0, len(sel_bands)-shape[0])
            pad_r = (0, r_size-shape[1])
            pad_c = (0, c_size-shape[2])

            if not (pad_b == pad_r == pad_c == (0, 0)):
                value = np.pad(value, (pad_b, pad_r, pad_c), mode = 'edge')

        self._dataset.write_array(value, x_off, y_off, band_list = sel_bands) 

    def __str__(self):  
        return f'<DataSet:{self.Name}>'
    
    def __repr__(self):
        return f'<DataSet:{self.Name}>'  
      
    def _repr_html_(self):
        '''HTML style for Jupyter NoteBook.'''

        table = gdata.GMAHTMLTable(1, 1, 0, False) 

        base_infos = {'SpatRef':self.SpatRef.Name, 'Driver': self.Driver, 'Boundary': self.Boundary}
        table.set_base_info(base_infos)
        table.add_head(['Items', 'Values'])

        table.add_text(f'{self.Bands} Bands × {self.Rows} Rows × {self.Columns} Columns')

        table.add_row(['Resolution', self.Resolution])
        table.add_row(['DataType', self.DataType])
        table.add_row(['NoData', self.NoData])

        metadata = self.Metadata
        def _get_comp(met_dict):
            comp = met_dict.get('IMAGE_STRUCTURE', {}).get('COMPRESSION', '')
            return comp
        comp = _get_comp(metadata)
        if comp == '':
            band_met = metadata.get('bands', [])
            for bmd in band_met:
                comp = _get_comp(bmd)
                if comp != '':
                    break

        table.add_row(['Compression', comp])
        table.add_row(['GeoTransform', self.GeoTransform])
        table.add_row(['ColorTable', True if self.GetColorTable() else False])  

        return table.to_html()
    
    def __del__(self):
        '''del dataset.'''
        if env.WorkSpace.lower() in self._dataset_link.lower():
            self._unlink_()

        del self._dataset.this#  = None
        del self._dataset
    
    @property
    def _source_information(self):
        '''Source information.'''
        me_dict = read_json_from_text(self._dataset.info)        
        return me_dict
    
    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        del self
        
