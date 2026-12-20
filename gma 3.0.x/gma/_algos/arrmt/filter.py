# -*- coding: utf-8 -*-
"""
邻域运算：聚合、普通滤波与高斯滤波。
"""

from . import (np, partial, error, env, _ndi, to_numeric_array, _unmask_values_,
               axes_init)

def _gauss_kernel_(size = 3, k_ndim = 2, sigma = 1, ns_range = 3):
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

def _get_operation_fun_(fun_name = 'Mean'):
    '''确定运算函数'''
    
    numpy_funs = ['Mean', 'Max', 'Min', 'Sum', 'Median']

    if fun_name.capitalize() in numpy_funs:
        fun = getattr(np, f'nan{fun_name.lower()}')
    else:
        raise error.ArrmtError(errors = fun_name, all_sels = numpy_funs)
             
    return fun

class FilterBase:
    
    def __init__(self, data, size = 3, nodata = None, axis = None):
        '''初始化数据核'''
        # 掩膜数组的掩膜位置按缺失处理，不再把被掩值的原值当数据
        self._data = _unmask_values_(to_numeric_array(data))

        if self._data.size == 0:
            raise error.ArrmtError('The input data is empty!')

        # 标记数据类型、形状、维度
        self._dtype = self._data.dtype  
        self._shape = self._data.shape
        self._ndim = self._data.ndim
        
        # 初始化参数
        if isinstance(size, (int, np.integer)) is False or size < 1:
            raise error.ArrmtError(f'The kernel size must be a positive integer! Set value: {size}!')
        self._size = int(size)
        self._adj_nodata_(nodata)
        self._adj_axis_(axis)
         
    def _adj_axis_(self, axis):
        '''初始化轴：None 表示全部轴''' 
        self._axis = axes_init(self._data, axis)[1]

    def _adj_nodata_(self, nodata):
        '''适应 NoData：None 表示不设缺失值，只有 nan 视为缺失'''
        if nodata is None:
            # 不再把 dtype 上限当作缺失值，避免 uint8 的 255 被静默丢弃
            self._nodata = np.nan
        elif isinstance(nodata, (int, float, np.integer, np.floating)):
            self._nodata = nodata
        else:
            raise error.ArrmtError('NoData must be a real number!')
               
    def _padding_data_(self, position = 'Both', use_for = 'Aggregate', mode = 'Edge'):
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
        re_kernel = kwargs.get('re_kernel', None)
        is_agg = kwargs.get('agg', False)

        if np.isnan(self._nodata):
            ma = partial(np.ma.masked_invalid)
        else:
            ma = partial(np.ma.masked_values, value = self._nodata)

        block_size = env.Arrmt.get('filter.block_size', 1e8)
        l = max(int(np.ceil(block_size / np.prod(cd.shape[1:]))), 1)

        # 均值、求和、中位数以及浮点核的运算会产生小数，整型输入需提升为浮点，避免截断
        funn = fun.__name__
        out_dtype = self._dtype
        if out_dtype.kind not in ('f', 'c'):
            if funn in ('nanmean', 'nansum', 'nanmedian') or re_kernel is not None:
                out_dtype = np.promote_types(self._dtype, np.float32)

        res = np.zeros(cd.shape[:self._ndim], dtype = out_dtype)

        ax = tuple(np.arange(-len(self._axis), 0).tolist())

        # 缺失值判定依据：滤波看中心像素，聚合看整块是否全部缺失
        if is_agg:
            center = None
        else:
            center = (slice(None),) * self._ndim + (self._size // 2,) * self._axis.size

        #### 处理一下 uint8 报错问题
        if funn[-3:] in ['min', 'max']:
            np_dt = cd.dtype
            if np_dt.kind == 'u':
                cd = cd.astype(np.int32)

        for i in np.arange(0, cd.shape[0], l):
            # 掩膜在乘核之前完成，避免缺失值被核系数改变后漏检
            masked_ar = ma(cd[i:i+l], copy = False)
            if re_kernel is not None:
                masked_ar = masked_ar * re_kernel

            ra = fun(masked_ar, axis = ax)

            loc = np.ma.getmaskarray(ra)
            if center is None:
                loc = loc | np.ma.getmaskarray(masked_ar).all(axis = ax)
            else:
                loc = loc | np.ma.getmaskarray(masked_ar)[center]

            res[i:i+l] = np.where(loc, self._nodata, np.ma.getdata(ra))

        return res

class FilterOperation(FilterBase):
    
    def __init__(self, data, size = 3, nodata = None, axis = None, edge_exp_mode = 'Edge'):
        '''初始化数据核'''
        super().__init__(data, size, nodata, axis)
        
        self._edge_exp_mode = edge_exp_mode
        
    def _tran_data_(self, pos = None, use_for = 'Filter'):
        '''修改数据维度'''
        # 填充数据
        if pos is None:
            pos = 'Front' if self._size % 2 == 0 else 'Both'

        cd = self._padding_data_(pos, use_for, self._edge_exp_mode)

        # 转换数据
        cd = np.lib.stride_tricks.sliding_window_view(cd, window_shape = [self._size] * self._axis.size,
                                                      axis = self._axis)
        
        return cd
           
    def _check_odd_(self):
        '''滤波窗口尺寸必须为正奇数'''
        if self._size % 2 != 1:
            raise error.ArrmtError(f'The filter kernel size must be a positive odd integer! Set value: {self._size}!')

    def _gauss_separable_(self, sigma = 1, ns_range = 1):
        '''无缺失值时的高斯滤波：核可分离，逐轴做一维卷积'''
        x = np.linspace(-ns_range * sigma, ns_range * sigma, self._size)
        k = np.exp(-(x ** 2) / (2 * sigma ** 2))
        k = k / k.sum()

        if self._dtype.kind == 'c':
            compute_dtype = np.complex128
        else:
            compute_dtype = np.float64
        out_dtype = self._dtype if self._dtype.kind in ('f', 'c') else np.promote_types(self._dtype, np.float32)

        res = self._data.astype(compute_dtype)
        for ax in self._axis:
            res = _ndi.convolve1d(res, k, axis = int(ax), mode = 'nearest')

        return res.astype(out_dtype)

    def general(self, method = 'Mean'):
        '''普通滤波。'''
        self._check_odd_()

        if self._shape == () or self._size == 1:
            return self._data.copy()
        
        fun = _get_operation_fun_(method)
        
        cd = self._tran_data_()

        # 掩膜并计算结果
        res = self._cal_(fun, cd)
        return res
    
    def gauss(self, sigma = 1, ns_range = 1):
        '''高斯滤波。'''
        self._check_odd_()

        if self._shape == () or self._size == 1:
            return self._data.copy()

        # 无缺失值且边缘按复制扩展时走可分离路径：一维卷积逐轴串联与整核卷积等价
        if self._edge_exp_mode == 'Edge' and np.isnan(self._nodata) \
           and not np.isnan(self._data).any():
            return self._gauss_separable_(sigma, ns_range)
        
        fun = _get_operation_fun_('Sum')
        
        # 生成高斯核
        gk = _gauss_kernel_(self._size, self._axis.size, sigma, ns_range)
        
        ## 归一化高斯核并扩展高斯核维度
        gk = np.expand_dims(gk / gk.sum(), tuple(np.arange(self._ndim)))

        cd = self._tran_data_()
        
        res = self._cal_(fun, cd, re_kernel = gk) 
        return res
  
    def aggregate(self, method = 'Max'):
        '''聚合。'''

        if self._shape == () or self._size == 1:
            return self._data.copy()
        
        fun = _get_operation_fun_(method)

        cd = self._tran_data_('Back', 'Aggregate')

        # 聚合窗口互不重叠，按步长取各块
        sel = tuple(slice(None, None, self._size) if n in self._axis else slice(None) for n in range(self._ndim))
        cd = cd[sel]

        # 掩膜并计算结果
        res = self._cal_(fun, cd, agg = True)

        return res
