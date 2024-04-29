# -*- coding: utf-8 -*-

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

def CallBack(x1, x2, x3):
    
    print('{:□<50s}'.format("█" * int((x1 * 50))) + '{:>3d}%'.format(int(x1 * 100)),
          end = '\r')
    
