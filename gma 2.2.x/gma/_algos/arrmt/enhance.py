# -*- coding: utf-8 -*-

from .base import np

class EnData:

    def __init__(self, data, ignore_value = None):

        if ignore_value is None:
            self._data = np.ma.masked_array(data)
            self._ignore_value = None
        else:
            if not np.isfinite(ignore_value):
                self._data = np.ma.masked_invalid(data)
            else:
                self._data = np.ma.masked_values(data, ignore_value)
                
            self._ignore_value = ignore_value

        self._dtype = self._data.dtype

class Stretch(EnData):
    '''数据拉伸'''
    def __init__(self, data, min_label = None, max_label = None, ignore_value = None):

        super().__init__(data, ignore_value)
            
        if max_label is None:
            self._max_label = np.nanmax(self._data)
        else:
            self._max_label = max_label
            
        if min_label is None:
            self._min_label = np.nanmin(self._data)
        else:
            self._min_label = min_label
        
    def _linear_(self, vmin, vmax):
        '''线性拉伸'''

        out = (self._data - vmin) / (vmax - vmin) * (self._max_label - self._min_label) + self._min_label   
        
        out = np.clip(out, self._min_label, self._max_label)
            
        return out.data.astype(self._dtype)
        
    def percentage(self, min_per = 5, max_per = 95):
        '''百分比截断。'''

        sel_d = self._data.data[~self._data.mask]

        vmin = np.nanpercentile(sel_d, min_per)
        vmax = np.nanpercentile(sel_d, max_per)
        
        return self._linear_(vmin, vmax)
    
    def std(self, num_of_std = 2):
        '''标准差拉伸'''
        
        vmean = np.nanmean(self._data)
        vstd = np.nanstd(self._data)

        return self._linear_(vmean - vstd * num_of_std, vmean + vstd * num_of_std)
    
    def max_min(self, vmin = None, vmax = None):
        '''最大值最小值。'''
        vmin = np.nanmin(self._data) if vmin is None else vmin
                                  
        vmax = np.nanmax(self._data) if vmax is None else vmax
  
        return self._linear_(vmin, vmax)
    
    def hist_equalize(self, bins = 256):
        '''直方图均衡化。'''
        
        data = self._data.data[~self._data.mask]
        
        hist, bin_edges = np.histogram(data, bins)
        # 计算归一化累积直方图
        data_cdf = hist.cumsum()
        data_cdf = data_cdf / data_cdf[-1]
        
        # 计算直方图中心
        bin_centers = bin_edges[:-1] + (bin_edges[1] - bin_edges[0]) * 0.5
        out_temp = np.interp(data.flat, bin_centers, data_cdf)
        
        # 缩放数据到指定范围
        out_temp = out_temp * (self._max_label - self._min_label) + self._min_label  

        if self._ignore_value:
            out = self._data.data.copy() 
            out[~self._data.mask] = out_temp
        else:
            out = out_temp.reshape(self._data.shape)
        
        return out.astype(self._dtype)
    
class Correction(EnData): 
    '''数据矫正。'''
    
    def __init__(self, data, constant = 1, ignore_value = None):    

        super().__init__(data, ignore_value)

        self._constant = constant

        self._vmax = np.nanmax(self._data)
        self._vmin = np.nanmin(self._data)
        
        self._vrange = self._vmax - self._vmin
    
    def gamma(self, v = 1):
        '''伽马变换。'''
        
        if self._dtype is np.uint8:
            lut = (255 * self._constant * (np.linspace(0, 1, 256) ** v))
            lut = np.minimum(lut, 255).astype('uint8')
            out = lut[self._data]
        else:
            out = (self._constant * np.power((self._data - self._vmin) / self._vrange, v) * self._vrange + self._vmin)
            
        if self._ignore_value is not None:
            out[self._data.mask] = self._ignore_value

        return out.data.astype(self._dtype)
    
    def log(self, inverse = False):
        '''对数变换。'''

        if inverse:
            out = (2 ** ((self._data - self._vmin) / self._vrange) - 1) * self._vrange * self._constant + self._vmin
        else:
            out = np.log2(1 + (self._data - self._vmin) / self._vrange) * self._vrange * self._constant + self._vmin
            
        if self._ignore_value is not None:
            out[self._data.mask] = self._ignore_value

        return out.data.astype(self._dtype)
    
    def sigmoid(self, inverse = False, cutoff = 0.5):  
        '''S型曲线函数变换。'''        
   
        if inverse:
            out = (1 - 1 / (1 + np.exp(self._constant * (cutoff - (self._data - self._vmin) / self._vrange)))) * self._vrange + self._vmin
        else:
            out = (1 / (1 + np.exp(self._constant * (cutoff - (self._data - self._vmin)/ self._vrange)))) * self._vrange + self._vmin
            
        if self._ignore_value is not None:
            out[self._data.mask] = self._ignore_value

        return out.data.astype(self._dtype)             

    
