# -*- coding: utf-8 -*-
"""
气候指数。
"""

from . import np, stats, error, to_num_arrays_with_same_shape, axis_init

from .utils import ParameterFitting, DataPreparation

class Indices(DataPreparation):
    
    def __init__(self, data, axis = None, scale = 1, periodicity = 12):
        ''''''
        ## 0. 普通参数
        self._scale = scale
        self._periodicity = periodicity

        self._pars = None
        
        ## 1. 准备数据
        super().__init__(data, axis)

        self._data = self.sum_scale(self._scale)
        self._data_shape = list(self._data.shape)
        
    def _reshape_and_extend_(self):
        '''更改输入数据维度为 （axis / periodicity, periodicity, n），并补充末尾缺失数据'''
        # 交换设置轴到 0 
        if self._data.ndim > 1:
            data = np.swapaxes(self._data, 0, self._axis)
        else:
            data = np.expand_dims(self._data, -1)
        
        # 填充不足 data.shape[0] / periodicity
        b = data.shape[0] % self._periodicity
        self._add_rows = 0 if b == 0 else self._periodicity - b
        
        pad = [(0, self._add_rows)] + [(0, 0)] * (data.ndim - 1)
        data = np.pad(data, pad, mode = "constant", constant_values = np.nan)
        
        # 更改为目标维度（3维）
        periodicity_times = data.shape[0] // self._periodicity 
        
        data = data.reshape(periodicity_times, self._periodicity, *data.shape[1:])   

        return data
         
    def _restore_reshape_and_extend_(self, scale_data):
        '''对 _reshape_and_extend_ 修改的维度和数据进行还原'''
        # 还原为原始维度（2维）
        scale_data = scale_data.reshape(np.prod(scale_data.shape[:2]), *scale_data.shape[2:])

        # 去除尾部填充值
        scale_data = scale_data[:len(scale_data) - self._add_rows]

        scale_data = np.swapaxes(scale_data, self._axis, 0).reshape(self._data_shape)
        
        return scale_data      
         
    def percentage(self):
        '''百分率指数'''
        re_data = self._reshape_and_extend_()
        
        vmean = np.nanmean(re_data, axis = 0, keepdims = True)

        inscale = (re_data - vmean) / vmean

        res = self._restore_reshape_and_extend_(inscale)    

        return res      
    
    def concentration(self):
        '''聚集度指数'''
        re_data = self._reshape_and_extend_()
        
        sq_sum = np.sum(re_data ** 2, axis = 1, keepdims = True) 
        sum_sq = np.sum(re_data, axis = 1, keepdims = True) ** 2

        inscale = sq_sum / sum_sq # * 100
        
        ### 重建数组据形状
        self._data_shape[self._axis] = inscale.shape[0]
        self._add_rows = 0

        res = self._restore_reshape_and_extend_(inscale)    

        return  res  
    
    def _get_distribution_fun_name_(self, distribution):
         
         all_funs = {'Gamma': 'gamma', 
                     'LogLogistic':'log_logistic', 
                     'Pearson3': 'pearson3'}
             
         distribution_fun_name = all_funs.get(distribution, None)
         if distribution_fun_name:
             return distribution_fun_name
         else:
             raise error.ClimetError(errors = distribution_fun_name, all_sels = all_funs.keys())
        
    def auto_fit(self, distribution = 'Gamma', fit_method = 'MLE', calibration = None):
        '''自动拟合参数'''
        distribution_name = self._get_distribution_fun_name_(distribution)


        re_data = self._reshape_and_extend_()
        
        # 1. 计算累积概率
        prob = Probabilities(re_data, 0, fit_method = fit_method, calibration = calibration)

        pro_result = getattr(prob, distribution_name)()
        
        if self._periodicity == 1:
            pro_result = np.expand_dims(pro_result, 1)

        # 2.生成结果
        res = stats.norm.ppf(pro_result)

        # 3.还原数据
        res = self._restore_reshape_and_extend_(res)    
        
        return res

class Probabilities:
    '''计算累积分布概率'''
    
    def __init__(self, data, axis, fit_method = 'MLE', calibration = None):

        self._data, self._axis = axis_init(data, axis)

        self._fit_method = self._get_fit_fun_name_(fit_method)
        self._slice = self._get_calibration_slice_(calibration)

    def _get_calibration_slice_(self, calibration):

        if calibration is None:
            sli = slice(None)
        else:
            try:
                sli = np.arange(len(self._data))[calibration]
            except:
                raise error.ClimetError(f'Incorrect calibration interval: {calibration}!') from None
            
        return sli
         
    def _get_fit_fun_name_(self, fit_method):
         
         all_funs = {'MLE': 'mle', 'LMoment': 'l_moment_pwd', 'LMoment2': 'l_moment'}

         fit_fun_name = all_funs.get(fit_method, None)
         if fit_fun_name:
             return fit_fun_name
         else:
             raise error.ClimetError(errors = fit_method, all_sels = all_funs.keys())
                
    def _fit_pars_(self, make_positive = True):
        '''拟合参数'''
        if make_positive: ## 使数据均为 正数
            vmin = np.nanmin(self._data, axis = self._axis, keepdims = True)
            
            mdv = vmin.min()
            if mdv < 0:
                if mdv < -10000:
                    self._data[self._data < -10000] = -10000
                    vmin[vmin < -10000] = -10000
                
                vmin[vmin > 0] = 0
                
                self._data = self._data + np.abs(vmin) * 2
                
        fit_data = self._data[self._slice]
        
        pf = ParameterFitting(fit_data, self._axis)
        pars = getattr(pf, self._fit_method)()
        
        #### 统一处理为3参数
        if len(pars) == 3:
            p1, p2, p3 = pars
        else:
            p1, p2 = pars
            p3 = 0
        
        return p1, p2, p3
    
    def gamma(self):
        '''gamma 分布累积概率'''
    
        # 计算 0 值概率并填充 0 值 为 NaN
        zeros = (self._data == 0).sum(axis = self._axis, keepdims = True)
        pro_of_zero = zeros / self._data.shape[self._axis]
        self._data[self._data == 0] = np.nan
        
        alpha, beta, loc = self._fit_pars_()#[:2]

        # 使用gamma CDF 查找 gamma 概率值
        gamma_pro = stats.gamma.cdf(self._data, a = alpha, scale = beta, loc = loc)
        
        gamma_pro = pro_of_zero + (1 - pro_of_zero) * gamma_pro

        return gamma_pro
    
    def log_logistic(self):
        '''Log-Logistic 分布累积概率'''
        alpha, beta, gamma1 = self._fit_pars_(False)

        log_logistic_pro = 1 / (1 + (alpha / (self._data - gamma1)) ** beta)
        # Probabilities = stats.fisk.cdf(self._data, beta, loc = gamma1, scale = alpha)

        return log_logistic_pro

    def pearson3(self):
        '''pearson III 分布累积概率'''  
        
        scale, skew, loc = self._fit_pars_()

        alpha = 4.0 / (skew ** 2)
        min_possible = loc - ((alpha * scale * skew) / 2.0)

        zeros = (self._data == 0).sum(axis = self._axis, keepdims = True)
        pro_of_zero = zeros / self._data.shape[self._axis]

        pearson3_pro = stats.pearson3.cdf(self._data, skew, loc, scale)

        pearson3_pro[(self._data < 0.0005) & (pro_of_zero > 0.0)] = 0.0
        pearson3_pro[(self._data < 0.0005) & (pro_of_zero <= 0.0)] = 0.0005

        pearson3_pro[(self._data <= min_possible) & (skew >= 0)] = 0.0005
        pearson3_pro[(self._data >= min_possible) & (skew < 0)] = 0.9995
        
        pearson3_pro = pro_of_zero + (1.0 - pro_of_zero) * pearson3_pro

        return pearson3_pro


#################################### SPEI
def SPEI(pre, pet, axis = None, scale = 1, periodicity = 12, distribution = 'LogLogistic',
         fit_method = 'LMoment', calibration = None):
    '''
    Calculate the Standardized Precipitation Evapotranspiration Index. 
    
    Parameters
    ----------
    pre: array. 
        Precipitation (mm).

    pet: array. 
        Potential evapotranspiration (mm).

    **Optional
    ----------
    axis = int. Default None. 
        Calculation axis. If not set (None), multidimensional data will be expanded to 1 dimension for calculation.

    scale = int. Default 1.
        Time scale. For example: 1, 3 or others.
    
    periodicity = int. Default 12. 
        Periodicity of data. For example: the monthly scale can have a period of 12.
        
    distribution = str. Default 'LogLogistic'.
        Distribution type to be used for the internal fitting/transform computation. 
        Supported distributions include: 
 
            'Gamma', 'LogLogistic', 'Pearson3'.
            
    fit_method = str. Default 'LMoment'.
        Fitting methods for distribution parameters. 
        Supported method include: 
 
            'MLE': Maximum Likelihood Estimation, 
            
            'LMoment': L-Moment Estimation(PWD),
            
            'LMoment2': L-Moment Estimation.

    calibration = list, slice or None. Default None.
        Fit the calibration interval of distribution parameter data, Based on the periodicity.
        Default(None) using all data. For example: 
            
            Select the data from 1-5 periodicity to fit parameters: 
                
                calibration = [0, 5]
            
            Then apply the parameter fitting results to all data.
    
    *Note: scale, periodicity, Calibration are based on calculated axis!

    Returns
    ----------
    Type: array.
    
    References
    ----------
    Vicente-Serrano S M , S Beguería, JI López-Moreno. A Multiscalar Drought Index 
    Sensitive to Global Warming: The Standardized Precipitation Evapotranspiration Index[J]. 
    Journal of Climate, 2010, 23(7):1696-1718.  
    
    '''

    pre, pet = to_num_arrays_with_same_shape(pre, pet)

    wb = np.subtract(pre, pet, dtype = pre.dtype)
    
    calIndices = Indices(wb, axis, scale, periodicity)
    
    res = calIndices.auto_fit(distribution, fit_method, calibration)

    return res

#################################### PAP
def PAP(pre, axis = None, scale = 1, periodicity = 12):
    '''
    Calculate fluctuation of precipitation to multi-year averages.
    
    Parameters
    ----------
    pre: array. 
        Precipitation (mm).

    **Optional
    ----------
    axis = int. Default None. 
        Calculation axis. If not set (None), multidimensional data will be expanded to 1 dimension for calculation.

    scale = int. Default 1.
        Time scale. For example: 1, 3 or others.
    
    periodicity = int. Default 12. 
        Periodicity of data. For example: the monthly scale can have a period of 12.
    
    *Note: scale, periodicity are based on calculated axis!

    Returns
    ----------
    Type: array.
    
    References
    ----------
    https://image.data.cma.cn/staticDry/article/20170927151824947.pdf
    
    '''
    
    cal_indices = Indices(pre, axis, scale, periodicity)

    res = cal_indices.percentage()
    
    return res

#################################### PAP
def PCI(pre, axis = None, scale = 1, periodicity = 12):
    '''
    Calculate Precipitation Concentration Index.
    
    Parameters
    ----------
    pre: array. 
        Precipitation (mm).

    **Optional
    ----------
    axis = int. Default None. 
        Calculation axis. If not set (None), multidimensional data will be expanded to 1 dimension for calculation.

    scale = int. Default 1.
        Time scale. For example: 1, 3 or others.

    periodicity = int. Default 12. 
        Periodicity of data. For example: the monthly scale can have a period of 12.
    
    *Note: scale, periodicity are based on calculated axis!

    Returns
    ----------
    Type: array.
    
    *Note: 
        
        1.The PCI index scales down the amount of axis data. On axis, 
    there is only one set of results per periodicity.
    
        2.Data on axis with less than one periodicity will not be computed!.
    
    References
    ----------
    De Luis M, González-Hidalgo J C, Raventós J, et al. 1997. Distribucion espacial de la 
    concentracion y agresividad de la lluvia en el territorio de la Comunidad Valenciana [J]. 
    Cuaternario y Geomorfologia, 11: 33–44.
    
    Oliver J E. 1980. Monthly precipitation distribution: A comparative index [J]. Professional
    Geographer, 32: 300–309.
    
    '''
    
    cal_indices = Indices(pre, axis, scale, periodicity)

    res = cal_indices.concentration()
    
    return res

#################################### SPI
def SPI(pre, axis = None, scale = 1, periodicity = 12, distribution = 'Gamma', 
        fit_method = 'MLE', calibration = None):   
    '''
    Calculate the Standardized Precipitation Index.
    
    Parameters
    ----------
    pre: array. 
        Precipitation (mm).

    **Optional
    ----------
    axis = int. Default None. 
        Calculation axis. If not set (None), multidimensional data will be expanded to 1 dimension for calculation.

    scale = int. Default 1.
        Time scale. For example: 1, 3 or others.
    
    periodicity = int. Default 12. 
        Periodicity of data. For example: the monthly scale can have a period of 12.
        
    distribution = str. Default 'Gamma'.
        Distribution type to be used for the internal fitting/transform computation. 
        Supported distributions include: 
 
            'Gamma', 'LogLogistic', 'Pearson3'.
            
    fit_method = str. Default 'MLE'.
        Fitting methods for distribution parameters. 
        Supported method include: 
 
            'MLE': Maximum Likelihood Estimation, 
            
            'LMoment': L-Moment Estimation(PWD),
            
            'LMoment2': L-Moment Estimation.

    calibration = list, slice or None. Default None.
        Fit the calibration interval of distribution parameter data, Based on the periodicity.
        Default(None) using all data. For example: 
            
            Select the data from 1-5 periodicity to fit parameters: 
                
                calibration = [0, 5]
            
            Then apply the parameter fitting results to all data.
    
    *Note: scale, periodicity, Calibration are based on calculated axis!

    Returns
    ----------
    Type: array.
    
    References
    ----------
    McKee T B, Doesken N J, Kleis J. The relationship of drought frequency and duration to time scales[R]. 
    Eighth Conf. on Applied Climatology, Anaheim, CA: American Meteor Society, 1993.
    
    '''

    cal_indices = Indices(pre, axis, scale, periodicity)
    
    res = cal_indices.auto_fit(distribution, fit_method, calibration)

    return res

#################################### SPI
def RMI(pre, pet, axis = None, scale = 1):   
    '''
    Calculate Relative Moisture Index.
    
    Parameters
    ----------
    pre: array. 
        Precipitation (mm).
        
    pet: array. 
        Potential evapotranspiration (mm).

    **Optional
    ----------
    axis = int. Default None. 
        Calculation axis. If not set (None), multidimensional data will be expanded to 1 dimension for calculation.

    scale = int. Default 1.
        Time scale. For example: 1, 3 or others.

    Returns
    ----------
    Type: array.
    
    References
    ----------
    https://image.data.cma.cn/staticDry/article/20170927151824947.pdf
    
    '''
    
    pre, pet = to_num_arrays_with_same_shape(pre, pet)
    
    if scale != 1:
        pre = DataPreparation(pre, axis).sum_scale(scale)
        pet = DataPreparation(pet, axis).sum_scale(scale)
    
    res = (pre - pet) / pet

    return res

#################################### SPI
def SWAP(pre, a = 0.9, n = 44, axis = None, scale = 1, periodicity = 365, distribution = 'Gamma', 
        fit_method = 'MLE', calibration = None):   
    '''
    Calculate the Standardized Weighted Average of Precipitation.
    
    Parameters
    ----------
    pre: array. 
        Precipitation (mm).

    **Optional
    ----------
    a = float. Default 0.9. 
        The parameter of weight decay over time.
        
    N = int. Default 44. 
        Days of Impact in the Early Stage.  
    
    axis = int. Default None. 
        Calculation axis. If not set (None), multidimensional data will be expanded to 1 dimension for calculation.

    scale = int. Default 1.
        Time scale. For example: 1, 3 or others.
    
    periodicity = int. Default 365. 
        periodicity of data. For example: the monthly scale can have a period of 12.
        
    distribution = str. Default 'Gamma'.
        Distribution type to be used for the internal fitting/transform computation. 
        Supported distributions include: 
 
            'Gamma', 'LogLogistic', 'Pearson3'.
            
    fit_method = str. Default 'MLE'.
        Fitting methods for distribution parameters. 
        Supported method include: 
 
            'MLE': Maximum Likelihood Estimation, 
            
            'LMoment': L-Moment Estimation(PWD),
            
            'LMoment2': L-Moment Estimation.

    calibration = list, slice or None. Default None.
        Fit the calibration interval of distribution parameter data, Based on the periodicity.
        Default(None) using all data. For example: 
            
            Select the data from 1-5 periodicity to fit parameters: 
                
                calibration = [0, 5]
            
            Then apply the parameter fitting results to all data.
    
    *Note: scale, periodicity, Calibration are based on calculated axis!

    Returns
    ----------
    Type: array.
    
    References
    ----------
    J2009-Determining the start, duration, and strength of flood and drought with daily precipitation: Rational
    J2014-The day-to-day monitoring of the 2011 severe drought in China.
    GB/T 20481—201× Grades of meteorological drought.
    
    '''
    
    cal_indices = Indices(pre, axis, scale, periodicity)

    # 加权重建数据(WAP)
    omega = (1 - a) * a ** np.arange(n + 1)/(1 - a ** (n + 1)) 
    
    cal_indices._data = cal_indices.convolve(omega, 'direct', 0)  

    # 按照 SPI 方式计算结果
    res = cal_indices.auto_fit(distribution, fit_method, calibration)

    return res