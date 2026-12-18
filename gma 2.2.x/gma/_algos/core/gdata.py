# -*- coding: utf-8 -*-

pstyle = '''
<style>
.container {
   display: flex;
   gap: 50px;
   align-items: flex-start;
}
.base_info {
    font-size:11.5px;
    color:#696969;
    font-style:italic;
    text-overflow:ellipsis;
    overflow:hidden;
    white-space:nowrap;
}
.data_type {
    font-size:12px;
}

.img {
    /*border: 1px solid lightgray;*/
}
</style>
'''

class GMAHTMLTable:
    def __init__(self, column_size = 5, index_size = 1, group_size = 0, flex = False, style = None):
        self._base = []
        self._head = []
        self._data = []
        self._type = []
        self._text = []
        self._cont = []

        self._column_total = column_size + index_size + group_size
        
        self._templ_head = f'<tr>{"<th>%s</th>"*(self._column_total)}</tr>'
        self._templ_type = f'<tr>{"<td></td>"*(index_size + group_size)}{"""<td class="data_type">%s</td>"""*column_size}</tr>'

        self._templ_row = f'<tr>{"<th>%s</th>"*index_size}{"<td>%s</td>" * column_size}</tr>'

        self._templ_text = '<p>%s</p>'
        
        cont = ' class="container"' if flex else ""
        self._templ_table = f'<div{cont}>%s</div>'

        self._stype = style if style else pstyle

    def set_base_info(self, base_info = {}):
        if base_info:
            infos = '&emsp;'.join([f'<strong>{bn}: </strong>{bv}' for bn, bv in base_info.items()])
            self._base = (f'<p class="base_info">&ensp;%s</p>') % infos
    
    def add_type(self, types):
        self._type.append(self._templ_type % tuple(types))
    
    def add_head(self, head):
        self._head.append(self._templ_head % tuple(head))
        
    def add_row(self, row):
        self._data.append(self._templ_row % tuple(row))

    def add_group_row(self, row, rowspan = 1, valign = "top"):
        temp = f'<tr><th rowspan="{rowspan}" valign="{valign}">%s</th>{self._templ_row[4:-5]}</tr>'
        self._data.append(temp % tuple(row))

    def add_text(self, text):
        self._text.append(self._templ_text % text)

    def add_container(self, data):
        self._cont.append(data)

    def _repr_html_(self):
        return self.to_html(keep_row_shape = True)
    
    def __len__(self):
        return len(self._data)
    
    def to_html(self, keep_row_shape = False, style = {}):

        base = ''.join(self._base)
        dtype = ''.join(self._type)
        head = '<thead>%s</thead>' % (dtype + ''.join(self._head))
        if keep_row_shape:
            from .env import JupyterShowMaxShape
            r = JupyterShowMaxShape[0]
            if len(self._data) <= r:
                data = '<tbody>%s</tbody>' % ''.join(self._data)
            else: 
                add_text = self._templ_row % tuple(['...'] * self._column_total)
                l = r // 2
                data0 = self._data[:l]
                data1 = self._data[-l+1:]
                data = '<tbody>%s</tbody>' % ''.join(data0 + [add_text] + data1)  
        else:
            data = '<tbody>%s</tbody>' % ''.join(self._data)

        text = ''.join(self._text)
        cont = ''.join(self._cont)

        if isinstance(style, dict):
            stl = []
            for k, v in style.items():
                stl.append(f'{k}:{v}')
            stl = ';'.join(stl)
            t_style = f' style="{stl}"'
        elif style:
            t_style = f' style="{style}"'
        else:
            t_style = ''

        table = self._templ_table % (f'<table{t_style}>{head}{data}</table>' + cont)

        return self._stype + base + table + text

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
    def __getitem__(self, indices):
        V = getattr(self, indices, None)
        if V is None:
            raise AttributeError(f"{self.__class__.__name__} "
                                 f"has no constant '{indices}'.")
        return V
        
    def __setitem__(self, indices, values):
        exec(f'self.{indices} = {values}')
        
    pycls.__getitem__ = __getitem__
    pycls.__setitem__ = __setitem__
    
    return pycls()    
