# -*- coding: utf-8 -*-

from .base import np, special, signal, stats, axis_init
from .static import *

class DataPreparation:
    
    def __init__(self, data, axis = None):

        self._data, self._axis = axis_init(data, axis)
        if self._data.dtype.kind not in ['f']:
            self._data = self._data.astype(np.float32)
        
    def sum_scale(self, scale = 1):
        '''对水分平衡进行尺度累积'''
        if scale == 1:
            return self._data

        shape = list(self._data.shape)
        if shape[self._axis] < scale:
            return np.full(shape, np.nan)
        else:
            shape = self._data.ndim * [1] 
            shape[self._axis] = scale

        # 离散卷积求和
        sliding_sums = signal.convolve(self._data, np.ones(shape), mode = "valid")

        p_width = self._data.ndim * [(0,0)]
        p_width[self._axis] = (scale - 1, 0)
        
        return np.pad(sliding_sums, p_width, mode = "constant", constant_values = np.nan)
    
    def convolve(self, con, method = 'auto', fit_constant = np.nan):
        '''对水分平衡进行尺度累积'''
        
        ### 可优化
        if con.ndim < self._data.ndim:
            con = np.expand_dims(con, list(range(1, self._data.ndim - con.ndim + 1)))
            con = con.swapaxes(0, self._axis)
            
        elif con.ndim > self._data.ndim:
            con = eval(f'con[{",".join(["0"] * (con.ndim - self._data.ndim))}]')
        
        # 离散卷积求和
        sliding_sums = signal.convolve(self._data, con, mode = "valid", method = method)

        p_width = self._data.ndim * [(0,0)]
        p_width[self._axis] = (con.shape[self._axis] - 1, 0)
        
        return np.pad(sliding_sums, p_width, mode = "constant", constant_values = fit_constant)
    
class ParameterFitting:
    
    def __init__(self, data, axis = None):
        
        self._data, self._axis = axis_init(data, axis)
        
    def _pwd_(self):
        '''概率加权距'''
        pwd = np.sort(self._data, axis = self._axis)
        
        n = np.isfinite(pwd).sum(axis = self._axis)
        
        i = np.ones(pwd.shape)
        i = np.cumsum(i, axis = self._axis)
        i[~np.isfinite(pwd)] = np.nan
        
        def _ld_(p): 
            ld = (1 - (i - 0.35) / n) ** p
            new_ld = np.nanmean(ld * pwd, axis = self._axis, dtype = self._data.dtype, keepdims = True)
            # LDNew = np.expand_dims(LD, list(np.arange(1, Ndim, dtype = int))).swapaxes(0, self._axis)
            return new_ld
        
        return [_ld_(p) for p in range(3)]
        
    def l_moment_pwd(self):
        '''L-矩估计法（概率加权矩）拟合 alpha, Beta, Gamma 参数！'''
        w0, w1, w2 = self._pwd_()
        
        beta = (2 * w1 - w0) / (6 * w1 - w0 - 6 * w2)
        alpha = (w0 - 2 * w1) * beta / (special.gamma(1 + (1 / beta)) * special.gamma(1 - (1 / beta)))
        gamma1 = w0 - alpha * (special.gamma(1 + ( 1 / beta)) * special.gamma(1 - (1 / beta)))
        
        return alpha, beta, gamma1
    
    def mle(self):
        '''最大似然法拟合 alphas, Betas 参数！'''
        vmean = np.nanmean(self._data, axis = self._axis, keepdims = True)
        log_vmean = np.log(vmean)
        
        vlogs = np.log(self._data)
        vmean_logs = np.nanmean(vlogs, axis = self._axis, keepdims = True)
        a = log_vmean - vmean_logs
        alphas = (1 + np.sqrt(1 + 4 * a / 3)) / (4 * a)
        betas = vmean / alphas

        return alphas, betas#, Mean
    
    def moment_scipy(self):
        '''scipy 的 Moment 算法扩展！'''
        # Use explicit formulas for mm (gh-19884)
        vmean = np.nanmean(self._data, axis = self._axis, keepdims = True)

        vvar = np.nanvar(self._data, axis = self._axis, keepdims = True)
        
        vmean3 = np.nanmean((self._data - vmean) ** 3, axis = self._axis, keepdims = True)
        
        scale = vmean3 / (2 * vvar)
        a = vvar / (scale ** 2)
        
        loc = vmean - a * scale

        return a, scale, loc

    def gamma_mle_scipy(self):
        '''scipy 的 MLE 算法扩展！'''
        # Use explicit formulas for mm (gh-19884)
        itershape = list(self._data.shape)
        itershape[self._axis] = 1
        
        ## scipy 无法向量化，只能用循环了
        a = np.zeros(itershape)
        loc = np.zeros(itershape)
        scale = np.zeros(itershape)
        
        for idx in np.ndindex(*itershape):
            idxn = list(idx)
            idxn[self._axis] = ...

            temp_data = self._data[idxn]
            
            ## 清理 nan/inf/0 数据
            temp_data = temp_data[np.isfinite(temp_data)]
            temp_data = temp_data[temp_data != 0]

            parm = stats.gamma.fit(temp_data)
            
            a[idx], loc[idx], scale[idx] = parm[0], parm[1], parm[2]
        
        return a, scale, loc
    
    def _fit_l_moment_(self):
        '''L-矩估计法（2）的前三组样本！'''
        values = np.sort(self._data, axis = self._axis)
        
        l = values.shape[self._axis]
        vrange = np.array(np.arange(l), ndmin = values.ndim).swapaxes(-1, self._axis)
        
        s0 = np.nanmean(values, axis = self._axis, keepdims = True)
        s1 = np.nansum(vrange * values, axis = self._axis, keepdims = True)
        s2 = np.nansum((vrange-1) * vrange * values, axis = self._axis, keepdims = True)

        il = np.count_nonzero(~np.isnan(values), axis = self._axis, keepdims = True)

        s1 = s1 / ((il - 1) * il)
        s2 = s2 / (((il - 1) * il) * (il - 2))
        
        s2 = s0 + 6 * (s2 - s1)
        s1 = -s0 + 2 * s1

        return np.array([s0, s1, s2 / s1])

    def l_moment(self):
        '''L-矩估计法拟合 Loc, scale, skew 参数！'''
        lm_fits = self._fit_l_moment_()
    
        loc = lm_fits[0]
        
        scale = np.full(lm_fits[1].shape, np.nan)
        skew = scale.copy()
        
        t3 = np.abs(lm_fits[2])
        
        # 第一组
        l1 = t3 < 1e-6
        scale[l1] = lm_fits[1][l1] * np.sqrt(np.pi)
        skew[l1] = 0
        
        # 第二组
        alpha = scale.copy()
        l2 = (t3 >= 1e-6) & (t3 < 0.333333333)
        t_l2 = np.pi * 3 * t3[l2] ** 2
        alpha[l2] = (1.0 + (c1 * t_l2)) / (t_l2 * (1.0 + (t_l2 * (c2 + (t_l2 * c3)))))
        
        l3 = t3 >= 0.333333333
        t_l3 = 1 - t3[l3]
        alpha[l3] = t_l3 * (d1 + (t_l3 * (d2 + (t_l3 * d3)))) / (1.0 + (t_l3 * (d4 + (t_l3 * (d5 + (t_l3 * d6))))))
        
        l = t3 >= 1e-6
        alpha_root = np.sqrt(alpha[l])
        beta = np.sqrt(np.pi) * lm_fits[1][l] * np.exp(special.loggamma(alpha[l]) - special.loggamma(alpha[l] + 0.5))
        scale[l] = beta * alpha_root
        skew[l] = 2.0 / alpha_root
        skew[lm_fits[2] < 0] = -skew[lm_fits[2] < 0]

        return scale, skew, loc


