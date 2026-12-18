# -*- coding: utf-8 -*-

from . import tools

def concat_items(items = []):
    itemInfo = tools.concat_items(items, connector = ', ', keep_str_type = True)
    return itemInfo

###############################################################################

class GMAError(Exception):
    def __init__(self, msg = '', errors = [], all_sels = [], **kwargs): 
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
        err_info = f'Field {concat_items(errors)} does not exist.' if errors else ''
        super().__init__(msg + err_info, all_sels = all_sels)

class MethodError(GMAError):
    def __init__(self, msg = '', errors = [], all_sels = [], **kwargs): 
        err_info = f'Undefined method {concat_items(errors)} does not exist.' if errors else ''
        super().__init__(msg + err_info, all_sels = all_sels)

        