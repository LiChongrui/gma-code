# -*- coding: utf-8 -*-
"""
一些数学运算的相关算法。
"""

from .base import np, pd, error, to_numeric_array, axis_init, keep_iterable
    
def fill_nodata(data, nodatas = None, method = 'linear', axis = None, **kwargs):
    '''对缺失值或异常值值进行【插补】。'''
    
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

    data = _fill_(df_data).to_numpy()
    if len(shape) >= 2:
        data = np.swapaxes(data.reshape(s0), 0, axis)
    data = data.reshape(shape)
   
    return data
