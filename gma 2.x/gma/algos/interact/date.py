# -*- coding: utf-8 -*-
"""
系统交互操作。
"""
from ..core.iplib import pd

def DateSeries(StartDate, EndDate, DateDelta = 'D', Format = '%Y%m%d'):
    '''【日期序列】。构造一个日期序列列表。'''
    try:
        TS = pd.to_datetime(StartDate, format = Format)
        TE = pd.to_datetime(EndDate,  format = Format)
    except:
        raise TypeError(f'Cannot convert {StartDate, EndDate} to a date in the configured format {Format}!') from None
    
    try:
        DTRange = pd.date_range(TS, TE, freq = DateDelta)
    except:
        raise TypeError(f'Cannot generate date sequences at the configured time interval {DateDelta}!') from None
    
    return DTRange

