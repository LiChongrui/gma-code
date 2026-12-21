# -*- coding: utf-8 -*-

'''gma 与私有 GDAL 之间的唯一通道：函数入口、错误检查与句柄转换。'''

from . import _core as C
from ..core import env, error, warnings, np, os, json, re, dtypes

###############################################################################
# 错误状态：GDAL 的全局错误只从下面三个入口取用
get_last_error_msg = C.GetLastErrorMsg
get_last_error_code = C.GetLastErrorType
error_reset = C.ErrorReset

###############################################################################
# 码表：底层返回码到消息。消息会抛给用户，用英文
# OGR 的错误码，几何与图层共用，异常类型由调用方决定
ogr_error_info = {
    1:'Not enough data to deserialize.', # NOT_ENOUGH_DATA
    2:'Not enough memory.', # NOT_ENOUGH_MEMORY
    3:'Unsupported geometry type.', # UNSUPPORTED_GEOMETRY_TYPE
    4:'Unsupported operation.', # UNSUPPORTED_OPERATION
    5:'Corrupt data.', # CORRUPT_DATA
    6:'Unspecified failure.', # FAILURE
    7:'Unsupported spatial reference system.', # UNSUPPORTED_SRS
    8:'Invalid handle.', # INVALID_HANDLE
    9:'Non-existing feature.'} # NON_EXISTING_FEATURE

# 矢量转换的完成状态码
vector_translate_info = {
    2:'The operation completed, but there were non-critical issues.',
    3:'The operation failed to complete successfully.',
    4:'The operation failed and cannot be recovered (most severe).'}

###############################################################################
# 调用入口：一次调用只走一个入口，错误在这里统一处理

def call(fun, *args, **kwargs):
    '''调用一个 GDAL 函数，并检查全局错误状态。'''

    error_reset()
    try:
        res = fun(*args, **kwargs)
    except Exception as e:
        error_info = str(e)
        if 'in method' not in error_info:
            raise error.DriverError(error_info) from e

        er_args = error_info.split(",")[-1].split('of')[0].strip()
        message = f"An error occurred during translating({er_args} error)!"
        raise error.DriverError(message) from None

    code = get_last_error_code()
    if not code:
        return res

    er = get_last_error_msg()
    if code > 2:
        raise error.DriverError(er)

    if env.UseGDALWarnings:
        warnings.warn(er)

    return res

def call_handle(handle, fun, *args, **kwargs):
    '''在底层句柄上调用一个函数，句柄作为首个参数。'''

    res = call(fun, handle, *args, **kwargs)
    return res

def call_ogr(handle, fun, *args, **kwargs):
    '''调用一个函数，并检查它返回的 OGR 错误码。'''

    res = call_handle(handle, fun, *args, **kwargs)

    if type(res) is int:
        er = ogr_error_info.get(res, None)
        if er:
            raise error.LayerError(er)

    return res


###############################################################################
# 底层函数
# 包装调用、VSI 与目录别名，以及文件、描述、配置的薄封装

def gdal_fun_decorator(func):
    '''把一个底层函数包成带错误检查的调用。'''

    def wrapper(*args, **kwargs):
        return call(func, *args, **kwargs)

    return wrapper

dataset_io_numpy = gdal_fun_decorator(C.DatasetIONumPy)
band_io_numpy = gdal_fun_decorator(C.BandRasterIONumPy)
open_numpy_array = gdal_fun_decorator(C.OpenNumPyArray)
polygonize = gdal_fun_decorator(C.FPolygonize)
rasterize = gdal_fun_decorator(C.RasterizeLayer)
contour_generate = gdal_fun_decorator(C.ContourGenerate)
dataset_close = gdal_fun_decorator(C.Dataset_Close)

read_dir_recursive = C.ReadDirRecursive
read_dir = C.ReadDir

vsi_fwrite_l = C.VSIFWriteL
vsi_fclose_l = C.VSIFCloseL
vsi_fopen_l = C.VSIFOpenL
vsi_ftell_l = C.VSIFTellL
vsi_fseek_l = C.VSIFSeekL
vsi_fread_l = C.VSIFReadL

warp_to_ds = gdal_fun_decorator(C.wrapper_GDALWarpDestDS)
warp_to_file = gdal_fun_decorator(C.wrapper_GDALWarpDestName)
translate_internal = gdal_fun_decorator(C.TranslateInternal)
vector_translate_to_ds = gdal_fun_decorator(C.wrapper_GDALVectorTranslateDestDS)
vector_translate_to_file = gdal_fun_decorator(C.wrapper_GDALVectorTranslateDestName)
raster_vrt_internal_ds = gdal_fun_decorator(C.BuildVRTInternalObjects)
raster_vrt_internal_file = gdal_fun_decorator(C.BuildVRTInternalNames)
dem_processing_internal = gdal_fun_decorator(C.DEMProcessingInternal)

new_vector_translate_options = gdal_fun_decorator(C.new_GDALVectorTranslateOptions)
new_warp_options = gdal_fun_decorator(C.new_GDALWarpAppOptions)
new_translate_options = gdal_fun_decorator(C.new_GDALTranslateOptions)
new_build_vrt_options = gdal_fun_decorator(C.new_GDALBuildVRTOptions)
new_dem_processing_options = gdal_fun_decorator(C.new_GDALDEMProcessingOptions)

def remove_file(path):
    '''删除一个文件。'''
    C.Unlink(path)

def get_description(handle):
    '''取对象的描述。'''
    res = C.MajorObject_GetDescription(handle)
    return res

def open_dataset(in_src, flag, allowed_drivers, open_options, sibling_files):
    '''按一种打开方式打开数据集。'''
    res = C.OpenEx(in_src, flag, allowed_drivers, open_options, sibling_files)
    return res

def info_string(ds, options):
    '''取数据集的详细信息。'''
    res = C.InfoInternal(ds, C.new_GDALInfoOptions(options))
    return res

def push_quiet_error_handler():
    '''屏蔽 GDAL 的错误输出。'''
    C.PushErrorHandler('CPLQuietErrorHandler')

def set_config_option(key, value):
    '''设置一个 GDAL 配置项。'''
    C.SetConfigOption(key, value)

def get_link(handle):
    '''取句柄对应的路径，分隔符统一为正斜杠。'''

    path = get_description(handle)
    if path is None:
        path = ''
    else:
        path = os.path.normpath(path).replace('\\', '/')

    return path

def get_info(ds, show_gcps = True, show_metadata = True, show_rat = False,
             show_colortable = False, show_nodata = True, show_mask = False,
             list_mdd = False, show_file_list = True, all_metadata = False,
             ooptions = None):
    '''读数据集的信息，返回解析后的字典。'''

    ooptions = [] if ooptions is None else ooptions

    options = ['-json']
    if not show_gcps:
        options += ['-nogcp']
    if not show_metadata:
        options += ['-nomd']
    if not show_rat:
        options += ['-norat']
    if not show_colortable:
        options += ['-noct']
    if not show_nodata:
        options += ['-nonodata']
    if not show_mask:
        options += ['-nomask']
    if list_mdd:
        options += ['-listmdd']
    if not show_file_list:
        options += ['-nofl']
    if all_metadata:
        options += ['-mdd', 'all']
    options += ooptions

    info = info_string(ds, options)

    if isinstance(info, str):
        res = json.loads(info)
    else:
        res = {}

    return res

###############################################################################
# 句柄：种类登记、转换，以及转换失败时的报错
# 每种句柄只登记一次底层类型标记（dataset 与 geodatabase 同一句柄）
_HANDLE_KINDS = {
    'dataset': 'GDALDatasetShadow *',
    'geodatabase': 'GDALDatasetShadow *',
    'band': 'GDALRasterBandShadow *',
    'crs': 'OSRSpatialReferenceShadow *',
    'tran': 'OSRCoordinateTransformationShadow *',
    'feature': 'OGRFeatureShadow *',
    'ftypes': 'OGRFeatureDefnShadow *',
    'ftype': 'OGRFieldDefnShadow *',
    'geometry': 'OGRGeometryShadow *',
    'layer': 'OGRLayerShadow *',
    'driver': 'GDALDriverShadow *',
    'ct': 'GDALColorTableShadow *'}

# 转换失败时的异常类与文案。文案会抛给用户，用英文
_HANDLE_ERRORS = {
    'dataset': (error.ParameterError, '"{data}" is not a dataset!'),
    'band': (error.ParameterError, '"{data}" is not a band!'),
    'feature': (error.GeomError, '{data} is not FeatureShadow!'),
    'geometry': (error.GeomError, '{data} is not GeometryShadow!'),
    'ftypes': (error.FieldError, '"{data}" is not a field defn set!'),
    'ftype': (error.FieldError, '"{data}" is not a field type!'),
    'layer': (error.LayerError, '"{data}" is not a layer!'),
    'ct': (error.ParameterError, '"{data}" is not a color table!'),
    'tran': (error.SpatRefError, '"{data}" is not a coordinate '
        'transformation!'),
    'driver': (error.DriverError, 'Driver({data}) does not exist. '
        'Please check the name in gma.driver.DriverStatistics.')}

# 种类名不同、底层句柄与文案相同，报错时借用哪一条
_HANDLE_ERROR_OF = {'geodatabase': 'dataset'}

def _handle_error_(kind, data):
    '''为句柄转换失败构造异常，该种类没有文案时为空 -> Exception.'''

    kind = _HANDLE_ERROR_OF.get(kind, kind)
    if kind not in _HANDLE_ERRORS:
        return None

    err, message = _HANDLE_ERRORS[kind]
    return err(message.format(data = data))

def to_handle(data, kind, exact = False):
    '''取输入的底层 C 句柄，取不到时为空 -> object。'''

    mark = _HANDLE_KINDS[kind]

    # 转发层自身也可以直接当作句柄来源
    ffi = getattr(data, '_ffi', None)
    if getattr(data, '_kind_', None) == kind:
        ffi = data

    # 业务对象的句柄交给同族的转发层保管，种类一致才认
    if ffi is not None and getattr(ffi, '_kind_', None) == kind:
        this = getattr(ffi, '_h_', None)
        if this:
            data = this

    if mark in data.__repr__():
        return data

    if exact:
        er = _handle_error_(kind, data)
        if er:
            raise er


###############################################################################
# 族：各族转发层的共用基类

class FfiBase:
    '''各族转发层的基类。'''

    __slots__ = ('_h_',)
    _kind_ = ''

    def __init__(self, data, exact = False):
        '''把输入转成本族的底层句柄。'''
        self._h_ = to_handle(data, self._kind_, exact)

    def call_(self, fun, *args, **kwargs):
        '''在本族句柄上调用一个底层函数。'''
        return call_handle(self._h_, fun, *args, **kwargs)


###############################################################################
# 族：Driver

class DriverFfi(FfiBase):
    '''Driver 族的转发层。'''

    __slots__ = ()
    _kind_ = 'driver'

    def __init__(self, data, exact = True):
        '''按序号、名称或句柄解析驱动，句柄借用自 GDAL 注册表，从不释放。'''
        if isinstance(data, int):
            data = call(C.GetDriver, data)
        elif isinstance(data, str):
            data = call(C.GetDriverByName, data) or data

        super().__init__(data, exact)

    @staticmethod
    def count(): return call(C.GetDriverCount)

    def short_name(self): return call_handle(self._h_, C.Driver_ShortName_get)
    def metadata_item(self, key, domain = ''):
        return call_handle(self._h_, C.MajorObject_GetMetadataItem, key, domain)
    def create(self, path, xsize, ysize, bands, dtype, options):
        return call_handle(self._h_, C.Driver_Create, path, xsize, ysize, bands,
                           dtype, options)


###############################################################################
# 族：ColorTable

class ColorTableFfi(FfiBase):
    '''ColorTable 族的转发层。'''

    __slots__ = ()
    _kind_ = 'ct'

    def __init__(self, data = None, exact = True):
        '''空输入新建一张色表，否则按句柄解析。'''
        if data is None:
            data = call(C.new_ColorTable)

        super().__init__(data, exact)

    def color_count(self): return call_handle(self._h_, C.ColorTable_GetCount)
    def get_color_entry(self, entry):
        return call_handle(self._h_, C.ColorTable_GetColorEntry, entry)
    def set_color_entry(self, entry, centry):
        return call_handle(self._h_, C.ColorTable_SetColorEntry, entry, centry)
    def create_color_ramp(self, n_start, start, n_end, end):
        return call_handle(self._h_, C.ColorTable_CreateColorRamp, n_start, start,
                           n_end, end)


###############################################################################
# 族：FeatureDefn

class FeatureDefnFfi(FfiBase):
    '''FeatureDefn 族的转发层。'''

    __slots__ = ()
    _kind_ = 'ftypes'

    @classmethod
    def new(cls):
        '''新建一个空的字段定义集。'''
        this = call(C.new_FeatureDefn)
        return cls(this)


    def field_count(self): return call_handle(self._h_, C.FeatureDefn_GetFieldCount)
    def field_defn(self, i):
        return call_handle(self._h_, C.FeatureDefn_GetFieldDefn, i)
    def add_field(self, ftype):
        ftype = to_handle(ftype, 'ftype', True)
        return call_handle(self._h_, C.FeatureDefn_AddFieldDefn, ftype)
    def set_gtype(self, gtype):
        return call_handle(self._h_, C.FeatureDefn_SetGeomType, gtype)


###############################################################################
# 族：FieldDefn

class FieldDefnFfi(FfiBase):
    '''FieldDefn 族的转发层。'''

    __slots__ = ()
    _kind_ = 'ftype'

    def __init__(self, data = None, name = None, code = 0, exact = True):
        '''按句柄解析，句柄为空时用名称与类型码新建。'''
        this = None
        if data is not None:
            this = to_handle(data, self._kind_, exact)

        if not this:
            this = call(C.new_FieldDefn, name, code)

        super().__init__(this, exact)

    @classmethod
    def parse(cls, data, exact = False):
        '''按句柄解析，解析不到时为空。'''
        this = to_handle(data, cls._kind_, exact)
        res = cls.__new__(cls)
        res._h_ = this
        return res

    def default(self): return call_handle(self._h_, C.FieldDefn_GetDefault)
    def type_code(self): return call_handle(self._h_, C.FieldDefn_GetType)
    def type_name(self): return call_handle(self._h_, C.FieldDefn_GetTypeName)
    def name(self): return call_handle(self._h_, C.FieldDefn_GetName)
    def precision(self): return call_handle(self._h_, C.FieldDefn_GetPrecision)
    def width(self): return call_handle(self._h_, C.FieldDefn_GetWidth)
    def set_precision(self, precision):
        return call_handle(self._h_, C.FieldDefn_SetPrecision, precision)
    def set_type(self, code): return call_handle(self._h_, C.FieldDefn_SetType, code)
    def set_width(self, width):
        return call_handle(self._h_, C.FieldDefn_SetWidth, width)


###############################################################################
# 族：Feature

class FeatureFfi(FfiBase):
    '''Feature 族的转发层。'''

    __slots__ = ()
    _kind_ = 'feature'

    @classmethod
    def new(cls, ftypes):
        '''按字段定义新建一个要素。'''

        ftypes = to_handle(ftypes, 'ftypes', True)
        this = call(C.new_Feature, ftypes)

        return cls(this)

    @classmethod
    def parse(cls, data, exact = False):
        '''按句柄解析，解析不到时为空。'''

        this = to_handle(data, cls._kind_, exact)
        res = cls.__new__(cls)
        res._h_ = this

        return res

    def __init__(self, data = None, exact = True):
        '''按句柄解析。'''
        super().__init__(data, exact)

    def clone(self): return call_handle(self._h_, C.Feature_Clone)
    def fid(self): return call_handle(self._h_, C.Feature_GetFID)
    def set_fid(self, fid): return call_handle(self._h_, C.Feature_SetFID, fid)
    def defn(self): return call_handle(self._h_, C.Feature_GetDefnRef)
    def geometry(self): return call_handle(self._h_, C.Feature_GetGeometryRef)
    def set_field(self, key, value):
        return call_handle(self._h_, C.Feature_SetField, key, value)
    def field_value(self, fun, key):
        return call_handle(self._h_, fun, key)
    def set_geometry(self, geom):
        geom = to_handle(geom, 'geometry', True)
        return call_handle(self._h_, C.Feature_SetGeometry, geom)
    def set_from(self, other):
        other = to_handle(other, self._kind_, True)
        return call_handle(self._h_, C.Feature_SetFrom, other)


###############################################################################
# 族：Band

class BandFfi(FfiBase):
    '''Band 族的转发层。'''

    __slots__ = ('_ds_', '_owner_')
    _kind_ = 'band'

    def __init__(self, data = None, dataset = None, exact = True):
        '''按句柄解析波段，同时记下它所属的数据集。'''

        super().__init__(data, exact)

        this_ds = None
        if dataset is not None:
            this_ds = to_handle(dataset, 'dataset', exact)

        if this_ds is None and self._h_ is not None:
            this_ds = call_handle(self._h_, C.Band_GetDataset)

        self._ds_ = this_ds
        self._owner_ = dataset if isinstance(dataset, DatasetFfi) else None

    def flush(self):
        '''把挂起的改动落盘，并让所属数据集的读缓存失效。'''

        if self._owner_ is None:
            res = call_handle(self._ds_, C.Dataset_FlushCache)
        else:
            res = self._owner_.flush()
            self._owner_.read_cache.clear()

        return res

    def read_into(self, buf_array, column_off, row_off, column_size, row_size):
        '''把窗口内的数据读进给定数组'''

        res = band_io_numpy(
            self._h_, 0, column_off, row_off, column_size, row_size,
            buf_array, self.type_code(), 0, 1)

        return res

    @property
    def ds(self):
        '''波段所属的数据集句柄。'''

        return self._ds_

    def path(self):
        '''波段所属数据集的路径。'''

        res = get_link(self._ds_)
        return res
    def colortable(self): return call_handle(self._h_, C.Band_GetColorTable)
    def bid(self): return call_handle(self._h_, C.Band_GetBand)
    def block(self): return call_handle(self._h_, C.Band_GetBlockSize)
    def type_code(self): return call_handle(self._h_, C.Band_DataType_get)
    def mask_band(self): return call_handle(self._h_, C.Band_GetMaskBand)
    def is_mask(self): return call_handle(self._h_, C.Band_IsMaskBand)
    def metadata(self): return call_handle(self._h_, C.MajorObject_GetMetadata_Dict)
    def nodata(self): return call_handle(self._h_, C.Band_GetNoDataValue)
    def x_size(self): return call_handle(self._h_, C.Band_XSize_get)
    def y_size(self): return call_handle(self._h_, C.Band_YSize_get)
    def statistics(self, approx_ok):
        return call_handle(self._h_, C.Band_ComputeStatistics, approx_ok)
    def set_colortable(self, ct, *args):
        '''换调色板。'''

        ct = to_handle(ct, 'ct', True)
        res = call_handle(self._h_, C.Band_SetColorTable, ct, *args)

        return res
    def set_color_interpretation(self, code):
        return call_handle(self._h_, C.Band_SetRasterColorInterpretation, code)
    def delete_nodata(self): return call_handle(self._h_, C.Band_DeleteNoDataValue)
    def set_nodata(self, nodata):
        return call_handle(self._h_, C.Band_SetNoDataValue, nodata)
    def set_statistics(self, vmin, vmax, vmean, vstddev):
        return call_handle(self._h_, C.Band_SetStatistics, vmin, vmax, vmean, vstddev)


###############################################################################
# 族：Dataset

class DatasetFfi(FfiBase):
    '''Dataset 族的转发层。'''

    __slots__ = ('_read_cache_',)
    _kind_ = 'dataset'

    @property
    def read_cache(self):
        '''本数据集的读取缓存，首次使用时建。'''

        res = getattr(self, '_read_cache_', None)
        if res is None:
            res = []
            self._read_cache_ = res

        return res

    def read_into(self, buf_array, column_off, row_off, column_size, row_size,
                  band_list = None):
        '''把窗口内的数据读进给定数组'''

        res = dataset_io_numpy(
            self._h_, 0, column_off, row_off, column_size, row_size,
            buf_array, self.type_code(), 0, 1, band_list = band_list)

        return res

    def type_code(self):
        '''本数据集第一个波段的数据类型码'''

        band = self.band(1)
        res = call_handle(band, C.Band_DataType_get)

        return res

    def band(self, bid): return call_handle(self._h_, C.Dataset_GetRasterBand, bid)
    def band_count(self): return call_handle(self._h_, C.Dataset_RasterCount_get)
    def flush(self): return call_handle(self._h_, C.Dataset_FlushCache)
    def crs(self): return call_handle(self._h_, C.Dataset_GetSpatialRef)
    def driver(self): return call_handle(self._h_, C.Dataset_GetDriver)
    def gcps(self): return call_handle(self._h_, C.Dataset_GetGCPs)
    def geo_transform(self): return call_handle(self._h_, C.Dataset_GetGeoTransform)
    def x_size(self): return call_handle(self._h_, C.Dataset_RasterXSize_get)
    def y_size(self): return call_handle(self._h_, C.Dataset_RasterYSize_get)
    def set_crs(self, crs):
        crs = to_handle(crs, 'crs', True)
        return call_handle(self._h_, C.Dataset_SetSpatialRef, crs)
    def set_gcps(self, gcps, crs):
        crs = to_handle(crs, 'crs', True)
        return call_handle(self._h_, C.Dataset__SetGCPs2, gcps, crs)
    def set_geo_transform(self, geo_transform):
        return call_handle(self._h_, C.Dataset_SetGeoTransform, geo_transform)
    def set_metadata(self, metadata, domain):
        return call_handle(self._h_, C.MajorObject_SetMetadata, metadata, domain)
    def path(self):
        '''数据集的路径。'''

        res = get_link(self._h_)
        return res
    def info(self):
        '''数据集的信息，返回解析后的字典。'''

        res = get_info(self._h_)
        return res


###############################################################################
# 族：GeoDatabase

class GeoDatabaseFfi(DatasetFfi):
    '''GeoDatabase 族的转发层，兼作多图层与多数据集的容器。'''

    __slots__ = ()
    _kind_ = 'geodatabase'

    @classmethod
    def parse(cls, data, exact = False):
        '''按句柄解析，解析不到时为空。'''

        this = to_handle(data, cls._kind_, exact)
        res = cls.__new__(cls)
        res._h_ = this

        return res

    def create_layer(self, name, crs, code, options):
        '''按名称、坐标系、几何类型码与选项新建图层，返回图层句柄。'''

        crs = to_handle(crs, 'crs', True)
        res = call_handle(self._h_, C.Dataset_CreateLayer, name, crs, code, options)

        return res

    def delete_layer(self, index):
        res = call_handle(self._h_, C.Dataset_DeleteLayer, index)
        return res

    def layer_by_index(self, index):
        res = call_handle(self._h_, C.Dataset_GetLayerByIndex, index)
        return res

    def layer_by_name(self, name):
        res = call_handle(self._h_, C.Dataset_GetLayerByName, name)
        return res

    def layer_count(self):
        res = call_handle(self._h_, C.Dataset_GetLayerCount)
        return res

    def files(self):
        res = call_handle(self._h_, C.Dataset_GetFileList)
        return res


###############################################################################
# 族：Layer

# 图层级叠置运算的入口，结果写入另一个图层
_LAYER_OVERLAYS = {
    'clip': C.Layer_Clip,
    'erase': C.Layer_Erase,
    'identity': C.Layer_Identity,
    'intersection': C.Layer_Intersection,
    'sym_difference': C.Layer_SymDifference,
    'union': C.Layer_Union,
    'update': C.Layer_Update}

class LayerFfi(FfiBase):
    '''Layer 族的转发层。'''

    __slots__ = ('_gdb_',)
    _kind_ = 'layer'

    def __init__(self, data, gdb = None, exact = True):
        '''按句柄解析图层，同时记下它所属的数据集。'''

        this_gdb = None
        if gdb is not None:
            this_gdb = to_handle(gdb, 'geodatabase', exact)

        super().__init__(data, exact)
        self._gdb_ = this_gdb

    @classmethod
    def parse(cls, data, exact = False):
        '''按句柄解析，解析不到时为空。'''

        this = to_handle(data, cls._kind_, exact)
        res = cls.__new__(cls)
        res._h_ = this
        res._gdb_ = None

        return res

    @property
    def gdb(self):
        '''图层所属数据集的句柄。'''

        return self._gdb_

    def count(self):
        res = call_handle(self._h_, C.Layer_GetFeatureCount)
        return res

    def next_feature(self):
        res = call_handle(self._h_, C.Layer_GetNextFeature)
        return res

    def feature(self, fid):
        res = call_handle(self._h_, C.Layer_GetFeature, fid)
        return res

    def reset_reading(self):
        res = call_handle(self._h_, C.Layer_ResetReading)
        return res

    def sync_to_disk(self):
        res = call_handle(self._h_, C.Layer_SyncToDisk)
        return res

    def create_feature(self, feature):
        '''写入一个新要素，返回 OGR 错误码。'''

        feature = to_handle(feature, 'feature', True)
        res = call_ogr(self._h_, C.Layer_CreateFeature, feature)

        return res

    def set_feature(self, feature):
        '''改写已有要素，返回 OGR 错误码。'''

        feature = to_handle(feature, 'feature', True)
        res = call_ogr(self._h_, C.Layer_SetFeature, feature)

        return res

    def delete_feature(self, fid):
        res = call_ogr(self._h_, C.Layer_DeleteFeature, fid)
        return res

    def create_field(self, ftype):
        '''新建字段，返回 OGR 错误码。'''

        ftype = to_handle(ftype, 'ftype', True)
        res = call_ogr(self._h_, C.Layer_CreateField, ftype)

        return res

    def alter_field(self, index, ftype):
        '''改已有字段的定义，一并更新宽与精度，返回 OGR 错误码。'''

        ftype = to_handle(ftype, 'ftype', True)
        res = call_ogr(self._h_, C.Layer_AlterFieldDefn, index, ftype,
                       C.ALTER_WIDTH_PRECISION_FLAG)

        return res

    def delete_field(self, index):
        res = call_ogr(self._h_, C.Layer_DeleteField, index)
        return res

    def find_field(self, name):
        '''按名称查字段序号，查不到为 -1。'''

        res = call_handle(self._h_, C.Layer_FindFieldIndex, name, 0)
        return res

    def fid_column(self):
        res = call_handle(self._h_, C.Layer_GetFIDColumn)
        return res

    def geometry_column(self):
        res = call_handle(self._h_, C.Layer_GetGeometryColumn)
        return res

    def defn(self):
        res = call_handle(self._h_, C.Layer_GetLayerDefn)
        return res

    def geom_type(self):
        res = call_handle(self._h_, C.Layer_GetGeomType)
        return res

    def name(self):
        res = call_handle(self._h_, C.Layer_GetName)
        return res

    def extent(self):
        '''图层的范围，按 GDAL 的平铺顺序给出。'''

        res = call_handle(self._h_, C.Layer_GetExtent)
        return res

    def spatial_ref(self):
        res = call_handle(self._h_, C.Layer_GetSpatialRef)
        return res

    def spatial_filter(self):
        res = call_handle(self._h_, C.Layer_GetSpatialFilter)
        return res

    def set_spatial_filter(self, geom):
        '''设空间筛选的几何，传空清除筛选。'''

        geom = to_handle(geom, 'geometry')
        res = call_ogr(self._h_, C.Layer_SetSpatialFilter, geom)

        return res

    def test_capability(self, cap):
        res = call_handle(self._h_, C.Layer_TestCapability, cap)
        return res

    def driver(self):
        '''打开本图层的数据集所用的驱动。'''

        res = call_handle(self._gdb_, C.Dataset_GetDriver)
        return res

    def path(self):
        '''本图层的数据集所在路径。'''

        res = get_link(self._gdb_)
        return res

    def overlay(self, how, other, result, **kwargs):
        '''在本图层上做叠置运算，结果写入目标图层。'''

        fun = _LAYER_OVERLAYS[how]
        other = to_handle(other, 'layer', True)
        result = to_handle(result, 'layer', True)
        res = call_handle(self._h_, fun, other, result, **kwargs)

        return res

###############################################################################
# 族：SpatialReference

# 依次尝试的文本导入接口，都不认时按导入失败处理
_CRS_IMPORTS = ['Wkt', 'Proj4', 'ESRI', 'MICoordSys', 'Ozi', 'PCI', 'USGS', 'Url',
                'XML']

class SpatialReferenceFfi(FfiBase):
    '''SpatialReference 族的转发层。'''

    __slots__ = ()
    _kind_ = 'crs'

    @classmethod
    def build(cls, proj):
        '''按已有句柄、EPSG 编号或定义文本构造。'''
        this = cls(proj)
        if this._h_:
            return this

        this._h_ = call(C.new_SpatialReference)
        if proj in ('', None):
            return this

        if this.import_epsg(proj) != 0 and this.import_text(str(proj)) != 0:
            raise error.SpatRefError(f'Cannot import the coordinate system: {proj}!')

        return this

    def import_epsg(self, wkid):
        '''按 EPSG 编号导入，失败时返回非零码。'''
        try:
            wkid = int(wkid)
        except (TypeError, ValueError):
            # 传入的不是 EPSG 编号，按导入失败处理
            return 1

        info = call_handle(self._h_, C.SpatialReference_ImportFromEPSG, wkid)
        if info != 0:
            info = call_handle(self._h_, C.SpatialReference_ImportFromEPSGA, wkid)

        return info

    def import_text(self, proj):
        '''按定义文本导入，失败时返回非零码。'''
        proj_wkt = C.GetUserInputAsWKT(proj)
        if isinstance(proj_wkt, str):
            info = call_handle(self._h_, C.SpatialReference_ImportFromWkt, proj_wkt)
            return info

        for name in _CRS_IMPORTS:
            import_fun = getattr(C, f'SpatialReference_ImportFrom{name}')
            try:
                info = call_handle(self._h_, import_fun, proj)
            except (AttributeError, RuntimeError, TypeError):
                # 本版本没有这种导入接口，或这条定义不是该格式，换下一种
                continue

            if info == 0:
                return 0

        return 5

    def angular_units(self):
        value = call_handle(self._h_, C.SpatialReference_GetAngularUnits)
        units = call_handle(self._h_, C.SpatialReference_GetAngularUnitsName)
        return value, units

    def area_of_use(self):
        aou = call_handle(self._h_, C.SpatialReference_GetAreaOfUse)
        if aou is None:
            return None

        west = C.OSRAreaOfUse_west_lon_degree_get(aou)
        south = C.OSRAreaOfUse_south_lat_degree_get(aou)
        east = C.OSRAreaOfUse_east_lon_degree_get(aou)
        north = C.OSRAreaOfUse_north_lat_degree_get(aou)

        return west, south, east, north

    def attr_value(self, key, child = 0):
        return call_handle(self._h_, C.SpatialReference_GetAttrValue, key, child)
    def auto_identify_epsg(self):
        return call_handle(self._h_, C.SpatialReference_AutoIdentifyEPSG)
    def axes_count(self): return call_handle(self._h_, C.SpatialReference_GetAxesCount)
    def clone(self): return call_handle(self._h_, C.SpatialReference_Clone)
    def geog_cs(self): return call_handle(self._h_, C.SpatialReference_CloneGeogCS)
    def inv_flattening(self):
        return call_handle(self._h_, C.SpatialReference_GetInvFlattening)
    def is_compound(self):
        return call_handle(self._h_, C.SpatialReference_IsCompound)
    def is_derived_geographic(self):
        return call_handle(self._h_, C.SpatialReference_IsDerivedGeographic)
    def is_geocentric(self):
        return call_handle(self._h_, C.SpatialReference_IsGeocentric)
    def is_geographic(self):
        return call_handle(self._h_, C.SpatialReference_IsGeographic)
    def is_local(self): return call_handle(self._h_, C.SpatialReference_IsLocal)
    def is_projected(self):
        return call_handle(self._h_, C.SpatialReference_IsProjected)
    def is_vertical(self): return call_handle(self._h_, C.SpatialReference_IsVertical)

    def linear_units(self):
        value = call_handle(self._h_, C.SpatialReference_GetLinearUnits)
        units = call_handle(self._h_, C.SpatialReference_GetLinearUnitsName)
        return value, units

    def name(self): return call_handle(self._h_, C.SpatialReference_GetName)
    def semi_major(self): return call_handle(self._h_, C.SpatialReference_GetSemiMajor)
    def semi_minor(self): return call_handle(self._h_, C.SpatialReference_GetSemiMinor)


    def to_mi_coord_sys(self):
        return call_handle(self._h_, C.SpatialReference_ExportToMICoordSys)
    def to_pci(self): return call_handle(self._h_, C.SpatialReference_ExportToPCI)
    def to_pretty_wkt(self):
        return call_handle(self._h_, C.SpatialReference_ExportToPrettyWkt)
    def to_proj4(self): return call_handle(self._h_, C.SpatialReference_ExportToProj4)
    def to_projjson(self):
        return call_handle(self._h_, C.SpatialReference_ExportToPROJJSON)
    def to_usgs(self): return call_handle(self._h_, C.SpatialReference_ExportToUSGS)
    def to_wkt(self): return call_handle(self._h_, C.SpatialReference_ExportToWkt)
    def to_xml(self): return call_handle(self._h_, C.SpatialReference_ExportToXML)


###############################################################################
# 族：CoordinateTransformation

class CoordinateTransformationFfi(FfiBase):
    '''CoordinateTransformation 族的转发层。'''

    __slots__ = ()
    _kind_ = 'tran'

    @classmethod
    def build(cls, in_crs, out_crs):
        '''在两套坐标系之间建立转换，坐标轴一律按传统顺序。'''
        in_h = SpatialReferenceFfi.build(in_crs)._h_
        out_h = SpatialReferenceFfi.build(out_crs)._h_

        C.SpatialReference_SetAxisMappingStrategy(in_h, 0)
        C.SpatialReference_SetAxisMappingStrategy(out_h, 0)

        this = cls(call(C.CreateCoordinateTransformation, in_h, out_h))
        if this._h_ is None:
            raise error.SpatRefError(
                'Cannot build a coordinate transformation between the two crs. '
                f'Got {in_crs} and {out_crs}.')

        return this

    def transform_points(self, points):
        return call_handle(self._h_, C.CoordinateTransformation_TransformPoints,
            points)


###############################################################################
# 族：Geometry

# 构造入口：按 CreateGeometryFromXxx 的后缀索引
_GEOM_BUILDERS = {name[len('CreateGeometryFrom'):]: getattr(C, name)
                  for name in dir(C) if name.startswith('CreateGeometryFrom')}

_GEOM_OVERLAYS = {
    'intersection': C.Geometry_Intersection,
    'union': C.Geometry_Union,
    'sym_difference': C.Geometry_SymDifference,
    'difference': C.Geometry_Difference}

_GEOM_PREDICATES = {
    'disjoint': C.Geometry_Disjoint,
    'crosses': C.Geometry_Crosses,
    'equals': C.Geometry_Equals,
    'intersects': C.Geometry_Intersects,
    'overlaps': C.Geometry_Overlaps,
    'touches': C.Geometry_Touches,
    'within': C.Geometry_Within,
    'contains': C.Geometry_Contains}

_GEOM_SET_POINTS = {
    'XY': C.Geometry_SetPoint_2D,
    'XYZ': C.Geometry_SetPoint,
    'XYM': C.Geometry_SetPointM,
    'XYZM': C.Geometry_SetPointZM}

_GEOM_ADD_POINTS = {
    'XY': C.Geometry_AddPoint_2D,
    'XYZ': C.Geometry_AddPoint,
    'XYM': C.Geometry_AddPointM,
    'XYZM': C.Geometry_AddPointZM}

_JSON_START = re.compile(r'^\s*{')
_GML_START = re.compile(r'^\s*<')

# 叠置与关系可用的方式，供业务层校验时报出全部可选值
OVERLAY_TYPES = tuple(_GEOM_OVERLAYS)
PREDICATE_TYPES = tuple(_GEOM_PREDICATES)

class GeometryFfi(FfiBase):
    '''Geometry 族的转发层。'''

    __slots__ = ()
    _kind_ = 'geometry'

    @classmethod
    def build(cls, data, gtype = 'Polygon'):
        '''按数据与几何类型构造，解析方式取决于输入的种类。'''
        this = cls(data)
        if this._h_:
            return this

        gtype = dtypes.get_gtype(gtype)
        if data is None:
            this._h_ = call(C.new_Geometry, gtype.code)
            return this

        if isinstance(data, (np.ndarray, tuple, list)):
            this._h_ = cls._from_points_(data, gtype)
            return this

        if gtype.name not in ['Polygon', 'None']:
            raise error.ParameterError(
                'Cannot set gtype, since data is a Geometry!')

        if isinstance(data, str):
            this._h_ = cls._from_text_(data)
        elif isinstance(data, (bytes, bytearray)):
            this._h_ = cls._from_bytes_(data)
        else:
            this._h_ = to_handle(data, 'geometry', True)

        return this

    @staticmethod
    def _try_(item, *stypes):
        '''依次尝试解析入口，返回第一个有效结果。'''
        for stype in stypes:
            builder = _GEOM_BUILDERS.get(stype)
            if builder is None:
                continue

            try:
                geom = builder(item)
            except Exception:
                # 该解析入口认不出这种输入，换下一个继续试
                continue

            if geom is not None:
                return geom

    @classmethod
    def _from_text_(cls, text):
        '''按 JSON、GML 或 WKT 文本构造。'''
        if bool(_JSON_START.match(text)):
            geom = cls._try_(text, 'Json', 'EsriJson')
        elif bool(_GML_START.match(text)):
            geom = cls._try_(text, 'GML')
        else:
            geom = cls._try_(text, 'Wkt')

        if geom is None:
            raise error.GeomError('Cannot create a geometry from this text!')

        return geom

    @classmethod
    def _from_bytes_(cls, geom_bytes):
        '''按二进制构造。'''
        geom = cls._try_(geom_bytes, 'Wkb')
        if geom is None:
            raise error.GeomError('Cannot create a geometry from these bytes!')

        return geom

    @classmethod
    def _from_points_(cls, data, gtype):
        '''按坐标构造，逐层补中括号重试。'''
        if isinstance(data, np.ndarray):
            points = data.tolist()
        elif isinstance(data, tuple):
            points = list(data)
        else:
            points = data

        table = str.maketrans({'(': '[', ')': ']', '{': '[', '}': ']'})
        points_str = str(points).translate(table)

        for _ in range(4):
            text = '{"type":"%s", "coordinates":%s}' % (gtype, points_str)
            geom = cls._try_(text, 'Json')
            if geom is not None:
                return geom
            points_str = f'[{points_str}]'

        raise error.GeomError(f'Cannot create the `{gtype}` from the points!')

    def overlay(self, how, other):
        other = to_handle(other, 'geometry', True)
        return call_handle(self._h_, _GEOM_OVERLAYS[how], other)
    def relate(self, how, other):
        other = to_handle(other, 'geometry', True)
        return call_handle(self._h_, _GEOM_PREDICATES[how], other)
    def add_geometry(self, other):
        other = to_handle(other, 'geometry', True)
        return call_handle(self._h_, C.Geometry_AddGeometry, other)
    def add_point(self, dim, *point):
        return call_handle(self._h_, _GEOM_ADD_POINTS[dim], *point)
    def assign_crs(self, crs):
        crs = to_handle(crs, 'crs', True)
        return call_handle(self._h_, C.Geometry_AssignSpatialReference, crs)
    def distance(self, other, is_3d = False):
        other = to_handle(other, 'geometry', True)
        fun = C.Geometry_Distance3D if is_3d else C.Geometry_Distance
        return call_handle(self._h_, fun, other)
    def set_dim(self, zdim, measured):
        call_handle(self._h_, C.Geometry_Set3D, zdim)
        return call_handle(self._h_, C.Geometry_SetMeasured, measured)
    def set_point(self, dim, i, *point):
        return call_handle(self._h_, _GEOM_SET_POINTS[dim], i, *point)
    def simplify(self, tolerance, preserve_topology = False):
        fun = C.Geometry_SimplifyPreserveTopology if preserve_topology \
            else C.Geometry_Simplify
        return call_handle(self._h_, fun, tolerance)
    def transform(self, tran):
        tran = to_handle(tran, 'tran', True)
        return call_handle(self._h_, C.Geometry_Transform, tran)

    def area(self): return call_handle(self._h_, C.Geometry_Area)
    def boundary(self): return call_handle(self._h_, C.Geometry_Boundary)
    def buffer(self, distance, quadsecs):
        return call_handle(self._h_, C.Geometry_Buffer, distance, quadsecs)
    def centroid(self): return call_handle(self._h_, C.Geometry_Centroid)
    def clone(self): return call_handle(self._h_, C.Geometry_Clone)
    def close_rings(self): return call_handle(self._h_, C.Geometry_CloseRings)
    def concave_hull(self, ratio, allow_holes):
        return call_handle(self._h_, C.Geometry_ConcaveHull, ratio, allow_holes)
    def convex_hull(self): return call_handle(self._h_, C.Geometry_ConvexHull)
    def delaunay_triangulation(self, tolerance, only_edges):
        return call_handle(self._h_, C.Geometry_DelaunayTriangulation, tolerance,
            only_edges)
    def empty(self): return call_handle(self._h_, C.Geometry_Empty)
    def envelope(self): return call_handle(self._h_, C.Geometry_GetEnvelope)
    def envelope_3d(self): return call_handle(self._h_, C.Geometry_GetEnvelope3D)
    def flatten_to_2d(self): return call_handle(self._h_, C.Geometry_FlattenTo2D)
    def geodesic_area(self):
        return call_handle(self._h_, C.Geometry_GeodesicArea)
    def geodesic_length(self):
        return call_handle(self._h_, C.Geometry_GeodesicLength)
    def geometry_count(self):
        return call_handle(self._h_, C.Geometry_GetGeometryCount)
    def geometry_ref(self, index):
        return call_handle(self._h_, C.Geometry_GetGeometryRef, index)
    def is_empty(self): return call_handle(self._h_, C.Geometry_IsEmpty)
    def is_measured(self): return call_handle(self._h_, C.Geometry_IsMeasured)
    def is_ring(self): return call_handle(self._h_, C.Geometry_IsRing)
    def is_simple(self): return call_handle(self._h_, C.Geometry_IsSimple)
    def is_valid(self): return call_handle(self._h_, C.Geometry_IsValid)
    def length(self): return call_handle(self._h_, C.Geometry_Length)
    def make_valid(self, options):
        return call_handle(self._h_, C.Geometry_MakeValid, options)
    def normalize(self): return call_handle(self._h_, C.Geometry_Normalize)
    def points(self, ndim): return call_handle(self._h_, C.Geometry_GetPoints, ndim)
    def point_on_surface(self):
        return call_handle(self._h_, C.Geometry_PointOnSurface)
    def remove_geometry(self, i):
        return call_handle(self._h_, C.Geometry_RemoveGeometry, i)
    def remove_lower_dimension_sub_geoms(self):
        return call_handle(self._h_, C.Geometry_RemoveLowerDimensionSubGeoms)
    def segmentize(self, max_length):
        return call_handle(self._h_, C.Geometry_Segmentize, max_length)
    def set_precision(self, precision):
        return call_handle(self._h_, C.Geometry_SetPrecision, precision)
    def srs(self): return call_handle(self._h_, C.Geometry_GetSpatialReference)
    def swap_xy(self): return call_handle(self._h_, C.Geometry_SwapXY)
    def to_gml(self): return call_handle(self._h_, C.Geometry_ExportToGML)
    def to_iso_wkb(self): return call_handle(self._h_, C.Geometry_ExportToIsoWkb)
    def to_iso_wkt(self): return call_handle(self._h_, C.Geometry_ExportToIsoWkt)
    def to_json(self): return call_handle(self._h_, C.Geometry_ExportToJson)
    def to_kml(self): return call_handle(self._h_, C.Geometry_ExportToKML)
    def to_wkb(self): return call_handle(self._h_, C.Geometry_ExportToWkb)
    def to_wkt(self): return call_handle(self._h_, C.Geometry_ExportToWkt)
    def type_code(self): return call_handle(self._h_, C.Geometry_GetGeometryType)
    def unary_union(self): return call_handle(self._h_, C.Geometry_UnaryUnion)
    def wkb_size(self): return call_handle(self._h_, C.Geometry_WkbSize)


###############################################################################
# 字段取值

_FIELD_READERS = {
    0: C.Feature_GetFieldAsInteger,
    1: C.Feature_GetFieldAsIntegerList,
    2: C.Feature_GetFieldAsDouble,
    3: C.Feature_GetFieldAsDoubleList,
    4: C.Feature_GetFieldAsString,
    5: C.Feature_GetFieldAsStringList,
    6: C.Feature_GetFieldAsString,
    7: C.Feature_GetFieldAsStringList,
    8: C.Feature_GetFieldAsBinary,
    9: C.Feature_GetFieldAsDateTime,
    10: C.Feature_GetFieldAsDateTime,
    11: C.Feature_GetFieldAsDateTime,
    12: C.Feature_GetFieldAsInteger64,
    13: C.Feature_GetFieldAsInteger64List,
}

def field_reader(code):
    '''取字段类型对应的取值函数。'''
    return _FIELD_READERS.get(code, C.Feature_GetFieldAsString)


###############################################################################
# 控制点

def read_gcp(gcp):
    '''读取一个控制点。'''
    res = (C.GDAL_GCP_GCPX_get(gcp),
           C.GDAL_GCP_GCPY_get(gcp),
           C.GDAL_GCP_GCPZ_get(gcp),
           C.GDAL_GCP_GCPPixel_get(gcp),
           C.GDAL_GCP_GCPLine_get(gcp),
           C.GDAL_GCP_Info_get(gcp),
           C.GDAL_GCP_Id_get(gcp))
    return res

def new_gcp(*args):
    '''新建一个控制点。'''
    res = C.new_GCP(*args)
    return res

