# -*- coding: utf-8 -*-

from .base import np, error
    
def get_st_en_points(points):
    '''获取端点'''
    st, en = [], []
    for p in points:
        if len(p) >= 2:
            st.append(p[:2])
            en.append(p[-2:][::-1])
    return st, en

def get_ticks_and_lloc(points, length, tick_pad):
    '''获取刻度和标注点'''

    p0 = points[0]
    p_1 = points[1]

    # 按照两点计算延长点
    a, b = p0[0] - p_1[0], p0[1] - p_1[1]
    c = (a ** 2 + b ** 2) ** 0.5

    ## 刻度点
    p1 = [length * (a / c) + p0[0], length * (b / c) + p0[1]]
    p2 = [tick_pad * (a / c) + p1[0], tick_pad * (b / c) + p1[1]]

    # 角度
    angle = np.rad2deg(np.arcsin(abs(b) / c))
    if a < 0:
        if b >= 0: # 第四象限
            angle = 180 - angle
        else: # 第三象限
            angle = angle + 180
    else:
        if b <= 0: # 第二象限
            angle = 360 - angle
        else: # 第一象限
            pass 

    return [*p0, *p1, *p2, angle] 
    
def hor_ver_adjust(angle):
    '''根据角度计算调整方式'''
    if (135 >= angle >= 45):
        horizontal = 'center'
        vertical = 'bottom'
    elif (225 > angle > 135):
        horizontal = 'right'
        vertical = 'center'   
    elif (315 >= angle >= 225):
        horizontal = 'center'
        vertical = 'top'
    else:
        horizontal = 'left'
        vertical = 'center'  
    return [horizontal, vertical]  

def strip_end(v):
    v = str(v)
    if '.' in v:
        v = v.rstrip('0').rstrip('.') 
    return v
    
def format_grid_label(value, unit = 'D', precision = 0):
    '''格式化网格标注'''
    
    if np.isfinite(value) == False:
        return ''
    unit = str(unit).upper()
    precision = precision if isinstance(precision, int) else 0
    
    # 转换单位
    value = 180 if value == -180 else value
    x = '-' if value < 0 else '+' if value > 0 else ''

    # 度分
    value = abs(value)    
    degree = int(value)
    minute = (value - degree) * 60
    
    if unit == 'DM':
        minute = round(minute, precision)
        if minute == 60:
            degree, minute = degree + 1, 0.0
        degree = str(degree)
        minute = strip_end(minute)
        second = "0"
        v = f'{degree}°{minute}′'   
        
    elif unit == 'DMS': 
        second = round((minute - int(minute)) * 60, precision)
        minute = int(minute) 
        if second == 60:
            minute, second = minute + 1, 0.0
        if minute == 60:
            degree, minute = degree + 1, 0

        degree = str(degree)
        minute = str(minute)
        second = strip_end(second)
        
        v = f'{degree}°{minute}′{second}″'

    else:
        degree = strip_end(round(value, precision))
        minute = "0"
        second = "0"
        v = degree + '°'
        
    if degree == minute == second == "0":
        pass
    elif degree == "180" and minute == second == "0":
        pass
    else:
        v = x + v 

    return v

################### 数组拉伸和矫正
def remap_range(remap, nodata, method):
    '''生成分段函数'''
    remap = np.atleast_1d(remap)

    if remap.ndim == 1:
        rar2 = np.zeros((remap.size, 2))
        rar2[:, 0] = remap
        rar2[:, 1] = np.arange(remap.size)
        remap = rar2
    elif remap.ndim != 2 or remap.shape[1] != 2:
        raise error.PlotError('The remap object must be a 2-D array (n × 2).')
    
    asel = remap[:, 0].argsort()

    if method == 'Range':
        symbol = '<='
    elif method == 'Unique':
        symbol = '=='
    else:
        raise error.PlotError(error =[method], all_sels = ['Range', 'Unique'])

    s_nodata = str(nodata) if np.isfinite(nodata) else f'np.{nodata}'
        
    cond_list, values = [], []
        
    for i in asel:
        r, v = remap[i]
        if np.isfinite(r):
            cond = f'draw_data{symbol}{r}'
        else:
            cond = f'np.is{r}(draw_data)'
            
        if np.isfinite(v):
            value = str(v)
        else:
            value = f'np.{v}'
   
        cond_list.append(cond)
        values.append(value)

    return cond_list, values, remap[:, 1], s_nodata
