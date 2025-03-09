# -*- coding: utf-8 -*-

from . import tools

class GMAError(Exception):
    def __init__(self, msg = None, default = '', *args, **kwargs): 
        self.msg = default if msg is None else msg
    def __str__(self):
        return self.msg

class GeomError(GMAError):
    def __init__(self, msg = None, *args, **kwargs):
        default = 'Geometry exceptional or non-existent geometry!'
        super().__init__(msg, default)

class MethodError(GMAError):
    def __init__(self, msg = None, errors = [], allSels = [], **kwargs):
        
        if errors:
            errInfo = f''' "{tools.concat_items(errors, '", "')}"'''
        if allSels:
            allInfo = f''' Please select one from "{tools.concat_items(allSels, '", "')}".'''

        default = f'Undefined method{errInfo}.{allInfo}'
        super().__init__(msg, default)
        
class TranslateError(GMAError):
    def __init__(self, msg = None, *args, **kwargs):
        default = 'An error occurred during translating!'
        super().__init__(msg, default)
        
        