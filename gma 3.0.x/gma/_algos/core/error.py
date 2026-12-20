# -*- coding: utf-8 -*-

from . import tools
from . import np

def concat_items(items = []):
    # numpy 标量转成原生数值，避免报错信息里出现 np.int64(5) 这类写法
    items = [item.item() if isinstance(item, np.generic) else item for item in tools.keep_iterable(items)]
    itemInfo = str(items)[1:-1]
    return itemInfo

###############################################################################

class GMAError(Exception):
    def __init__(self, msg = '', errors = [], all_sels = [], **kwargs):
        # 允许传入 list、tuple、dict_keys、ndarray 等，避免对数组直接判空
        errors = [] if errors is None else tools.keep_iterable(errors)
        all_sels = [] if all_sels is None else tools.keep_iterable(all_sels)
        all_info = f' Please select one from {concat_items(all_sels)}.' if all_sels else ''
        err_info = f'Undefined {concat_items(errors)}.' if errors else ''
        self.msg = msg + err_info + all_info
    def __str__(self):
        return self.msg
    
class PlotError(GMAError):
    def __init__(self, msg = '', *args, **kwargs): 
        super().__init__(msg, *args, **kwargs)

class SpmisError(GMAError):
    def __init__(self, msg = '', *args, **kwargs): 
        super().__init__(msg, *args, **kwargs)

class ArrmtError(GMAError):
    def __init__(self, msg = '', *args, **kwargs): 
        super().__init__(msg, *args, **kwargs)

class ClimetError(GMAError):
    def __init__(self, msg = '', *args, **kwargs): 
        super().__init__(msg, *args, **kwargs)

class RSVIError(GMAError):
    def __init__(self, msg = '', *args, **kwargs): 
        super().__init__(msg, *args, **kwargs)
 
class ProjError(GMAError):
    def __init__(self, msg = '', *args, **kwargs): 
        super().__init__(msg, *args, **kwargs)

class SpatRefError(GMAError):
    def __init__(self, msg = '', *args, **kwargs): 
        super().__init__(msg, *args, **kwargs)

class GeomError(GMAError):
    def __init__(self, msg = '', *args, **kwargs):
        msg = msg if msg else 'Geometry exceptional or non-existent geometry! '
        super().__init__(msg, *args, **kwargs)
   
class TranslateError(GMAError):
    def __init__(self, msg = '', *args, **kwargs):
        msg = msg if msg else 'An error occurred during translating! '
        super().__init__(msg, *args, **kwargs)

###############################################################################
class ParameterError(GMAError):
    def __init__(self, msg = '', **kwargs):
        super().__init__(msg, **kwargs)

class FormatError(GMAError):
    def __init__(self, msg = '', **kwargs):
        super().__init__(msg, **kwargs)

class LayerError(GMAError):
    def __init__(self, msg = '', **kwargs):
        super().__init__(msg, **kwargs)

class FieldError(GMAError):
    def __init__(self, msg = '', errors = [], all_sels = [], **kwargs):
        errors = [] if errors is None else tools.keep_iterable(errors)
        err_info = f'Field {concat_items(errors)} does not exist.' if errors else ''
        super().__init__(msg + err_info, all_sels = all_sels)

class MethodError(GMAError):
    def __init__(self, msg = '', errors = [], all_sels = [], **kwargs): 
        errors = [] if errors is None else tools.keep_iterable(errors)
        err_info = f'Undefined method {concat_items(errors)} does not exist.' if errors else ''
        super().__init__(msg + err_info, all_sels = all_sels)

        