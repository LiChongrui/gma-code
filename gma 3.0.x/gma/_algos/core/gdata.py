# -*- coding: utf-8 -*-

dstyle = '''
<style>
    .dict-container {

    }

    .base_info {
        font-size:11.5px;
        color:#696969;
        font-style:italic;
        text-overflow:ellipsis;
        overflow:hidden;
        white-space:nowrap;
    }
    .text {
        font-size:12px;
        color:#696969;
        font-style:italic;
    }
    
    details {
      margin-bottom: 0.5em;
    }
    
    summary {
        font-size:11.5px;
        font-weight:bold;
    }
    
    summary:hover {
        background-color: #f5f5f5;
    }
    
    .nested-dict {
        margin-left: 20px;
        padding-left: 15px;
        border-left: 2px solid #ccc;
    }
    
    .key-value {
        color:#696969;
        font-size:11.5px;
        margin: 3px 0;
    }
    
    .key {
        font-weight: bold;
    }
    
    .value {
    }
</style>
'''

class GMAHTMLDetails:

    def __init__(self, data = None, style = None, nopened = 3):
        
        self._details_open_temp = '<details open>%s</details>'
        self._details_close_temp = '<details>%s</details>'
        self._summary_temp = '<summary>%s</summary>'
        self._ke_group_temp = '<div class="nested-dict">%s</div>'
        self._kv_temp = '<div class="key-value"><span class="key">%s: </span><span class="value">%s</span></div>'
        self._templ_text = '<p class="text">%s</p>'
        
        self._details = []
        self._base = []
        self._text = []
        self._stype = style if style else dstyle
        self._nnods_count = 0
        self._nopened = nopened

        if data:
            self.add_details(data)
    
    def add_details(self, data):

        def _add_dict_(items):
            details = ''
            for key, values in items.items():
                self._nnods_count += 1 
                cur_i = self._nnods_count

                summary = self._summary_temp % key
                ke_group_temp = ''
                if isinstance(values, dict):
                    for k, v in values.items():
                        if isinstance(v, dict):
                            kv_text = _add_dict_({k: v})
                        else:
                            kv_text = self._kv_temp % (k, v)
                        ke_group_temp += kv_text

                ke_group_temp = self._ke_group_temp % ke_group_temp
                detail = summary + ke_group_temp

                if cur_i > self._nopened:
                    detail = self._details_close_temp % detail
                else:
                    detail = self._details_open_temp % detail

                details += detail

            return details
            
        details = _add_dict_(data)
        self._details.append(details)

    def set_base_info(self, base_info = {}):
        if base_info:
            infos = '&emsp;'.join([f'<strong>{bn}: </strong>{bv}' for bn, bv in base_info.items()])
            self._base = ['<p class="base_info">&ensp;%s </p>' % infos]

    def add_text(self, text):
        self._text.append(self._templ_text % text)

    def to_html(self):

        return self._stype + ''.join(self._base) + ''.join(self._details) + ''.join(self._text)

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
    .text {
        font-size:12px;
        color:#696969;
        font-style:italic;
    }

    .data_type {
        font-size:12px;
    }

    .data_table {
        font-size:13px !important;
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

        self._templ_text = '<p class="text">%s</p>'
        
        cont = ' class="container"' if flex else ""
        self._templ_table = f'<div{cont}>%s</div>'

        self._stype = style if style else pstyle

    def set_base_info(self, base_info = {}):
        if base_info:
            infos = '&emsp;'.join([f'<strong>{bn}: </strong>{bv}' for bn, bv in base_info.items()])
            self._base = ['<p class="base_info">&ensp;%s</p>' % infos]
    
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
    
    def to_html(self, keep_row_shape = False):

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
        table = self._templ_table % (f'<table class="data_table">{head}{data}</table>' + cont)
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

    def __contains__(self, item):
        return item in [self.name, self.code, self]

    def __eq__(self, item):
        if item is self:
            return True
        return item in [self.name, self.code]

    def __repr__(self):
        return self.name
    
    def __str__(self):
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
