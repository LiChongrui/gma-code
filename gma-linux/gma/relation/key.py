# -*- coding: utf-8 -*-

import psutil
from . import driver
from .dtype import *

def GenRCOptions(Format):
    '''根据栅格格式生成创建选项。--> list''' 
    CreationOptionInfo = driver.GetRACreationOption(Format)
    if len(CreationOptionInfo) == 0:
        CreationOption =  []
    else:
        NAIndex = CreationOptionInfo.index[CreationOptionInfo['default'].isna()]
        CreationOptionInfo = CreationOptionInfo.drop(index = NAIndex)
        CreationOption = list(CreationOptionInfo['name'] + '=' + CreationOptionInfo['default'])
    return CreationOption

def GenVLCOptions(Format):
    '''根据栅格格式生成创建选项。--> list''' 
    CreationOptionInfo = driver.GetVELayerCreationOption(Format)
    if len(CreationOptionInfo) == 0:
        CreationOption =  []
    else:
        NAIndex = CreationOptionInfo.index[CreationOptionInfo['default'].isna()]
        CreationOptionInfo = CreationOptionInfo.drop(index = NAIndex)
        CreationOption = list(CreationOptionInfo['name'] + '=' + CreationOptionInfo['default'])
    return CreationOption

########### 其他
def SetMemoryUse(Size = None, Percentage = 0.9):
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

###### 以下内容后续删除    
def GetRasterEXTFromDriver(Driver):
    '''根据栅格驱动名称输出扩展名。--> str'''
    return driver.GetRasterFormat(Driver).Extension

def GetVectorEXTFromDriver(Driver):
    '''根据矢量驱动名称输出扩展名。--> str'''
    return driver.GetVectorFormat(Driver).Extension
