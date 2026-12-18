# -*- coding: utf-8 -*-
"""
空间杂项计算。
"""
from . import pd, np, env, init_points, Dataset, Layer, Feature, Geometry

def extract_values(points, in_ds):
    '''
    Extracting data from raster dataset based on point coordinates.

    Parameters
    ----------
    points: list, tuple or array.
        The X (longitude), Y (latitude) coordinates of the point to be transformed. 
        
    in_ds: Dataset.
        A gma raster dataset.

    Returns
    ----------
    Type: DataFrame.

    '''
    
    if isinstance(in_ds, Dataset) is False:
        raise TypeError('Please enter a gma Dataset.')
    
    points = init_points(points)   

    bands = in_ds.shape[0]
    bands_list = [f'Band_{b}' for b in range(1, bands + 1)]

    env.AlgorithmProgress(0)
    values = in_ds.extract_values(points)
    env.AlgorithmProgress(1)

    out = pd.DataFrame(points, columns = ['X', 'Y'])
    for i, band in enumerate(bands_list):
        out[band] = values[:, i]

    return out
        
def zonal_statistics(in_ly, in_ds, agg_fun = np.sum):
    '''
    Statistics by region according to Features.

    Parameters
    ----------
    in_ly: Layer.
        A gma vector layer.
    
    in_ds: Dataset.
        A gma raster dataset.

    **Optional
    ----------
    agg_fun = def. Default np.sum.
        Calculate functions. For Example:

        ```
        def func(in_ar):
            return in_ar.mean()
            
        agg_fun = func
        ```
        
        in_ar: Input NumPy arrays with region shape and a masked use in_ds nodata.

    Returns
    ----------
    Type: DataFrame.

    '''
    
    if isinstance(in_ly, Layer):
        pass
    elif isinstance(in_ly, (Feature, Geometry)):
        in_ly = [in_ly]
    else:
        raise TypeError('Please enter a gma Layer, Feature or Geometry.')
    
    if isinstance(in_ds, Dataset) is False:
        raise TypeError('Please enter a gma Dataset.')
    
    index = []
    datas = []

    # 进度条用
    l = len(in_ly)
    env.AlgorithmProgress(0)

    for i, ft in enumerate(in_ly):
        
        clip_ds = in_ds.clip(ft)
        ar = clip_ds.to_numpy(mask_nodata = True)
        index.append(ft.fid)
        datas.append(agg_fun(ar))

        env.AlgorithmProgress((i + 1) / l) # 进度条用

    out = pd.DataFrame(datas, columns = ['statistics'], index = index)

    return out