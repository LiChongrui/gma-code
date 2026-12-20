# -*- coding: utf-8 -*-
"""
测试用的取数封装。

包内目前只提供类，还没有函数式对外接口；这里按类取值，供各测试脚本调用。
"""

import os
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)

from gmapalmer import PalmersBase, ScpdsiBase  # noqa: E402

def PDSI(pre, pet, awc, **kwargs):
    '''PDSI'''
    return PalmersBase(pre, pet, awc, **kwargs).calculate()["PDSI"]

def PHDI(pre, pet, awc, **kwargs):
    '''PHDI'''
    return PalmersBase(pre, pet, awc, **kwargs).calculate()["PHDI"]

def PMDI(pre, pet, awc, **kwargs):
    '''PMDI'''
    return PalmersBase(pre, pet, awc, **kwargs).calculate()["PMDI"]

def ZIndex(pre, pet, awc, **kwargs):
    '''Z'''
    return PalmersBase(pre, pet, awc, **kwargs).calculate()["Z"]

def SCPDSI(pre, pet, awc, **kwargs):
    '''scPDSI'''
    return ScpdsiBase(pre, pet, awc, **kwargs).calculate()
