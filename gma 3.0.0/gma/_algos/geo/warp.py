# -*- coding: utf-8 -*-
from .base import error, dtypes, env, _gdal, open_ex, call_gdal_fun

warp_to_ds = lambda *args, **kwargs:call_gdal_fun(_gdal.wrapper_GDALWarpDestDS, *args, **kwargs)
warp_to_file = lambda *args, **kwargs:call_gdal_fun(_gdal.wrapper_GDALWarpDestName, *args, **kwargs)
translate_internal = lambda *args, **kwargs:call_gdal_fun(_gdal.TranslateInternal, *args, **kwargs)
vector_translate_to_ds = lambda *args, **kwargs:call_gdal_fun(_gdal.wrapper_GDALVectorTranslateDestDS, *args, **kwargs)
vector_translate_to_file = lambda *args, **kwargs:call_gdal_fun(_gdal.wrapper_GDALVectorTranslateDestName, *args, **kwargs)
raster_vrt_internal_ds = lambda *args, **kwargs:call_gdal_fun(_gdal.BuildVRTInternalObjects, *args, **kwargs)
raster_vrt_internal_file = lambda *args, **kwargs:call_gdal_fun(_gdal.BuildVRTInternalNames, *args, **kwargs)
dem_processing_internal = lambda *args, **kwargs:call_gdal_fun(_gdal.DEMProcessingInternal, *args, **kwargs)

new_vector_translate_options = lambda *args, **kwargs:call_gdal_fun(_gdal.new_GDALVectorTranslateOptions, *args, **kwargs)
new_warp_options = lambda *args, **kwargs:call_gdal_fun(_gdal.new_GDALWarpAppOptions, *args, **kwargs)
new_translate_options = lambda *args, **kwargs:call_gdal_fun(_gdal.new_GDALTranslateOptions, *args, **kwargs)
new_build_vrt_options = lambda *args, **kwargs:call_gdal_fun(_gdal.new_GDALBuildVRTOptions, *args, **kwargs)
new_dem_processing_options = lambda *args, **kwargs:call_gdal_fun(_gdal.new_GDALDEMProcessingOptions, *args, **kwargs)


raster_warp_opts = dict(src_bands = ['-srcband', 'opt'],
                        dst_bands = ['-dstband', 'opt'],
                        driver = ['-of', 'nor'],
                        output_dtype = ['-ot', 'dtype'],
                        working_dtype = ['-wt', 'dtype'],
                        output_bounds = ['-te', 'listf'],
                        output_bounds_crs = ['-te_srs', 'nor'],
                        xy_res = ['-tr', 'listf'],
                        xy_size = ['-ts', 'listf'], # width, height
                        src_crs = ['-s_srs', 'nor'],
                        dst_crs = ['-t_srs', 'nor'],
                        coordinate_operation = ['-ct', 'nor'],
                        target_aligned_pixels = ['-tap', None],
                        src_alpha = ['-srcalpha', None],
                        dst_alpha = ['-dstalpha', None],
                        warp_options = ['-wo', 'opt'],
                        error_threshold = ['-et', 'strf'],            
                        resample_alg = ['-r', 'ralg'],
                        memory_limit = ['-wm', 'nor'],
                        creation_options = ['-co', 'opt'],
                        src_nodata = ['-srcnodata', 'nor'],
                        dst_nodata = ['-dstnodata', 'nor'],
                        multithread = ['-multi', None],
                        tps = ['-tps', None],
                        rpc = ['-rpc', None],
                        geoloc = ['-geoloc', None],
                        polynomial_order = ['-order', 'nor'],  
                        transformer_options = ['-to', 'opt'],
                        cutline = ['-cutline', 'nor'],
                        cutline_crs = ['-cutline_srs', 'nor'], 
                        cutline_layer = ['-cl', 'nor'],
                        cutline_where = ['-cwhere', 'nor'],
                        cutline_sql = ['-csql', 'nor'],
                        cutline_blend = ['-cblend', 'nor'],
                        crop_to_cutline = ['-crop_to_cutline', None],
                        copy_metadata = ['-nomd', None],
                        metadata_conflict_value = ['-cvmd', 'nor'],
                        set_color_interpretation = ['-setci', None],
                        overview_level = ['-ovr', 'ovr']
                       )

raster_translate_opts = dict(driver = ['-of', 'nor'],
                             output_dtype = ['-ot', 'dtype'],
                             mask_band = ['-mask', 'nor'],
                             band_list = ['-b', 'opt'],
                             xy_size = ['-outsize', 'listf'], 
                             creation_options = ['-co', 'opt'],
                             src_win = ['-srcwin', 'listf'],
                             strict = ['-strict', None],
                             unscale = ['-unscale', None],
                             scale_params = ['-scale', 'listf_sub'], # list_sub = [[2,3], [4,5]] ==> ['-scale', '2', '3', '-scale', '4', '5']
                             exponents = ['-exponent', 'listf_all'], # list_all = [2, 4] ==> ['-exponent', '2', '-exponent', '4']
                             output_bounds = ['-a_ullr', 'listf'],
                             output_geotransform = ['-a_gt', 'listf'],
                             metadata_options = ['-mo', 'opt'],
                             output_crs = ['-a_srs', 'nor'],
                             nogcp = ['-nogcp', None],
                             gcps = ['-gcp', 'lists'],
                             proj_win = ['-projwin', 'lists'],
                             proj_win_crs = ['-projwin_srs', 'nor'],
                             nodata = ['-a_nodata', 'nor'],
                             rgb_expand = ['-expand','nor'],
                             stats = ['-stats', None],
                             rat = ['-norat', None],
                             xmp = ['-noxmp', None],
                             resample_alg = ['-r', 'ralg'],
                             xy_res = ['-tr', 'listf'],
                             overview_level = ['-ovr', 'ovr'],
                            )
vector_translate_opts = dict(driver = ['-f', 'nor'],
                             src_crs = ['-s_srs', 'nor'],
                             dst_crs = ['-t_srs', 'nor'],
                             coordinate_operation = ['-ct', 'nor'],
                             sql_statement = ['-sql', 'nor'],
                             sql_dialect = ['-dialect', 'nor'],
                             where = ['-where', 'nor'],
                             access_mode = [None, 'oval'],
                             add_fields = ['-addfields', None],
                             force_nullable = ['-forceNullable', None],
                             empty_str_as_null = ['-emptyStrAsNull', None],
                             select_fields = ['-select', 'str_field'],
                             dataset_creation_options = ['-dsco', 'opt'],
                             layer_creation_options = ['-lco', 'opt'],
                             src_layers = [None, 'name'],
                             dst_layer = ['-nln', 'nor'],
                             transaction_size = ['-gt', 'nor'],
                             clip_src = ['-clipsrc', 'nor'],
                             clip_src_sql = ['-clipsrcsql', 'nor'],
                             clip_src_layer = ['-clipsrclayer', 'nor'],
                             clip_src_where = ['-clipsrcwhere', 'nor'],
                             clip_dst = ['-clipdst', 'nor'],
                             clip_dst_sql = ['-clipdstsql', 'nor'],
                             clip_dst_layer = ['-clipdstlayer', 'nor'],
                             clip_dst_where = ['-clipdstwhere', 'nor'],
                             simplify_tolerance = ['-simplify', 'nor'],
                             segmentize_max_dist = ['-segmentize', 'nor'],
                             make_valid = ['-makevalid', None],
                             map_field_type = ['-mapFieldType', 'str_field_dtype'],
                             explode_collections = ['-explodecollections', None],
                             preserve_fid = ['-preserve_fid', None],
                             spat_filter = ['-spat', 'listf'],
                             spat_crs = ['-spat_srs', 'nor'],
                             geometry_type = ['-nlt', 'gtype'],
                             dim = ['-dim', 'nor'],
                             z_field = ['-zfield', 'nor'],
                             resolve_domains = ['-resolveDomains', None],
                             skip_failures = ['-skip', None],
                             limit = ['-limit', 'nor']
                            )
raster_vrt_opts = dict(resolution = ['-resolution', 'nor'],
                       output_bounds = ['-te', 'listf'],
                       xy_res = ['-tr', 'listf'],
                       target_aligned_pixels = ['-tap', None],
                       separate = ['-separate', None],
                       band_list = ['-b', 'opt'],
                       add_alpha = ['-addalpha', None],
                       resample_alg = ['-r', 'ralg'],
                       output_crs = ['-a_srs', 'nor'],
                       allow_projection_difference = ['-allow_projection_difference', None],
                       src_nodata = ['-srcnodata', 'nor'],
                       vrt_nodata = ['-vrtnodata', 'nor'],
                       hidenodata = ['-hidenodata', None],
                       strict = ['-strict', None]
                      )
raster_dem_opts = dict(driver = ['-f', 'nor'],
                       creation_options = ['-co', 'opt'],
                       compute_edges = ['-compute_edges', None],
                       algos = ['-alg', 'nor'],
                       band = ['-b', 'opt'],
                       z_factor = ['-z', 'nor'], 
                       scale = ['-s', 'nor'],
                       azimuth = ['-az', 'nor'],
                       altitude = ['-alt', 'nor'],
                       combined = ['-combined', None],
                       multi_directional = ['-multidirectional', None],
                       igor = ['-igor', None],
                       slope_percent = ['-p', None],
                       trigonometric = ['-trigonometric', None],
                       zero_for_flat = ['-zero_for_flat', None],
                       color_selection = [None, 'oval'],
                       add_alpha = ['-alpha', None]
                      )

to_strf = lambda x:f'{x:.18g}'if isinstance(x, (float, int)) else str(x)

class GeoTranslate:
    def __init__(self, tr_type = 'raster_warp', callback = None, callback_data = None, **kwargs):
        self._options = []
        self._callback = callback
        self._callback_data = callback_data

        if tr_type == 'raster_warp':
            self._pars_info = raster_warp_opts 
            self._gdal_options_ = new_warp_options
            self._tr_fun_ = self._raster_warp_
            def_pars = env.RasterConfig.get('process.wrap', {}).copy()
        elif tr_type == 'raster_translate':
            self._pars_info = raster_translate_opts
            self._gdal_options_ = new_translate_options
            self._tr_fun_ = self._raster_translate_
            def_pars = env.RasterConfig.get('process.translate', {}).copy()
        elif tr_type == 'vector_translate':
            self._pars_info = vector_translate_opts
            self._gdal_options_ = new_vector_translate_options
            self._tr_fun_ = self._vecotor_translate_
            def_pars = env.VectorConfig.get('process.translate', {}).copy()
        elif tr_type == 'raster_vrt':
            self._pars_info = raster_vrt_opts
            self._gdal_options_ = new_build_vrt_options
            self._tr_fun_ = self._raster_vrt_
            def_pars = env.RasterConfig.get('process.vrt', {}).copy()
        elif tr_type == 'raster_dem':
            self._pars_info = raster_dem_opts
            self._gdal_options_ = new_dem_processing_options
            self._tr_fun_ = self._raster_dem_
            def_pars = env.RasterConfig.get('process.dem', {}).copy()
        else:
            raise error.TranslateError(f'Unknown translate type: {tr_type}')
        
        def_pars.update(kwargs)
        for name, value in def_pars.items():
            self._add_options_(name, value)

    def _add_options_(self, name, value):
        gdal_opt, otype = self._pars_info.get(name, ['error', 'error'])
        if otype == 'error': # 类型错误
            raise error.ParameterError(errors = name, all_sels = self._pars_info.keys())
        if value is None or value is False: # 值为空，为 None 则跳过
            return
        if otype is None: # 类型为 None
            self._options += [gdal_opt]
            return
        add_fun = getattr(self, f'_add_{otype}_', None)
        if add_fun is None: # 不存在的参数类型
            raise error.ParameterError(errors = name, all_sels = self._pars_info.keys())
        else:
            add_fun(gdal_opt, value)

    def _add_gtype_(self, gdal_opt, value):
        if isinstance(value, (list, tuple)):
            for v in value:
                self._options += [gdal_opt, dtypes.get_tran_geom_dtype_name(v)]
        else:
            self._options += [gdal_opt, dtypes.get_tran_geom_dtype_name(value)]
        
    def _add_name_(self, gdal_opt, value):
        if isinstance(value, (list, tuple)):
            self._options += [str(v) for v in value]
        else:
            self._options += [str(value)]
            
    def _add_str_field_dtype_(self, gdal_opt, value):
        if isinstance(value, (list, tuple)):
            self._options += [gdal_opt, ','.join([dtypes.get_field_dtype_name(v) for v in value])]
        else:
            self._options += [gdal_opt, dtypes.get_field_dtype_name(value)]
            
    def _add_str_field_(self, gdal_opt, value):
        self._options += [gdal_opt, ','.join([f'"{v}"' for v in value])]
        
    def _add_oval_(self, gdal_opt, value):
        self._options += [f'-{value}']

    def _add_ovr_(self, gdal_opt, value):
        if isinstance(value, int):
            value = 'AUTO' + str(value) if value < 0 else str(value)
        elif isinstance(value, (list, tuple)):
            value = ' '.join([str(v) for v in value])
        else:
            value = str(value)  
        self._options += [gdal_opt, value]

    def _add_ralg_(self, gdal_opt, value):
        self._options += [gdal_opt, dtypes.get_resample_method_name(value)]
        
    def _add_nor_(self, gdal_opt, value):
        self._options += [gdal_opt, str(value)]
        
    def _add_dtype_(self, gdal_opt, value):
        self._options += [gdal_opt, dtypes.get_raster_dtype_name(value)]

    def _add_listf_all_(self, gdal_opt, value):
        for v in value:
            self._options += [gdal_opt, to_strf(v)]

    def _add_listf_sub_(self, gdal_opt, value):
        for vs in value:
            self._options += [gdal_opt] + [to_strf(v) for v in vs]
      
    def _add_listf_(self, gdal_opt, value):
        self._options += [gdal_opt] + [to_strf(v) for v in value]
        
    def _add_lists_(self, gdal_opt, value):
        self._options += [gdal_opt] + [str(v) for v in value]

    def _add_opt_(self, gdal_opt, value):
        if isinstance(value, dict):
            for k, v in value.items():
                self._options += [gdal_opt, f'{k}={v}']
        elif isinstance(value, (list, tuple)):
            for opt in value:
                self._options += [gdal_opt, str(opt)] 
        else:
            self._options += [gdal_opt, str(value)]
            
    def _add_strf_(self, gdal_opt, value):
        self._options += [gdal_opt, to_strf(value)]

    def _raster_warp_(self, in_src, out_dst, **kwargs):
        
        if isinstance(in_src, str):
            src_ds = [open_ex(in_src)]
        elif isinstance(in_src, (list, tuple)):
            src_ds = [open_ex(elt) if isinstance(elt, str) else elt for elt in in_src]
        else:
            src_ds = [in_src]

        opts = self._gdal_options_(self._options) 
        warp_fun = warp_to_file if isinstance(out_dst, str) else warp_to_ds

        return warp_fun(out_dst, src_ds, opts, self._callback, self._callback_data)

    def _raster_translate_(self, in_src, out_dst, **kwargs):
        
        if isinstance(in_src, str):
            in_src = open_ex(in_src)
            
        opts = self._gdal_options_(self._options) 
        
        return translate_internal(out_dst, in_src, opts, self._callback, self._callback_data)
        
    def _vecotor_translate_(self, in_src, out_dst, **kwargs): 
        
        if isinstance(in_src, str):
            in_src = open_ex(in_src, 4)

        if self._callback:
            if '-progress' not in self._options:
                self._options += ['-progress']

        opts = self._gdal_options_(self._options) 
        tr_fun = vector_translate_to_file if isinstance(out_dst, str) else vector_translate_to_ds

        ds = tr_fun(out_dst, in_src, opts, self._callback, self._callback_data)

        return ds

    def _raster_vrt_(self, in_src, out_dst, **kwargs): 
        
        if isinstance(in_src, str):
            src_file, scr_ds = [str(in_src)], []
        elif isinstance(in_src, (list, tuple)):
            src_file, scr_ds = [], []
            for elt in in_src:
                if isinstance(elt, str):
                    src_file.append(elt)
                else:
                    scr_ds.append(elt)
                    
            if src_file and scr_ds:
                raise error.TranslateError('Mix of names and dataset objects not supported')
        else:
            src_file, scr_ds = [], [in_src]
            
        opts = self._gdal_options_(self._options) 
        if src_file:
            return raster_vrt_internal_file(out_dst, src_file, opts, self._callback, self._callback_data)
        else:
            return raster_vrt_internal_ds(out_dst, scr_ds, opts, self._callback, self._callback_data)

    def _raster_dem_(self, in_src, out_dst, processing = "hillshade", color_file_name = None, **kwargs):
        '''
        processing:
            one of "hillshade", "slope", "aspect", "color-relief", "TRI", "TPI", "Roughness"
        '''
    
        if isinstance(in_src, str):
            in_src = open_ex(in_src)

        if color_file_name is None:
            pass
        elif not isinstance(color_file_name, str):
            color_file_name = str(color_file_name)

        opts = self._gdal_options_(self._options) 
        return dem_processing_internal(out_dst, in_src, processing, color_file_name, opts, self._callback, self._callback_data)

    def tran(self, in_src, out_dst, **kwargs):

        ds = self._tr_fun_(in_src, out_dst, **kwargs)
        if ds is None:
            return out_dst
        if isinstance(out_dst, str):
            return ds
        else:
            return out_dst

