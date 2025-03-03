# -*- coding: utf-8 -*-

from .iplib import Iterable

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

def CallBack(x1, *args):

    print('{:□<50s}'.format("█" * int((x1 * 50))) + '{:>3d}%'.format(int(x1 * 100)),
          end = '\r')
    
def keep_iterable(Item):
    
    if isinstance(Item, str):
        Items = [Item]
    elif isinstance(Item, Iterable):
        Items = Item
    else:
        Items = [Item]
           
    return Items

def resize_items(Items, SelNum):
    
    Items = keep_iterable(Items)
    
    if len(Items) > SelNum:
        Items = Items[:SelNum]
    elif len(Items) < SelNum:
        Items = Items + [Items[-1]] * (SelNum - len(Items)) 
    return Items

def concat_items(Items, Connector = '', Ignores = ['']):
    
    Items = keep_iterable(Items)
    
    NewItems = [item if isinstance(item, str) else str(item) 
                for item in Items if item not in Ignores]
    res = Connector.join(NewItems)
    
    return res
    

