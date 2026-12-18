# -*- coding: utf-8 -*-
"""
气象指数。
"""

from . import np, to_numeric_array, to_num_arrays_with_same_shape

class MoistureIndex:
    ''' 降水-蒸散 指数 '''
    def __init__(self, pre, et0, axis = None):

        ## 初始化计算数据
        self._pre, self._et0 = to_num_arrays_with_same_shape(pre, et0)
        if axis is None:
            self._pre = self._pre.flatten()
            self._et0 = self._et0.flatten()
            self._base_axis = 0
        else:
            self._base_axis = axis
            self._pre = self._pre.swapaxes(0, self._base_axis)
            self._et0 = self._et0.swapaxes(0, self._base_axis)

        self._shape = self._pre.shape

    def CWDI(self, weights = [0.1, 0.15, 0.2, 0.25, 0.3], duration_per_weight = 10):

        weights = to_numeric_array(weights).flatten()

        ## 确定每个计算单元所需的数据长度（0轴上）
        x_len = len(weights) * duration_per_weight

        ## 输出数组
        res = np.full(self._shape, np.nan)

        ## 循环 x_len 次，计算每个位置的结果
        for i in range(x_len):

            ## 每 x_len 个数据为一组，末尾不足 x_len 的数据本轮计算时被丢弃
            d_num = (self._shape[0] - i) % x_len
            d_end = self._shape[0] - d_num
            c_pre, c_et0 = self._pre[i:d_end], self._et0[i:d_end]
            
            ## 每 duration_per_weight 个数据为一组，计算累加值，以及i_cwdi
            new_shape = (c_pre.shape[0] // duration_per_weight, duration_per_weight, 
                        *c_pre.shape[1:])
            c_pre = c_pre.reshape(new_shape).sum(axis = 1)
            c_et0 = c_et0.reshape(new_shape).sum(axis = 1)
            i_cwdi = (1 - c_pre / c_et0) * 100
            i_cwdi[i_cwdi < 0] = 0

            ## 每 len(weights) 个数据为一组，计算 cwdi
            i_cwdi = i_cwdi.reshape(i_cwdi.shape[0] // len(weights), len(weights), *i_cwdi.shape[1:])
            d_weights = weights[None, :, *([None] * (i_cwdi.ndim - 2))]
            cwdi = (i_cwdi * d_weights).sum(axis = 1)

            res[(i + x_len - 1)::x_len] = cwdi

        return res.swapaxes(0, self._base_axis)
    
class PreIdx:
    ''' 降水 指数 '''
    def __init__(self, pre, axis = None):

        ## 初始化计算数据
        self._pre = to_num_arrays_with_same_shape(pre)
        if axis is None:
            self._pre = self._pre.flatten()
            self._base_axis = 0
        else:
            self._base_axis = axis
            self._pre = self._pre.swapaxes(0, self._base_axis)
        self._shape = self._pre.shape
        
    
    def SWAP(self, ):
        ''''''
        
        
    
def CWDI(pre, etc, axis = None, weights = [0.1, 0.15, 0.2, 0.25, 0.3], duration_per_weight = 10):
    '''
    Calculate Crop Water Deficit Index.
    
    Parameters
    ----------
    pre: array. 
        Precipitation (mm).
        
    etc: array. 
        Crop water requirements (mm).

    **Optional
    ----------
    axis = int. Default None. 
        Calculation axis. If not set (None), multidimensional data will be expanded to 1 dimension for calculation.

    weights = list. Default [0.1, 0.15, 0.2, 0.25, 0.3].
        Weighting factors. The length of weights determines the number of weighting factors, and the sum of weights 
        should be 1. Date from oldest to newest.

    duration_per_weight = int. Default 10. 
        The length of water deficit corresponding to each weighting factor.
    
    *Note: The data used in calculating each CWDI is len(weights) × duration_per_weight.

    Returns
    ----------
    Type: array(%).
    
    References
    ----------
    Li Chongrui, You Songcai, Wu Yongfeng, Wang Yihao. Improved crop water deficit index for monitoring 
    drought disaster change process of spring maize in the Northeast China[J]. 
    Transactions of the Chinese Society of Agricultural Engineering (Transactions of the CSAE), 
    2019, 35(21): 175-185. DOI: 10.11975/j.issn.1002-6819.2019.21.021
    
    '''

    return MoistureIndex(pre, etc, axis).CWDI(weights, duration_per_weight)
    