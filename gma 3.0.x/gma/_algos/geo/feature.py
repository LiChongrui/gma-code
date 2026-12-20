# -*- coding: utf-8 -*-
from .base import (gdata, env, error, tools, ggdal, call_gdal_fun, get_sel)

from .geometry import Geometry, _to_geometry_shadow_
from .field import FieldTypes

######################################################################################################
def _to_feature_shadow_(data, exact = False):

    this = getattr(data, '_feature', None)
    if this:
        data = this
    if 'OGRFeatureShadow *' in data.__repr__():
        return data
    else:
        this = getattr(data, 'this', None) 
        if this:
            if 'OGRFeatureShadow *' in this.__repr__():
                return this
            
    if exact:     
        raise error.GeomError(f'{data} is not FeatureShadow!')

class Feature:
    '''
    Feature object for vector data.
    '''

    def __init__(self, geom = None, values = [], gtype = None, ftypes = None, crs = None):
        '''
        Create a Feature object.

        **Optional
        ----------
        geom = None or Geometry. Default None.
            The geometry of the feature. If None, create an empty geometry. 

        values = list. Default [].
            The field values of the feature.    

        gtype = str or None. Default None.
            The geometry type of the feature. See `dtypes.DefinedGeomTypes` for valid types. If None, use the geometry type of `geom`.  
        
        ftypes = None or list of FieldType. Default None.
            The FieldTypes of the feature. If None, create an empty FieldTypes.

        crs = str, int or None. Default None.
            The projection of the geometry. If None, no projection is set.

        '''
        feature = _to_feature_shadow_(geom)
        if feature:
            if gtype or crs or values or ftypes:
                raise error.FieldError(f'If geom is a Feature, gtype, proj, fields and ftypes can not be set!')
            self._feature = feature
        else:
            values = tools.keep_iterable(values)
            if not isinstance(ftypes, FieldTypes):
                if ftypes is None:
                    ftypes = [val.__class__.__name__ for val in values]
                else:
                    ftypes = tools.resize_items(ftypes, len(values))

                ftypes = FieldTypes(ftypes)
    
            self._feature = _to_feature_shadow_(ggdal.new_Feature(ftypes._ftypes))

            if geom is not None:
                geom = Geometry(geom, gtype, crs)
                self.set_geom(geom)

            for i, value in enumerate(values):
                self[i] = value

    def __contains__(self, item):
        for ftype in self.ftypes:
            if ftype.name == item:
                return True    
        return False
    
    def __iter__(self):

        for i, ftype in enumerate(self.ftypes):
            value = ftype._ogr_get_field_fun_()(self._feature, i)
            name = ftype.name
            yield name, value

    def __repr__(self):
        return self.__str__()
    
    def __str__(self):
        return f'<Feature:{self.geom.gtype}>'
    
    def __getitem__(self, key):

        if isinstance(key, int):
            return self._ffun_(self.ftypes[key]._ogr_get_field_fun_(), key)

        for i, ftype in enumerate(self.ftypes):
            if ftype.name == key:
                return self._ffun_(ftype._ogr_get_field_fun_(), i)

        raise error.FieldError(f'Error key({key})!')

    def __setitem__(self, key, value):

        self._ffun_(ggdal.Feature_SetField, key, value)

    def _ffun_(self, func, *args, **kwargs):
        res = call_gdal_fun(func, self._feature, *args, **kwargs) 
        return res
    
    def _ffun_to_feature_(self, func, *args, **kwargs):
        res = self._ffun_(func, *args, **kwargs)
        res = Feature(res) 
        return res
    
    def _repr_html_(self):
        '''HTML style for Jupyter NoteBook.'''
    
        max_cols = env.JupyterShowMaxShape[0]

        ftypes = self.ftypes
        field_count = len(ftypes)
        sel_fields_range, _ = get_sel(field_count, max_cols)

        if not self.geom.is_empty():
            table = gdata.GMAHTMLTable(5, 1, 0, True)
            ########################################################
            from ..carto.utils import to_bytes_io
            ax = self.geom.plot()
            encoded = to_bytes_io(ax)
            fig_data = f"data:image/png;base64,{encoded}"

            width_bou = ax.get_xlim()
            width = width_bou[1] - width_bou[0]
            height_bou = ax.get_ylim()
            height = height_bou[1] - height_bou[0]
            bili = width / height

            height_base = min(35 * field_count, 350)
            height_base = 250 if height_base < 250 else height_base
            width_base = height_base * bili
            if width_base > 600:
                width_base = 600
                height_base = width_base / bili
            ########################################################
            img = f'<img src="{fig_data}" class="img" width="{width_base}" height="{height_base}">'
            table1 = gdata.GMAHTMLTable(1, 0, 0, False) 
            table1.add_head(['Preview'])
            table1.add_row([img])
            table.add_container(table1.to_html())
    
        else:
            table = gdata.GMAHTMLTable(5, 1, 0, False)

        base_infos = {'Coordinate Reference System':self.crs.name, 'FID':self.fid, 'Geom Type':self.geom.gtype, 
                      'Bounds': self.geom.bounds}
        table.set_base_info(base_infos)

        columns = ['', 'Name', 'Value', 'Type', 'Precision', 'Width']
        table.add_head(columns)

        def set_data(frange):
            for i in range(*frange):
                ftype = self.ftypes[i]
                value = self[i]
                data = [i, ftype.name, value, ftype.ftype, 
                        ftype.precision, ftype.width]
                table.add_row(data)
        
        set_data(sel_fields_range[0])
        if sel_fields_range[1] != (0, 0):
            data = ['...'] * 6
            table.add_row(data)
            set_data(sel_fields_range[1])

        table.add_text(f'{len(self.geom)} Sub Geoms ; {field_count} Fields')

        return table._repr_html_()
    
    def copy(self):
        '''copy self. --> Feature'''
        return self._ffun_to_feature_(ggdal.Feature_Clone)
    
    @property
    def crs(self):
        '''Get coordinate reference system. --> CoordinateReferenceSystem'''
        return self.geom.crs
     
    @property
    def fid(self):
        '''Get feature identifier. --> int'''
        return self._ffun_(ggdal.Feature_GetFID)
    
    @property
    def fields(self):
        '''Get fields for feature. --> dict'''
        return {k:v for k, v in self}
    
    @property
    def ftypes(self):
        '''Get field types for feature. --> FieldTypes'''
        return FieldTypes(self._ffun_(ggdal.Feature_GetDefnRef))
    
    @property
    def geom(self):
        '''Get geometry for feature. --> Geometry'''
        return Geometry(self._ffun_(ggdal.Feature_GetGeometryRef))
    
    def plot(self, ax = None, **kwargs):
        '''
        Make plots of Geometry.

        **Optional
        ----------
        ax = None or matplotlib.~.AxesSubplot. Default None.
            A matplotlib subplot. If None, a default axes will be created. 

        **kwargs
            Other plotting parameters. For more, see:
                matplotlib.collections.PolyCollection, LineCollection or PointCollection.  
                  
        Returns
        -------
        matplotlib.~.AxesSubplot

        '''
        ax = self.geom.plot(ax, **kwargs)

        return ax
    
    def set_fid(self, fid):
        '''
        Set the feature identifier.

        Parameters
        -----------
        fid: int.
            the new feature identifier value to assign.

        '''
        self._ffun_(ggdal.Feature_SetFID, fid) 

    def set_geom(self, geom):
        '''
        Set feature geometry.

        This function updates the features geometry, except that this function does not assume
        ownership of the passed geometry, but instead makes a copy of it.

        Parameters
        -----------
        geom: Geometry.
            new geometry to apply to feature.

        '''
        geom_sh = _to_geometry_shadow_(geom)
        self._ffun_(ggdal.Feature_SetGeometry, geom_sh)

    def update(self, other):
        '''
        Set one feature from another.

        Overwrite the contents of this feature from the geometry and
        attributes of another. 

        Parameters
        -----------
        other: Feature.
            feature from which geometry and field values will be copied.

        '''
        other = _to_feature_shadow_(other)
        self._ffun_(ggdal.Feature_SetFrom, other)

