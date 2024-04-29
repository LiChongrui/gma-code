# -*- coding: utf-8 -*-
from .iplib import types, dt

########### 其他
# def GetAvailableFreeMemory(Size = None, Percentage = 0.9):
#     '''设置函数执行过程中最大的内存使用量'''
#     import psutil
#     if Size is None:
#         pass
#     elif isinstance(Size, (int, float)):
#         if Size > 0:
#             MS = Size * 1024 ** 2
#             return MS

#     if isinstance(Size, (int, float)):
#         if Percentage > 0:
#             MP = psutil.virtual_memory().free * Percentage
#         else:
#             MP = psutil.virtual_memory().free * 0.9
#     else:
#         MP = psutil.virtual_memory().free * 0.9

#     return MP

# def _InitAPIClass(pycls):
#     '''自动初始化类'''
#     Funs = [m for m in dir(pycls) if m.startswith('__') is False]
#     Name = pycls.__name__
    
#     NewM = types.ModuleType(Name)

#     for Fun in Funs:
#         Module = getattr(pycls, Fun)
#         setattr(NewM, Fun, Module)
    
#     return NewM

# def _InitCONSClass(pycls):
#     '''自动初始化常数类'''

#     return pycls()

# def Timer(func):
#     def wrapper(*args, **kwargs):
#         StartTime = dt.datetime.now()
#         Result = func(*args, **kwargs)
#         EndTime = dt.datetime.now()
#         print(EndTime - StartTime)
#         return Result
#     return wrapper