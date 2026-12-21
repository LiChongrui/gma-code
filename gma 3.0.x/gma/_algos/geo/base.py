# -*- coding: utf-8 -*-

'''地理数据文件的基础操作：驱动调用、临时路径与功能名解析。'''

from . import (os, np, glob, xet, tools, error, env, is_iterable)
from ._ffi import (dataset_close, read_dir_recursive, read_dir, vsi_fwrite_l,
                   vsi_fclose_l, vsi_fopen_l, vsi_ftell_l, vsi_fseek_l,
                   vsi_fread_l, remove_file, open_dataset, set_config_option,
                   push_quiet_error_handler)
from .static import CHARACTERS

###########################################################################
temporary = {}

class GIOTemporary:
    def __init__(self, item):
        self._closed = False
        self._init_shadow_(item)
        self._add_to_opened_()

    def _init_shadow_(self, item):

        shadows = []

        ## 句柄交给转发层保管的对象，按自持或所属的数据集登记起来，
        ## 靠它挡住所属数据集被提前关闭
        ffi = getattr(item, '_ffi', None)
        kind = getattr(ffi, '_kind_', '')
        if kind in ('dataset', 'geodatabase'):
            i_shadow = ffi._h_
        elif kind == 'layer':
            i_shadow = ffi.gdb
        elif kind == 'band':
            i_shadow = ffi.ds
        else:
            i_shadow = None

        if i_shadow:
            shadows.append([i_shadow, id(i_shadow)])

        self._link = item.link
        self._shadows = shadows
        self._file_item = temporary.setdefault(self._link, {})

    def _add_to_opened_(self):
        for _, sdow_id in self._shadows:
            self._file_item.setdefault(sdow_id, 0)
            self._file_item[sdow_id] += 1
        return self._file_item

    def _unlink_(self):

        if not self._file_item:
            unlink(self._link)
            temporary.pop(self._link)

    def _close_(self, sdow):
        dataset_close(sdow)

    def close_opened(self):
        ## 确保句柄只被释放一次，避免显式关闭后析构再次释放同一句柄
        if self._closed:
            return self._file_item
        self._closed = True

        for sdow, sdow_id in self._shadows:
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

def unlink(in_path):
    works = env.WorkSpace.lower()
    if in_path.lower().startswith(works):
        remove_file(in_path)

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

def open_ex(in_src, flags = 0, allowed_drivers = None, open_options = None,
    sibling_files = None):

    allowed_drivers = [] if allowed_drivers is None else allowed_drivers
    open_options = [] if open_options is None else open_options
    sibling_files = [] if sibling_files is None else sibling_files
    if not is_iterable(flags):
        flags = [flags]

    for flag in flags:
        bds = open_dataset(in_src, flag, allowed_drivers, open_options, sibling_files)
        if bds is not None:
            return bds
    raise error.DriverError(f'Unable to open {in_src}!')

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
push_quiet_error_handler()
set_config_option('TIFF_USE_OVR', 'YES')
set_config_option('GTIFF_VIRTUAL_MEM_IO', 'IF_ENOUGH_RAM')
set_config_option('GDAL_NUM_THREADS', 'ALL_CPUS')
set_config_option('GTIFF_DIRECT_IO', 'YES')
set_config_option('OGR_GPKG_NUM_THREADS', '4')

set_config_option('CPL_DEBUG', 'OFF')
set_config_option('CPL_LOG_ERRORS', 'OFF')

set_config_option('OGR_ENABLE_PARTIAL_REPROJECTION', 'TRUE')
set_config_option('OGR_SQLITE_SYNCHRONOUS', 'OFF')
set_config_option('SQLITE_USE_OGR_VFS', 'YES')
set_config_option('GDAL_CONTINUE_ON_ERROR', 'YES')  # 尝试让GDAL在遇到错误时继续执行
set_config_option('GDAL_VRT_ENABLE_PYTHON', 'YES')
set_config_option('GDAL_ARRAY_OPEN_BY_FILENAME', 'TRUE')
set_config_option('OGR_ORGANIZE_POLYGONS', 'SKIP')
