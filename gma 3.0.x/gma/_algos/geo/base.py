# -*- coding: utf-8 -*-

from ..core import (os, np, json, io, os, re, xet, sqlite3, glob, warnings, GMA_Data, 
                    tools, error, gdata, dtypes, env)

try:
    from . import _core as ggdal
except ImportError as _error:
    from ._deps import _explain_dll_error_

    raise _explain_dll_error_(_error) from None

from ..core.tools import init_data, is_iterable

###########################################################################
temporary = {}

class GIOTemporary:
    def __init__(self, item):
        self._closed = False
        self._init_shadow_(item)
        self._add_to_opened_()
    
    def _init_shadow_(self, item):
 
        shadows = []

        ## 栅格数据集合数据库
        for s_name in ['_dataset', '_geodatabase']:
            i_shadow = getattr(item, s_name, '')
            if i_shadow:
                i_shadow_id = id(i_shadow)
                shadows.append([i_shadow, i_shadow_id])

        self.link = item.link
        self.shadows = shadows
        self._file_item = temporary.setdefault(self.link, {})
    
    def _add_to_opened_(self):
        for _, sdow_id in self.shadows:
            self._file_item.setdefault(sdow_id, 0)
            self._file_item[sdow_id] += 1
        return self._file_item
      
    def _unlink_(self):

        if not self._file_item:
            unlink(self.link)
            temporary.pop(self.link)
 
    def _close_(self, sdow):
        dataset_close(sdow)

    def close_opened(self):
        ## 确保句柄只被释放一次，避免显式关闭后析构再次释放同一句柄
        if self._closed:
            return self._file_item
        self._closed = True

        for sdow, sdow_id in self.shadows:
            ## 已被其他实例释放，跳过
            if sdow_id not in self._file_item:
                continue

            ## 计数减一
            count_sdow = self._file_item[sdow_id]
            count_sdow -= 1
            if count_sdow <= 0:
                self._file_item.pop(sdow_id)
                self._close_(sdow)
            else:
                self._file_item[sdow_id] = count_sdow

        self._unlink_()
        return self._file_item

###########################################################################

def gdal_fun_decorator(func):
    def wrapper(*args, **kwargs):
        return call_gdal_fun(func, *args, **kwargs)
    return wrapper

dataset_io_numpy = gdal_fun_decorator(ggdal.DatasetIONumPy)
band_io_numpy = gdal_fun_decorator(ggdal.BandRasterIONumPy)
open_numpy_array = gdal_fun_decorator(ggdal.OpenNumPyArray)
polygonize = gdal_fun_decorator(ggdal.FPolygonize)
rasterize = gdal_fun_decorator(ggdal.RasterizeLayer)
build_overviews = gdal_fun_decorator(ggdal.Dataset_BuildOverviews)
contour_generate = gdal_fun_decorator(ggdal.ContourGenerate)
file_from_mem_buffer = gdal_fun_decorator(ggdal.FileFromMemBuffer)
dataset_close = gdal_fun_decorator(ggdal.Dataset_Close)

term_progress = ggdal.TermProgress_nocb
# unlink = ggdal.Unlink
get_driver_by_name = ggdal.GetDriverByName
get_last_error_msg = ggdal.GetLastErrorMsg
get_last_error_code = ggdal.GetLastErrorType
error_reset = ggdal.ErrorReset

read_dir_recursive = ggdal.ReadDirRecursive
read_dir = ggdal.ReadDir

vsi_fwrite_l = ggdal.VSIFWriteL
vsi_fclose_l = ggdal.VSIFCloseL
vsi_fopen_l = ggdal.VSIFOpenL
vsi_ftell_l = ggdal.VSIFTellL
vsi_fseek_l = ggdal.VSIFSeekL
vsi_fread_l = ggdal.VSIFReadL

def unlink(in_path):
    works = env.WorkSpace.lower()
    if in_path.lower().startswith(works):
        ggdal.Unlink(in_path)

def get_link(shadown):
    path = ggdal.MajorObject_GetDescription(shadown)
    if path is None:
        return ''
    return os.path.normpath(path).replace('\\', '/')

def write_bstr(output, bstr, mode = 'w'):
    vsi_file = vsi_fopen_l(output, mode)
    vsi_fwrite_l(bstr, 1, len(bstr), vsi_file)
    vsi_fclose_l(vsi_file)

def create_bou(left, bottom, right, top):
    
    bou = np.linspace([[left, top], [left, bottom], [right, bottom], [right, top]], 
                      [[left, bottom], [right, bottom], [right, top], [left, top]], 
                      env.IntPointNumber, 
                      endpoint = False, axis = 1)
    
    bou = np.concatenate(bou).tolist() # 可以配置精度
    bou.append(bou[0])

    return bou
    
def list_dir(in_path, recursive = False, **kwargs):

    if os.path.isfile(in_path):
        return [in_path]

    if '/vsi' == in_path[:4].lower():
        if recursive:
            items = read_dir_recursive(in_path, **kwargs)
        else:
            items = read_dir(in_path)  
        if not items:
            items = []
        else:
            items = [f'{in_path}/{it}' for it in items]
    else:
        if recursive:
            items = glob.glob(f'{in_path}/**/*', recursive = True)
        else:
            items = glob.glob(f'{in_path}/*')      

    return items

def vsi_read(virtual_csv_path, mode = 'r'):
    # 以读取的方式打开虚拟文件
    virtual_csv_file = vsi_fopen_l(virtual_csv_path, mode)
    vsi_fseek_l(virtual_csv_file, 0, 2)  # 将文件指针移动到文件末尾
    file_size = vsi_ftell_l(virtual_csv_file)  # 获取当前文件指针位置
    vsi_fseek_l(virtual_csv_file, 0, 0)  # 将文件指针移动到文件开头

    atio = vsi_fread_l(1, file_size, virtual_csv_file)
    vsi_fclose_l(virtual_csv_file)
    
    return atio

def get_xy_resolution(res):

    res_xy = tools.resize_items(res, 2)
    for r in res_xy:
        if not isinstance(r, (int, float)):
            raise ValueError(f'Incorrect resolution:{res}!')
    return res_xy

def open_ex(in_src, flags = 0, allowed_drivers = [], open_options = [], sibling_files = []):

    if not is_iterable(flags):
        flags = [flags]

    for flag in flags:
        bds = ggdal.OpenEx(in_src, flag, allowed_drivers, open_options, sibling_files)
        if bds is not None:
            return bds
        # bds = call_gdal_fun(ggdal.OpenEx, in_src, flag, allowed_drivers, open_options, sibling_files)
    # if bds is not None:
    #     return bds
    raise error.GMAError(f'Unable to open {in_src}!')

geom_error_info = {1:'Insufficient data to construct or process geometry.', # 'NOT_ENOUGH_DATA', 
                   2:'Memory allocation failed during geometry operation.', # 'NOT_ENOUGH_MEMORY',
                   3:'Specified geometry type is not supported.', # 'UNSUPPORTED_GEOMETRY_TYPE',
                   4:'Requested operation is invalid for this geometry.', # 'UNSUPPORTED_OPERATION',
                   5:'Geometry data is corrupted or malformed.', # 'CORRUPT_DATA',
                   6:'General operation failure without specific error code.', # 'FAILURE',
                   7:'Spatial reference system is not supported.', # 'UNSUPPORTED_SRS',
                   8:'Invalid geometry or feature handle.', # 'INVALID_HANDLE',
                   9:'Referenced feature does not exist.', # 'NON_EXISTING_FEATURE'
                   }

vector_tranlate_info = {2:'The operation completed, but there were non-critical issues.', 
                        3:'The operation failed to complete successfully.', 
                        4:'The operation failed and cannot be recovered (most severe).'
                   }

#############################################################################################

def call_gdal_fun(fun, *args, **kwargs):
    error_reset()
    try:
        res = fun(*args, **kwargs)
    except Exception as e:
        error_info = str(e)
        if 'in method' in error_info:
            er_args = error_info.split(",")[-1].split('of')[0].strip()
            error_info = f"An error occurred during translating({er_args} error)!"
        raise error.TranslateError(error_info) from None
    
    er = get_last_error_msg()
    code = get_last_error_code()
    error_reset()

    if code in (3, 4):  # 处理错误
        raise error.TranslateError(er)

    if env.UseGDALWarnings:
        if er:
            warnings.warn(er) 

    return res

CHARACTERS = list('abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ')
############################################## 随机名称
def randint_name(size = 6): 

    # 随机选择6个字符
    random_chars = np.random.choice(CHARACTERS, size = size)
    # 将结果转换为字符串
    result = ''.join(random_chars)
    
    return result

def mem_temp_path(ext = ''):
    '''Temp layer file path in work space. -> str'''
    if not ext.startswith('.'):
        ext = f'.{ext}'
    return f'{env.WorkSpace}/{randint_name()}{ext}'

####################### jupyter 用
def get_sel(count_x, max_l):
    if count_x > max_l:
        l = max_l
        half_of_max = max_l // 2
        sels0 = (0, half_of_max)
        if max_l % 2 == 0:
            sels2 = (count_x - half_of_max + 1, count_x)
        else:
            sels2 = (count_x - half_of_max, count_x)
        sels = [sels0, sels2]
    else:
        l = count_x
        sels = [(0, count_x), (0, 0)]
    return sels, l 

def get_sel_from_list(sel_range, all_sel):
    sel = all_sel[slice(*sel_range[0])]
    sel_range1 = sel_range[1]
    if sel_range1 != (0, 0):
        sel += ['...'] + all_sel[slice(*sel_range1)]
    return sel

def get_indices(indices):

    type0 = range
    if isinstance(indices, range):
        ind = indices
    elif isinstance(indices, slice):
        ind = range(indices.stop)[indices]
    else:
        if isinstance(indices, (tuple, list)):
            ind = indices
        elif isinstance(indices, (np.ndarray)):
            ind = indices.flatten().tolist()
        else:
            ind = [indices]

        type0 = type(ind[0])
        if type0 not in (int, str):
            raise ValueError(f'Invalid indices type: {type0}!')
        errors = [i for i in ind if not isinstance(i, type0)]
        if errors:
            raise error.GeomError('The data types are different for all items!') 
        
    return ind, type0

def get_info(ds, show_gcps = True, show_metadata = True, show_rat = False, show_colortable = False,
             show_nodata = True, show_mask = False, list_mdd = False, show_file_list = True, all_metadata = False, 
             ooptions = []):
    
    new_options = ['-json']
    if not show_gcps:
        new_options += ['-nogcp']
    if not show_metadata:
        new_options += ['-nomd']

    if not show_rat:
        new_options += ['-norat']
    if not show_colortable:
        new_options += ['-noct']
    if not show_nodata:
        new_options += ['-nonodata']
    if not show_mask:
        new_options += ['-nomask']
    if list_mdd:
        new_options += ['-listmdd']
    if not show_file_list:
        new_options += ['-nofl']
    if all_metadata:
        new_options += ['-mdd', 'all']
    new_options += ooptions

    me_str = ggdal.InfoInternal(ds, ggdal.new_GDALInfoOptions(new_options))

    if isinstance(me_str, str):
        import json
        json_dict = json.loads(me_str)
    else:
        json_dict = {}

    return json_dict

def get_name(des):

    file_name = os.path.basename(des)
    if ':' in file_name:
        names = file_name.split(":")
        return ':'.join(names[1:])
    else:
        return os.path.splitext(file_name)[0]

# ## 注册 GDAL 功能
# #### gdal
# ggdal.Dataset_swigregister(BaseDataSet)
# ggdal.Driver_swigregister(BaseDriver)
# ggdal.GDALInfoOptions_swigregister(BaseInfoOptions)
# ggdal.ColorTable_swigregister(BaseColorTable)
# ggdal.Band_swigregister(BaseBand)

# #### osr
# _osr.SpatialReference_swigregister(BaseSpatialReference)
# _osr.AreaOfUse_swigregister(BaseAreaOfUse)
# _osr.CoordinateTransformation_swigregister(BaseCoordinateTransformation)

# #### ogr
# _ogr.Layer_swigregister(BaseLayer)
# _ogr.Feature_swigregister(BaseFeature)
# _ogr.Geometry_swigregister(Geometry)
# _ogr.FeatureDefn_swigregister(BaseFeatureDefn)
# _ogr.FieldDefn_swigregister(BaseFieldDefn)

# ggdal.GDALWarpAppOptions_swigregister(GDALWarpAppOptions)
# ggdal.GDALTranslateOptions_swigregister(GDALTranslateOptions)
# ggdal.GDALVectorTranslateOptions_swigregister(GDALVectorTranslateOptions)
# ggdal.GDALBuildVRTOptions_swigregister(GDALBuildVRTOptions)
# ggdal.GDALDEMProcessingOptions_swigregister(GDALDEMProcessingOptions)

###########################################################################
ggdal.PushErrorHandler('CPLQuietErrorHandler')
ggdal.SetConfigOption('TIFF_USE_OVR', 'YES')
ggdal.SetConfigOption('GTIFF_VIRTUAL_MEM_IO', 'IF_ENOUGH_RAM')
ggdal.SetConfigOption('GDAL_NUM_THREADS', 'ALL_CPUS')
ggdal.SetConfigOption('GTIFF_DIRECT_IO', 'YES')
ggdal.SetConfigOption('OGR_GPKG_NUM_THREADS', '4')

ggdal.SetConfigOption('CPL_DEBUG', 'OFF')
ggdal.SetConfigOption('CPL_LOG_ERRORS', 'OFF')

ggdal.SetConfigOption('OGR_ENABLE_PARTIAL_REPROJECTION', 'TRUE')
ggdal.SetConfigOption('OGR_SQLITE_SYNCHRONOUS', 'OFF')
ggdal.SetConfigOption('SQLITE_USE_OGR_VFS', 'YES')
ggdal.SetConfigOption('GDAL_CONTINUE_ON_ERROR', 'YES')  # 尝试让GDAL在遇到错误时继续执行
ggdal.SetConfigOption('GDAL_VRT_ENABLE_PYTHON', 'YES')
ggdal.SetConfigOption('GDAL_ARRAY_OPEN_BY_FILENAME', 'TRUE')
ggdal.SetConfigOption('OGR_ORGANIZE_POLYGONS', 'SKIP')






