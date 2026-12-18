# -*- coding: utf-8 -*-
from ._algos.dataio import base as _bs
from ._algos.dataio.veds import GMAVectorTranslate as _gvt
from ._algos.dataio.rads import GMARasterTranslate as _grt
from ._algos.dataio import open as _op
from ._algos.dataio import vrt as _vrt

_bs.warnings.warn('The etools module is temporary and will be adjusted in future versions. ')

def list_dir(in_path, recursive = False):
    '''
    List all files or dirs (include memory path)!

    Parameters
    ----------
    in_path: str.
        The input file path.

    **Optional
    ----------
    recursive = bool. Default False.
        Whether match any files and zero or more directories and subdirectories.

    Returns
    ----------
    Type: bytes.
        
    '''

    return _bs.list_dir(in_path, recursive)

def read(in_path):
    '''
    Read data file (include memory files) as bytes!

    Parameters
    ----------
    in_path: str.
        The input file path.

    Returns
    ----------
    Type: bytes.
        
    '''
    mode = 'r'
    atio = _bs.vsi_read(in_path, mode)
    # data_bytes = bytes(atio)

    return atio

def geo_translate(in_src, out_dest = None, tr_type = 'warp', **kwargs):
    '''
    Geographic data translate!

    Parameters
    ----------
    in_src: str or list.
        The input raster path or path collection.

    **Optional
    ----------
    out_dest = str or None. Default None.
        The output raster file path. If not set (None), a memory file is created.

    tr_type = str. Default 'warp'.
        The type of geographic data translation. Supported types include:

        'warp',  'translate', 'vrt', 'dem' - Raster data translate.
        'vector' - Vector data translate.   

    **kwargs:
        Other parameters passed to ._algos.dataio.veds.GMAVectorTranslate or ._algos.dataio.rads.GMARasterTranslate.   

    Returns
    ----------
    Type: DataSet('warp', 'translate', 'vrt', 'dem') / Layer('vector').
        
    '''

    kwargs['output'] = out_dest
    if 'vector' in tr_type:
        res = _gvt(in_src, **kwargs)
    else:
        kwargs['tr_type'] = tr_type 
        res = _grt(in_src, **kwargs)

    return res

def mosaic(in_src, out_dest, **kwargs):
    '''
    Combine multiple raster datasets into a new raster dataset.

    Parameters
    ----------
    in_src: str or list.
        The input raster path or path collection.

    out_dest: str.
        The output raster file path.

    **Optional
    ----------
    **kwargs:
        Other parameters passed to geo_translate.   

    Returns
    ----------
    Type: DataSet.
        
    '''

    kwargs['tr_type'] = 'warp'
    kwargs['out_dest'] = out_dest
    return geo_translate(in_src, **kwargs)

def orthorectification(in_src, out_dest, dem = None, **kwargs):

    '''
    Orthorectify the image based on rational polynomial coefficients (RPC).

    Parameters
    ----------
    in_src: str.
        The input raster file path.

    out_dest: str.
        The output raster file path.

    **Optional
    ----------
    dem = float, str or None. Default None.
        The name of the fixed height or DEM file used for RPC calculations. Default is
        not set (None).

    **kwargs:
        Other parameters passed to geo_translate.
        
    Returns
    ----------
    Type: DataSet.

    '''
       
    if dem is None:
        tfo = ''
    elif isinstance(dem, str):
        tfo = f'RPC_DEM={dem}'
    elif isinstance(dem, (int, float)):
        tfo = f'RPC_HEIGHT={dem}'
    else:
        raise _bs.error.TranslateError(f'DEM({dem}) must be a number or a raster file path.')

    ds = _bs.open_ex(in_src)
    mata = ds.metadata

    if 'RPC' not in mata and 'rpc' not in mata:
        raise _bs.error.TranslateError('RPC (Rational Polynomial Coefficients) metadata for the input raster not found! '
                                       'The input raster must have an internal RPC or an external .rpb or _RPC.txt file '
                                       'describing the RPC in the same path.')

    kwargs['tr_type'] = 'warp'
    kwargs['out_dest'] = out_dest
    kwargs['rpc'] = True

    tr_opt = kwargs.get('transformer_options', [])
    if isinstance(tr_opt, str):
        tr_opt = [tr_opt]
    elif isinstance(tr_opt, list):
        pass
    elif isinstance(tr_opt, dict):
        tr_opt = [f'{k}={v}' for k, v in tr_opt.items()]

    if tfo:
        tr_opt.append(tfo)
    
    kwargs['transformer_options'] = tr_opt
    
    return geo_translate(ds, **kwargs)
  
def pansharpen(in_pan, in_multi, out_dest, resample = 'Cubic', spat_adjust = 'Union', bands = None,
               threads = None, bit_depth = None, **kwargs):
    '''
    Fusion of panchromatic and multispectral images based on Pansharpen method.
    
    Parameters
    ----------
    in_pan: str.
        The panchromatic image path.

    in_multi: str.
        The multispectral image path.

    out_dest: str.
        The output raster file path.

    **Optional
    ----------
    resample: str. Default 'Cubic'.
        Resampling method. Supported resampling methods include:

        'Nearest', 'Bilinear', 'Cubic', 'CubicSpline', 'Lanczos', 'Average'.

    spat_adjust: str. Default 'Union'.
        Space coordinate system adjustment. Supported adjustments methods include:    
        'Union', 'Intersection', 'None', 'NoneWithoutWarning'.

    bands = list. Default None.
        List of fused multispectral bands. For example [1,2...], the band count starts at 0. 
        The default is to fuse all bands of the input multispectral data (None).

        ***The weight value ('weights') for each band is the same, determined by the 
        number of Bands, which is 1 / len(Bands).
    
    threads = int, 'ALL_CPUS' or None. Default None. 
        The number of threads that converge on the computer's CPU. Multithreading is 
        not used by default (None).
        
    bit_depth = int. Default None.
        The amount of information used to represent each pixel or sample.

    **kwargs:
        Other parameters passed to geo_translate.
 
    Returns
    ----------
    Type: DataSet.

    '''
   
    if resample is not None:
        resample = str(resample)

    pan = _bs.open_ex(in_pan)
    multi = _bs.open_ex(in_multi)

    if bands is not None:
        sel_bands = multi._get_sel_bands_(bands)
    else:
        sel_bands = list(range(1, multi.bands + 1))
    
    # 根节点
    root = _bs.xet.Element('VRTDataset')
    root.set('subClass',"VRTPansharpenedDataset")

    ## 参数节点
    opts = _bs.xet.SubElement(root, "PansharpeningOptions")

    ### 算法
    algorithm = _bs.xet.SubElement(opts, "AlgorithmOptions")
    weights = _bs.xet.SubElement(algorithm, "Weights")
    weights.text = ','.join([str(1 / len(sel_bands)) for b in sel_bands])
    
    ### 重采样
    if resample is not None:
        rem = _bs.xet.SubElement(opts, "Resampling")
        rem.text = resample
        
    ### 多线程
    if threads is not None:
        num_t = _bs.xet.SubElement(opts, "NumThreads")
        num_t.text = str(threads)            
        
    ### 位深
    if bit_depth in range(1, 32):
        bit_d = _bs.xet.SubElement(opts, "BitDepth")
        bit_d.text = str(bit_depth)
        
    # ### 无效值
    # if in_nodata is not None:
    #     out_d = _bs.xet.SubElement(opts, "NoData")
    #     out_d.text = str(in_nodata)   
        
    ### 无效值
    if multi.bands > 1:
        nodata = multi.get_band(1).nodata
        if nodata is not None:
            out_d = _bs.xet.SubElement(opts, "NoData")
            out_d.text = str(nodata)            
    
    ### 空间坐标系调整
    if spat_adjust is not None:
        spat_a = _bs.xet.SubElement(opts, "SpatialExtentAdjustment")
        spat_a.text = str(spat_adjust)   
        
    ### 全色影像
    pan_opt = _bs.xet.SubElement(opts, "PanchroBand")

    #### 资源点
    pan_relative = '1'
    pan_source_file = _bs.xet.SubElement(pan_opt, "SourceFilename")
    pan_source_file.set('relativeToVRT', pan_relative)
    pan_source_file.text = pan.linked_path

    pan_source_band = _bs.xet.SubElement(pan_opt, "SourceBand")
    pan_source_band.text = '1'   
    
    ### 多光谱影像
    for i, b in enumerate(sel_bands):
        spectral_b = _bs.xet.SubElement(opts, "SpectralBand")
        spectral_b.set('dstBand', str(i + 1))

        sn_source_file = _bs.xet.SubElement(spectral_b, "SourceFilename")
        sn_source_file.set('relativeToVRT', pan_relative)
        sn_source_file.text = multi.linked_path

        sn_source_band = _bs.xet.SubElement(spectral_b, "SourceBand")
        sn_source_band.text = str(b)

    vrt_str = str(_bs.xet.tostring(root), encoding = 'UTF-8')

    kwargs['tr_type'] = 'warp'
    kwargs['out_dest'] = out_dest

    return geo_translate(vrt_str, **kwargs)

def roughness(in_src, out_dest, compute_edges = None, band = 1, **kwargs):
    '''
    Calculate roughness from any supported DEM raster file!
    
    Parameters
    ----------
    in_src: str.
        The input raster file path.

    out_dest: str.
        The output raster file path.

    **Optional
    ----------
    compute_edges = bool. Default True.
        Whether to compute raster edge data and data near no data values. 
        Setting values that are not True are treated as False.
    
    band = int. Default 0.
        Number of the element calculation band. Start with 1.

    **kwargs:
        Other parameters passed to geo_translate.

    Returns
    ----------
    Type: DataSet.

    '''
    kwargs['tr_type'] = 'dem'
    kwargs['out_dest'] = out_dest
    kwargs['compute_edges'] = compute_edges
    kwargs['band'] = band
    kwargs['optional'] = dict(processing = "Roughness")

    return geo_translate(in_src, **kwargs)

def hillshade(in_src, out_dest, compute_edges = None, band = 1, z_factor = 1.0, scale = 1.0, azimuth = 315.0, 
               altitude = 45.0, combined = False, algos = 'Horn', **kwargs):
    '''
    Calculate hillshade from any supported DEM raster file!

    Parameters
    ----------
    in_src: str.
        The input raster file path.

    out_dest: str.
        The output raster file path.

    **Optional
    ----------
    compute_edges = bool. Default True.
        Whether to compute raster edge data and data near no data values. 
        Setting values that are not True are treated as False.
    
    band = int. Default 0.
        Number of the element calculation band. Start with 1.

    z_factor = float. Default 1.0.
        Vertical exaggeration.
    
    scale = float. Default 1.0.
        The ratio of vertical units to horizontal. If the vertical unit is m 
        and the horizontal unit is °, you can set Scale = 111120.

    azimuth = float. Default 315.0.
        Azimuth of the light(°).
   
    altitude = float. Default 45.0.
        Altitude of the light(°).
    
    combined = bool. Default False.
        Whether to compute blended shadows. Setting values that are not True 
        are treated as False.
    
    algos = str. Default 'Horn'.
        Surface algorithm. May be 'Horn' or 'ZevenbergenThorne'.

    OutFormat = str or a class of gma RasterFormat. Default 'GTiff'.
        Output file format. For more, see rasp.Basic.ToOtherFormat.

    **kwargs:
        Other parameters passed to geo_translate.
   
    Returns
    ----------
    Type: DataSet. 
   
    '''

    kwargs['tr_type'] = 'dem'
    kwargs['out_dest'] = out_dest
    kwargs['compute_edges'] = compute_edges
    kwargs['z_factor'] = z_factor
    kwargs['scale'] = scale
    kwargs['azimuth'] = azimuth
    kwargs['altitude'] = altitude
    kwargs['combined'] = combined
    kwargs['algos'] = algos
    kwargs['band'] = band
    kwargs['optional'] = dict(processing = "hillshade")

    return geo_translate(in_src, **kwargs)

def slope(in_src, out_dest, compute_edges = None, band = 1, scale = 1.0, use_degree = True, 
          algos = 'Horn', **kwargs):
    '''
    Calculate slope from any supported DEM raster file!

    Parameters
    ----------
    in_src: str.
        The input raster file path.

    out_dest: str.
        The output raster file path.
        
    **Optional
    ----------
    compute_edges = bool. Default True.
        Whether to compute raster edge data and data near no data values. 
        Setting values that are not True are treated as False.
    
    band = int. Default 0.
        Number of the element calculation band. Start with 1.
    
    scale = float. Default 1.0.
        The ratio of vertical units to horizontal. If the vertical unit is m 
        and the horizontal unit is °, you can set Scale = 111120.

    use_degree = bool. Default True.
        Whether to use degrees (°) for slope. If false (False), the slope is expressed
        as a percentage (%).
    
    algos = str. Default 'Horn'.
        Surface algorithm. May be 'Horn' or 'ZevenbergenThorne'.
        
    **kwargs:
        Other parameters passed to geo_translate.
        
    Returns
    ----------
    Type: DataSet.
   
    '''  

    kwargs['tr_type'] = 'dem'
    kwargs['out_dest'] = out_dest
    kwargs['compute_edges'] = compute_edges
    kwargs['scale'] = scale
    kwargs['algos'] = algos
    kwargs['band'] = band
    kwargs['optional'] = dict(processing = "slope")
    kwargs['slope_percent'] = False if use_degree else True 

    return geo_translate(in_src, **kwargs)

def aspect(in_src, out_dest, compute_edges = None, band = 1, trigonometric = False, 
           zero_for_flat = False, algos = 'Horn',  **kwargs):
    '''
    Calculate aspect from any supported DEM raster file!

    Parameters
    ----------
    in_src: str.
        The input raster file path.

    out_dest: str.
        The output raster file path.
        
    **Optional
    ----------
    compute_edges = bool. Default True.
        Whether to compute raster edge data and data near no data values. 
        Setting values that are not True are treated as False.
    
    band = int. Default 0.
        Number of the element calculation band. Start with 1.
    
    trigonometric = bool. Default False.
        Whether to use (triangular) angles instead of azimuths. Setting values that 
        are not True are treated as False.
    
        Azimuth angle: take the true north direction as 0°, and the horizontal included 
        angle between the clockwise direction and the target direction line.
        
        (Triangular) angle: 0° from due east. The horizontal angle between the 
        counterclockwise direction and the target direction line.
        
    zero_for_flat = bool. Default False.
        Whether to assign 0 to areas with 0° aspect. The default (False) assignment is -9999.
        Setting values that are not True are treated as False.
    
    algos = str. Default 'Horn'.
        Surface algorithm. May be 'Horn' or 'ZevenbergenThorne'.
        
    **kwargs:
        Other parameters passed to geo_translate.
        
    Returns
    ----------
    Type: DataSet.
   
    '''

    kwargs['tr_type'] = 'dem'
    kwargs['out_dest'] = out_dest
    kwargs['compute_edges'] = compute_edges
    kwargs['band'] = band
    kwargs['trigonometric'] = trigonometric
    kwargs['zero_for_flat'] = zero_for_flat
    kwargs['algos'] = algos
    kwargs['optional'] = dict(processing = "aspect")

    return geo_translate(in_src, **kwargs)

def tri(in_src, out_dest, compute_edges = None, band = 1, **kwargs):
    '''
    Calculate Terrain Ruggedness Index from any supported DEM raster file!

    Parameters
    ----------
    in_src: str.
        The input raster file path.

    out_dest: str.
        The output raster file path.
        
    **Optional
    ----------
    compute_edges = bool. Default True.
        Whether to compute raster edge data and data near no data values. 
        Setting values that are not True are treated as False.
    
    band = int. Default 0.
        Number of the element calculation band. Start with 1.
        
    **kwargs:
        Other parameters passed to geo_translate.
        
    Returns
    ----------
    Type: DataSet.
   
    '''
    kwargs['tr_type'] = 'dem'
    kwargs['out_dest'] = out_dest
    kwargs['compute_edges'] = compute_edges
    kwargs['band'] = band
    kwargs['optional'] = dict(processing = "TRI")

    return geo_translate(in_src, **kwargs)

def tpi(in_src, out_dest, compute_edges = None, band = 1, **kwargs):
    '''
    Calculate Terrain Ruggedness Index from any supported DEM raster file!

    Parameters
    ----------
    in_src: str.
        The input raster file path.

    out_dest: str.
        The output raster file path.
        
    **Optional
    ----------
    compute_edges = bool. Default True.
        Whether to compute raster edge data and data near no data values. 
        Setting values that are not True are treated as False.
    
    band = int. Default 0.
        Number of the element calculation band. Start with 1.
        
    **kwargs:
        Other parameters passed to geo_translate.
        
    Returns
    ----------
    Type: DataSet.
   
    '''
    kwargs['tr_type'] = 'dem'
    kwargs['out_dest'] = out_dest
    kwargs['compute_edges'] = compute_edges
    kwargs['band'] = band
    kwargs['optional'] = dict(processing = "TPI")

    return geo_translate(in_src, **kwargs)

def list_gitems(in_src, ltype = None, **kwargs):
    '''
    List all layers or dataset of input file, layer/dataset or geo database.

    Parameters
    ----------
    in_src: str.
        The input file path.
    
    **Optional
    ----------   
    ltype = str or None. Default None.
        The type of items to list. Supported types include: 
        'Layer', 'DataSet'. If not set (None), all layers and datasets are listed.

    **kwargs:
        Other parameters passed to io.Open.

    Returns
    ----------
    Type: list of Layer/dataset.

    '''
    list_items = [[], []]

    from ._algos.dataio.database import GeoDataBase

    if ltype == 'Layer':
        from ._algos.dataio.veds import Layer
        lt = Layer
    elif ltype == 'DataSet':
        from ._algos.dataio.rads import DataSet
        lt = DataSet
    elif ltype is None:
        from ._algos.dataio.rads import DataSet
        from ._algos.dataio.veds import Layer
        lt = (DataSet, Layer)
    else:
        raise _bs.error.GMAError(errors = ltype, all_sels = ['Layer', 'DataSet'])

    def add_items(item): 
        if isinstance(item, lt):
            it_path = f'{item._dataset_link}|name={item.Name}'
            if it_path not in list_items[0]:
                list_items[0].append(it_path)
                list_items[1].append(item)
        else:
            if isinstance(item, GeoDataBase):
                add_gdb(item)
            else:
                item = str(item)
                if _bs.os.path.isfile(item):
                    add_file(item)
                else:
                    add_dir(item)

    def add_gdb(item):
        path = item._linked_path
        for it in item.iteritems(ltype):
            it_path = f'{path}|name={it.Name}'
            if it_path not in list_items[0]:
                list_items[0].append(it_path)
                list_items[1].append(it)

    def add_file(item):
        try:
            gdb = _op.Open(item, **kwargs)
        except:
            return  
        add_gdb(gdb)

    def add_dir(item):
        try:
            gdb = _op.Open(item, **kwargs)
            add_gdb(gdb)  
        except:
            pass
        list_fs = list_dir(item)
        for f in list_fs:
            if _bs.os.path.isdir(f):
                add_dir(f)
            else:
                add_file(f)

    for item in _bs.tools.keep_iterable(in_src):
        add_items(item)

    return list_items[1]

def list_layers(in_src, **kwargs):
    '''
    List all layers of input file, layer or geo database.

    Parameters
    ----------
    in_src: str.
        The input file path.
    
    **Optional
    ----------
    **kwargs:
        Other parameters passed to io.Open.

    Returns
    ----------
    Type: list of Layer.

    '''

    return list_gitems(in_src, ltype = 'Layer', **kwargs)

def list_datasets(in_src, **kwargs):
    '''
    List all datasets of input file, dataset or geo database.

    Parameters
    ----------
    in_src: str.
        The input file path.
    
    **Optional
    ----------
    **kwargs:
        Other parameters passed to io.Open.

    Returns
    ----------
    Type: list of dataset.

    '''

    return list_gitems(in_src, ltype = 'DataSet', **kwargs)

def merge(in_src, out_dest, **kwargs):
    '''
    Merge all layers.

    Parameters
    ----------
    in_src: str.
        The input vector file path.

    out_dest: str.
        The output vector file path.
        
    **Optional
    ----------   
    **kwargs:
        Other parameters passed to geo_translate.

    Returns
    ----------
    Type: Layer.

    '''

    layers = list_layers(in_src)
    if layers:
        ly0 = layers[0]
        mlayers = [ly0._norm_mlayer_(mly) for mly in layers[1:]]
        vrt_ds = _vrt.VRTDataSource()
        vrt_ds.union_layer(ly0, *mlayers)
        kwargs['output'] = out_dest
        glayer = vrt_ds.open_vrt(**kwargs)
        return glayer
    else:
        raise _bs.error.TranslateError(f'Inputs is empty!')
    

