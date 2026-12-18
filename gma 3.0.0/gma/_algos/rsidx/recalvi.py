# -*- coding: utf-8 -*-
"""
标准的指数运算相关算法。
"""
from . import np, error, namedtuple, VIDataPreparation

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
        
        res = namedtuple('TVDI', ['TVDI', 'x_vi', 'wet_lst', 'dry_lst', 
                                  'wet_a', 'wet_b', 'dry_a', 'dry_b'])
        
        return res(tvdi,x_vi, wet_lst, dry_lst, wet_a, wet_b, dry_a, dry_b)

def TVDI(vi, lst, vi_range = [0.2, 0.8], lst_range = [200, 350], delta = 0.01,
         vi_nodata = None, lst_nodata = None, out_nodata = -1.0):

    '''
    Calculate the Temperature Vegetation Drought Index.

    Parameters
    ----------
    vi: array.
        Vegetation index data.

    lst: array.
        Land surface temperature (K).

    **Optional
    ----------
    vi_range = list. Default [0.2, 0.8]. 
        Valid value range of vegetation index participating in wet and dry edge fitting.

    lst_range = list. Default [200, 350]. 
        Valid value range of land surface temperature participating in wet and dry edge fitting.

    delta = float. Default 0.01. 
        The sample spacing for vegetation index sampling during wet and dry edge fitting.

    vi_nodata = float. Default None.
        Invalid value in vegetation index data.

    lst_nodata = float. Default None.
        Invalid value in land surface temperature data.

    out_nodata = float. Default -1.0.
        Invalid values in TVDI results. The value of the corresponding position of vi_nodata and lst_nodata   
        will also be changed to out_nodata.

    Returns
    ----------
    Type: namedtuple.
                       
        TVDI: TVDI results.
        
        x_vi: VI involved in fitting.
        
        wet_lst: Wet edge LST involved in fitting.
        
        dry_lst: Dry edge LST involved in fitting.
        
        wet_a: Wet side equation coefficients.
        
        wet_b: Wet side equation constants.
        
        dry_a: Dry side equation coefficients.
        
        dry_b: Dry side equation constants
        
    '''

    return MoistureVI(vi, lst).TVDI(vi_range, lst_range, delta,
                                    vi_nodata, lst_nodata, out_nodata)
