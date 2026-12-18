# -*- coding: utf-8 -*-
from .base import (error, dtypes, tools, gdata, ggdal, call_gdal_fun)

get_field_type_name = ggdal.GetFieldTypeName

######################################################################################################
def _to_ftypes_shadow_(data):

    this = getattr(data, '_ftypes', None)
    if this:
        data = this

    elif 'OGRFeatureDefnShadow *' in data.__repr__():
        return data
    else:
        this = getattr(data, 'this', None)
        if this:
            if 'OGRFeatureDefnShadow *' in this.__repr__():
                return this

class FieldTypes:
    '''
    Field types object for vector data.
    '''
    def __init__(self, ftypes = None):
        '''
        Create a FeatureDefn object.

        **Optional
        ----------
        ftype = None or list of FieldType. Default None.
            If None, create an empty FieldTypes.

        '''

        self._ftypes = _to_ftypes_shadow_(ftypes)
        if self._ftypes is None:
            self._ftypes = _to_ftypes_shadow_(ggdal.new_FeatureDefn())

            if ftypes is not None:
                
                ftypes = tools.keep_iterable(ftypes)
                for i, pars in enumerate(ftypes):
                    ftype = _to_ftype_shadow_(pars)
                    if not ftype:
                        pars = tools.keep_iterable(pars)
                        
                        if len(pars) == 1:
                            name, par = None, pars[0]
                        else:
                            name, par = str(pars[0]), pars[1]
                        ftype = FieldType(name, par)
                    self.add_ftype(ftype)

    def __getitem__(self, i):
        ftype = self._ffun_(ggdal.FeatureDefn_GetFieldDefn, i)
        return FieldType(ftype)

    def __iter__(self):
        for i in range(len(self)):
            ftype = self._ffun_(ggdal.FeatureDefn_GetFieldDefn, i)
            yield FieldType(ftype)

    def __len__(self):
        return self._ffun_(ggdal.FeatureDefn_GetFieldCount)  
    
    def __repr__(self):
        return self.__str__()
    
    def __str__(self):
        info = ''
        for fdn in self:
            info += f'{fdn}\n'
        return info

    def _ffun_(self, func, *args, **kwargs):
        res = call_gdal_fun(func, self._ftypes, *args, **kwargs) 
        return res
    
    def _get_field_id_(self, field_name):
        '''Get the field id by the name. -> int''' 
        for i, fdn in enumerate(self):
            if fdn.name == field_name:
                return i
        return -1
    
    def _repr_html_(self):

        tb = gdata.GMAHTMLTable(3, 1, 0)
        tb.add_head(['Name', 'Type', 'Width', 'Precision'])
        for fdn in self:
            tb.add_row([fdn.name, fdn.ftype, fdn.width, fdn.precision])

        return tb.to_html()

    def add_ftype(self, ftype):
        '''
        Add a FieldType to this FieldTypes.

        Parameters
        ----------
        ftype: FieldType
            The FieldType to add.
 
        '''
        ftype = _to_ftype_shadow_(ftype)
        self._ffun_(ggdal.FeatureDefn_AddFieldDefn, ftype)

    @property
    def ftypes(self):
        '''Field names. -> list''' 
        return [fdn.ftype for fdn in self]

    @property
    def names(self):
        '''Field names. -> list''' 
        return [fdn.name for fdn in self]
    
    def set_gtype(self, gtype):
        '''
        Set a geom type to this FieldTypes.

        Parameters
        ----------
        gtype: int, str
            The geom type to set.
        
        '''

        gtype = dtypes.get_gtype(gtype).code
        self._ffun_(ggdal.FeatureDefn_SetGeomType, gtype)
        
#################################################################################################
def _to_ftype_shadow_(data, exact = False):

    this = getattr(data, '_ftype', None)
    if this:
        data = this

    if 'OGRFieldDefnShadow *' in data.__repr__():
        return data
    else:
        this = getattr(data, 'this', None)
        if this:
            if 'OGRFieldDefnShadow *' in this.__repr__():
                return this
    if exact:
        raise error.FieldError('data must be a FieldType or SwigPyObject')

class FieldType:
    '''
    Field type object for vector data.
    '''
    def __init__(self, name = None, dtype = 'UNKNOWN'):
        '''
        Create a FieldType object.

        **Optional
        ----------
        name = str or None. Default None.
            The name of the field. None for dtype name.

        dtype = str. Default 'UNKNOWN'.
            The data type of the field. See `dtypes.DefinedFieldDataTypes` for valid types.

        '''
        self._ftype = _to_ftype_shadow_(name)
        if not self._ftype:
            dtype = dtypes.get_field_dtype(dtype)
            if name is None:
                name = dtype.name
            else:
                name = str(name)
            code = dtype.code
            self._ftype = _to_ftype_shadow_(ggdal.new_FieldDefn(name, code))
  
    def __repr__(self):
        return self.__str__()
          
    def __str__(self):
        return f'"{self.name}" - Type:"{self.ftype}", Width:{self.width}, Precision:{self.precision}'
    
    def _ffun_(self, func, *args, **kwargs):
        res = call_gdal_fun(func, self._ftype, *args, **kwargs) 
        return res
    
    def _ogr_get_field_fun_(self):

        c_dtype = self._ffun_(ggdal.FieldDefn_GetType)

        if c_dtype == 0:
            return ggdal.Feature_GetFieldAsInteger
        elif c_dtype == 1:
            return ggdal.Feature_GetFieldAsIntegerList
        elif c_dtype == 2:
            return ggdal.Feature_GetFieldAsDouble
        elif c_dtype == 3:
            return ggdal.Feature_GetFieldAsDoubleList
        elif c_dtype in [4, 6]:
            return ggdal.Feature_GetFieldAsString
        elif c_dtype in [5, 7]:
            return ggdal.Feature_GetFieldAsStringList
        elif c_dtype == 8:
            return ggdal.Feature_GetFieldAsBinary
        elif c_dtype in [9, 10, 11]:
            return ggdal.Feature_GetFieldAsDateTime
        elif c_dtype == 12:
            return ggdal.Feature_GetFieldAsInteger64 
        elif c_dtype == 13:
            return ggdal.Feature_GetFieldAsInteger64List
        else:
            return ggdal.Feature_GetFieldAsString
        
    @property
    def default(self):
        '''Field default value. -> str/int/float/...''' 
        return self._ffun_(ggdal.FieldDefn_GetDefault)
    
    @property
    def ftype(self):
        '''Field data type. -> str''' 
        return self._ffun_(ggdal.FieldDefn_GetTypeName)
    
    @property    
    def name(self):
        '''Field name. -> str''' 
        return self._ffun_(ggdal.FieldDefn_GetName)
    
    @property
    def precision(self):
        '''Field precision. -> int''' 
        return self._ffun_(ggdal.FieldDefn_GetPrecision)
    
    @property
    def width(self):
        '''Field width. -> int''' 
        return self._ffun_(ggdal.FieldDefn_GetWidth)
    
    def set_precision(self, precision):
        '''
        Set the formatting precision for this field in characters.

        Parameters
        -----------
        precision: int
            the new precision.

        '''
        self._ffun_(ggdal.FieldDefn_SetPrecision, precision)

    def set_type(self, f_dtype):
        '''
        Set the formatting width for this field in characters.

        Parameters
        -----------
        f_dtype: int, str
            the new field data type
        '''
        f_dtype = dtypes.get_field_dtype(f_dtype)
        self._ffun_(ggdal.FieldDefn_SetType, f_dtype.code)

    def set_width(self, width):
        '''
        Set the formatting width for this field in characters.

        Parameters
        -----------
        width: int
            the new width
        '''

        self._ffun_(ggdal.FieldDefn_SetWidth, width)




    

