# -*- coding: utf-8 -*-

from .base import np, partial, ToNumericArray, Stretch, Correction
    
def GetSTENPoints(Points):
    '''获取端点'''
    ST, EN = [], []
    for p in Points:
        if len(p) >= 3:
            ST.append(p[:2])
            EN.append(p[-2:][::-1])
    return ST, EN

def GetTicksAndLLOC(Points, Length, TickPad):
    '''获取刻度和标注点'''

    P0 = Points[0]
    P_1 = Points[1]

    # 按照两点计算延长点
    A, B = P0[0] - P_1[0], P0[1] - P_1[1]
    C = (A ** 2 + B ** 2) ** 0.5

    ## 刻度点
    P1 = [Length * (A / C) + P0[0], Length * (B / C) + P0[1]]
    P2 = [TickPad * (A / C) + P1[0], TickPad * (B / C) + P1[1]]

    # 角度
    Angle = np.rad2deg(np.arcsin(abs(B) / C))

    if A < 0:
        if B >= 0: # 第四象限
            Angle = 180 - Angle
        else: # 第三象限
            Angle = Angle + 180
    else:
        if B <= 0: # 第二象限
            Angle = 360 - Angle
        else: # 第一象限
            pass               

    return [*P0, *P1, *P2, Angle] 
    
    
def HorVerAdjust(Angle):
    '''根据角度计算调整方式'''
    if (135 >= Angle >= 45):
        Horizontal = 'center'
        Vertical = 'bottom'
    elif (225 > Angle > 135):
        Horizontal = 'right'
        Vertical = 'center'   
    elif (315 >= Angle >= 225):
        Horizontal = 'center'
        Vertical = 'top'
    else:
        Horizontal = 'left'
        Vertical = 'center'  
    return [Horizontal, Vertical]  

def FormatGridLabel(Value, Unit = 'D', Precision = 0):
    '''格式化网格标注'''
    
    if np.isfinite(Value) == False:
        return ''
    
    # 转换单位
    if Value == -180:
        Value == 180

    if Value < 0:
        X = '-'
    elif Value > 0:
        X = '+'
    else:
        X = ''
        
    Value = abs(Value)    
    Degree = int(Value)
    Minute = (Value - Degree) * 60
    if Unit == 'DM':
        Minute = round(Minute, Precision)
        if Minute == 60:
            Degree = str(Degree + 1)
            Minute = 0
        Minute = str(Minute).rstrip('0').rstrip('.')
        Second = "0"
        Degree = str(Degree)

        V = f'{Degree}°{Minute}′'
        
    elif Unit == 'DMS':
        Second = round((Minute - int(Minute)) * 60, Precision)
        if Second == 60:
            Minute = int(Minute) + 1
            Second = 0
        else:
            Minute = int(Minute)   
            # Second = str(Second).rstrip('0').rstrip('.')
        
        if Minute == 60:
            Degree = Degree + 1
            Minute = 0
            
        Degree = str(Degree)
        Second = str(Second).rstrip('0').rstrip('.')
        Minute = str(Minute)
        
        V = f'{Degree}°{Minute}′{Second}″'

    else:
        Degree = str(round(Value, Precision)).rstrip('0').rstrip('.')
        Minute = "0"
        Second = "0"
        V = Degree + '°'
        
    if Degree == Minute == Second == "0":
        pass
    elif Degree == "180" and Minute == Second == "0":
        pass
    else:
        V = X + V  

    return V

################### 数组拉伸和矫正
def StretchA(Data, Method = 'Percentage', StretchPROP = {}):
    '''拉伸数组！'''
    
    StrMethod = getattr(Stretch, Method, None)
    
    if StrMethod is None:
        Ms = [n for n in dir(Stretch) if '_' not in n]
        raise ValueError(f'Please select one method from {Ms}.')
            
    InitParNames = Stretch.__init__.__code__.co_varnames[1:]
    StrMethodParNames = StrMethod.__code__.co_varnames[1:]
    
    InitPar, FunPar = {}, {}
    for k, v in StretchPROP.items():
        if k in InitParNames:
            InitPar[k] = v
        elif k in StrMethodParNames:
            FunPar[k] = v
        else:
            print(f'The "{Method}" method has ignored the non-existent parameter: {k}.')

    Out = eval(f'Stretch(Data, **{InitPar}).{Method}(**{FunPar})')

    return Out        
        
def CorrectionA(Data, Method = 'Gamma', CorrectionPROP = {}):
    '''数据矫正。'''

    CorMethod = getattr(Correction, Method, None)
    
    if CorMethod is None:
        Ms = [n for n in dir(Correction) if '_' not in n]
        raise ValueError(f'Please select one method from {Ms}')
        
    InitParNames = Correction.__init__.__code__.co_varnames[1:]
    StrMethodParNames = CorMethod.__code__.co_varnames[1:]

    InitPar, FunPar = {}, {}
    for k, v in CorrectionPROP.items():
        if k in InitParNames:
            InitPar[k] = v
        elif k in StrMethodParNames:
            FunPar[k] = v
        else:
            print(f'The "{Method}" method has ignored the non-existent parameter: {k}.')

    Out = eval(f'Correction(Data, **{InitPar}).{Method}(**{FunPar})')

    return Out

def RemapRange(Remap, NoData, Method):
    '''生成分段函数'''
    Remap = ToNumericArray(Remap)

    if Remap.ndim == 1:
        PD = np.zeros((Remap.size, 2))
        PD[:, 0] = Remap
        PD[:, 1] = np.arange(Remap.size)
        Remap = PD
    
    elif Remap.ndim != 2 or Remap.shape[1] != 2:
        raise ValueError('The remap object must be a 2-D array (n × 2).')

    Remap = Remap[~np.isnan(Remap[:, 0])]
    Remap[~np.isfinite(Remap)] = NoData
    Remap = Remap[Remap[:, 0].argsort()]

    if Method == 'Range':
        Symbol = '<='
    elif Method == 'Unique':
        Symbol = '=='
    else:
        raise ValueError(f'Undefined method: {Method}. Please select one from Range, Unique!')

    CD = [f'Data=={NoData}'] + [f'Data{Symbol}{i}' if np.isfinite(i) else f'Data{Symbol}np.{str(i)}' 
          for i in Remap[:, 0]]
    CondList = ', '.join(CD)

    V = [str(NoData)] + [str(i) if np.isfinite(i) else f'np.{str(i)}' for i in Remap[:, 1]]
    Values = ', '.join(V)    

    return CondList, Values   
