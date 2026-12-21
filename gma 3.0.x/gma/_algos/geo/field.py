# -*- coding: utf-8 -*-

'''字段定义：类型、宽度、精度与字段集合。'''

from . import (dtypes, tools, gdata)
from ._ffi import (FeatureDefnFfi, FieldDefnFfi, field_reader)

###############################################################################
class FieldTypes:
    '''The field definitions of a vector data, kept in order.'''

    def __init__(self, ftypes = None):
        '''
        Create a set of field definitions.

        Optional
        --------
        ftypes = None or list. Default None.
            Field definitions to hold. Each item is a FieldType, or a pair of (name,
            data type). None for an empty set.

        Examples
        --------
        >>> from gma import gio
        >>> ftypes = gio.FieldTypes([('NAME', 'String'),
        ...                          ('CODE', 'Integer')])
        >>> print(ftypes.names, ftypes.ftypes)
        ['NAME', 'CODE'] ['String', 'Integer']
        '''

        this = FeatureDefnFfi(ftypes)
        empty = this._h_ is None
        if empty:
            this = FeatureDefnFfi.new()

        self._ffi = this

        if empty and ftypes is not None:

            ftypes = tools.keep_iterable(ftypes)
            for i, pars in enumerate(ftypes):
                ftype = FieldDefnFfi.parse(pars)
                if not ftype._h_:
                    pars = tools.keep_iterable(pars)

                    if len(pars) == 1:
                        name, par = None, pars[0]
                    else:
                        name, par = str(pars[0]), pars[1]
                    ftype = FieldType(name, par)
                self.add_ftype(ftype)

    def __getitem__(self, i):
        '''Get the field definition at index i. -> FieldType'''
        ftype = self._ffi.field_defn(i)
        return FieldType(ftype)

    def __iter__(self):
        '''Iterate over the field definitions. -> FieldType'''
        for i in range(len(self)):
            ftype = self._ffi.field_defn(i)
            yield FieldType(ftype)

    def __len__(self):
        '''Number of fields. -> int'''
        return self._ffi.field_count()

    def __repr__(self):
        return self.__str__()

    def __str__(self):
        '''One line for each field definition.'''
        info = ''
        for fdn in self:
            info += f'{fdn}\n'
        return info


    def _get_field_id_(self, field_name):
        '''按字段名取字段索引。'''
        for i, fdn in enumerate(self):
            if fdn.name == field_name:
                return i
        return -1

    def _get_(self, field_name):
        '''按字段名取字段定义，忽略大小写，找不到返回 None'''

        target = str(field_name).lower()
        for fdn in self:
            if fdn.name.lower() == target:
                return fdn

        return None

    def _repr_html_(self):
        '''Jupyter Notebook 中的 HTML 表。'''

        tb = gdata.GMAHTMLTable(3, 1, 0)
        tb.add_head(['Name', 'Type', 'Width', 'Precision'])
        for fdn in self:
            tb.add_row([fdn.name, fdn.ftype, fdn.width, fdn.precision])

        return tb.to_html()

    def add_ftype(self, ftype):
        '''
        Add one field definition to this set.

        Only a standalone set accepts new fields. A set owned by a built layer is
        sealed by GDAL, and adding to it raises DriverError.

        Parameters
        ----------
        ftype: FieldType The FieldType to add.
        '''
        self._ffi.add_field(ftype)

    @property
    def ftypes(self):
        '''Data type of every field. -> list'''
        return [fdn.ftype for fdn in self]

    @property
    def names(self):
        '''Name of every field. -> list'''
        return [fdn.name for fdn in self]

    def set_gtype(self, gtype):
        '''
        Set the geometry type of this set.

        Only a standalone set accepts a new geometry type. A set owned by a built
        layer is sealed by GDAL, and setting it raises DriverError.

        Parameters
        ----------
        gtype: int or str The geometry type, such as 'Point', 'Line' or 'Polygon'.
        '''

        gtype = dtypes.get_gtype(gtype).code
        self._ffi.set_gtype(gtype)

###############################################################################
class FieldType:
    '''The definition of one field: name, data type, width and precision.'''

    def __init__(self, name = None, dtype = 'String'):
        '''
        Create a field definition.

        Optional
        --------
        name = str or None. Default None.
            Name of the field. None for the name of the data type.

        dtype = str. Default 'String'.
            Data type of the field. Valid names are 'Integer', 'IntegerList',
            'Integer64', 'Integer64List', 'Real', 'RealList', 'String', 'StringList',
            'WideString', 'WideStringList', 'Binary', 'Date', 'Time' and 'DateTime'.

        Examples
        --------
        >>> from gma import gio
        >>> ftype = gio.FieldType('HIGHT', 'Real')
        >>> print(ftype)
        "HIGHT" - Type:"Real", Width:0, Precision:0
        '''
        this = FieldDefnFfi.parse(name)
        if this._h_:
            self._ffi = this
            return

        dtype = dtypes.get_field_dtype(dtype)
        if name is None:
            name = dtype.name
        else:
            name = str(name)

        self._ffi = FieldDefnFfi(None, name, dtype.code)

    def __repr__(self):
        return self.__str__()

    def __str__(self):
        '''Format this field as one line of text.'''
        return (f'"{self.name}" - Type:"{self.ftype}", ' f'Width:{self.width}, '
            f'Precision:{self.precision}')


    def _ogr_get_field_fun_(self):
        '''取读取本字段类型单个值的函数。'''
        fun = field_reader(self._ffi.type_code())
        return fun

    @property
    def default(self):
        '''Default value of the field. -> str/int/float/...'''
        return self._ffi.default()

    @property
    def ftype(self):
        '''Data type of the field. -> str'''
        return self._ffi.type_name()

    @property
    def name(self):
        '''Name of the field. -> str'''
        return self._ffi.name()

    @property
    def precision(self):
        '''Number of decimal digits of the field. -> int'''
        return self._ffi.precision()

    @property
    def width(self):
        '''Width of the field in characters. -> int'''
        return self._ffi.width()

    def set_precision(self, precision):
        '''
        Set the number of decimal digits of this field.

        Parameters
        ----------
        precision: int.
            The digits after the decimal point.
        '''
        self._ffi.set_precision(precision)

    def set_type(self, f_dtype):
        '''
        Set the data type of this field.

        Parameters
        ----------
        f_dtype: str or int The new data type, such as 'Integer', or its code.
        '''
        f_dtype = dtypes.get_field_dtype(f_dtype)
        self._ffi.set_type(f_dtype.code)

    def set_width(self, width):
        '''
        Set the width of this field in characters.

        Parameters
        ----------
        width: int.
            The new width.
        '''

        self._ffi.set_width(width)
