# -*- coding: utf-8 -*-

from ..core.iplib import namedtuple, np
from ..core import error
from ..arrmt.base import to_num_arrays_with_same_shape, to_numeric_array

class VIDataPreparation:
    
    def __init__(self, *args):
        '''初始化数据'''
        self._datas = to_num_arrays_with_same_shape(*args)


