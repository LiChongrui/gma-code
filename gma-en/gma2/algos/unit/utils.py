# -*- coding: utf-8 -*-
"""
空间杂项计算。
"""
from . import constants

def INITUint(UnitName, Type = 'Mass'):
    '''检查单位名，并返标准单位到输入单位的换算值'''
    DefinedUint = getattr(constants, Type)
    if UnitName not in DefinedUint.keys() :
        raise ValueError(f"Unit {UnitName} is Undefined! Supported units: {', '.join(list(DefinedUint.keys()))}!")
    else:
        return DefinedUint[UnitName]


    
    
    
