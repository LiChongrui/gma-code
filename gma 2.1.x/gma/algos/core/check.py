# -*- coding: utf-8 -*-

from .iplib import np, os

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

        if isinstance(Value, (int, float)):        
            pass
        else:
            if np.size(Value) != 1:
                raise TypeError(ErrorInfo)            
            elif isinstance(Value, np.integer):
                Value = int(Value.flatten()[0])
            elif isinstance(Value, np.floating):
                Value = float(Value.flatten()[0])
            else:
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

def INITBoundary(Boundary):
    '''四至边界检查'''
    try:
        Left, Bottom, Right, Top = [ValueType(b, 'real') for b in Boundary][:4]
    except:
        raise ValueError('Boundary must have 4 elements!')

    if Left <= Right and Bottom <= Top:
        pass
    else:
        raise ValueError(f'Top ({Top}) must be larger than bottom ({Bottom}) and '
                         f'right ({Right}) must be larger than left ({Left})!')
 
    return Left, Bottom, Right, Top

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
    if DirPath[:7].lower() != '/vsimem':
        if os.path.isdir(DirPath) is False:
            raise ValueError(f'The folder path "{DirPath}" does not exist!')
            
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
