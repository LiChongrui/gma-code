# -*- coding: utf-8 -*-
'''空间数据提取与分区统计。'''

from . import pd, np, env, error, init_points, Dataset, Layer, Feature, Geometry

## 分区统计的默认聚合函数
DEFAULT_AGG = np.sum


def extract_values(points, in_ds, crs = None):
    '''按点提取栅格值，返回 X、Y 与各波段构成的表'''

    if isinstance(in_ds, Dataset) is False:
        raise error.LayerError(f'in_ds must be a gma Dataset! Got '
            f'{type(in_ds).__name__}.')

    env.AlgorithmProgress(0)
    values = in_ds.extract_values(points, crs)
    env.AlgorithmProgress(1)

    bands = [f'Band_{b}' for b in range(1, values.shape[1] + 1)]
    out = pd.DataFrame(init_points(points), columns = ['X', 'Y'])
    out[bands] = values

    return out


def zonal_statistics(in_ly, in_ds, agg_fun = DEFAULT_AGG):
    '''按要素裁剪栅格后聚合，返回以要素 fid 为索引的统计表（多波段一并聚合）'''

    if isinstance(in_ly, (Feature, Geometry)):
        in_ly = [in_ly]
    elif isinstance(in_ly, Layer) is False:
        raise error.LayerError(f'in_ly must be a gma Layer, Feature or Geometry! '
            f'Got {type(in_ly).__name__}.')

    if isinstance(in_ds, Dataset) is False:
        raise error.LayerError(f'in_ds must be a gma Dataset! Got '
            f'{type(in_ds).__name__}.')

    l = len(in_ly)
    if not l:
        env.AlgorithmProgress(1)
        return pd.DataFrame([], columns = ['statistics'], index = [])

    index = []
    datas = []
    env.AlgorithmProgress(0)

    for i, ft in enumerate(in_ly):
        clip_ds = in_ds.clip(ft)
        try:
            ar = clip_ds.to_numpy(mask_nodata = True)
        finally:
            clip_ds._close_()

        index.append(getattr(ft, 'fid', i)) # 裸 Geometry 没有 fid，用序号兜底
        datas.append(np.ma.filled(agg_fun(ar), np.nan))
        env.AlgorithmProgress((i + 1) / l)

    return pd.DataFrame(datas, columns = ['statistics'], index = index)
