# -*- coding: utf-8 -*-
"""
一些数学运算的相关算法。
"""

from . import np, pd, error, to_numeric_array, axis_init, keep_iterable
    
def fill_nodata(data, nodatas = None, method = 'linear', axis = None, **kwargs):
    '''
    Interpolate missing or abnormal values.

    Parameters
    ----------
    data: list, tuple, Series, DataFrame or array. 
        Data to be filled.

    **Optional
    ----------
    nodatas = float or list. Default None.
        Flags missing values that need to be filled. Can be a number (float) or a list of numbers (list). 

        Note: 1. When nodatas is a list, all values in the list will be interpolated. 
        2. The original NAN, INF, strings that cannot be converted into numbers and other abnormal values 
        in the data will also be interpolated.

    method = str. Default 'linear'.
        Interpolation method. Supported methods include: 

        'index', 'values', 'pad', 'nearest', 'zero', 'slinear', 'quadratic', 'cubic', 'spline',
        'barycentric', 'polynomial', 'from_derivatives', 'krogh', 'piecewise_polynomial','pchip', 'akima', 
        'cubicspline', 'linear'.

    axis = int. Default None. 
        Axis used for data interpolation. By default (None), if the data is less than 3 dimensions, the first
        dimension is the axis; if the data is higher than 3 dimensions, the penultimate dimension is the axis.

    **kwargs. Additional arguments to pass to the interpolation function.
        For example: method is 'polynomial' or 'spline', you need to set order (order), the default order is 3.

    Returns
    ----------
    Type: Series, DataFrame returns the input type; list, tuple, array returns an array.

    '''
    
    # 格式化填充值
    nodatas = keep_iterable(nodatas) if nodatas else [np.inf]
    nodatas = np.unique(to_numeric_array(nodatas))

    data, axis = axis_init(data, axis)
    dtype = data.dtype
    if dtype.kind in ('i', 'c'):
        data = data.astype(float)   
    data[np.isin(data, nodatas)] = np.nan

    shape = data.shape
    if data.ndim >= 2:
        data = np.swapaxes(data, 0, axis)
        s0 = data.shape
        data = data.reshape((s0[0], np.prod(s0[1:])))

    df_data = pd.DataFrame(data)
    
    # 格式化边缘值填充方法
    ld = 'forward' if method == 'pad' else 'both'
  
    def _fill_(df):
        # 对 polynomial 和 spline 插值方法初始化阶数
        if method in ['polynomial', 'spline']:
            if 'order' not in kwargs:          
                kwargs['order'] = 3     
            try:
                df = df.interpolate(method = method, limit_direction = ld, **kwargs)
            except Exception as E:
                raise error.ArrmtError(str(E)) from None          
        else:
            df = df.interpolate(method = method, limit_direction = ld)
                       
        # 格式化边缘数据
        if df.isna().values.any() == True:
            df = df.ffill()
            df = df.bfill()

        return df

    data = _fill_(df_data).to_numpy(copy = True)

    if len(shape) >= 2:
        data = np.swapaxes(data.reshape(s0), 0, axis)
    data = data.reshape(shape)

    return data
