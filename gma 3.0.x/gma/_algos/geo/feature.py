# -*- coding: utf-8 -*-

'''要素：几何与字段值的组合、规范化与写出。'''

from . import (gdata, env, error, tools)
from ._ffi import (FeatureFfi)
from .base import (get_sel)

from .geometry import Geometry
from .field import FieldTypes

###############################################################################
class Feature:
    '''
    One feature of a layer: a geometry and its field values.
    '''

    def __init__(self, geom = None, values = None, gtype = None,
                 ftypes = None, crs = None):
        '''
        Create a feature from a geometry and field values.

        Optional
        --------
        geom = Geometry or None. Default None.
            Geometry of the feature. None for an empty geometry.

        values = list. Default [].
            Field values, in the order of ftypes.

        gtype = str or None. Default None.
            Geometry type, such as 'Point', 'Line' or 'Polygon'. None for the type of
            geom.

        ftypes = FieldTypes or None. Default None.
            Field definitions. None to build them from values.

        crs = str, int or None. Default None.
            Coordinate reference system of the geometry. None for no CRS.

        Examples
        --------
        >>> from gma import gio, sample_data
        >>> ly = gio.open_vector(sample_data.path('counties'))
        >>> ft = ly[0]
        >>> print(ft, ft.geom.gtype, len(ft.fields))
        <Feature:Polygon> Polygon 3
        '''
        values = [] if values is None else values
        this = FeatureFfi(geom, False)
        if this._h_:
            if gtype or crs or values or ftypes:
                raise error.FieldError(
                    'If geom is a Feature, gtype, crs, values and '
                    'ftypes can not be set!')
            self._ffi = this
        else:
            values = tools.keep_iterable(values)
            if not isinstance(ftypes, FieldTypes):
                if ftypes is None:
                    ftypes = [val.__class__.__name__ for val in values]
                else:
                    ftypes = tools.resize_items(ftypes, len(values))

                ftypes = FieldTypes(ftypes)

            self._ffi = FeatureFfi.new(ftypes)

            if geom is not None:
                if isinstance(geom, Geometry):
                    if gtype is not None and geom.gtype != gtype:
                        raise error.FieldError(
                            f'Geometry type mismatch! Expected: {gtype}, '
                            f'Set value: {geom.gtype}')
                    if crs is not None and geom.crs != crs:
                        geom = geom.to_crs(crs)
                else:
                    geom = Geometry(geom, gtype, crs)
                self.set_geom(geom)

            for i, value in enumerate(values):
                self[i] = value

    def __contains__(self, item):
        '''Test whether a field name is in this feature. -> bool'''
        for ftype in self.ftypes:
            if ftype.name == item:
                return True
        return False

    def __iter__(self):
        '''Iterate over the (field name, value) pairs.'''
        for i, ftype in enumerate(self.ftypes):
            value = self._ffi.field_value(ftype._ogr_get_field_fun_(), i)
            name = ftype.name
            yield name, value

    def __repr__(self):
        return self.__str__()

    def __str__(self):
        '''Format this feature as its geometry type.'''
        return f'<Feature:{self.geom.gtype}>'

    def __getitem__(self, key):

        '''Get a field value by name or by index.'''
        if isinstance(key, int):
            return self._ffi.field_value(self.ftypes[key]._ogr_get_field_fun_(), key)

        for i, ftype in enumerate(self.ftypes):
            if ftype.name == key:
                return self._ffi.field_value(ftype._ogr_get_field_fun_(), i)

        raise error.FieldError(f'Error key({key})!')

    def __setitem__(self, key, value):

        '''Set a field value by name or by index.'''
        self._ffi.set_field(key, value)

    def _repr_html_(self):
        '''Jupyter Notebook 中的 HTML 表。'''

        max_cols = env.JupyterShowMaxShape[0]

        ftypes = self.ftypes
        geom = self.geom
        field_count = len(ftypes)
        sel_fields_range, _ = get_sel(field_count, max_cols)

        if not geom.is_empty():
            table = gdata.GMAHTMLTable(5, 1, 0, True)
            ########################################################
            from ..carto import to_bytes_io
            ax = geom.plot()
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
            img = (f'<img src="{fig_data}" class="img" ' f'width="{width_base}" '
                f'height="{height_base}">')
            table1 = gdata.GMAHTMLTable(1, 0, 0, False)
            table1.add_head(['Preview'])
            table1.add_row([img])
            table.add_container(table1.to_html())

        else:
            table = gdata.GMAHTMLTable(5, 1, 0, False)

        base_infos = {
            'Coordinate Reference System': self.crs.name,
            'FID': self.fid, 'Geom Type': geom.gtype,
            'Bounds': geom.bounds}
        table.set_base_info(base_infos)

        columns = ['', 'Name', 'Value', 'Type', 'Precision', 'Width']
        table.add_head(columns)

        def set_data(frange):
            for i in range(*frange):
                ftype = self.ftypes[i]
                value = self[i]
                data = [i, ftype.name, value, ftype.ftype, ftype.precision, ftype.width]
                table.add_row(data)

        set_data(sel_fields_range[0])
        if sel_fields_range[1] != (0, 0):
            data = ['...'] * 6
            table.add_row(data)
            set_data(sel_fields_range[1])

        table.add_text(f'{len(geom)} Sub Geoms ; {field_count} Fields')

        return table._repr_html_()

    def copy(self):
        '''
        Copy this feature. -> Feature
        '''
        return Feature(self._ffi.clone())

    @property
    def crs(self):
        '''
        Coordinate system of the geometry. -> CoordinateReferenceSystem
        '''
        return self.geom.crs

    @property
    def fid(self):
        '''
        Identifier of the feature. -> int
        '''
        return self._ffi.fid()

    @property
    def fields(self):
        '''
        Field values as a name to value dict. -> dict
        '''
        return {k:v for k, v in self}

    @property
    def ftypes(self):
        '''
        Field definitions of the feature. -> FieldTypes
        '''
        return FieldTypes(self._ffi.defn())

    @property
    def geom(self):
        '''
        Geometry of the feature. -> Geometry
        '''
        return Geometry(self._ffi.geometry())

    def plot(self, ax = None, **kwargs):
        '''
        Draw the geometry of this feature.

        Optional
        --------
        ax = Axes or None. Default None.
            Axes to draw on. None for a new one.

        **kwargs
            Style of the collection, see matplotlib.collections.PolyCollection,
            LineCollection and PointCollection.

        Returns
        --------
        Axes
            The axes the feature is drawn on.
        '''
        ax = self.geom.plot(ax, **kwargs)

        return ax

    def set_fid(self, fid):
        '''
        Set the identifier of this feature.

        Parameters
        ----------
        fid: int.
            The new identifier.
        '''
        self._ffi.set_fid(fid)

    def set_geom(self, geom):
        '''
        Set the geometry of this feature.

        The geometry is copied, so this feature does not take ownership of geom.

        Parameters
        ----------
        geom: Geometry The new geometry.
        '''
        self._ffi.set_geometry(geom)

    def update(self, other):
        '''
        Overwrite the geometry and field values of this feature.

        The values come from another feature. The identifier is not copied, so it
        becomes -1.

        Parameters
        ----------
        other: Feature The feature to copy from.
        '''
        self._ffi.set_from(other)
