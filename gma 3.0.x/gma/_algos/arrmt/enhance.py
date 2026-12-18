# -*- coding: utf-8 -*-

from . import np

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

    
def gamma(data, constant = 1, ignore_value = None, gamma_v = 1):
    '''
    Gamma transform.
    Reference equation: Out = constant * ((data - vvmin) / vptp) ** gamma_v) * vptp.

    Parameters
    ----------
    data: array.
        The data to be corrected.

    **Optional
    ----------
    constant = float. Default 1. 
        The constant term of the correction factor.

    ignore_value = float or None. Default None.
        The value that is not involved in the calculation.
        
    gamma_v = float. Default 1.
        Gamma value.

    **Note
    ----------
    If the input data type is uint8, the data will be transformed between 0 ~ 255.
    Otherwise, it will transform between the maximum and vminimum values of the input array.

    Returns
    ----------
    Type: array.
    

    '''
    return Correction(data, constant, ignore_value).gamma(gamma_v)

def log(data, constant = 1, ignore_value = None, inverse = False):
    '''
    Logarithmic transformation.
    Reference equation: Out = log2(1 + (data - vmin) / vptp) * vptp * constant.

    Parameters
    ----------
    data: array.
        The data to be corrected.

    **Optional
    ----------
    constant = float. Default 1. 
        The constant term of the correction factor.

    ignore_value = float or None. Default None.
        The value that is not involved in the calculation.
        
    inverse = bool. Default False.
        Whether to perform the inverse change.

    Returns
    ----------
    Type: array.
    

    '''
    return Correction(data, constant, ignore_value).log(inverse)

def sigmoid(data, constant = 1, ignore_value = None, inverse = False, cutoff = 0.5):
    '''
    S-shaped curve function transformation.
    Reference equation: Out = 1 / (1 + exp(constant * (cutoff - (data - vmin) / vptp))) * vptp.

    Parameters
    ----------
    data: array.
        The data to be corrected.

    **Optional
    ----------
    constant = float. Default 1. 
        The constant term of the correction factor.

    ignore_value = float or None. Default None.
        The value that is not involved in the calculation.
        
    inverse = bool. Default False.
        Whether to perform the inverse change.

    cutoff = bool. Default 0.5.
        The intercept point of the S-curve. The default is the midpoint (0.5).

    Returns
    ----------
    Type: array.
    

    '''
    return Correction(data, constant, ignore_value).sigmoid(inverse, cutoff)

def percentage(data, min_label = None, max_label = None, ignore_value = None, min_per = 5, max_per = 95):
    '''
    Truncates the array based on the percentage interval entered.
    Then stretch it to the specified range.

    Parameters
    ----------
    data: array.
        The data to be stretched.

    **Optional
    ----------
    min_label = float or None. Default None. 
        Minimum value after stretching. Default(None) is the minimum value of the input data.
    
    max_label = float or None. Default None. 
        Maximum value after stretching. Default(None) is the maximum value of the input data.

    ignore_value = float or None. Default None.
        The value that is not involved in the calculation.

    min_per = float. Default 5.
        Specify the percentage of the low values to exclude from the stretch, which must be between 0 and 100.

    max_per = float. Default 5.
        Specify the percentage of the high values to exclude from the stretch, which must be between 0 and 100.

    Returns
    ----------
    Type: array.
        
    '''

    return Stretch(data, min_label, max_label, ignore_value).percentage(min_per, max_per)


def std(data, min_label = None, max_label = None, ignore_value = None, NUMofSTD = 2):
    '''
    Standard deviation stretch. This method is used to emphasize how much feature values vary from the mean value;
    it is best when used on normally distributed data.

    Parameters
    ----------
    data: array.
        The data to be stretched.

    **Optional
    ----------
    min_label = float or None. Default None. 
        Minimum value after stretching. Default(None) is the minimum value of the input data.
    
    max_label = float or None. Default None. 
        Maximum value after stretching. Default(None) is the maximum value of the input data.

    ignore_value = float or None. Default None.
        The value that is not involved in the calculation.

    NUMofSTD = float. Default 2.
        Number of standard deviation.

    Returns
    ----------
    Type: array.
        
    '''

    return Stretch(data, min_label, max_label, ignore_value).std(NUMofSTD)

def max_min(data, min_label = None, max_label = None, ignore_value = None, MinV = None, MaxV = None):
    '''
    Use linear stretching with the minimum and maximum output pixel values as the endpoints of the histogram.

    Parameters
    ----------
    data: array.
        The data to be stretched.

    **Optional
    ----------
    min_label = float or None. Default None. 
        Minimum value after stretching. Default(None) is the minimum value of the input data.
    
    max_label = float or None. Default None. 
        Maximum value after stretching. Default(None) is the maximum value of the input data.

    ignore_value = float or None. Default None.
        The value that is not involved in the calculation.

    MinV = float or None. Default None.
        Minimum value. Default(None) is the minimum value of the input data.

    MaxV = float or None. Default None.
        Maximum value. Default(None) is the minimum value of the input data.

    Returns
    ----------
    Type: array.
        
    '''

    return Stretch(data, min_label, max_label, ignore_value).max_min(MinV, MaxV)


def hist_equalize(data, min_label = None, max_label = None, ignore_value = None, bins = 256):
    '''
    Apply non-linear contrast stretching, where the values are distributed within the bit depth range.

    Parameters
    ----------
    data: array.
        The data to be stretched.

    **Optional
    ----------
    min_label = float or None. Default None. 
        Minimum value after stretching. Default(None) is the minimum value of the input data.
    
    max_label = float or None. Default None. 
        Maximum value after stretching. Default(None) is the maximum value of the input data.

    ignore_value = float or None. Default None.
        The value that is not involved in the calculation.

    bins = int. Default 256.
        Number of histogram bins.

    Returns
    ----------
    Type: array.
        
    '''

    return Stretch(data, min_label, max_label, ignore_value).hist_equalize(bins)