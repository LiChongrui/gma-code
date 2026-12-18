# -*- coding: utf-8 -*-

from .base import get_driver_by_name, np, env, tools, error
from ..core.dtype import get_raster_dtype_code
from ..core import gformat

CHARACTERS = list('abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ')

def cal_fun(in_ar): 
    return 
    
def vrt_raster_fun(in_ar, out_ar, xoff, yoff, xsize, ysize, raster_xsize, raster_ysize,
                   buf_radius, gt, **kwargs):
    
    res = cal_fun(in_ar) 
    if res is None:
        return
    nodata = kwargs.get('nodata', None)
    if nodata:
        nodata = float(nodata)
        mask = in_ar[0] != nodata
        out_ar[mask] = res[mask]
    else:
        out_ar[:] = res
        
def get_xy_resolution(res):

    res_xy = tools.resize_items(res, 2)
    for r in res_xy:
        if not isinstance(r, (int, float)):
            raise ValueError(f'Incorrect resolution:{res}!')
    return res_xy
    
def create_vector(output = None, format = None):
    ''''''
    if format is None:
        format = env.GeoConfig.get("VeFormat", 'GPKG')

    ve_format = gformat.GetVectorFormat(format)
    if output is None:
        output = _mem_temp_path(ve_format.Extension)

    driver = get_driver_by_name(ve_format.Name)
    bds = driver.create(output, 0, 0, 0, 0, options = ve_format.VLCOptions)

    return bds

def create_raster(shape = (1, 512, 512), output = None, format = None, 
                  dtype = 'Float32'):
    ''''''
    if format is None:
        format = env.GeoConfig.get("RaFormat", 'GTiff')   
    ra_format = gformat.GetRasterFormat(format)
    
    if output is None:
        output = _mem_temp_path(ra_format.Extension)

    bands, rows, columns = shape
    # 创建数据集
    driver = get_driver_by_name(ra_format.Name)
    bds = driver.create(output, columns, rows, bands, 
                        get_raster_dtype_code(dtype),
                        options = ra_format.RCOptions)

    return bds
    
############################################## 随机名称
def _randint_name(size = 6): 

    # 随机选择6个字符
    random_chars = np.random.choice(CHARACTERS, size = size)
    # 将结果转换为字符串
    result = ''.join(random_chars)
    
    return result

def _mem_temp_path(ext = ''):
    '''Temp layer file path in work space. -> str'''
    if ext is None:
        temp_format = env.GeoConfig.get("VeFormat", 'GPKG')
        temp_format = gformat.GetVectorFormat(temp_format)
        ext = temp_format.Extension
        
    return f'{env.WorkSpace}/{_randint_name()}{ext}'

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


    
