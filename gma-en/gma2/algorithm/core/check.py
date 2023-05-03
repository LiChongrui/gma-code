# -*- coding: utf-8 -*-

from .iplib import os, np, Iterable

def ValueType(Value, Type = 'str'):
    '''数据类型检查'''
    
    ErrorInfo = f'The value "{Value}" must be {Type}!'

    # 字符串
    if Type == 'str':
        if isinstance(Value, str) is False:
            raise TypeError(ErrorInfo)
        
    # 整型数类(非负整数、正整数、整数)
    elif Type in ['uint', 'pint', 'int']:
        if isinstance(Value, int) is False:
            raise TypeError(ErrorInfo)
        elif Type == 'uint':
            if Value < 0:
                raise TypeError(ErrorInfo)
        elif Type == 'pint':
            if Value <= 0:
                raise TypeError(ErrorInfo)
    # 布尔型
    elif Type == 'bool':
        if isinstance(Value, bool) is False:
            raise TypeError(ErrorInfo)
            
    # 实数类（所有数字，非负实数，正实数，实数）
    elif Type in ['unfinite', 'ureal', 'preal', 'real']:
        
        if isinstance(Value, (int, float)) is False:
            raise TypeError(ErrorInfo)
        if np.isfinite(Value):
            if Type == 'preal': # 正数
                if Value <= 0:
                    raise TypeError(ErrorInfo)
            elif Type == 'ureal': # 非负实数
                if Value < 0:
                    raise TypeError(ErrorInfo)
        elif Type == 'unfinite': # 包含无效值 nan 或 inf
            pass
        else: # 实数
            raise TypeError(ErrorInfo)
    # 其他
    else:
        raise TypeError(f'Unknown type: "{Type}"!')
    
    return Value


####### 路径和字符
def ChineseStr(String):
    '''中文字符检查'''
    for CH in str(String):
        if (u'\u4e00' <= CH <= u'\u9fff'):
            return True
    return False
                          
def ParentPath(Path, Format = None):
    '''父文件夹路经检查!'''

    Path = ValueType(Path, Type = 'str')

    if Format in ['netCDF']:
        if ChineseStr(Path) == True:
            raise ValueError(f'Drive format {Format} does not support Chinese path: {Path}!' )

    DirPath = os.path.dirname(Path)
    
    if os.path.isdir(DirPath) is False:
        raise ValueError(f'The path "{Path}" does not exist!')
        
    return Path
                
def DirPath(Path, Format = None):
    '''文件夹路经检查'''
    Path = ValueType(Path, Type = 'str')
    
    if os.path.exists(Path) is False:
        raise ValueError(f'The path "{Path}" does not exist!')
        
    # 不支持中文的驱动
    if Format in ['netCDF']:
        if ChineseStr(Path) == True:
            raise TypeError(f'Drive format {Format} does not support Chinese path: {Path}!' )
            
    return Path

def INITBoundary(Boundary):
    '''四至边界检查'''
    try:
        if len(Boundary) != 4:
            raise ValueError('Interpolation boundary must have 4 elements!')
    except:
        raise ValueError('Interpolation boundary must have 4 elements!')

    Left, Bottom, Right, Top = [ValueType(b, 'rnumber') for b in Boundary]

    if Left >= Right:
        raise ValueError(f'The right boundary ({Right}) must be larger than the left boundary ({Left})!')
    if Bottom >= Top:
        raise ValueError(f'The top boundary ({Top}) must be larger than the bottom boundary ({Bottom})!')
    return Left, Bottom, Right, Top

def IterOBJ(Object):
    '''生成可迭代对象列表'''
    if isinstance(Object, str):
        return [Object]
    if isinstance(Object, Iterable):
        return list(Object)
    else:
        return [Object]
