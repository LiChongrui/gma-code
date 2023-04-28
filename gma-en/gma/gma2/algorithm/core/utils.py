# -*- coding: utf-8 -*-
from .iplib import psutil

########### 其他
def GetAvailableFreeMemory(Size = None, Percentage = 0.9):
    '''设置函数执行过程中最大的内存使用量'''

    if Size is None:
        pass
    elif isinstance(Size, (int, float)):
        if Size > 0:
            MS = Size * 1024 ** 2
            return MS

    if isinstance(Size, (int, float)):
        if Percentage > 0:
            MP = psutil.virtual_memory().free * Percentage
        else:
            MP = psutil.virtual_memory().free * 0.9
    else:
        MP = psutil.virtual_memory().free * 0.9

    return MP

