# -*- coding: utf-8 -*-
from .extlib import _gdal, _gdal_array, _ogr, _osr

from ..core import tools, error, gdata, env, gformat, dtype
from ..core.iplib import (os, np, json, io, os, xet, sqlite3, glob, warnings, GMA_Data)

dataset_io_numpy = lambda *args, **kwargs:call_gdal_fun(_gdal_array.DatasetIONumPy, *args, **kwargs)
open_numpy_array = lambda *args, **kwargs:call_gdal_fun(_gdal_array.OpenNumPyArray, *args, **kwargs)
polygonize = lambda *args, **kwargs:call_gdal_fun(_gdal.FPolygonize, *args, **kwargs)
rasterize = lambda *args, **kwargs:call_gdal_fun(_gdal.RasterizeLayer, *args, **kwargs)
build_overviews = lambda *args, **kwargs:call_gdal_fun(_gdal.Dataset_BuildOverviews, *args, **kwargs)
contour_generate = lambda *args, **kwargs:call_gdal_fun(_gdal.ContourGenerate, *args, **kwargs)

band_io_numpy = lambda *args, **kwargs:call_gdal_fun(_gdal_array.BandRasterIONumPy, *args, **kwargs)
file_from_mem_buffer = lambda *args, **kwargs:call_gdal_fun(_gdal.FileFromMemBuffer, *args, **kwargs)


term_progress = _gdal.TermProgress_nocb
un_link = _gdal.Unlink

geometry_type_to_name = _ogr.GeometryTypeToName
get_data_type_name = _gdal.GetDataTypeName
get_field_type_name = _ogr.GetFieldTypeName
get_driver_by_name = _gdal.GetDriverByName

get_last_error_msg = _gdal.GetLastErrorMsg
error_reset = _gdal.ErrorReset

warp_to_ds = lambda *args, **kwargs:call_gdal_fun(_gdal.wrapper_GDALWarpDestDS, *args, **kwargs)
warp_to_file = lambda *args, **kwargs:call_gdal_fun(_gdal.wrapper_GDALWarpDestName, *args, **kwargs)
translate_internal = lambda *args, **kwargs:call_gdal_fun(_gdal.TranslateInternal, *args, **kwargs)
vector_translate_to_ds = lambda *args, **kwargs:call_gdal_fun(_gdal.wrapper_GDALVectorTranslateDestDS, *args, **kwargs)
vector_translate_to_file = lambda *args, **kwargs:call_gdal_fun(_gdal.wrapper_GDALVectorTranslateDestName, *args, **kwargs)
raster_vrt_internal_ds = lambda *args, **kwargs:call_gdal_fun(_gdal.BuildVRTInternalObjects, *args, **kwargs)
raster_vrt_internal_file = lambda *args, **kwargs:call_gdal_fun(_gdal.BuildVRTInternalNames, *args, **kwargs)
dem_processing_internal = lambda *args, **kwargs:call_gdal_fun(_gdal.DEMProcessingInternal, *args, **kwargs)

def list_dir(in_path, recursive = False, **kwargs):

    if os.path.isfile(in_path):
        return [in_path]
    
    if '/vis' == in_path[:4].lower():
        if recursive:
            items = _gdal.ReadDirRecursive(in_path, **kwargs)
        else:
            items = _gdal.ReadDir(in_path)  
        if not items:
            items = []
        else:
            items = [f'{in_path}/{it}' for it in items[2:]]
    else:
        if recursive:
            items = glob.glob(f'{in_path}/**/*', recursive = True)
        else:
            items = glob.glob(f'{in_path}/*')      

    return items

def creat_base_geometry(str_or_points, gtype = 'Polygon', proj = None, keep_nor = True):

    spat_ref = get_spat_ref(proj)

    if isinstance(str_or_points, (np.ndarray, tuple, list)) is False:
        bgeom = create_base_geometry_from_str(str_or_points) 
    else:
        gtype = dtype.get_tran_geom_dtype_name(gtype)
        if isinstance(str_or_points, np.ndarray):
            points = str_or_points.tolist()
        elif isinstance(str_or_points, tuple):
            points = list(str_or_points)
        else:
            points = str_or_points
            
        bgeom = create_base_geometry_from_points(points, gtype) 
    
    if bgeom is None:
        raise error.GMAError('Unable to create input as Feature!')
        
    gtype = bgeom.geom_type.upper()     
    if 'POLYGON' in gtype:
        bgeom.close_rings()

    if proj:
        bgeom.set_spat_ref(spat_ref)

    if keep_nor:
        bgeom = bgeom.self_tran(method = 'MakeValid')
        if 'POLYGON' in gtype:
            bgeom = bgeom.self_tran(method = 'Normalize')

    return bgeom

def get_coord_transform(in_srs, tr_srs):

    in_srs = get_spat_ref(in_srs)
    tr_srs = get_spat_ref(tr_srs)

    _osr.SpatialReference_SetAxisMappingStrategy(in_srs, 0)
    _osr.SpatialReference_SetAxisMappingStrategy(tr_srs, 0)
    
    tran = _osr.CreateCoordinateTransformation(in_srs, tr_srs) 
    return tran

def call_gdal_fun(fun, *args, **kwargs):
    error_reset()
    try:
        ds = fun(*args, **kwargs)
    except Exception as e:
        e = str(e)
        if 'in method' in e:
            er_args = e.split(",")[-1].split('of')[0].strip()
            raise error.TranslateError(f"An error occurred during translating({er_args} error)!") from None
        raise error.TranslateError(e) from None

    er = get_last_error_msg()
    error_reset()

    if er and not ds:
        if ds != 0:
            raise error.TranslateError(er)
    if env.UseGDALWarnings:
        if er:
            warnings.warn(er) 

    return ds

def vsi_read(virtual_csv_path, mode = 'r'):
    # 以读取的方式打开虚拟文件
    virtual_csv_file = _gdal.VSIFOpenL(virtual_csv_path, mode)
    _gdal.VSIFSeekL(virtual_csv_file, 0, 2)  # 将文件指针移动到文件末尾
    file_size = _gdal.VSIFTellL(virtual_csv_file)  # 获取当前文件指针位置
    _gdal.VSIFSeekL(virtual_csv_file, 0, 0)  # 将文件指针移动到文件开头

    atio = _gdal.VSIFReadL(1, file_size, virtual_csv_file)
    _gdal.VSIFCloseL(virtual_csv_file)
    
    return atio

def create_base_geometry_from_str(geom_str):
    '''从 字符串创建 几何体'''
    str_gtypes = ['Wkt', 'Json', 'EsriJson', 'GML', 'Wkb']
    for stype in str_gtypes:
        try:
            ogr_geom = eval(f'_ogr.CreateGeometryFrom{stype}')(geom_str)          
            if ogr_geom is not None:
                if ogr_geom.is_empty() is False:
                    return ogr_geom
        except:
            pass
    raise error.GeomError('Cannot create the geometry from the string!')
    
def create_base_geometry_from_points(points, gtype):
    points_str = str(points).replace('(', '[').replace(')', ']')
    for i in range(4):
        jsonp = '{"type":"%s", "coordinates":%s}' % (gtype, points_str)
        ogr_geom = _ogr.CreateGeometryFromJson(jsonp)
  
        if ogr_geom is not None:
            if ogr_geom.is_empty() is False:
                return ogr_geom
        points_str= f'[{points_str}]'
    
    raise error.GeomError('Cannot create the geometry from the points!')
   
def create_base_feature(feature_defn = None, field_defns = None):
    
    if feature_defn is None:
        feature_defn = BaseFeatureDefn()
        
    if field_defns:
        field_defns = tools.keep_iterable(field_defns)
        for field_defn in field_defns:
            feature_defn.add_field_defn(field_defn)   
        
    ofeature = BaseFeature(feature_defn)
    return ofeature

def create_base_feature_from_str_or_point(str_or_point, gtype = 'Polygon', proj = 'WGS84', fields = {}):
    '''创建Feature'''

    bgeom = creat_base_geometry(str_or_point, gtype = gtype, proj = proj)

    feature_defn = create_base_feature_defn()
    ################## 创建字段定义
    set_fv = {}
    for k, v in fields.items(): 
        v = list(tools.keep_iterable(v))
        if len(v) >= 2:
            v[1] = dtype.get_field_dtype_code(v[1])
        field_defn = create_base_field_defn(k, *v)
        feature_defn.add_field_defn(field_defn)
        if v[0]:
            set_fv[k] = v[0]
    
    ofeature = create_base_feature(feature_defn)
    ################## 设置字段值
    for k, v in set_fv.items(): 
        ofeature.set_field(k, v)
        
    ofeature.set_geom(bgeom)

    return ofeature

def create_base_feature_defn(field_defns = None):
    
    feature_defn = BaseFeatureDefn()
    if field_defns:    
        field_defns = tools.keep_iterable(field_defns) 
        for field_defn in field_defns:
            feature_defn.add_field_defn(field_defn) 
        
    return feature_defn

def create_base_field_defn(name, field_type = 0, precision = None, width = None):
    
    ogr_field_defn = BaseFieldDefn(name, field_type)
    if precision:
        ogr_field_defn.set_precision(precision)
    if width:
        ogr_field_defn.set_precision(width)
    
    return ogr_field_defn

def open_ex(infile, *args, **kwargs):

    if 'nOpenFlags' in kwargs:
        flags = [kwargs['nOpenFlags']]
    else:
        flags = [1, 0, 2, 3, 4]

    if not isinstance(infile, str):
        file = getattr(infile, '_dataset_link', None)
        if file is None:
            file = getattr(infile, 'dataset_link', None)
        if file:
            infile = file

    for flag in flags:
        kwargs['nOpenFlags'] = flag
        bds = _gdal.OpenEx(infile, *args, **kwargs)
        if bds is not None:
            return bds

    raise error.GMAError(f'Unable to open {infile}!')

def read_json_from_text(text):
    ''''''
    try:
        json_dict = eval(text)
    except:
        json_dict = json.load(io.StringIO(text))
    return json_dict

def get_spat_ref(proj):

    def import_from_WKID(WKID):
        try:
            WKID = int(WKID)
        except:
            return 1
        info = _osr.SpatialReference_ImportFromEPSG(spat_ref, WKID)
        if info != 0:
            info = _osr.SpatialReference_ImportFromEPSGA(spat_ref, WKID)    
        return info
    
    def import_from_str(proj):
        proj_wkt = _osr.GetUserInputAsWKT(proj)
        if isinstance(proj_wkt, str):
            info = _osr.SpatialReference_ImportFromWkt(spat_ref, proj_wkt)
            return info
                
        proj_methods = ['Wkt', 'Proj4', 'ESRI', 'MICoordSys', 
                        'Ozi', 'PCI', 'USGS', 'Url', 'XML']
        for m in proj_methods:
            try:
                Info = eval(f'_osr.SpatialReference_ImportFrom{m}(spat_ref, proj)')
            except:
                Info = 5
                continue
            if Info == 0:
                return 0
        return 5 

    if isinstance(proj, BaseSpatialReference):
        spat_ref = proj.clone()
        return spat_ref
    else:
        spat_ref = getattr(proj, '_spat_ref', None)
        if isinstance(spat_ref, BaseSpatialReference):
            spat_ref = spat_ref.clone()
            return spat_ref
        
        spat_ref = BaseSpatialReference()
        if proj not in ('', None):
            Info = import_from_WKID(proj)
            if Info != 0:
                Info = import_from_str(str(proj))
            if Info != 0:
                raise error.ProjError(f'Cannot import the coordinate system: {proj}!')
        return spat_ref

# GeomTranErrors = {
#     _ogr.OGRERR_NONE: "NONE",
#     _ogr.OGRERR_NOT_ENOUGH_DATA: "NOT_ENOUGH_DATA",
#     _ogr.OGRERR_NOT_ENOUGH_MEMORY: "NOT_ENOUGH_MEMORY",
#     _ogr.OGRERR_UNSUPPORTED_GEOMETRY_TYPE: "UNSUPPORTED_GEOMETRY_TYPE",
#     _ogr.OGRERR_UNSUPPORTED_OPERATION: "UNSUPPORTED_OPERATION",
#     _ogr.OGRERR_CORRUPT_DATA: "CORRUPT_DATA",
#     _ogr.OGRERR_FAILURE: "FAILURE",
#     _ogr.OGRERR_UNSUPPORTED_SRS: "UNSUPPORTED_SRS",
#     _ogr.OGRERR_INVALID_HANDLE: "INVALID_HANDLE"
#     }

# _ogr._UseExceptions()
# _gdal._UseExceptions()
# _osr._UseExceptions()

_gdal.SetConfigOption('GTIFF_VIRTUAL_MEM_IO', 'IF_ENOUGH_RAM')
_gdal.SetConfigOption('OGR_ENABLE_PARTIAL_REPROJECTION', 'TRUE')
_gdal.PushErrorHandler('CPLQuietErrorHandler')
_gdal.SetConfigOption('OGR_SQLITE_SYNCHRONOUS', 'OFF')
_gdal.SetConfigOption('SQLITE_USE_OGR_VFS', 'YES')
_gdal.SetConfigOption('GDAL_CONTINUE_ON_ERROR', 'YES')  # 尝试让GDAL在遇到错误时继续执行
_gdal.SetConfigOption('GDAL_VRT_ENABLE_PYTHON', 'YES')
_gdal.SetConfigOption('GDAL_ARRAY_OPEN_BY_FILENAME', 'TRUE')
_gdal.SetConfigOption('OGR_ORGANIZE_POLYGONS', 'SKIP')
_gdal.SetConfigOption('GDAL_NUM_THREADS', 'ALL_CPUS')
_gdal.SetConfigOption('SHAPE_2GB_LIMIT', 'YES')
_gdal.SetConfigOption('OGR_GPKG_NUM_THREADS', '4')

_gdal.SetConfigOption('TIFF_USE_OVR', 'YES')

def set_gdal_config_opt(k, v):
    _gdal.SetConfigOption(k, v)

########################################################## 基类
class BaseDataSet: 
    '''Base DataSet.'''

    def __init__(self, *args, **kwargs):
        raise AttributeError("No constructor defined!")

    def add_layer(self, layer, new_name = None, **kwargs):

        if new_name is None:
            new_name = layer.name

        nly = _gdal.Dataset_CopyLayer(self, BaseLayer, new_name, **kwargs)
        nly.sync_to_disk()
        return nly

    @property
    def bands(self):
        return _gdal.Dataset_RasterCount_get(self)

    @property
    def columns(self):
        return _gdal.Dataset_RasterXSize_get(self)
    
    @property
    def rows(self):
        return _gdal.Dataset_RasterYSize_get(self)   
 
    def create_layer(self, name, **kwargs):
        new_layer = _gdal.Dataset_CreateLayer(self, name, **kwargs)
        return new_layer
    
    def delete_layer(self, layer_id = 0):
        _gdal.Dataset_DeleteLayer(self, layer_id)

    @property
    def driver(self):
        dr = _gdal.Dataset_GetDriver(self)
        return dr.name
    
    def flush_cache(self):
        _gdal.Dataset_FlushCache(self)    
        
    @property
    def file_list(self):
        return _gdal.Dataset_GetFileList(self)
        
    @property
    def geo_transform(self):
        return _gdal.Dataset_GetGeoTransform(self)
    
    def get_band(self, bid):   
        return _gdal.Dataset_GetRasterBand(self, bid)

    def get_layer(self, layer_id_or_name):

        if isinstance(layer_id_or_name, int):
            layer = _gdal.Dataset_GetLayerByIndex(self, layer_id_or_name)
        else:
            layer = _gdal.Dataset_GetLayerByName(self, layer_id_or_name)
        
        if layer is None:
            raise RuntimeError(f'Cannot get the Layer({layer_id_or_name}).')
        
        return layer
    
    def get_sub_dataset(self, dataset_id_or_name = 0):

        if isinstance(dataset_id_or_name, int):
            ds_info = self._dataset_info
            if len(ds_info) > 0:
                file_info = list(ds_info.values())[dataset_id_or_name]
            else:
                file_info = ''
        else:
            file_info = self._dataset_info[dataset_id_or_name]
            
        dataset = open_ex(file_info)
        return dataset
    
    def get_item(self, i):
        
        if i < self.raster_count:
            return 'DataSet', i, self.get_sub_dataset(i)
        else:
            i1 = i - self.raster_count
            return 'Layer', i1, self.get_layer(i1)
    
    @property
    def info(self):
        '''Source information.'''
        opt = ['-json', '-mdd', 'all']
        me_str = _gdal.InfoInternal(self, _gdal.new_GDALInfoOptions(opt))
        return me_str

    @property
    def linked_path(self):
        '''DataSet path link.--> str'''
        path = _gdal.MajorObject_GetDescription(self)
        return path.replace('\\', '/')
    
    @property
    def metadata(self):
        '''DataBase metadata. -> dict'''
        md_dict = read_json_from_text(self.info)
        return md_dict.get('metadata', {})     
    
    @property
    def name(self):
        '''Raster Name.--> str'''
        des = self.linked_path.replace('"', '')
        file_name = os.path.basename(des)
        if ':' in file_name:
            return file_name.split(":")[-1]
        else:
            return os.path.splitext(file_name)[0]
        
    @property
    def ra_data_type(self):
        '''Raster data type.--> str'''
        if self.ra_shape[0] == 0:
            return 'Byte'
        band = _gdal.Dataset_GetRasterBand(self, 1)
        return band.datatype
 
    @property
    def ra_shape(self):
        '''The number of raster bands.--> int'''
        return (self.bands, self.rows, self.columns)
    
    def write_array(self, ar, x_off, y_off, band_list = None, **kwargs):
        '''Set array to dataset.'''
        
        if not isinstance(ar, np.ndarray):
            ar = np.array(ar)  
        
        if ar.ndim == 2:
            ar = ar[None, :, :]
     
        band_list = list(range(1, len(ar) + 1)) if band_list is None else band_list
        
        # dcode = 7 if ar.dtype.kind != 'c' else 11
        dcode = _gdal.Band_DataType_get(self.get_band(1))
        
        npdt = dtype.raster_to_numpy_dtype(dcode) 
        if npdt != ar.dtype:
            ar = ar.astype(npdt)
        
        y_size, x_size = ar.shape[1:]
        dataset_io_numpy(self, 1, x_off, y_off, x_size, y_size,
                         ar, dcode, 0, band_list = band_list, **kwargs)
            
        self.flush_cache()    

    def save_layer(self, output = None, format = None, **kwargs):
        
        from .utils import CreateVectorEx
        from .warp import VectorTranslate

        new_ds = CreateVectorEx(output, format)
        kwargs.update(dict(skipFailures = True))

        output = new_ds.linked_path
        VectorTranslate(self, output, **kwargs)
 
        return open_ex(output)
   
    def set_geo_transform(self, transform):
        _gdal.Dataset_SetGeoTransform(self, transform)  
        self.flush_cache()

    def set_metadata(self, metadata):
        _gdal.MajorObject_SetMetadata(self, metadata)
        self.flush_cache()
        
    def set_spat_ref(self, spat_ref):
        _gdal.Dataset_SetSpatialRef(self, spat_ref)   
        self.flush_cache()
        
    @property
    def spat_ref(self):
        '''Spatial Reference. -> SpatialReference'''
        return _gdal.Dataset_GetSpatialRef(self)
    
    def un_link(self):
        '''DataSet path link.--> str'''
        
        base_name = os.path.basename(self.linked_path)
        temp_files = _gdal.ReadDir(env.WorkSpace)
        
        for f in temp_files:
            if base_name in f:
                f_path = f'{env.WorkSpace}/{f}'
                un_link(f_path)

    @property
    def _dataset_info(self):
        '''Data Info.'''
        sd_meta = self.metadata.get('SUBDATASETS', {})

        if sd_meta:
            n, d = [], []
            for k, v in sd_meta.items():
                if k.endswith('_NAME'):
                    n.append(v) 
                if k.endswith('_DESC'):
                    d.append(v.split()[1])  
            sd_dict = dict(zip(d, n))    
        else: 
            sd_dict = {}
            if (_gdal.Dataset_RasterCount_get(self) != 0):
                path = self.linked_path.replace('"', '')
                Name = os.path.basename(path).split('.')[0]
                sd_dict[Name] = path
    
        return sd_dict
    
    @property
    def layer_count(self):
        '''The number of layer.'''
        return _gdal.Dataset_GetLayerCount(self)

    @property
    def layer_names(self):
        names = [_ogr.Layer_GetName(self.get_layer(i)) for i in range(self.layer_count)]
        return names
    
    @property
    def raster_count(self):
        '''The number of layer.'''
        return len(self._dataset_info)
    
    @property
    def raster_names(self):
        '''The number of layer.'''
        return list(self._dataset_info)
    
    def _get_sel_bands_(self, bands):

        sel_bands = tools.keep_iterable(bands)
        all_bands = list(range(1, self.bands + 1))

        error_names = [b for b in sel_bands if b not in all_bands]
        if error_names:
            raise error.FieldError(errors = error_names, all_sels = all_bands) 
        
        return sel_bands

    @property
    def _jupyter_info(self):
        
        r_data_type = self.ra_data_type
        r_shape = self.ra_shape
        
        sd_spat = self.spat_ref
        if sd_spat is None:
            spat_ref_name = None
        else:
            spat_ref_name = sd_spat.name
            
        return [r_data_type, "%s (Bands) × %s (Rows) × %s (Columns)" % r_shape,
                spat_ref_name, '', '']
    
    def __iter__(self):
        for i in range(self.raster_count + self.layer_count):
            yield self.get_item(i)

    def __contains__(self, layer):
        for lybase in self:
            if layer == lybase:
                return True
        return False

    def __str__(self):
        return self.linked_path

    def __repr__(self):
        return self.linked_path

    __swig_destroy__ = _gdal.delete_Dataset
    
class BaseLayer: 
    '''Base Layer.'''

    def __init__(self, *args, **kwargs):
        raise AttributeError("No constructor defined!")
    
    ######################################################
    def goverlay(self, mlayer, **kwargs):
        from .utils import create_vector
        v_ds = create_vector()
        layer = v_ds.c

    def sync_to_disk(self):
        _ogr.Layer_SyncToDisk(self)

    def clip(self, mlayer, olayer, **kwargs):    
        _ogr.Layer_Clip(self, mlayer, olayer, **kwargs)   
        
    def erase(self, mlayer, olayer, **kwargs):    
        _ogr.Layer_Erase(self, mlayer, olayer, **kwargs) 
        
    def identity(self, mlayer, olayer, **kwargs):    
        _ogr.Layer_Identity(self, mlayer, olayer, **kwargs)    
        
    def intersection(self, mlayer, olayer, **kwargs):    
        _ogr.Layer_Intersection(self, mlayer, olayer, **kwargs)
        
    def sym_difference(self, mlayer, olayer, **kwargs):    
        _ogr.Layer_SymDifference(self, mlayer, olayer, **kwargs)     
        
    def union(self, mlayer, olayer, **kwargs):    
        _ogr.Layer_Union(self, mlayer, olayer, **kwargs)          
        
    def update(self, mlayer, olayer, **kwargs):    
        _ogr.Layer_Update(self, mlayer, olayer, **kwargs)   
        
    #######################################################
    
    def create_new_field(self, name, ftype, *args):
        field_defn = BaseFieldDefn(name, ftype) 
        if args:
            field_defn.set_precision(args[0])
            field_defn.set_width(args[1])
        try:
            self.set_field(field_defn)
        except:
            raise RuntimeError(f'Cannot create the field({name}).') from None

    @property
    def boundary(self):    
        try:
            bou = _ogr.Layer_GetExtent(self)    
            bou = (bou[0], bou[2], bou[1], bou[3])
        except:
            bou = (0, 0, 1, 1)
        return bou      
        
    @property
    def feature_count(self):
        '''The number of feature. -> int'''
        return _ogr.Layer_GetFeatureCount(self)
    
    @property    
    def feature_defn(self):
        return _ogr.Layer_GetLayerDefn(self) 

    @property
    def fid_col(self):
        _fid_c = _ogr.Layer_GetFIDColumn(self)
        if _fid_c == '':
            _fid_c = 'ROWID' 
        return _fid_c
    
    @property
    def field_count(self):
        '''Field names. -> list''' 
        return self.feature_defn.field_count   
    
    @property
    def field_names(self):
        '''Field names. -> list''' 
        return [fdn.name for fdn in self.feature_defn]
    
    @property
    def first_fid(self):
        _ogr.Layer_ResetReading(self)
        ft = _ogr.Layer_GetNextFeature(self)
        return ft.fid
    
    @property    
    def geom_col(self):    
        _geom_c = _ogr.Layer_GetGeometryColumn(self)
        if _geom_c == '':
            if self.geom_type is not None:
               _geom_c = 'geometry'   
        return _geom_c
    
    @property
    def geom_type(self):

        geom_code = _ogr.Layer_GetGeomType(self)
        
        gt = geometry_type_to_name(geom_code).replace(' ', '').split('(')[0]
        if gt.lower() == 'none':
            gt = None
        elif 'unrecognized' in gt.lower():
            gt = None

        return gt    
    
    def get_feature(self, fid):        
        return _ogr.Layer_GetFeature(self, fid)   

    def set_field(self, BaseFieldDefn):
        _ogr.Layer_CreateField(self, BaseFieldDefn)
    
    def get_spatial_filter(self):
        return _ogr.Layer_GetSpatialFilter(self)    
    
    # def get_BaseDataSet(self):
    #     return _ogr.Layer_GetDataSet(self)
    
    @property
    def _jupyter_info(self):
        g_type = self.geom_type
        ft_count = self.feature_count
        fd_count = self.field_count
        geom_col = self.geom_col
        fid_col = self.fid_col
        
        ly_spat = self.spat_ref
        if ly_spat is None:
            spat_ref_name = ''
        else:
            spat_ref_name = ly_spat.name
            
        if g_type:
            geom_name = 'Geometries'
        else:
            geom_name = 'Rows'      
            g_type = ''

        return [g_type, f"{ft_count} ({geom_name}) × {fd_count} (Fields)",
                spat_ref_name, geom_col, fid_col]

    @property
    def name(self):
        return _ogr.Layer_GetName(self)

    def re_reading(self):
        _ogr.Layer_ResetReading(self)
        
    def rename(self, new_name):  
        _ogr.Layer_Rename(self, new_name)
        
    def save(self, output = None, format = None, **kwargs):

        from .utils import CreateVectorEx
        dataset = CreateVectorEx(output, format)
        dataset.add_layer(self, self.name)
        
        return dataset
    
    def set_feature(self, feature):
        set_types = ['Upsert', 'Create', 'Set']
        for st in set_types:
            try:
                eval(f'_ogr.Layer_{st}Feature')(self, feature)
                return
            except:
                pass

        raise RuntimeError(f'Cannot set the feature.')
            
    def set_spatial_filter(self, geom):
        _ogr.Layer_SetSpatialFilter(self, geom)
                  
    @property
    def spat_ref(self):
        '''Spatial Reference. -> SpatialReference'''
        return _ogr.Layer_GetSpatialRef(self)
    
    def to_dataset(self):
        return _ogr.Layer_GetDataSet(self)
  
    def __iter__(self):
        _ogr.Layer_ResetReading(self)
        while True:
            base_ft = _ogr.Layer_GetNextFeature(self)
            if not base_ft:
                break
            yield base_ft

    def __str__(self):
        return self.name

    def __repr__(self):
        return self.name
           
class BaseFeature: 
    '''Base Feature.'''
    def __init__(self, *args, **kwargs):
        '''FeatureDefn'''
        _ogr.Feature_swiginit(self, _ogr.new_Feature(*args, **kwargs))
        
    def copy(self):  
        new_ft = self.empty()
        new_ft.set_from(self)
        return new_ft
    
    def empty(self):
        return BaseFeature(self.feature_defn)     
    
    @property
    def feature_defn(self):
        return _ogr.Feature_GetDefnRef(self)  
    
    @property
    def fid(self):
        return _ogr.Feature_GetFID(self)
    
    @property    
    def geom(self):
        return _ogr.Feature_GetGeometryRef(self)    

    def set_fid(self, fid):
        _ogr.Feature_SetFID(self, fid)
        
    def set_field(self, name_or_id, *args):
        _ogr.Feature_SetField(self, name_or_id, *args)
        
    def set_from(self, new_ft):
        _ogr.Feature_SetFrom(self, new_ft)
        
    def set_geom(self, geom):
        _ogr.Feature_SetGeometry(self, geom) 

    def get_field_defn(self, i):
        return _ogr.Feature_GetFieldDefnRef(self, i)

    def _get_field_value_(self, fdn, i):
        
        data_type = fdn.data_type
        if data_type == 12:
            value = _ogr.Feature_GetFieldAsInteger64(self, i)
        elif data_type == 2:
            value = _ogr.Feature_GetFieldAsDouble(self, i)
        elif data_type == 5:
            value = _ogr.Feature_GetFieldAsStringLis(self, i)
        elif data_type == [1, 13]:
            value = _ogr.Feature_GetFieldAsInteger64List(self, i)
        elif data_type == 3:
            value = _ogr.Feature_GetFieldAsDoubleList(self, i)
        else:
            try:
                value = _ogr.Feature_GetFieldAsString(self, i)
            except:
                value = _ogr.Feature_GetFieldAsBinary(self, i)         
        return value

    __swig_destroy__ = _ogr.delete_Feature
    
class BaseGeometry:
    '''Base Geometry.'''
    def __init__(self, *args, **kwargs):
        '''type=wkbUnknown, wkt=None, wkb=0, gml=None'''
        _ogr.Geometry_swiginit(self, _ogr.new_Geometry(*args, **kwargs))
        
    def add_geometry(self, *args):
        return _ogr.Geometry_AddGeometry(self, *args)
    
    def add_point(self, *args, **kwargs):
        return _ogr.Geometry_AddPoint(self, *args, **kwargs)        
        
    @property
    def area(self, *args):
        return _ogr.Geometry_GetArea(self, *args)

    @property
    def centroid(self, *args):
        return _ogr.Geometry_Centroid(self, *args).get_points()

    def close_rings(self, *args):
        return _ogr.Geometry_CloseRings(self, *args)

    def copy(self):
        return _ogr.Geometry_Clone(self)

    def export(self, stype = 'IsoWkt'):

        mm = ['GML', 'IsoWkb', 'IsoWkt', 'Json', 'KML', 'Wkb', 'Wkt']
        if stype not in mm:
            raise ValueError(f'Please select the type from {mm}!')
        ex_geom = eval(f'_ogr.Geometry_ExportTo{stype}(self)')
        return ex_geom
    
    @property
    def boundary(self):
        try:
            bou = _ogr.Geometry_GetEnvelope(self)  
            bou = (bou[0], bou[2], bou[1], bou[3])
        except:
            bou = (0, 0, 1, 1)
        return bou
    
    @property    
    def geom_count(self):
        count = _ogr.Geometry_GetGeometryCount(self)
        return count
    
    def geom_test(self, mgeom = None, method = 'Contains', **kwargs):
        
        md = eval(f'_ogr.Geometry_{method}')
        
        if mgeom is None:
            return md(self, **kwargs)
        else:
            return md(self, mgeom, **kwargs)    
    
    @property
    def geom_type(self):
        geom_code = _ogr.Geometry_GetGeometryType(self)
        
        gt = geometry_type_to_name(geom_code).replace(' ', '').split('(')[0]
        if gt.lower() == 'none':
            gt = None
        elif 'unrecognized' in gt.lower():
            gt = None

        return gt
    
    def get_extent(self):
        ext = _ogr.Geometry_GetBoundary(self)
        return ext
    
    def get_points(self, ndim = 2):
        if self.is_empty():
            return [[]]
        return _ogr.Geometry_GetPoints(self, ndim)
    
    def get_sub_geom(self, i):
        return _ogr.Geometry_GetGeometryRef(self, i)

    def goverlay(self, MGeom, method = 'Difference', **kwargs):
        md = eval(f'_ogr.Geometry_{method}')
        return md(self, MGeom, **kwargs)

    # def goverlay_test(self, MGeom, method = 'Difference', **kwargs):
    #     ''' '''
    #     md = eval(f'_ogr.Geometry_{method}')
    #     return md(self, MGeom, **kwargs)
    
    def is_empty(self):
        return _ogr.Geometry_IsEmpty(self)   
    
    @property
    def length(self, *args):
        return _ogr.Geometry_Length(self, *args)

    def make_valid(self, *args, **kwargs):
        return _ogr.Geometry_MakeValid(self, *args, **kwargs)
    
    @property
    def point_on_surface(self, *args):
        return _ogr.Geometry_PointOnSurface(self, *args).get_points()
    
    def self_tran(self, *args, method = 'Simplify', **kwargs):  
        md = eval(f'_ogr.Geometry_{method}')
        return md(self, *args, **kwargs)
    
    # def self_test(self, *args, method = 'Simplify', **kwargs):  
    #     md = eval(f'_ogr.Geometry_{method}')
    #     return md(self, *args, **kwargs)

    def set_spat_ref(self, BaseSpatialReference):
        return _ogr.Geometry_AssignSpatialReference(self, BaseSpatialReference)

    @property
    def spat_ref(self):
        return _ogr.Geometry_GetSpatialReference(self)

    def transform(self, tran):
        return call_gdal_fun(_ogr.Geometry_Transform, self, tran)    
    
    def __iter__(self):
        ''''''
        geom_count = self.geom_count
        if geom_count >= 1:
            for i in range(geom_count):
                geom = _ogr.Geometry_GetGeometryRef(self, i)
                if geom.is_empty() == False:
                    yield geom
        else:
            yield self
            
    def __getitem__(self, gid):
        return _ogr.Geometry_GetGeometryRef(self, gid)

    __swig_destroy__ = _ogr.delete_Geometry

class BaseDriver:
    '''Base Driver.'''
    def __init__(self, *args, **kwargs):
        raise AttributeError("No constructor defined")
        
    def create(self, path, xsize, ysize, bands = 1, dtype = 0, options = []):
        return call_gdal_fun(_gdal.Driver_Create, self, path, xsize, ysize, bands, dtype, options)
    
    @property
    def name(self):
        return _gdal.Driver_ShortName_get(self)
 
class BaseFeatureDefn:
    '''Base Feature Defn.'''
    def __init__(self, *args, **kwargs):
        '''name_null_ok=None'''
        _ogr.FeatureDefn_swiginit(self, _ogr.new_FeatureDefn(*args, **kwargs))
        
    def add_field_defn(self, FieldDefn):
        _ogr.FeatureDefn_AddFieldDefn(self, FieldDefn)
        
    @property
    def field_count(self):
        '''Field names. -> list'''
        return _ogr.FeatureDefn_GetFieldCount(self)  
        
    @property
    def field_names(self):
        '''Field names. -> list''' 
        return [fdn.name for fdn in self]

    def _get_field_id_(self, field_name):
        '''Get the field id by the name. -> int''' 
        for i, fdn in enumerate(self):
            if fdn.name == field_name:
                return i
        return -1
    
    def _get_fdn_by_idx_(self, idx):
        return _ogr.FeatureDefn_GetFieldDefn(self, idx)
    
    def __iter__(self):
        for i in range(self.field_count):
            yield self._get_fdn_by_idx_(i)
            
    def __iter_field_info__(self):
        '''Field names. -> list''' 
        for fdn in self:
            yield {fdn.name: [fdn.data_type_name, fdn.precision, fdn.width]}
                               
    __swig_destroy__ = _ogr.delete_FeatureDefn    
    
class BaseInfoOptions:
    '''Base Info.'''
    def __init__(self, *args):
        '''char ** options'''
        _gdal.GDALInfoOptions_swiginit(self, _gdal.new_GDALInfoOptions(*args))
        
    __swig_destroy__ = _gdal.delete_GDALInfoOptions
    
class BaseAreaOfUse:
    '''Base AreaOfUse.'''
    def __init__(self, *args):
        '''west_lon_degree,south_lat_degree, east_lon_degree,north_lat_degree, name'''
        _osr.AreaOfUse_swiginit(self, _osr.new_AreaOfUse(*args))
        
    __swig_destroy__ = _osr.delete_AreaOfUse
    
class BaseFieldDefn:
    '''Base Field Defn.'''

    def __init__(self, *args, **kwargs):
        '''name_null_ok="unnamed", field_type=OFTString'''
        _ogr.FieldDefn_swiginit(self, _ogr.new_FieldDefn(*args, **kwargs))
        
    @property
    def data_type(self, *args):
        return _ogr.FieldDefn_GetType(self, *args)
    
    @property
    def data_type_name(self, *args):
        return _ogr.FieldDefn_GetTypeName(self, *args)
    
    @property    
    def name(self, *args):
        return _ogr.FieldDefn_GetName(self, *args)
    
    @property
    def precision(self, *args):
        return _ogr.FieldDefn_GetPrecision(self, *args)

    def set_precision(self, precision, *args):
        _ogr.FieldDefn_SetPrecision(self, precision, *args)

    def set_width(self, width, *args):
        _ogr.FieldDefn_SetWidth(self, width, *args)
        
    @property
    def width(self, *args):
        return _ogr.FieldDefn_GetWidth(self, *args)
 
    __swig_destroy__ = _ogr.delete_FieldDefn
    
class BaseCoordinateTransformation(object):
    '''Base Coordinate Transformation.'''

    def __init__(self, *args):
        """SpatialReference src, SpatialReference dst, 
        CoordinateTransformationOptions options
        """
        _osr.CoordinateTransformation_swiginit(self, _osr.new_CoordinateTransformation(*args))
    __swig_destroy__ = _osr.delete_CoordinateTransformation
    
    def transform_points(self, *args):
        return call_gdal_fun(_osr.CoordinateTransformation_TransformPoints, self, *args)
    
    def transform_geometry(self, geometry):
        return call_gdal_fun(_ogr.Geometry_Transform, geometry, self)    
    
class BaseColorTable:
    """Base Color Table."""

    def __init__(self, *args, **kwargs):
        r"""GDALPaletteInterp palette=GPI_RGB"""
        _gdal.ColorTable_swiginit(self, _gdal.new_ColorTable(*args, **kwargs))
    __swig_destroy__ = _gdal.delete_ColorTable

    @property
    def color_count(self, *args):
        return _gdal.ColorTable_GetCount(self, *args)

    def get_color_entry(self, *args):
        return _gdal.ColorTable_GetColorEntry(self, *args)

    def set_color_entry(self, *args):
        return _gdal.ColorTable_SetColorEntry(self, *args)

    def create_color_ramp(self, *args):
        return _gdal.ColorTable_CreateColorRamp(self, *args)
    
class BaseSpatialReference: 
    '''Base Spatial Reference.'''
    def __init__(self, *args, **kwargs):
        this = _osr.new_SpatialReference(*args, **kwargs)
        _osr.SpatialReference_swiginit(self, this)
        
    __swig_destroy__ = _osr.delete_SpatialReference
    
    def to_wkt(self):
        return _osr.SpatialReference_ExportToWkt(self)
    
    @property
    def name(self):      
        return _osr.SpatialReference_GetName(self)
    
    def clone(self):
        return _osr.SpatialReference_Clone(self)
    
    def clone_gcs(self):
        return _osr.SpatialReference_CloneGeogCS(self)  
    
    @property 
    def axes_count(self):    
        return _osr.SpatialReference_GetAxesCount(self)
    
    @property 
    def inv_flattening(self):    
        return _osr.SpatialReference_GetInvFlattening(self)
    
    def export_to(self, format = 'Wkt'):
        to_fun = eval(f'_osr.SpatialReference_ExportTo{format}')
        geom = call_gdal_fun(to_fun, self)
        return geom  
    
    @property 
    def primem(self):
        value = _osr.SpatialReference_GetAttrValue(self, 'PRIMEM', 1)
        value = 0 if value is None else float(value) 
        name = _osr.SpatialReference_GetAttrValue(self, 'PRIMEM', 0)
        return value, name
    
    @property
    def datum_name(self):    
        '''Datum name.--> str'''    
        return _osr.SpatialReference_GetAttrValue(self, "DATUM")    
    
    @property 
    def linear_units(self):    
        value = _osr.SpatialReference_GetLinearUnits(self)
        units = _osr.SpatialReference_GetLinearUnitsName(self)
        return value, units
    
    @property
    def angular_units(self):
        value = _osr.SpatialReference_GetAngularUnits(self)
        units = _osr.SpatialReference_GetAngularUnitsName(self)
        return value, units
    
    @property
    def area_of_use(self):
        aou = _osr.SpatialReference_GetAreaOfUse(self)
        if aou is None:
            return None 
        else:
            west = _osr.OSRAreaOfUse_west_lon_degree_get(aou)
            east = _osr.OSRAreaOfUse_east_lon_degree_get(aou)
            south = _osr.OSRAreaOfUse_south_lat_degree_get(aou)
            north = _osr.OSRAreaOfUse_north_lat_degree_get(aou)

        return west, south, east, north
    
    @property 
    def type(self):

        stype = []
        if _osr.SpatialReference_IsCompound(self) == 1:
            stype.append('compound')
        if _osr.SpatialReference_IsDerivedGeographic(self) == 1:
            stype.append('derivedGeographic')
        if _osr.SpatialReference_IsGeocentric(self) == 1:
            stype.append('geocentric')
        if _osr.SpatialReference_IsGeographic(self) == 1:
            stype.append('geographic')
        if _osr.SpatialReference_IsLocal(self) == 1:
            stype.append('local')
        if _osr.SpatialReference_IsProjected(self) == 1:
            stype.append('projected')
        if _osr.SpatialReference_IsVertical(self) == 1:
            stype.append('vertical')
   
        stype = '/'.join(stype)
        
        return stype
    
    @property
    def proj_method(self):
        return _osr.SpatialReference_GetAttrValue(self, 'PROJECTION')  
    
    @property 
    def well_known_id(self):
        if _osr.SpatialReference_AutoIdentifyEPSG(self) == 0:
            sr_id = _osr.SpatialReference_GetAttrValue(self, 'AUTHORITY', 1)
            sr_name = _osr.SpatialReference_GetAttrValue(self, 'AUTHORITY', 0)  
        else:
            sr_id, sr_name = '', ''
        
        return sr_id, sr_name
      
    @property 
    def semi_major(self):    
        return _osr.SpatialReference_GetSemiMajor(self)
    
    @property
    def semi_minor(self):    
        return _osr.SpatialReference_GetSemiMinor(self)
    
    @property
    def spheroid_name(self):    
        return _osr.SpatialReference_GetAttrValue(self, "SPHEROID")
    
    def __eq__(self, spat_ref):
        if _osr.SpatialReference_IsSame(self, spat_ref) == 1:
            return True
        if self.export_to() == spat_ref.export_to():
            return True
        
        return False

class BaseBand:

    def __init__(self, *args, **kwargs):
        raise AttributeError("No constructor defined")

    @property
    def datatype(self):
        code = _gdal.Band_DataType_get(self)
        return _gdal.GetDataTypeName(code)
    
    @property    
    def nodata(self):
        return _gdal.Band_GetNoDataValue(self) 

    def get_statistics(self, *args):           
        return _gdal.Band_ComputeStatistics(self, *args)   
    
    def get_mask_band(self, *args):           
        return _gdal.Band_GetMaskBand(self, *args)  
    
    def get_color_table(self, *args):
    
        c_table = _gdal.Band_GetColorTable(self)
        if c_table is None:
            return {}
        
        count = c_table.color_count
        table = {i:tuple(c_table.get_color_entry(i)) for i in range(count)}

        return table
        
    def set_nodata(self, nodata):   
        _gdal.Band_SetNoDataValue(self, nodata)    
        
    def set_statistics(self, *args):           
        _gdal.Band_SetStatistics(self, *args)

    def set_color_table(self, ct, *args):

        cor_tb = BaseColorTable()
        
        new_ct = self.get_color_table()
        new_ct.update(ct)
        for k, v in new_ct.items():
            cor_tb.set_color_entry(k, tuple(v))

        _gdal.Band_SetColorTable(self, cor_tb, *args)
        _gdal.Band_SetRasterColorInterpretation(self, 2)

class GDALWarpAppOptions(object):
    def __init__(self, *args): 
        _gdal.GDALWarpAppOptions_swiginit(self, _gdal.new_GDALWarpAppOptions(*args))   
    __swig_destroy__ = _gdal.delete_GDALWarpAppOptions

class GDALTranslateOptions(object):
    def __init__(self, *args):   
        _gdal.GDALTranslateOptions_swiginit(self, _gdal.new_GDALTranslateOptions(*args))
    __swig_destroy__ = _gdal.delete_GDALTranslateOptions 

class GDALVectorTranslateOptions(object):
    def __init__(self, *args):
        _gdal.GDALVectorTranslateOptions_swiginit(self, _gdal.new_GDALVectorTranslateOptions(*args))
    __swig_destroy__ = _gdal.delete_GDALVectorTranslateOptions

class GDALBuildVRTOptions(object):
    def __init__(self, *args):
        r"""__init__(GDALBuildVRTOptions self, char ** options) -> GDALBuildVRTOptions"""
        _gdal.GDALBuildVRTOptions_swiginit(self, _gdal.new_GDALBuildVRTOptions(*args))
    __swig_destroy__ = _gdal.delete_GDALBuildVRTOptions

class GDALDEMProcessingOptions:
    def __init__(self, *args):
        _gdal.GDALDEMProcessingOptions_swiginit(self, _gdal.new_GDALDEMProcessingOptions(*args))
    __swig_destroy__ = _gdal.delete_GDALDEMProcessingOptions

## 注册 GDAL 功能
#### gdal
_gdal.Dataset_swigregister(BaseDataSet)
_gdal.Driver_swigregister(BaseDriver)
_gdal.GDALInfoOptions_swigregister(BaseInfoOptions)
_gdal.ColorTable_swigregister(BaseColorTable)
_gdal.Band_swigregister(BaseBand)

#### osr
_osr.SpatialReference_swigregister(BaseSpatialReference)
_osr.AreaOfUse_swigregister(BaseAreaOfUse)
_osr.CoordinateTransformation_swigregister(BaseCoordinateTransformation)

#### ogr
_ogr.Layer_swigregister(BaseLayer)
_ogr.Feature_swigregister(BaseFeature)
_ogr.Geometry_swigregister(BaseGeometry)
_ogr.FeatureDefn_swigregister(BaseFeatureDefn)
_ogr.FieldDefn_swigregister(BaseFieldDefn)

_gdal.GDALWarpAppOptions_swigregister(GDALWarpAppOptions)
_gdal.GDALTranslateOptions_swigregister(GDALTranslateOptions)
_gdal.GDALVectorTranslateOptions_swigregister(GDALVectorTranslateOptions)
_gdal.GDALBuildVRTOptions_swigregister(GDALBuildVRTOptions)
_gdal.GDALDEMProcessingOptions_swigregister(GDALDEMProcessingOptions)
###########################################################################








