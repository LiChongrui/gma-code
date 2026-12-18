# -*- coding: utf-8 -*-
"""
一些数学运算的相关算法。
"""

from . import np, partial, error, dtypes, to_numeric_array, keep_iterable

def gauss_kernel(size = 3, k_ndim = 2, sigma = 1, ns_range = 3):
    '''生成指定维度的高斯核'''
    
    # 确定高斯分布范围
    s_sigma = ns_range * sigma
    
    # 生产高斯核坐标
    x = [np.linspace(-s_sigma, s_sigma, size)] * k_ndim
    xs = np.meshgrid(*x)#, sparse = True)
    
    s = (np.array(xs) ** 2).sum(axis = 0)
    # 生产高斯核
    gauss = 1 / (2 * np.pi * sigma ** 2) * np.exp(-s / (2 * sigma ** 2))
    
    return gauss

def get_operation_fun(fun_name = 'Mean'):
    '''确定运算函数'''
    
    numpy_funs = ['Mean', 'Max', 'Min', 'Sum', 'Median']

    if fun_name.capitalize() in numpy_funs:
        fun = eval(f'np.nan{fun_name.lower()}')
    else:
        raise error.ArrmtError(errors = fun_name, all_sels = numpy_funs)
             
    return fun

class KernelUtils:
    
    def __init__(self, data, size = 3, nodata = None, axis = None):
        '''初始化数据核'''
        self._data = to_numeric_array(data)   
        
        # 标记数据类型、形状、维度
        self._dtype = self._data.dtype  
        self._shape = self._data.shape
        self._ndim = self._data.ndim
        
        # 初始化参数
        self._size = size
        self._adj_nodata_(nodata)
        self._adj_axis_(axis)
         
    def _adj_axis_(self, axis):
        '''初始化轴''' 
        if axis is None:
            self._axis = np.arange(self._ndim)            
        else:
            ax_ranges = np.arange(-self._ndim, self._ndim)
            axis = np.unique(np.int32(keep_iterable(axis)))

            errors = [ax for ax in axis if ax not in ax_ranges]
            if errors:
                raise error.ArrmtError(errors = errors, all_sels = ax_ranges)
          
            # 修改轴序号为正序
            self._axis = np.where(axis < 0, axis + self._ndim, axis)

    def _adj_nodata_(self, nodata):
        '''适应 NoData '''
        if isinstance(nodata, (int, float)):
            self._nodata = nodata
        elif nodata is None:
            self._nodata = dtypes.get_default_nodata_value(self._dtype)
        else:
            raise error.ArrmtError('NoData must be a real number!')
               
    def padding_data(self, position = 'Both', use_for = 'Aggregate', mode = 'Edge'):
        '''填充数据'''
        if use_for.capitalize() == 'Aggregate':
            l = self._size - 1
        else:
            l = self._size // 2
            
        # 填充位置
        if position == 'Both':
            pwl = l
        elif position == 'Front':
            pwl = [l, 0]
        elif position == 'Back':
            pwl = [0, l]
        else:
            raise error.ArrmtError('Only three types of data filling are supported: Both, Front and Back!')

        # 填充方法
        if isinstance(mode, (int, float)):
            mode = {'mode':'constant', 'constant_values': mode}
        else:
            all_modes = ['Edge', 'Linear_Ramp', 'Maximum', 'Mean', 'Median', 'Minimum', 'Reflect', 'Symmetric', 'Wrap', 'Empty']
            mode = mode.lower()
            for s_mode in all_modes:
                if mode == s_mode.lower():
                    mode = {'mode': mode}
                    break
            if not isinstance(mode, dict):
                raise error.ArrmtError(errors = mode, all_sels = all_modes)
            
        # 确定填充数量
        pw = np.array([(0,0)] * self._ndim)
        pw[self._axis] = pwl
 
        return np.pad(self._data, pw, **mode)

    def _cal_(self, fun, cd, **kwargs):
        '''分块运算'''
        ## 计算块数
        if 're_kernel' in kwargs:
            re_kernel = kwargs['re_kernel']
        else:
            re_kernel = 1

        if np.isnan(self._nodata):
            ma = partial(np.ma.masked_invalid)
        else:
            ma = partial(np.ma.masked_values, value = self._nodata)

        l = np.ceil(1e8 / np.prod(cd.shape[1:])).astype(np.int32)
        res = np.zeros(cd.shape[:self._ndim], dtype = self._dtype)

        ax = tuple(np.arange(-len(self._axis), 0).tolist())

        #### 处理一下 uint8 报错问题
        funn = fun.__name__
        if funn[-3:] in ['min', 'max']:
            np_dt = cd.dtype
            if np_dt.kind == 'u':
                cd = cd.astype(np.int64)

        for i in np.arange(0, cd.shape[0], l):
            masked_ar = ma(cd[i:i+l] * re_kernel, copy = False)
            ra = fun(masked_ar, axis = ax)
            if masked_ar.mask.ndim != False:
                sli = np.array([':'] * self._ndim)
                sli = np.append(sli, [f'{self._size // 2}'] * self._axis.size)
                loc = eval(f'masked_ar.mask[{",".join(sli)}]')
                res[i:i+l] = np.where(loc, self._nodata, ra)
            else:
                res[i:i+l] = ra

            
        return res

class FilterOperation(KernelUtils):
    
    def __init__(self, data, size = 3, nodata = None, axis = None, edge_exp_mode = 'Edge'):
        '''初始化数据核'''
        super().__init__(data, size, nodata, axis)
        
        self._edge_exp_mode = edge_exp_mode
        
    def _tran_data_(self, pos = None, use_for = 'Filter'):
        '''修改数据维度'''
        # 填充数据
        if pos is None:
            pos = 'Front' if self._size % 2 == 0 else 'Both'

        cd = self.padding_data(pos, use_for, self._edge_exp_mode)

        # 转换数据
        cd = np.lib.stride_tricks.sliding_window_view(cd, window_shape = [self._size] * self._axis.size,
                                                      axis = self._axis)
        
        return cd
           
    def general(self, method = 'Mean'):
        '''普通滤波。'''
        
        if self._shape == () or self._size == 1:
            return self._data.copy()
        
        fun = get_operation_fun(method)
        
        cd = self._tran_data_()

        # 掩膜并计算结果
        res = self._cal_(fun, cd)
        return res
    
    def gauss(self, sigma = 1, ns_range = 1):
        '''高斯滤波。'''
        if self._shape == () or self._size == 1:
            return self._data.copy()
        
        fun = get_operation_fun('Sum')
        
        # 生成高斯核
        gk = gauss_kernel(self._size, self._axis.size, sigma, ns_range)
        
        ## 归一化高斯核并扩展高斯核维度
        gk = np.expand_dims(gk / gk.sum(), tuple(np.arange(self._ndim)))

        cd = self._tran_data_()
        
        res = self._cal_(fun, cd, re_kernel = gk) 
        return res
  
    def aggregate(self, method = 'Max'):
        '''聚合。'''

        if self._shape == () or self._size == 1:
            return self._data.copy()
        
        fun = get_operation_fun(method)

        cd = self._tran_data_('Back', 'Aggregate')

        sli = [f'::{self._size}' if n in self._axis else ':' for n in range(self._ndim)] 
        cd = eval(f'cd[{",".join(sli)}]')

        # 掩膜并计算结果
        res = self._cal_(fun, cd)

        return res


def aggregate(data, size = 3, nodata = None, axis = None, method = 'Max'):
    '''
    Aggregate array.

    Parameters
    ----------
    data: array.
        Data to be calculated.

    **Optional
    ----------
    size = int. Default 3. 
        Zoom factor. The output array is scaled by a factor of size.
    
    nodata = float. Default None. 
        Invalid value in input array. This value will not participate in the aggregation 
        calculation and is automatically set by default (None).
    
    axis = int or list. Default None. 
        Calculation axis. Automatically expand to all axis by default (None).
    
    method = str. Default 'Max'. 
        Aggregation method. Indicate how the value of each output cell is determined. 
        Supported methods include:
    
        'Mean', 'Max', 'Min', 'Sum', 'Median'.
        
    Returns
    ----------
    Type: array.
           
    '''
    
    return FilterOperation(data, size, nodata, axis).aggregate(method)

def general_filter(data, size = 3, nodata = None, axis = None, edge_exp_mode = 'Edge', method = 'Mean'):
    '''
    Apply a general filter to an array.

    Parameters
    ----------
    data: array.
        Data to be calculated.

    **Optional
    ----------
    size = int. Default 3. 
        Filter kernel size.
    
    nodata = float. Default None. 
        Invalid value in input array. This value will not participate in the aggregation 
        calculation and is automatically set by default (None).
    
    axis = int or list. Default None. 
        Calculation axis. Automatically expand to all axis by default (None).
    
    edge_exp_mode = str or float. Default 'Edge'. 
    
        Edge data scaling method. Supported methods include:
    
        'Edge', 'Linear_Ramp', 'Maximum', 'Mean', 'Median', 'Minimum',            
        'Reflect', 'Symmetric', 'Wrap', 'Empty'.
        
        *If the configuration is a constant, it will be extended with this constant.
        
    method = str. Default 'Mean'. 
        Indicate how the value of each output cell is determined. Supported methods include:
    
        'Mean', 'Max', 'Min', 'Sum', 'Median'.
        
    Returns
    ----------
    Type: array.
           
    '''
    
    return FilterOperation(data, size, nodata, axis, edge_exp_mode).general(method)

def gauss_filter(data, size = 3, nodata = None, axis = None, edge_exp_mode = 'Edge', sigma = 1, ns_range = 1):
    '''
    Apply a gaussian filter to an array.

    Parameters
    ----------
    data: array.
        Data to be calculated.

    **Optional
    ----------
    size = int. Default 3. 
        Filter kernel size.
    
    nodata = float. Default None. 
        Invalid value in input array. This value will not participate in the aggregation 
        calculation and is automatically set by default (None).
    
    axis = int or list. Default None. 
        Calculation axis. Automatically expand to all axis by default (None).
    
    edge_exp_mode = str or float. Default 'Edge'. 
    
        Edge data scaling method. Edge value expansion ('Edge') is used by default. 
        Supported methods include:
    
        'Edge', 'Linear_Ramp', 'Maximum', 'Mean', 'Median', 'Minimum',            
        'Reflect', 'Symmetric', 'Wrap', 'Empty'.
        
        *If the configuration is a constant, it will be extended with this constant.
    
    sigma = float. Default 1. 
        Generates the standard deviation of the Gaussian filter kernel.
    
    ns_range = float. Default 1. 
        The range to generate the Gaussian filter kernel. Defaults to within ± 1 standard 
        deviation of a Gaussian distribution.
        
    Returns
    ----------
    Type: array.
           
    '''
    
    return FilterOperation(data, size, nodata, axis, edge_exp_mode).gauss(sigma, ns_range)