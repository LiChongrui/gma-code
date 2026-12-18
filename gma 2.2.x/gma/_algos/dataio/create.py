# -*- coding: utf-8 -*-

from .base import (create_base_feature_from_str_or_point, create_base_feature,
                   open_numpy_array, file_from_mem_buffer, gformat,
                   np, env, tools, error)

from .utils import create_vector, _randint_name
from ..core import dtype

from .spatref import SpatialReference

def create_gdb(gdb_path, format = 'GPKG', **kwargs):
    '''创建数据库'''
    su_format = ['LIBKML', 'SQLite', 'ODS', 'GPKG', 'OpenFileGDB']

    gdb_format = gformat.GetVectorFormat(format)
    if gdb_format.Name not in su_format:
        raise error.GMAError(f'Unsupported GeoDataBase Format! Please select one from {su_format}!')
        
    bds = create_vector(output = gdb_path, format = format)

    from .database import GeoDataBase
    return GeoDataBase(bds)

def create_feature(str_or_point, gtype = 'Polygon', proj = 'WGS84', fields = {}):
    '''创建Feature'''
    ofeature = create_base_feature_from_str_or_point(str_or_point, gtype, 
                                                     proj, fields)
    from .veds import Feature
    return Feature(ofeature)

def create_layer(*features, name = None, proj = 'WGS84', gtype = None, 
                 output = None, format = None, **kwargs):
    '''创建 gma Layer！'''

    spat = SpatialReference(proj)
    gtype_code = 0 if gtype is None else dtype.get_geom_dtype_code(gtype)

    name = _randint_name() if name is None else str(name)
    bds = create_vector(output = output, format = format)

    blayer = bds.create_layer(name, srs = spat._spat_ref, geom_type = gtype_code, options = kwargs)
      
    names = []
    def set_feature(ft):
        ft_spat_ref = ft.SpatRef._spat_ref
        if ft_spat_ref != spat._spat_ref:
            ft = ft.Reproject(spat)
            
        for i, fdn in ft._iter_fdn_():
            n = fdn.name
            if n not in names:
                names.append(n)
                blayer.set_field(fdn)
        
        new_bft = create_base_feature(blayer.feature_defn)
        new_bft.set_from(ft._feature)

        blayer.set_feature(new_bft)

    for set_ft in features:
        if tools.is_iterable(set_ft ):
            for ft in set_ft :
                set_feature(ft)
        else:
            set_feature(set_ft)

    from .veds import Layer
    return Layer(bds)

def create_dataset(array, output = None, proj = None, geot = None, 
                   rtype = None, nodata = None, format = 'GTiff',
                   compute_statistics = False, metadata = None, **kwargs):

    '''创建 gma DataSet！'''
    if isinstance(array, np.ndarray) is False:
        raise error.GMAError('The input data is not an numpy array.')

    dim = array.ndim
    if dim not in [2, 3]:
        raise error.GMAError('The array must be 2 or 3 dimensional! '
                             f'Input dimension: {dim}!')
    elif dim == 2:
        array = np.expand_dims(array, 0)

    if rtype is not None:
        ra_np_dt = dtype.raster_to_numpy_dtype(rtype)
    else:
        ra_np_dt = dtype.raster_to_numpy_dtype(array.dtype)

    np_dt = array.dtype
    array = array.astype(ra_np_dt) if np_dt != ra_np_dt else array

    if nodata is None:
        nodata = dtype.get_default_nodata_value(ra_np_dt)
    elif isinstance(nodata, (float, int, complex)):
        raise error.GMAError('NaData must be a number.')
   
    bds = open_numpy_array(array, True) 
    if proj is not None:
        spat = SpatialReference(proj)
        bds.set_spat_ref(spat._spat_ref) 
        
    if geot is None:    
        geot = (1, 1, 0, 1, 0, -1)
    bds.set_geo_transform(geot)  
    
    if isinstance(metadata, dict):
        bds.set_metadata(metadata)

    for i in range(len(array)):
        iband = bds.get_band(i + 1)
        # 写入波段nodata
        iband.set_nodata(nodata)  
        # 写入波段统计量
        if compute_statistics:
            try:
                statistics = iband.get_statistics(False)
                iband.set_statistics(*statistics)
            except:
                pass
            
    from .rads import GMARasterTranslate
    
    gdataset = GMARasterTranslate(bds, output, format, **kwargs)
    
    return gdataset

def create_layer_from_df(df, proj = 'WGS84', keep_wkt = False, **kwargs):
    '''从 pandas DataFrame 创建 gma Layer！'''
    
    df_tp = type(df)
    if df_tp.__name__ != 'DataFrame' or df_tp.__module__ != 'pandas.core.frame':
        raise error.GMAError(f'{df} is not a pandas DataFrame!')
    
    ## 自动确定几何类型
    if 'WKT' in df.columns:
        gtypes = df['WKT'].apply(lambda x:x.split('(')[0].strip())
        gtype = gtypes.value_counts().idxmax()
        kwargs['gtype'] = dtype.get_wkb_geom_dtype_name(gtype)

    buf = df.to_csv(index = False)
    
    name = _randint_name()
    vir_path = f"{env.WorkSpace}/{name}.csv"
    file_from_mem_buffer(vir_path, buf)
    proj = SpatialReference(proj).Export()

    from . import vrt
    vrt_ds_sql = vrt.VRTDataSource()
    
    kwargs['LayerSRS'] = proj
    vrt_par_ele = vrt_ds_sql.add_file(vir_path, new_name = name, **kwargs)

    if not keep_wkt:
        vrt_par_ele.set_open_options(options = {'KEEP_GEOM_COLUMNS':'No'})
    vrt_file = vrt_ds_sql.to_file()

    from .open import ReadVector
    nly = ReadVector(vrt_file)
 
    return nly

def build_virtual_raster_ds(gma_dses, **kwargs):
    
    from .rads import GMARasterTranslate
    kwargs['separate'] = True
    kwargs['format'] = 'VRT'
    gdataset = GMARasterTranslate(gma_dses, tr_type = 'vrt', **kwargs)
    
    return gdataset

def build_virtual_vector_gdb(gma_lys, **kwargs):

    from .vrt import VRTDataSource
    from .veds import Layer
    from .open import Open
    from .database import GeoDataBase

    layers = []
    for ly in tools.keep_iterable(gma_lys):
        if isinstance(ly, Layer):
            layers.append(ly)
        else:
            if isinstance(ly, GeoDataBase):
                gdb = ly
            else:
                gdb = Open(ly)
            for l in gdb.iteritems('Layer'):
                layers.append(l)

    vrt_ds = VRTDataSource()
    for i, ly in enumerate(layers):
        vrt_ds.add_layer(ly, new_name = ly.Name, **kwargs)

    return Open(vrt_ds.to_file())
