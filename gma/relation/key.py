# -*- coding: utf-8 -*-

import psutil
from gma.relation import driver

RasterFormat = driver.RasterFormatInfo().TransformableFormats

FillingMethod = {'time', 'index', 'values', 'pad', 'nearest', 'zero', 'slinear', 
                 'quadratic', 'cubic', 'spline', 'barycentric', 'polynomial', 
                 'from_derivatives', 'linear', 'krogh', 'piecewise_polynomial',
                 'pchip', 'akima', 'cubicspline'}

class SupportedDataType:
    '''支持的数据类型'''
    RasterDataType = {'Unknown': 0,
                      'Byte': 1,
                      'UInt16': 2,
                      'Int16': 3,
                      'UInt32': 4,
                      'Int32': 5,
                      'Float32': 6,
                      'Float64': 7,
                      'CInt16': 8,
                      'CInt32': 9,
                      'CFloat32': 10,
                      'CFloat64': 11
                      }
    
    
    DataType = {'Unknown': 0,
                'Byte': 1,
                'UInt16': 2,
                'Int16': 3,
                'UInt32': 4,
                'Int32': 5,
                'Float32': 6,
                'Float64': 7,
                'CInt16': 8,
                'CInt32': 9,
                'CFloat32': 10,
                'CFloat64': 11
                }
    
    FieldDataType = {'Integer': 0,
                     'IntegerList': 1,
                     'Real': 2,
                     'RealList': 3,
                     'String': 4,
                     'StringList': 5,
                     'WideString': 6,
                     'WideStringList': 7,
                     'Binary': 8,
                     'Date': 9,
                     'Time': 10,
                     'DateTime': 11,
                     'Integer64': 12,
                     'Integer64List': 13
                     }

ResampleMethod = {'Nearest Neighbour': 0,
                  'Bilinear': 1,
                  'Cubic': 2,
                  'CubicSpline': 3,
                  'Lanczos': 4,
                  'Average': 5,
                  'RMS': 6,
                  'Mode': 7
                  }

FeatureType = {'Unknown': 0,
               'Point': 1,
               'Line': 2,
               'Polygon': 3,
               'Multipoint': 4,
               'Multiline': 5,
               'Multipolygon': 6,
               'LinearRing': 101
               }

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
    
def GetRasterEXTFromDriver(Driver):
    '''根据栅格驱动名称输出扩展名。--> str'''
    return driver.GetRasterFormat(Driver).Extension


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


def GetVectorEXTFromDriver(Driver):
    '''根据矢量驱动名称输出扩展名。--> str'''
    return driver.GetVectorFormat(Driver).Extension


VectorFormat = driver.VectorFormatInfo().CreatableFormats


########### 其他

def SetMemoryUse(Size = None, Percentage = 0.9):
    '''
    简介
    ----------
    设置函数执行过程中最大的内存使用量。

    **可选参数
    ----------
    Size = number。设置函数可调用的内存大小，单位为 MB。默认不设置（None）。如果设置了 Size 且设置值正确，则 Percentage 参数不在生效；否则，将返回 Percentage 参数的结果。

    Percentage = number。设置函数可调用的内存占比。默认（0.9）为系统可用内存的 90%。如果 Percentage 设置值异常，则返回默认大小。

    返回
    ----------
    可调用内存大小，单位为 Byte。

    '''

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

