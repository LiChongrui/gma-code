# -*- coding: utf-8 -*-

from . import static

def GetResampleCode(ResampleMethod):
    '''GMA 重采样方法转到 GDAL 重采样代码'''
    
    if ResampleMethod in static.RMethods.keys():
        return static.RMethods[ResampleMethod]
    else:
        raise ValueError(f'Resample method "{ResampleMethod}" does not supported! Please select on from {list(static.RMethods)}!') 
                         
def GetResampleMethod(ResampleMethod):
    '''GMA 重采样方法转到 GDAL 重采样代码'''
    
         
    if ResampleMethod in static.RMethods.keys():
        return ResampleMethod
    else:
        raise ValueError(f'Resample method "{ResampleMethod}" does not supported! Please select on from {list(static.RMethods)}!') 
