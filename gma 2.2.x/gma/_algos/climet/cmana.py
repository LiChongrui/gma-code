# -*- coding: utf-8 -*-
"""
气候诊断。
"""
from .base import np, namedtuple, stats, error, axis_init

class Homogeneity:
    
    def __init__(self, data, axis = None):
  
        data, axis = axis_init(data, axis)
    
        # 将计算轴移动到第 1 个维度 从而方便计算
        data = np.moveaxis(data, axis, 0)
        
        self._data = np.ma.masked_invalid(data)
        self._n = np.count_nonzero(~self._data.mask, axis = 0)
        
    def Pettitt(self):
        """This function checks homogeneity test using A. N. Pettitt's (1979) method."""
        
        rd = np.ma.masked_array(stats.rankdata(self._data, axis = 0), self._data.mask)

        s = rd.cumsum(axis = 0)[:-1]
        
        nuni = np.cumsum(~s.mask, axis = 0)
       
        u0 = np.abs(2 * s - nuni * (np.expand_dims(self._n, 0) + 1))

        umax = u0.max(axis = 0)
        loc = u0.argmax(axis = 0) + 1

        if np.ma.isMaskedArray(umax):
            umax = umax.data

        p = np.clip(2 * np.exp((-6 * umax ** 2) / (self._n ** 3 + self._n ** 2)), 0, 1)
        
        res = namedtuple('Pettitt', ['MAXU', 'LOC', 'p'])
        
        return res(umax, loc, p)
    
    def SNHT(self):
        '''This function checks homogeneity test using H. Alexandersson (1986) method.'''
        
        s = self._data.cumsum(axis = 0)[:-1]
        rs = self._data[::-1].cumsum(axis = 0)[:-1]
        
        numi = np.cumsum(~s.mask, axis = 0)
        numir = np.cumsum(~rs.mask, axis = 0)[::-1]
        
        Mean = self._data.mean(axis = 0)
        vstd = self._data.std(ddof = 1, axis = 0) 
        
        z1 = (s - numi * Mean) / vstd / numi

        z2 = (rs[::-1] - numir * Mean) / vstd / (self._n - numi)
        
        t = numi * z1 ** 2 + (self._n - numi) * z2 ** 2 
        
        t_max = t.max(axis = 0)
        loc = t.argmax(axis = 0) + 1 
        
        if np.ma.isMaskedArray(t_max):
            t_max = t_max.data

        res = namedtuple('SNHT', ['MAXT', 'LOC'])
        
        return res(t_max, loc)
    
    def Buishand(self, method = 'Q'):
        """This function checks homogeneity test using Buishand's methods proposed in T. A. Buishand (1982)."""

        all_methods = ['Q', 'Range', 'LL Ration', 'U']
        if method not in all_methods:
            raise error.ClimetError(errors = method, all_sels = all_methods)

        numi = np.cumsum(~self._data.mask, axis = 0)

        s = self._data.cumsum(axis = 0) - numi * self._data.mean(axis = 0)
        
        s_std = s / self._data.std(axis = 0)  
        
        if method == 'Q':
            # Buishand's Q.
            q0 = np.abs(s_std)

            q = q0.max(axis = 0) / np.sqrt(self._n)
            loc = q0.argmax(axis = 0) + 1
            
            if np.ma.isMaskedArray(q):
                q = q.data

            res = namedtuple('BuishandQ', ['Q', 'LOC'])

            return res(q, loc) 
        
        elif method == 'Range':
            # Buishand's range.
            r = s_std.ptp(axis = 0) / np.sqrt(self._n)
            loc = np.abs(s).argmax(axis = 0) + 1

            if np.ma.isMaskedArray(r):
                r = r.data

            res = namedtuple('BuishandRange', ['R', 'LOC'])

            return res(r, loc)                
        
        elif method == 'LL Ration':
            # Buishand's likelihood ration.
            v0 = s_std[:-1] / (numi[:-1] *(self._n - numi[:-1])) ** 0.5

            v = np.abs(v0).max(axis = 0)
            loc = np.abs(s).argmax(axis = 0) + 1
            
            if np.ma.isMaskedArray(v):
                v = v.data
                
            res = namedtuple('BuishandLLR', ['R', 'LOC'])
    
            return res(v, loc)
    
        elif method == 'U':
            # Buishand's U.
            u = (s_std[:self._data.shape[0] - 1] ** 2).sum(axis = 0) / (self._n * (self._n + 1))

            loc = np.abs(s).argmax(axis = 0) + 1
            
            if np.ma.isMaskedArray(u):
                u = u.data
                
            res = namedtuple('BuishandU', ['U', 'LOC'])
    
            return res(u, loc)
    
def MK_mutation_test(data, axis = None):
    '''Mann-Kendall突变检验'''
    
    data, axis = axis_init(data, axis)
    # 交换维度
    data = np.swapaxes(data, 0, axis)

    shp = list(data.shape)          
    if shp[0] <= 2:
        return np.full(shp, 0)

    exa = list(range(1, data.ndim))
    numi = np.arange(1, shp[0])
    e = np.expand_dims((numi + 1) * numi / 4, exa)
    var = np.expand_dims((numi + 1)  * numi * (2 * (numi + 1) + 5) / 72, exa)
    
    # 填充数组
    shp[0] = 1
    full = np.full(shp, 0)

    # 正向    
    sk = np.cumsum([(data[i] > data[:i]).sum(axis = 0) for i in numi], axis = 0)
    ufk = np.concatenate([full, (sk - e) / np.sqrt(var)])
    ufk = np.swapaxes(ufk, 0, axis)
    
    # 逆向
    bk = np.cumsum([(data[i] > data[i:]).sum(axis = 0) for i in -(numi+1)], axis = 0)
    ubk = np.concatenate([full, -(bk - e) / np.sqrt(var)])[::-1]
    ubk = np.swapaxes(ubk, 0, axis)

    # 生成具名元组
    res = namedtuple('MKMutationTest', ['UFk', 'UBk'])
    
    return res(ufk, ubk)

