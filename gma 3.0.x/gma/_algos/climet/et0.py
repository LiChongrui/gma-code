# -*- coding: utf-8 -*-
'''
潜在蒸散量。
'''
from . import np, error, env, to_numeric_array, to_num_arrays_with_same_shape, to_arrays

from .utils import DataPreparation, is_leap

from .static import ET0PM, MonthDays

from .astronomy import SolarPosition, SolarPositionGrid, _day_of_year_

## 参考蒸散的公共中间量，供各方法共用，避免同一套公式在多处重复实现

def _extraterrestrial_(day, lat):
    '''天文辐射通量与昼长，共用同一份太阳位置解算'''
    sp = SolarPosition(day)

    return sp.solar_radiation_flux_oa(lat), sp.day_light_hours(lat)

def _saturation_vapor_pressure_(tem):
    '''饱和水气压（kPa）'''
    return 0.6108 * np.exp((17.27 * tem) / (tem + 237.3))

def _mean_saturation_vapor_pressure_(tmax, tmin):
    '''日平均饱和水气压（kPa），取最高与最低温对应值之平均'''
    return 0.5 * (_saturation_vapor_pressure_(tmax) + _saturation_vapor_pressure_(tmin))

def _actual_vapor_pressure_(rhu, es):
    '''实际水气压（kPa）'''
    return (rhu / 100) * es

def _slope_saturation_vapor_pressure_(t_mean):
    '''饱和水气压曲线斜率 Δ（kPa/℃）'''
    return 4098 * 0.6108 * np.exp((17.27 * t_mean) / (t_mean + 237.3)) / (t_mean +
        237.3) ** 2

def _psychrometric_constant_(prs):
    '''干湿表常数 γ（kPa/℃）'''
    return 0.00163 * prs * 0.1 / 2.45

def _wind_speed_2m_(win):
    '''10 m 风速换算为 2 m 风速（m/s）'''
    return 4.87 * win / np.log(67.8 * 10 - 5.42)

def _solar_radiation_(ra, nd, ssh, ele):
    '''晴天地表短波辐射通量与地表短波辐射通量（MJ/m2/d）'''
    a_s, b_s = ET0PM[0], ET0PM[1]

    rso = (0.75 + 2 * ele / 100000) * ra # 晴天地表短波辐射通量

    # 极夜昼长为 0，此处避免除零（ra 此时也为 0）
    rs = (a_s + b_s * ssh / np.where(nd > 0, nd, 1)) * ra # 地表短波辐射

    return rs, rso

def _net_radiation_(rs, rso, ea, tmax, tmin):
    '''地表净辐射通量（MJ/m2/d）'''
    a_s, b_s, a = ET0PM

    # FAO-56 要求 Rs/Rso 不大于 1；rso 为 0（极夜）时比值取 1，避免除零
    rs_ratio = np.where(rso > 0, np.minimum(rs / np.where(rso > 0, rso, 1), 1), 1)

    net_long = (4.903 / (10 ** 9) * 0.5 * ((tmax + 273.15) ** 4 + (tmin + 273.15) ** 4)
                * (0.34 - 0.14 * (ea ** 0.5)) * (1.35 * rs_ratio - 0.35))
    return (1 - a) * rs - net_long # 地表净辐射

class ET0Base:
    '''蒸散量的公共框架：模板方法，以及轴向数据的准备、校验与展开还原'''

    def _prepare_(self, data, axis):
        '''按计算轴准备数据，记录计算轴与原始形状'''
        p_data = DataPreparation(data, axis)

        self._axis = p_data._axis
        self._shp = p_data._data.shape

        return p_data._data

    def _check_lat_(self, lat):
        '''纬度须比数据低一维，或为一个单值'''
        shape = list(self._shp)
        shape.pop(self._axis)
        self._lat = to_numeric_array(lat)

        if shape == list(self._lat.shape) or self._lat.size == 1:
            pass
        else:
            raise error.ParameterError(
                'The non-calculated axial monthly temperature data '
                'should have the same shape as ' 'the latitude data! '
                'Furthermore, the latitude ' 'data must be one dimension '
                'lower than the temperature data or a ' 'single value.')

        self._lat = self._lat.flatten()

    def _align_(self, shp):
        '''把日序、纬度与高程对齐到数据形状，按时间轴与站点轴分别展开后校验广播。'''
        ndim = len(shp)
        n_time = shp[0]
        n_site = int(np.prod(shp[1:], dtype = int)) if ndim > 1 else 1
        time_shape = (n_time,) + (1,) * (ndim - 1)
        site_shape = (1,) + shp[1:] if ndim > 1 else (1,)

        def broadcastable(arr):
            try:
                return np.broadcast_shapes(shp, arr.shape) == shp
            except ValueError:
                return False

        def align(arr, name, target, size):
            if broadcastable(arr):
                return arr
            if arr.size == size:
                arr = arr.reshape(target)
                if broadcastable(arr):
                    return arr
            raise error.ParameterError(
                'The shape of %s is not compatible with the data '
                'shape %s: expected %s, but got %s!'
                % (name, shp, target, arr.shape))

        self._day = align(self._day, 'Day', time_shape, n_time)
        self._lat = align(self._lat, 'Lat', site_shape, n_site)
        self._ele = align(self._ele, 'Ele', site_shape, n_site)

    def _to_2d_(self, *arrays):
        '''把各个数组沿计算轴展开为（时间, 站点）二维'''
        res = []
        for arr in arrays:
            arr = np.swapaxes(arr, 0, self._axis)
            # 换轴后的完整形状，还原时先按它塑形再换回来
            self._n_shp = arr.shape
            res.append(
                arr.reshape((arr.shape[0], int(np.prod(arr.shape[1:], dtype = int)))))

        return res

    def _from_2d_(self, res):
        '''把二维结果还原回原始维度与计算轴'''
        return np.swapaxes(res.reshape(self._n_shp), self._axis, 0).reshape(self._shp)

    def _calc_(self):
        '''核心计算，由子类实现！'''
        raise NotImplementedError

    def calculate(self):
        '''模板：核心计算'''
        return self._calc_()

class ETPenmanMonteith(ET0Base):
    '''彭曼-蒙蒂斯式：以广播对齐代替轴向展开，只复用基类的模板方法'''

    def __init__(self, prs, win, tmax, tmin, rhu, ssh, lat, day, ele):

        datas = to_arrays(prs, win, tmax, tmin, rhu, ssh)
        self._prs, self._win, self._tmax, self._tmin, self._rhu, self._ssh = datas

        self._lat, self._day, self._ele = to_arrays(lat, day, ele)

        self._align_(self._prs.shape)

    def _calc_(self):
        '''【PM_ET0】。彭曼法（Penman Monteith）计算【日】【作物参考蒸散量（ET0）】。'''

        ra, nd = _extraterrestrial_(self._day, self._lat)

        es = _mean_saturation_vapor_pressure_(self._tmax, self._tmin)
        ea = _actual_vapor_pressure_(self._rhu, es)

        rs, rso = _solar_radiation_(ra, nd, self._ssh, self._ele)
        rn = _net_radiation_(rs, rso, ea, self._tmax, self._tmin)

        rc = _psychrometric_constant_(self._prs)
        t_mean = (self._tmax + self._tmin) * 0.5
        dt = _slope_saturation_vapor_pressure_(t_mean)

        u = _wind_speed_2m_(self._win)

        res = (rc * 900 * u * (es - ea) / (t_mean + 273.15) /
            (dt + rc * (1 + 0.34 * u)) + 0.408 * dt * rn / (dt + rc * (1 + 0.34 * u)))

        return res

class ETThornthwaite(ET0Base):

    def __init__(self, tem, lat = None, axis = None, start_year = None,
        start_month = 1):

        self._tem = self._prepare_(tem, axis)
        self._start_year = start_year
        self._lat = lat
        self._start_month = start_month

        self._check_()

    def _check_(self):
        '''检查其他参数'''
        if self._start_year is None or self._lat is None:
            # 给了纬度却没给起始年，昼长矫正无法进行，直接拦下而不是静默丢弃纬度
            if self._lat is not None:
                raise error.ParameterError(
                    'The starting year is required when a latitude '
                    'is given for the day length ' 'correction! '
                    'Set start_year, or pass lat = ' 'None to skip the correction.')
            self._lat = None
            self._start_year = None
        else:
            if isinstance(self._start_year, int) is False:
                raise error.ParameterError('The starting year of the data should be an '
                    'integer!')
            self._check_lat_(self._lat)
        if isinstance(self._start_month, int) is False:
            raise error.ParameterError('The starting month of the data should be an '
                'integer and between 1 and 12!')
        elif not (1 <= self._start_month <= 12):
            raise error.ParameterError('The starting month of the data should be an '
                'integer and between 1 and 12!')

    def _correct_(self, shape):
        '''矫正参数'''
        if self._start_year is None:
            return 1

        # 若纬度为单个值，则进行填充
        if self._lat.size == 1:
            self._lat = np.full(shape[-1], self._lat)

        ## 第二个参数（月日数 / 30）
        ym_s = np.array([MonthDays.Leap] * shape[0])
        ym_s[:, 1] = [
            29 if is_leap(y) else 28 for y in range(self._start_year, self._start_year +
            shape[0])]
        md = ym_s / 30

        ## 第一个参数（月平均日日照时数 / 12）
        lat = self._lat.flatten()
        dlh = np.empty(shape)
        sli = env.ClimetSlice

        # 昼长只取决于年型（365 / 366 天）与纬度，同一年型的月平均昼长只需计算一次
        cache = {}
        for y in range(shape[0]):
            year_days = int(ym_s[y].sum())
            st_doy = np.cumsum(np.concatenate(([0], ym_s[y])))
            for i in range(0, lat.size, sli):
                key = (year_days, i)
                dlh_at_lat = cache.get(key)
                if dlh_at_lat is None:
                    at_lat = SolarPositionGrid(range(1, year_days + 1),
                        lat[i:i+sli]).day_light_hours()
                    dlh_at_lat = np.array(
                        [np.mean(at_lat[st_doy[st]: st_doy[st + 1], :], axis = 0) / 12
                         for st in range(len(st_doy) - 1)])
                    cache[key] = dlh_at_lat
                dlh[y,:,i:i+sli] = dlh_at_lat

        return np.expand_dims(md, -1) * dlh

    def _calc_(self):
        '''计算 Thornthwaite 法 ET0！'''
        if self._shp[self._axis] < 12:
            raise error.FieldError('Thornthwaite requires at least 12 monthly values '
                'along the calculated axis to build ' 'the monthly climatology, but '
                'only %d were provided!' % self._shp[self._axis])

        # 将所有数据展开到二维
        cal_tem, = self._to_2d_(self._tem)
        s0, s1 = cal_tem.shape

        # 填充首末端不满整年的月份
        b = (s0 + self._start_month - 1) % 12
        pw = 0 if b == 0 else 12 - b
        cal_tem = np.pad(cal_tem, ((self._start_month - 1, pw), (0, 0)),
            mode = 'constant', constant_values = np.nan)
        years = (s0 + self._start_month - 1 + pw) // 12

        cal_tem = cal_tem.reshape(years, 12, s1)

        # 将负温度值调整为零，因为冰点以下无蒸发
        cal_tem[cal_tem < 0] = 0.0

        # 月轴上的月平均温度值
        mean_tht = np.nanmean(cal_tem, axis = 0)

        # 计算热指数（I）
        heat_index = np.nansum(np.power(mean_tht / 5.0, 1.514), axis = 0)

        # 计算a系数
        a = (6.75e-07 * heat_index ** 3) - (7.71e-05 * heat_index ** 2) + (1.792e-02 *
            heat_index) + 0.49239

        # 获取矫正量
        c = self._correct_((years, 12, s1))

        # 计算结果。热指数为 0 意味着全年月均温都不高于 0，此时蒸散量为 0
        legal_hi = np.where(heat_index > 0, heat_index, 1)
        res = 16 * c * ((10.0 * cal_tem / legal_hi) ** a)
        res = np.where(heat_index > 0, res, 0.0)

        # 清除首末端添加的填充数据
        en = s0 + self._start_month - 1
        res = res.reshape(years * 12, s1)[self._start_month - 1: en]

        return self._from_2d_(res)

class ETHargreaves(ET0Base):

    def __init__(self, tmax, tmin, lat = 34.6, t_mean = None, axis = None,
        start_year = 1992, start_day_of_year = 1):

        # 标量按长度 1 的序列处理，与 PenmanMonteith 保持一致
        tmax, tmin = np.atleast_1d(tmax), np.atleast_1d(tmin)

        if t_mean is None:
            self._tmax, self._tmin = to_num_arrays_with_same_shape(tmax, tmin)
            self._t_mean = (self._tmax + self._tmin) * 0.5
        else:
            self._tmax, self._tmin, self._t_mean = to_num_arrays_with_same_shape(tmax,
                tmin, np.atleast_1d(t_mean))

        self._lat = lat

        self._tmax = self._prepare_(self._tmax, axis)

        if self._shp != self._tmin.shape:
            self._tmin.resize(self._shp)
            self._t_mean.resize(self._shp)

        self._start_year = start_year

        self._start_day_of_year = start_day_of_year

        self._check_()

    def _check_(self):
        '''检查其他参数'''
        if isinstance(self._start_year, int) is False:
            raise error.ParameterError('The starting year of the data should be an '
                'integer!')

        # Tmax 低于 Tmin 会让 (Tmax - Tmin) ** 0.5 静默出 NaN
        if np.any(self._tmax < self._tmin):
            raise error.FieldError('The maximum temperature should not be less than '
                'the minimum temperature!')

        self._check_lat_(self._lat)

        year_days = 366 if is_leap(self._start_year) else 365

        if isinstance(self._start_day_of_year, int) is False:
            raise ValueError(f'The data start date sequence should be an integer and '
                f'between 1 ~ {year_days}!')
        elif not (1 <= self._start_day_of_year <= year_days):
            raise ValueError(f'The data start date sequence should be an integer and '
                f'between 1 ~ {year_days}!')

    def _calc_(self):

        # 构建轴方向上的日序序列
        doys = _day_of_year_(self._start_year, self._start_day_of_year,
            self._shp[self._axis])
        # 将数据展开到二维
        self._tmax, self._tmin, self._t_mean = self._to_2d_(self._tmax, self._tmin,
            self._t_mean)

        res = np.full(self._tmax.shape, np.nan)

        sli = env.ClimetSlice
        for s in range(0, self._shp[self._axis], sli):

            ra = SolarPositionGrid(doys[s:s+sli], self._lat).solar_radiation_flux_oa()

            res[s:s+sli] = 0.0023 * (self._t_mean[s:s+sli] +
                17.8) * (self._tmax[s:s+sli] - self._tmin[s:s+sli]) ** 0.5 * 0.408 * ra

        return self._from_2d_(res)

class ETPriestleyTaylor(ET0Base):
    '''普里斯特利-泰勒式：只保留辐射平衡项，以 alpha 吸收平流项'''

    def __init__(self, prs, tmax, tmin, ssh, lat, day, ele, rhu = None, alpha = 1.26):

        datas = to_arrays(prs, tmax, tmin, ssh)
        self._prs, self._tmax, self._tmin, self._ssh = datas

        self._lat, self._day, self._ele = to_arrays(lat, day, ele)

        self._rhu = None if rhu is None else to_numeric_array(rhu)

        if not (0.5 <= alpha <= 2.0):
            raise error.ParameterError(
                'The Priestley-Taylor coefficient alpha should be within 0.5 ~ 2.0!')

        self._alpha = alpha

        self._align_(self._tmax.shape)

    def _calc_(self):
        '''【PT_ET0】。普里斯特利-泰勒法计算【日】【作物参考蒸散量（ET0）】。'''

        ra, nd = _extraterrestrial_(self._day, self._lat)

        es = _mean_saturation_vapor_pressure_(self._tmax, self._tmin)

        # 缺湿度观测时按 FAO-56 以最低温对应的饱和水气压代替实际水气压
        if self._rhu is None:
            ea = _saturation_vapor_pressure_(self._tmin)
        else:
            ea = _actual_vapor_pressure_(self._rhu, es)

        rs, rso = _solar_radiation_(ra, nd, self._ssh, self._ele)
        rn = _net_radiation_(rs, rso, ea, self._tmax, self._tmin)

        rc = _psychrometric_constant_(self._prs)
        t_mean = (self._tmax + self._tmin) * 0.5
        dt = _slope_saturation_vapor_pressure_(t_mean)

        res = self._alpha * dt / (dt + rc) * rn * 0.408

        return res

class ETMakkink(ET0Base):
    '''马金克式：以地表短波辐射替代净辐射的平衡态方法，系数源自荷兰冷湿条件'''

    def __init__(self, prs, tmax, tmin, ssh, lat, day, ele, a = 0.61, b = 0.12):

        datas = to_arrays(prs, tmax, tmin, ssh)
        self._prs, self._tmax, self._tmin, self._ssh = datas

        self._lat, self._day, self._ele = to_arrays(lat, day, ele)

        if a <= 0:
            raise error.ParameterError('The Makkink coefficient a should be a positive '
                'number!')

        self._a, self._b = a, b

        self._align_(self._tmax.shape)

    def _calc_(self):
        '''【MK_ET0】。马金克法计算【日】【作物参考蒸散量（ET0）】。'''

        ra, nd = _extraterrestrial_(self._day, self._lat)

        rs = _solar_radiation_(ra, nd, self._ssh, self._ele)[0]

        rc = _psychrometric_constant_(self._prs)
        t_mean = (self._tmax + self._tmin) * 0.5
        dt = _slope_saturation_vapor_pressure_(t_mean)

        res = self._a * dt / (dt + rc) * rs * 0.408 - self._b

        return res
