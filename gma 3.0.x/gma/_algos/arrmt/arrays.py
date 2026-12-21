# -*- coding: utf-8 -*-
'''
数组底座：数值化、掩膜处理、形状校验与轴序号解析。
'''

from . import np, error, keep_iterable, pd


def to_numeric_array(data):
    '''强制转换为数值数组，无法转换的值记为 nan。'''
    if isinstance(data, (pd.DataFrame, pd.Series)):
        data = data.values
    elif isinstance(data, np.ndarray) is False:
        data = np.array(data)

    def is_numpy_num(data):
        # 检查是否为数组
        if isinstance(data, np.ndarray) is False:
            return False
        dtype = data.dtype
        if dtype.kind in ('i', 'f', 'c'):
            return True
        else:
            return False

    if is_numpy_num(data) is False:
        shape = data.shape
        data = pd.to_numeric(data.ravel(), errors = 'coerce').reshape(shape)

    if data.ndim < 1:
        data = np.atleast_1d(data)

    return data


def _unmask_values_(data):
    '''掩膜数组按缺失处理：被掩位置置为 nan，整型提升为浮点。'''
    if np.ma.isMaskedArray(data) is False:
        return data

    return np.ma.filled(data.astype(float), np.nan)


def to_arrays(*args):
    '''初始化数组数据。'''
    datas = [to_numeric_array(d) for d in args]
    if len(args) == 1:
        return datas[0]
    else:
        return datas


def to_num_arrays_with_same_shape(*args):
    '''初始化数组数据：校验形状一致后沿第 0 轴堆叠。
    返回的是形如 (n_arrays, ...) 的单个数组，可直接按行解包，
    因此调用方应写成 real, pred = to_num_arrays_with_same_shape(real, pred)。
    '''
    datas = [to_numeric_array(d) for d in args]
    shapes = [d.shape for d in datas]
    if len(set(shapes)) != 1:
        raise error.ParameterError(
            f'The data involved in the calculation must have the '
            f'same shape! ' f'Input shape: {shapes}!')
    return np.array(datas)


def axis_init(data, axis):
    '''单轴初始化：None 表示把数据压平为 1 维后沿第 0 轴计算，只接受单个轴。'''
    data = to_numeric_array(data)

    if axis is None:
        return data.flatten(), 0

    if isinstance(axis, (int, np.integer)) is False:
        raise error.ParameterError(
            f'Only a single axis is supported! Set value: {axis}!')

    axis = int(axis)
    if (-data.ndim <= axis < data.ndim) is False:
        raise error.ParameterError(f'Axis index is out of range! Set value: {axis}!')

    return data, axis


def axes_init(data, axis):
    '''多轴初始化：None 表示全部轴，也可给单个轴或多轴序列，返回升序轴序号。'''
    data = to_numeric_array(data)

    if axis is None:
        return data, np.arange(data.ndim)

    items = keep_iterable(axis)
    for item in items:
        if isinstance(item, (int, np.integer)) is False:
            raise error.ParameterError(f'Axis must be an integer! Set value: {item}!')

    axes = np.unique(np.asarray(items).astype(np.int32))
    ax_ranges = np.arange(-data.ndim, data.ndim)
    errors = [int(ax) for ax in axes if ax not in ax_ranges]
    if errors:
        raise error.ParameterError(errors = errors, all_sels = ax_ranges.tolist())

    # 负轴序号统一改为正序
    return data, np.where(axes < 0, axes + data.ndim, axes)
