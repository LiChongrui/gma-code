# -*- coding: utf-8 -*-
'''gma exceptions: a root class and six leaves split by what the caller must fix.'''

from . import tools
from . import np

__all__ = ['GMAError', 'ParameterError', 'FieldError', 'SpatRefError',
           'GeomError', 'DriverError', 'LayerError']

def concat_items(items = None):
    '''Join a group of values into the snippet of an error message.'''

    items = [] if items is None else items
    # numpy 标量转成原生数值，避免报错信息里出现 np.int64(5) 这类写法
    items = [
        item.item() if isinstance(
        item, np.generic) else item for item in tools.keep_iterable(items)]
    itemInfo = str(items)[1:-1]
    return itemInfo

###############################################################################

class GMAError(Exception):
    '''Root of all gma exceptions, building a three-part message.'''

    def __init__(self, msg = '', errors = None, all_sels = None, **kwargs):
        # 允许传入 list、tuple、dict_keys、ndarray 等，避免对数组直接判空
        errors = [] if errors is None else tools.keep_iterable(errors)
        all_sels = [] if all_sels is None else tools.keep_iterable(all_sels)
        all_info = ''
        if all_sels:
            all_info = f' Please select one from {concat_items(all_sels)}.'
        err_info = f'Undefined {concat_items(errors)}.' if errors else ''
        self.msg = msg + err_info + all_info

    def __str__(self):
        return self.msg

class ParameterError(GMAError):
    '''Invalid argument: out of range, wrong type, shape mismatch or unknown name.'''

class FieldError(GMAError):
    '''Invalid data: empty input, missing values, or an unknown field name.'''

    def __init__(self, msg = '', errors = None, all_sels = None, **kwargs):
        errors = [] if errors is None else tools.keep_iterable(errors)
        err_info = f'Field {concat_items(errors)} does not exist.' if errors else ''
        super().__init__(msg + err_info, all_sels = all_sels)

class SpatRefError(GMAError):
    '''Invalid coordinate reference: bad definition, missing, or out of extent.'''

class GeomError(GMAError):
    '''Invalid geometry: cannot be parsed, or the geometry is broken.'''

    def __init__(self, msg = '', **kwargs):
        msg = msg if msg else 'Geometry exceptional or non-existent geometry! '
        super().__init__(msg, **kwargs)

class DriverError(GMAError):
    '''Invalid file or driver: cannot open, unknown name, or lacks the ability.'''

class LayerError(GMAError):
    '''Operation not allowed by layer state: wrong type, read-only, empty, closed.'''
