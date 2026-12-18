# -*- coding: utf-8 -*-

def call_back(x1, *args):

    print('{:□<50s}'.format("█" * int((x1 * 50))) + '{:>3d}%'.format(int(x1 * 100)),
          end = '\r')
    
def is_iterable(item):
    it_name = item.__class__.__name__
    if it_name in ['Dataset', 'Layer', 'GeoDatabase', 'Band', 'Feature', 'Geometry'] or 'Base' in it_name[:4]:
        return False 
    elif isinstance(item, str):
        return False

    iterable = getattr(item, '__iter__', False)
    if iterable:
        return True
    return False

def keep_iterable(item):

    if isinstance(item, str):
        items = [item]
    if isinstance(item, dict):
        items = [item]   
    elif is_iterable(item):
        if isinstance(item, list):
            items = item      
        else:
            items = list(item)
    else:
        items = [item]
      
    return items

def resize_items(items, sel_num, repeat = False):
    items = keep_iterable(items)
    if len(items) > sel_num:
        items = items[:sel_num]
    elif len(items) < sel_num:
        if not repeat:
            items = items + [items[-1]] * (sel_num - len(items)) 
        else:
            cur_len = len(items)
            l = sel_num // cur_len
            items = items * l
            end_l = sel_num % cur_len
            items = items + items[:end_l]

    return items

def concat_items(items, connector = '', ignores = ['', None], keep_str_type = False):
    
    items = keep_iterable(items)
    def _get_item_(item):
        if item in ignores:
            return ''
        if isinstance(item, str):
            if keep_str_type and '(' not in item and '"' not in item and "'" not in item:
                item = f'"{item}"'
        else:
            item = str(item)
        return item
    
    if not items:
        return ''

    for i, item in enumerate(items):
        res = _get_item_(item)  
        if res:
            break
 
    for item in items[i + 1:]:
        item = _get_item_(item)
        if item:
            res += f'{connector}{item}'
    return res    
    
def init_data(pycls): 
    return pycls()
    
class IterList:
    
    def __init__(self, data):
        self._data = keep_iterable(data)

    def __len__(self):
        return len(self._data)
        
    def __getitem__(self, indice):
        i = indice % len(self)
        return self._data[i]
        
    def __setitem__(self, indice, value):
        i = indice % len(self)
        self._data[i] = value

    # def __iter__(self):
    #     for d in self._data:
    #         yield d