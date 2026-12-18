# -*- coding: utf-8 -*-
"""
标准的指数运算相关算法。
"""
from .base import np, error, namedtuple, VIDataPreparation

class MoistureVI(VIDataPreparation):
    '''水分相关植被指数！'''
    def __init__(self, *args):

        super().__init__(*args)
          
    def TVDI(self, vi_range = [0.2, 0.8], lst_range = [200, 350], delta = 0.01,
             vi_nodata = None, lst_nodata = None, out_nodata = -1):
        '''【TVDI】。计算温度植被干旱指数。'''
        
        if len(self._datas) != 2:
            raise error.RSVIError(f'TVDI requires 2 input data! Number of inputs: {len(self.Data)}!')

        vi, lst = self._datas
          
        # 格式化有效VI和LST
        vi_min, vi_max = vi_range
        lst_min, lst_max = lst_range
        
        data_loc = (vi >= vi_min) & (vi <= vi_max) & (lst >= lst_min) & (lst <= lst_max)
           
        vi_data = vi[data_loc]
        lst_data = lst[data_loc]

        # 计算切片分组中心值
        x_vi = np.arange(vi_min + delta * 0.5, vi_max - delta * 0.5, delta)

        # 获取干湿边数据
        dry_lst, wet_lst, no_vi = [], [], []
        for i in np.arange(0, len(x_vi), 1):
            left = vi_min + i * delta
            right = vi_min + (i + 1) * delta

            sel_lst= lst_data[(vi_data >= left) & (vi_data <= right)]
            if sel_lst.size == 0:
                no_vi.append(i)
            else:
                dry_lst.append(max(sel_lst))
                wet_lst.append(min(sel_lst))

        x_vi = np.delete(x_vi, no_vi)

        # 干湿边方程拟合
        wet_a, wet_b = np.polyfit(x_vi, wet_lst, deg = 1)
        dry_a, dry_b = np.polyfit(x_vi, dry_lst, deg = 1)

        # 计算TVDI
        cal_value_loc = (vi != vi_nodata) & (lst != lst_nodata)
        cau_vi = vi[cal_value_loc]
        cau_lst = lst[cal_value_loc]

        valid_tvdi = (cau_lst - (wet_a * cau_vi + wet_b)) / ((dry_a * cau_vi + dry_b) - (wet_a * cau_vi + wet_b))

        tvdi = np.full(vi.shape, out_nodata, dtype = vi.dtype)
        tvdi[cal_value_loc] = valid_tvdi
        
        res = namedtuple('TVDI', ['TVDI', 'XVI', 'WetLST', 'DryLST', 
                                  'WetA', 'WetB', 'DryA', 'DryB'])
        
        return res(tvdi,x_vi, wet_lst, dry_lst, wet_a, wet_b, dry_a, dry_b)



