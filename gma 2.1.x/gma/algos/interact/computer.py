# -*- coding: utf-8 -*-
"""
系统交互操作。
"""
from ..core.iplib import os, partial, Iterable

def MultiThreading(Function, MTParameters, THNumber = 'ALL_CPUS', Process = True, *args, **kwargs):
    '''【多线程】。创建多个线程，实现同一函数多个参数的同步执行。'''
    from concurrent.futures import ThreadPoolExecutor, tqdm
    
    import warnings
    warnings.warn('This function will be removed in a future release!', 
                  category = DeprecationWarning)
    
    
    # 构造偏函数来固定特定参数
    if args:
        if kwargs:
            DEF = partial(Function, *args, **kwargs)
        else:
            DEF = partial(Function, *args)
    else:
        if kwargs:
            DEF = partial(Function, **kwargs)
        else:
            DEF = partial(Function)

    if isinstance(MTParameters, Iterable) is False:
        raise TypeError('The set of parameters must be Iterable! Set type: %s' % type(MTParameters))

    # 初始化线程数
    if THNumber == 'ALL_CPUS':
        THN = os.cpu_count()

    elif isinstance(THNumber, int):
        if THNumber > 0:
            THN = THNumber
        else:
            raise ValueError('The number of threads is not set correctly! The number of threads must be greater than 0 or be ALL_CPUS! Configuration value: %s' % THNumber)
    else:
        raise TypeError('The number of threads is not set correctly! The number of threads must be greater than 0 or be ALL_CPUS! Configuration value: %s' % THNumber)

    # 确认参数
    if len(MTParameters) == 0:
        raise ValueError('Multi-threaded parameters cannot be an empty list!')
    elif len(MTParameters) == 1:
        return [DEF(MTParameters[0])]

    # 确认线程数量
    if THN > len(MTParameters):
        THN = len(MTParameters)
      
    OUTs = []

    # 创建线程池
    Pool = ThreadPoolExecutor(max_workers = THN)
    
    if Process == True:
        TR = tqdm.trange(0, len(MTParameters), THN, desc = f'Total: <{len(MTParameters)}> Thread')
    else:
        TR = range(0, len(MTParameters), THN)

    for i in TR:

        MTP = MTParameters[i: i + THN]
        O = Pool.map(DEF, MTP)
        if THN == 1:
            OUTs.append(O)
        else:
            OUTs = OUTs + list(O)

    Pool.shutdown()

    return OUTs

