# -*- coding: utf-8 -*-

'''
geo 包的依赖入口。

外部库、core 工具与低层扩展都从这里取，模块内的导入行因此指向包本身，而不是
某个同级模块。
'''

## 包内各模块统一从这里取依赖，故这些名字虽不在本文件使用，仍是公开接口
__all__ = ['os', 'np', 'json', 'io', 're', 'xet', 'sqlite3', 'glob', 'warnings',
           'GMA_Data', 'tools', 'error', 'gdata', 'dtypes', 'env', 'init_data',
           'is_iterable', 'pd', '_core']

from ..core import (os, np, json, io, re, xet, sqlite3, glob, warnings, GMA_Data,
                    tools, error, gdata, dtypes, env, init_data, is_iterable)

import pandas as pd

try:
    from . import _core
except ImportError as _error:
    from ._deps import _explain_dll_error_

    raise _explain_dll_error_(_error) from None
