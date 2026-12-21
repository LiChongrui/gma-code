# -*- coding: utf-8 -*-
from ._algos.geo import base as _bs
from ._algos.geo import vrt as _vrt
from ._algos.geo import layer as _ly
from ._algos.geo import dataset as _ds
from ._algos.geo import geodatabase as _gdb

def _open_raster_(in_src):

    if isinstance(in_src, _ds.Dataset):
        return in_src
    return _gdb.open_raster(in_src)

def progress_fun(x1, *args, **kwargs):
    '''
    Show the progress of a given ratio in one line.

    Parameters
    ----------
    x1: float.
        The progress ratio, a number between 0 and 1.

    *args
        Accepted and ignored, so the function fits a callback slot.

    **kwargs
        Accepted and ignored, so the function fits a callback slot.

    Returns
    --------
    None
        The result.

    Examples
    --------
    >>> from gma import etools
    >>> etools.progress_fun(0.4)  # doctest: +SKIP
    ████████████████████□□□□□□□□□□□□□□□□□□□□□□□□□□□□□□ 40%
    '''
    print('{:□<50s}'.format("█" * int((x1 * 50))) + '{:>3d}%'.format(int(x1 * 100)),
          end = '\r')

def list_dir(in_path, recursive = False):
    '''
    List all files or dirs (include memory path).

    Parameters
    ----------
    in_path: str.
        The input file path.

    Optional
    --------
    recursive = bool. Default False.
        Whether match any files and zero or more directories and subdirectories.

    Returns
    --------
    list
        The result.

    Examples
    --------
    >>> from gma import etools, sample_data
    >>> dem = sample_data.path('dem')
    >>> files = etools.list_dir(dem)
    >>> print(len(files), files[0].split('')[-1])
    1 grid_dem.tif
    '''
    return _bs.list_dir(in_path, recursive)

def read(in_path):
    '''
    Read data file (include memory files) as bytes.

    Parameters
    ----------
    in_path: str.
        The input file path.

    Returns
    --------
    bytearray
        The result.

    Examples
    --------
    >>> from gma import etools, sample_data
    >>> dem = sample_data.path('dem')
    >>> data = etools.read(dem)
    >>> print(len(data))
    45192
    '''
    mode = 'r'
    atio = _bs.vsi_read(in_path, mode)
    # data_bytes = bytes(atio)

    return atio

def translate(in_src, out_dst = None, tr_type = 'warp', **kwargs):
    '''
    Geographic data translate.

    Parameters
    ----------
    in_src: str or list.
        The input raster path or path collection.

    Optional
    --------
    out_dst = str or None. Default None.
        The output raster file path. If not set (None), a memory file is created.

    tr_type = str. Default 'warp'.
        The type of geographic data translation. Supported types include:

        'warp', 'translate', 'vrt', 'dem' - Raster data translate. 'vector' - Vector
        data translate.

    **kwargs
        Other parameters passed to ._algos.geo.dataset.raster_translate or
        ._algos.geo.layer.vector_translate.

    Returns
    --------
    DataSet('warp', 'translate', 'vrt', 'dem') / Layer('vector') The result.

    Examples
    --------
    >>> from gma import etools, sample_data
    >>> dem = sample_data.path('dem')
    >>> ds = etools.translate(dem, 'dem_60m.tif', xy_res = [60, 60])
    >>> print(ds.shape)
    (1, 60, 60)
    '''

    kwargs['out_dst'] = out_dst
    if 'vector' in tr_type:
        res = _ly.vector_translate(in_src, **kwargs)
    else:
        kwargs['tr_type'] = tr_type
        res = _ds.raster_translate(in_src, **kwargs)

    return res

def mosaic(in_src, out_dst, **kwargs):
    '''
    Combine multiple raster datasets into a new raster dataset.

    Parameters
    ----------
    in_src: str or list.
        The input raster path or path collection.

    out_dst: str.
        The output raster file path.

    Optional
    --------
    **kwargs
        Other parameters passed to translate.

    Returns
    --------
    DataSet
        The result.

    Examples
    --------
    >>> from gma import etools, sample_data
    >>> dem = sample_data.path('dem')
    >>> wbox = (584180, 4370940, 585980, 4374540)
    >>> ebox = (585980, 4370940, 587780, 4374540)
    >>> west = etools.translate(dem, 'west.tif', output_bounds = wbox)
    >>> east = etools.translate(dem, 'east.tif', output_bounds = ebox)
    >>> ds = etools.mosaic([west, east], 'mosaic.tif')
    >>> print(ds.shape)
    (1, 120, 120)
    '''

    kwargs['tr_type'] = 'warp'
    kwargs['out_dst'] = out_dst
    return translate(in_src, **kwargs)

def orthorectification(in_src, out_dst, dem = None, **kwargs):

    '''
    Orthorectify the image based on rational polynomial coefficients (RPC).

    Parameters
    ----------
    in_src: str.
        The input raster file path.

    out_dst: str.
        The output raster file path.

    Optional
    --------
    dem = float, str or None. Default None.
        The name of the fixed height or DEM file used for RPC calculations. Default is
        not set (None).

    **kwargs
        Other parameters passed to translate.

    Returns
    --------
    DataSet
        The result.

    Examples
    --------
    >>> from gma import etools, sample_data
    >>> dem = sample_data.path('dem')
    >>> try:
    ...     etools.orthorectification(dem, 'dem_ortho.tif')
    ... except Exception as e:
    ...     print(type(e).__name__)
    ParameterError
    '''

    if dem is None:
        tfo = ''
    elif isinstance(dem, str):
        tfo = f'RPC_DEM={dem}'
    elif isinstance(dem, (int, float)):
        tfo = f'RPC_HEIGHT={dem}'
    else:
        raise _bs.error.ParameterError(f'DEM({dem}) must be a number or a raster file '
            f'path.')

    ds = _open_raster_(in_src)
    mata = ds.metadata

    if 'RPC' not in mata and 'rpc' not in mata:
        raise _bs.error.FieldError('RPC (Rational Polynomial Coefficients) '
            'metadata for the input raster ' 'not found! '
            'The input raster must have an ' 'internal RPC or an external '
            '.rpb or _RPC.txt file ' 'describing the RPC in the same path.')

    kwargs['tr_type'] = 'warp'
    kwargs['out_dst'] = out_dst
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

    return translate(ds, **kwargs)

def pansharpen(in_pan, in_multi, out_dst, resample = 'Cubic', spat_adjust = 'Union',
    bands = None,
               threads = None, bit_depth = None, **kwargs):
    '''
    Fusion of panchromatic and multispectral images based on Pansharpen method.

    Parameters
    ----------
    in_pan: str.
        The panchromatic image path.

    in_multi: str.
        The multispectral image path.

    out_dst: str.
        The output raster file path.

    Optional
    --------
    resample = str. Default 'Cubic'.
        Resampling method. Supported resampling methods include:

        'Nearest', 'Bilinear', 'Cubic', 'CubicSpline', 'Lanczos', 'Average'.

    spat_adjust = str. Default 'Union'.
        Space coordinate system adjustment. Supported adjustments methods include:
        'Union', 'Intersection', 'None', 'NoneWithoutWarning'.

    bands = list. Default None.
        List of fused multispectral bands. For example [1,2...], the band count starts
        at 1. The default is to fuse all bands of the input multispectral data (None).

        ***The weight value ('weights') for each band is the same, determined by the
        number of Bands, which is 1 / len(Bands).

    threads = int, 'ALL_CPUS' or None. Default None.
        The number of threads that converge on the computer's CPU. Multithreading is not
        used by default (None).

    bit_depth = int. Default None.
        The amount of information used to represent each pixel or sample.

    **kwargs
        Other parameters passed to translate.

    Returns
    --------
    DataSet
        The result.

    Examples
    --------
    >>> from gma import etools, sample_data
    >>> pan = sample_data.path('dem')
    >>> ms = sample_data.path('ms')
    >>> ds = etools.pansharpen(pan, ms, 'pansharp.tif', bands = [1, 2, 3])
    >>> print(ds.shape)
    (3, 123, 123)
    '''

    if resample is not None:
        resample = str(resample)

    pan = _open_raster_(in_pan)
    multi = _open_raster_(in_multi)

    if bands is not None:
        sel_bands = multi._get_sel_bands_(bands)
    else:
        sel_bands = list(range(1, len(multi) + 1))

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
    if len(multi) > 1:
        nodata = multi[0].nodata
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
    pan_source_file.text = pan.link

    pan_source_band = _bs.xet.SubElement(pan_opt, "SourceBand")
    pan_source_band.text = '1'

    ### 多光谱影像
    for i, b in enumerate(sel_bands):
        spectral_b = _bs.xet.SubElement(opts, "SpectralBand")
        spectral_b.set('dstBand', str(i + 1))

        sn_source_file = _bs.xet.SubElement(spectral_b, "SourceFilename")
        sn_source_file.set('relativeToVRT', pan_relative)
        sn_source_file.text = multi.link

        sn_source_band = _bs.xet.SubElement(spectral_b, "SourceBand")
        sn_source_band.text = str(b)

    vrt_str = str(_bs.xet.tostring(root), encoding = 'UTF-8')

    kwargs['tr_type'] = 'warp'
    kwargs['out_dst'] = out_dst

    return translate(vrt_str, **kwargs)

def roughness(in_src, out_dst, compute_edges = None, band = 1, **kwargs):
    '''
    Calculate roughness from any supported DEM raster file.

    Parameters
    ----------
    in_src: str.
        The input raster file path.

    out_dst: str.
        The output raster file path.

    Optional
    --------
    compute_edges = bool. Default True.
        Whether to compute raster edge data and data near no data values. Setting values
        that are not True are treated as False.

    band = int. Default 1.
        Number of the element calculation band. Start with 1.

    **kwargs
        Other parameters passed to translate.

    Returns
    --------
    DataSet
        The result.

    Examples
    --------
    >>> from gma import etools, sample_data
    >>> dem = sample_data.path('dem')
    >>> ds = etools.roughness(dem, 'roughness.tif')
    >>> print(ds.shape, round(ds.statistics['Band1']['max'], 1))
    (1, 120, 120) 6.0
    '''
    kwargs['tr_type'] = 'dem'
    kwargs['out_dst'] = out_dst
    kwargs['compute_edges'] = compute_edges
    kwargs['band'] = band
    kwargs['optional'] = dict(processing = "Roughness")

    return translate(in_src, **kwargs)

def hillshade(in_src, out_dst, compute_edges = None, band = 1, z_factor = 1.0,
    scale = 1.0, azimuth = 315.0,
              altitude = 45.0, combined = False, algos = 'Horn', **kwargs):
    '''
    Calculate hillshade from any supported DEM raster file.

    Parameters
    ----------
    in_src: str.
        The input raster file path.

    out_dst: str.
        The output raster file path.

    Optional
    --------
    compute_edges = bool. Default True.
        Whether to compute raster edge data and data near no data values. Setting values
        that are not True are treated as False.

    band = int. Default 1.
        Number of the element calculation band. Start with 1.

    z_factor = float. Default 1.0.
        Vertical exaggeration.

    scale = float. Default 1.0.
        The ratio of vertical units to horizontal. If the vertical unit is m and the
        horizontal unit is °, you can set Scale = 111120.

    azimuth = float. Default 315.0.
        Azimuth of the light(°).

    altitude = float. Default 45.0.
        Altitude of the light(°).

    combined = bool. Default False.
        Whether to compute blended shadows. Setting values that are not True are treated
        as False.

    algos = str. Default 'Horn'.
        Surface algorithm. May be 'Horn' or 'ZevenbergenThorne'.

    **kwargs
        Other parameters passed to translate.

    Returns
    --------
    DataSet
        The result.

    Examples
    --------
    >>> from gma import etools, sample_data
    >>> dem = sample_data.path('dem')
    >>> ds = etools.hillshade(dem, 'hillshade.tif',
    ...                       azimuth = 300, altitude = 40)
    >>> print(ds.shape, round(ds.statistics['Band1']['max'], 1))
    (1, 120, 120) 175.0
    '''

    kwargs['tr_type'] = 'dem'
    kwargs['out_dst'] = out_dst
    kwargs['compute_edges'] = compute_edges
    kwargs['z_factor'] = z_factor
    kwargs['scale'] = scale
    kwargs['azimuth'] = azimuth
    kwargs['altitude'] = altitude
    kwargs['combined'] = combined
    kwargs['algos'] = algos
    kwargs['band'] = band
    kwargs['optional'] = dict(processing = "hillshade")

    return translate(in_src, **kwargs)

def slope(in_src, out_dst, compute_edges = None, band = 1, scale = 1.0,
    use_degree = True,
          algos = 'Horn', **kwargs):
    '''
    Calculate slope from any supported DEM raster file.

    Parameters
    ----------
    in_src: str.
        The input raster file path.

    out_dst: str.
        The output raster file path.

    Optional
    --------
    compute_edges = bool. Default True.
        Whether to compute raster edge data and data near no data values. Setting values
        that are not True are treated as False.

    band = int. Default 1.
        Number of the element calculation band. Start with 1.

    scale = float. Default 1.0.
        The ratio of vertical units to horizontal. If the vertical unit is m and the
        horizontal unit is °, you can set Scale = 111120.

    use_degree = bool. Default True.
        Whether to use degrees (°) for slope. If false (False), the slope is expressed
        as a percentage (%).

    algos = str. Default 'Horn'.
        Surface algorithm. May be 'Horn' or 'ZevenbergenThorne'.

    **kwargs
        Other parameters passed to translate.

    Returns
    --------
    DataSet
        The result.

    Examples
    --------
    >>> from gma import etools, sample_data
    >>> dem = sample_data.path('dem')
    >>> ds = etools.slope(dem, 'slope.tif')
    >>> print(ds.shape, round(ds.statistics['Band1']['max'], 1))
    (1, 120, 120) 4.6
    '''

    kwargs['tr_type'] = 'dem'
    kwargs['out_dst'] = out_dst
    kwargs['compute_edges'] = compute_edges
    kwargs['scale'] = scale
    kwargs['algos'] = algos
    kwargs['band'] = band
    kwargs['optional'] = dict(processing = "slope")
    kwargs['slope_percent'] = False if use_degree else True

    return translate(in_src, **kwargs)

def aspect(in_src, out_dst, compute_edges = None, band = 1, trigonometric = False,
           zero_for_flat = False, algos = 'Horn',  **kwargs):
    '''
    Calculate aspect from any supported DEM raster file.

    Parameters
    ----------
    in_src: str.
        The input raster file path.

    out_dst: str.
        The output raster file path.

    Optional
    --------
    compute_edges = bool. Default True.
        Whether to compute raster edge data and data near no data values. Setting values
        that are not True are treated as False.

    band = int. Default 1.
        Number of the element calculation band. Start with 1.

    trigonometric = bool. Default False.
        Whether to use (triangular) angles instead of azimuths. Setting values that are
        not True are treated as False.

        Azimuth angle: take the true north direction as 0°, and the horizontal included
        angle between the clockwise direction and the target direction line.

        (Triangular) angle: 0° from due east. The horizontal angle between the
        counterclockwise direction and the target direction line.

    zero_for_flat = bool. Default False.
        Whether to assign 0 to areas with 0° aspect. The default (False) assignment is
        -9999. Setting values that are not True are treated as False.

    algos = str. Default 'Horn'.
        Surface algorithm. May be 'Horn' or 'ZevenbergenThorne'.

    **kwargs
        Other parameters passed to translate.

    Returns
    --------
    DataSet
        The result.

    Examples
    --------
    >>> from gma import etools, sample_data
    >>> dem = sample_data.path('dem')
    >>> ds = etools.aspect(dem, 'aspect.tif', zero_for_flat = True)
    >>> print(ds.shape, round(ds.statistics['Band1']['max'], 1))
    (1, 120, 120) 256.3
    '''

    kwargs['tr_type'] = 'dem'
    kwargs['out_dst'] = out_dst
    kwargs['compute_edges'] = compute_edges
    kwargs['band'] = band
    kwargs['trigonometric'] = trigonometric
    kwargs['zero_for_flat'] = zero_for_flat
    kwargs['algos'] = algos
    kwargs['optional'] = dict(processing = "aspect")

    return translate(in_src, **kwargs)

def tri(in_src, out_dst, compute_edges = None, band = 1, **kwargs):
    '''
    Calculate Terrain Ruggedness Index from any supported DEM raster file.

    Parameters
    ----------
    in_src: str.
        The input raster file path.

    out_dst: str.
        The output raster file path.

    Optional
    --------
    compute_edges = bool. Default True.
        Whether to compute raster edge data and data near no data values. Setting values
        that are not True are treated as False.

    band = int. Default 1.
        Number of the element calculation band. Start with 1.

    **kwargs
        Other parameters passed to translate.

    Returns
    --------
    DataSet
        The result.

    Examples
    --------
    >>> from gma import etools, sample_data
    >>> dem = sample_data.path('dem')
    >>> ds = etools.tri(dem, 'tri.tif')
    >>> print(ds.shape, round(ds.statistics['Band1']['max'], 1))
    (1, 120, 120) 5.9
    '''
    kwargs['tr_type'] = 'dem'
    kwargs['out_dst'] = out_dst
    kwargs['compute_edges'] = compute_edges
    kwargs['band'] = band
    kwargs['optional'] = dict(processing = "TRI")

    return translate(in_src, **kwargs)

def tpi(in_src, out_dst, compute_edges = None, band = 1, **kwargs):
    '''
    Calculate Terrain Ruggedness Index from any supported DEM raster file.

    Parameters
    ----------
    in_src: str.
        The input raster file path.

    out_dst: str.
        The output raster file path.

    Optional
    --------
    compute_edges = bool. Default True.
        Whether to compute raster edge data and data near no data values. Setting values
        that are not True are treated as False.

    band = int. Default 1.
        Number of the element calculation band. Start with 1.

    **kwargs
        Other parameters passed to translate.

    Returns
    --------
    DataSet
        The result.

    Examples
    --------
    >>> from gma import etools, sample_data
    >>> dem = sample_data.path('dem')
    >>> ds = etools.tpi(dem, 'tpi.tif')
    >>> print(ds.shape, round(ds.statistics['Band1']['max'], 1))
    (1, 120, 120) 0.2
    '''
    kwargs['tr_type'] = 'dem'
    kwargs['out_dst'] = out_dst
    kwargs['compute_edges'] = compute_edges
    kwargs['band'] = band
    kwargs['optional'] = dict(processing = "TPI")

    return translate(in_src, **kwargs)

def merge(in_srcs, out_dst, **kwargs):
    '''
    Merge all layers.

    Parameters
    ----------
    in_srcs: str or list.
        The input vector items(file, layer or it's list).

    out_dst: str.
        The output vector file path.

    Optional
    --------
    **kwargs
        Other parameters passed to translate.

    Returns
    --------
    Layer
        The result.

    Examples
    --------
    >>> from gma import etools, gio, sample_data
    >>> ly = gio.open_vector(sample_data.path('counties'))
    >>> merged = etools.merge([ly, ly], 'counties_merged.gpkg')
    >>> print(len(merged))
    12
    '''

    layers = []
    for ly in _bs.tools.keep_iterable(in_srcs):
        if isinstance(ly, _ly.Layer):
            layers.append(ly)
        else:
            if isinstance(ly, _gdb.GeoDatabase):
                gdb = ly
            else:
                gdb = _gdb.open_file(ly, flag = 0|4)
            for l in gdb.iteritems('Layer'):
                layers.append(l)

    if layers:
        ly0 = layers[0]
        mlayers = [ly0._norm_mlayer_(mly) for mly in layers[1:]]
        vrt_ds = _vrt.VRTGeoDatabase()
        vrt_ds.union_layer(ly0, *mlayers)
        kwargs['out_dst'] = out_dst
        glayer = vrt_ds.open_vector(**kwargs)
        return glayer
    else:
        raise _bs.error.FieldError('Inputs is empty!')

