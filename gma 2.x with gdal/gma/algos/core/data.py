# -*- coding: utf-8 -*-

class GMADataType:
    '''gma data type class'''
    def __init__(self, name, code = 0, opt_dt = None, default = None, *args, **kwargs):
        self.name = name
        self.code = code
        if opt_dt:
            self.opt_dt = opt_dt
            
        if default:
            self.default = default
            
        for k, v in kwargs.items():
            if v is None:
                continue
            self.__dict__[k] = v

    def __str__(self):
        return self.name

    def __repr__(self):
        return self.name

def const(pycls, ermsg = ''):
    '''常数类'''
    def __getitem__(self, Indices):
        V = getattr(self, Indices, None)
        if V is None:
            raise AttributeError(f"{self.__class__.__name__} "
                                 f"has no constant '{Indices}'.")
        return V
        
    def __setitem__(self, Indices, Values):
        exec(f'self.{Indices} = {Values}')
        
    pycls.__getitem__ = __getitem__
    pycls.__setitem__ = __setitem__
    
    return pycls()    
