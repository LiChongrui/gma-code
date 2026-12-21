# -*- coding: utf-8 -*-

'''矢量图层：要素、字段、查询、空间筛选与写出。'''

import os

from . import (error, dtypes, gdata, tools, env, np, io, pd)
from ._ffi import LayerFfi, FeatureFfi, GeoDatabaseFfi, dataset_close
from .base import (GIOTemporary, randint_name, get_sel, get_sel_from_list,
                   mem_temp_path, write_bstr, unlink)

from .crs import CoordinateReferenceSystem
from .driver import VectorDriver
from .feature import Feature
from .geometry import Geometry
from .field import FieldTypes, FieldType
from .warp import GeoTranslate
from . import sql, vrt

def read_dataframe(df, geom_col = None, crs = 'WGS84', encoding = 'WKT',
                   gtype = None, **kwargs):
    '''Read a pandas DataFrame into a Layer, decoding the geometry column.'''

    fields = {k:{'type': dtypes.get_field_dtype(v)} for k, v in df.dtypes.items()}
    if geom_col is None:
        attrib = {}
    else:
        if geom_col not in df.columns:
            raise error.FieldError(errors = geom_col, all_sels = df.columns.to_list())

        attrib = kwargs
        attrib['encoding'] = encoding
        attrib['field'] = geom_col
        attrib['name'] = geom_col
        fields.pop(geom_col)

    if gtype is not None:
        gtype = dtypes.get_gtype(gtype).to_sql_wkb()

    crs = CoordinateReferenceSystem(crs).to_str()
    buffer = df.to_csv(index = False)
    name = randint_name()
    temp_csv_path = f'{env.WorkSpace}/{name}.csv'
    # file_from_mem_buffer(temp_csv_path, buffer)
    write_bstr(temp_csv_path, buffer)

    vgdb = vrt.VRTGeoDatabase()
    par = vgdb.add_file(temp_csv_path, select_name = name, gtype = gtype)
    par.set_layer_crs(crs)

    if attrib:
        geom_field = par.add_sub_element('GeometryField')
        geom_field.attrib = attrib

    if fields:
        par.set_fields(fields)

    glayer = vgdb.open_vector()
    unlink(temp_csv_path)

    return glayer

def _init_in_bds_(in_src, kwargs):
    '''把输入统一成库句柄，并记下要读的图层名'''

    if isinstance(in_src, str):
        res = in_src
    elif isinstance(in_src, Layer):
        kwargs['src_layers'] = in_src.name
        res = in_src._ffi.gdb
    else:
        res = GeoDatabaseFfi.parse(in_src, exact = True)._h_

    return res

def _init_out_bds_(out_dst, driver, kwargs):
    '''解析输出目标，返回库句柄与驱动'''

    from .geodatabase import GeoDatabase

    if isinstance(out_dst, str) or out_dst is None:
        if not isinstance(driver, VectorDriver):
            if driver is None:
                driver = env.VectorConfig.get("exchange.format", 'GPKG')
            ve_driver = VectorDriver(driver)
        else:
            ve_driver = driver

        if out_dst is None:
            out_bds = mem_temp_path(ve_driver.extension)
        else:
            out_bds = out_dst

        kwargs['driver'] = ve_driver.name
    else:
        if isinstance(out_dst, (Layer, GeoDatabase)):
            if driver:
                raise error.ParameterError(
                    'Modifying the driver of existing files is not '
                    'supported!')
            gds = out_dst
        else:
            gds = GeoDatabase(out_dst)

        ve_driver = gds.driver
        kwargs['driver'] = None
        out_bds = gds._ffi._h_

    if 'layer_creation_options' not in kwargs:
        kwargs['layer_creation_options'] = ve_driver.creation_options

    res = out_bds, ve_driver
    return res

def _fill_tran_options_(kwargs):
    '''补齐转换选项的默认值'''

    if 'skip_failures' not in kwargs:
        kwargs['skip_failures'] = True

    if 'geometry_type' in kwargs:
        gtype = dtypes.get_gtype(kwargs['geometry_type'])
        gtype_name, dim = gtype.base_type, gtype.dim

        if gtype == 'Unknown':
            kwargs['geometry_type'] = None
        else:
            kwargs['geometry_type'] = gtype_name

        if 'dim' not in kwargs:
            kwargs['dim'] = dim

    if 'make_valid' not in kwargs:
        kwargs['make_valid'] = True

    if 'sql_statement' in kwargs:
        if 'dst_layer' not in kwargs:
            kwargs['dst_layer'] = randint_name()
        if 'sql_dialect' not in kwargs:
            kwargs['sql_dialect'] = 'SQLite'

def vector_translate(in_src, out_dst = None, driver = None, optional = None, **kwargs):

    '''
    Translate vector data from one source to another.

    Parameters
    ----------
    in_src: Layer, GeoDatabase or str.
        The source of the vector data. It can be a Layer, a GeoDatabase, or a path of a
        vector file.

    Optional
    --------
    out_dst = Layer, GeoDatabase, str or None. Default None.
        The destination of the translation. If None, the result is created in a
        temporary file.

    driver = VectorDriver or str or None. Default None.
        The driver of the output. By default (None), the exchange format of the
        environment is used.

    optional = dict or None. Default None.
        Other options of the translation. The key 'return_result' controls whether the
        result layer is returned.

    **kwargs
        Other parameters of the translation, such as 'dst_layer', 'access_mode' and the
        coordinate system of the output.

    Returns
    --------
    Layer
        The translated layer.
    '''
    from .geodatabase import GeoDatabase

    optional = {} if optional is None else optional

    if 'callback' not in kwargs:
        kwargs['callback'] = env.GeoCallBack

    for k, v in kwargs.items():
        if 'crs' in k:
            if not isinstance(v, CoordinateReferenceSystem):
                v = CoordinateReferenceSystem(v)
            kwargs[k] = v.to_str()

    in_bds = _init_in_bds_(in_src, kwargs)
    out_bds, ve_driver = _init_out_bds_(out_dst, driver, kwargs)
    _fill_tran_options_(kwargs)

    return_result = optional.pop('return_result', True)
    gtr = GeoTranslate('vector_translate', **kwargs)

    new_bds = gtr.tran(in_bds, out_bds, **optional)

    if not return_result:
        dataset_close(new_bds)
        return

    gdb = GeoDatabase(new_bds)

    if not ve_driver.multi_layers: # 单图层驱动不支持设置图层名
        id_or_name = 0
    elif 'dst_layer' in kwargs:
        id_or_name = kwargs['dst_layer']
    elif 'src_layers' in kwargs:
        id_or_name = kwargs['src_layers']
    else:
        id_or_name = 0

    glayer = gdb.get_layer(id_or_name)

    return glayer

class SpatialiteMixin:

    '''Spatial analysis and geometry operations of Layer.'''
    def buffer(self, distance = 10, side = 'Both', dissolve = False, **kwargs):
        '''
        Creates buffer polygons around input features to a specified distance.

        Optional
        --------
        distance = float. Default 10.
            The distance around the input features that will be buffered.

        side = str. Default 'Both'.
            Specifies the sides of the input features that will be buffered. May be
            'Both', 'Left' or 'Right'. 'Both' is only supported for Polygon.

        dissolve = bool. Default False.
            Whether to dissolve the buffers into one feature.

        **kwargs
            Other parameters of the translation.

        Returns
        --------
        Layer
            The result layer.
        '''

        if side == 'Left':
            fun2 = 'ST_SingleSidedBuffer'
            pars2 = [distance, 0]
        elif side == 'Right':
            fun2 = 'ST_SingleSidedBuffer'
            pars2 = [distance, 1]
        elif side == 'Both':
            fun2 = 'ST_Buffer'
            pars2 = [distance]
        else:
            raise error.ParameterError(errors = side,
                                       all_sels = ['Both','Left','Right'])

        if dissolve:
            fun, keep_fields = 'ST_Union', False
        else:
            fun, keep_fields = None, True

        spl_sql = sql.SimpleSQL(self, keep_fields = keep_fields)
        spl_sql.set_geom_fun(fun)
        spl_sql.set_geom_fun(fun2, pars2)

        glayer = spl_sql.execute(gtype = 'MultiPolygon', tran_opts = kwargs)

        return glayer

    def boundary(self, **kwargs):
        '''
        Creates the boundary of each feature as a new layer.

        **kwargs
            Other parameters of the translation.

        Returns
        --------
        Layer
            The result layer.
        '''
        spl_sql = sql.SimpleSQL(self)
        spl_sql.set_geom_fun('ST_Boundary')

        glayer = spl_sql.execute(gtype = 'LineString', tran_opts = kwargs)

        return glayer

    def calculate_geometry(self, area = False, length = False, gtype = False,
                           circularity = False, num_points = False,
                           num_geometries = False, ellipsoid_area = False,
                           ellipsoid_length = False, keep_fields = False,
                           keep_geom = True, **kwargs):
        '''
        Calculate geometry attribute.

        Optional
        --------
        area = bool or str. Default False.
            Whether to calculate the area of the polygon. GeoGCS: deg2; ProjCS:m2. If
            str, it will be the new name of the output result.

        length = bool or str. Default False.
            Whether to calculate the length of a line. GeoGCS: deg; ProjCS:m. If str, it
            will be the new name of the output result.

        gtype = bool or str. Default False.
            Whether to get the type of the geometry. If str, it will be the new name of
            the output result.

        circularity = bool or str. Default False.
            Whether to computes the Circularity Index from the given Geometry. If str,
            it will be the new name of the output result.

        num_points = bool or str. Default False.
            Whether to count the number of inflection points. If str, it will be the new
            name of the output result.

        NumGeometries: bool or str. Default False.
            Whether to count the number of geometries. If str, it will be the new name
            of the output result.

        ellipsoid_area = bool or str. Default False.
            Whether to calculate the area of the polygon using crs's ellipsoid. Unit:
            m2. If str, it will be the new name of the output result.

        ellipsoid_length = bool or str. Default False.
            Whether to calculate the length of a line using crs's ellipsoid. Unit: m. If
            str, it will be the new name of the output result.

        keep_fields = bool or list. Default False.
            Whether to retain attribute table fields. If list, it specifies the field
            names to be retained.

        keep_geom = bool. Default True.
            Whether to retain geometry field.

        **kwargs
            Other parameters of the translation.

        Returns
        --------
        Layer
            The result layer.
        '''

        b_gtype = self.gtype
        is_line = b_gtype.is_line()

        base_funs = {'Area': [area, 'ST_Area', None],
                     'Length': [length,
                                'ST_Length' if is_line else 'ST_Perimeter',
                                None],
                     'GeomType': [gtype, 'ST_GeometryType', None],
                     'Circularity': [circularity, 'Circularity', None],
                     'NumPoints': [num_points, 'ST_NPoints', None],
                     'NumGeometries': [num_geometries, 'ST_NumGeometries',
                                       None],
                     'EllipsoidArea': [ellipsoid_area, 'ST_Area', 'TRUE'],
                     'EllipsoidLength': [ellipsoid_length,
            'ST_Length' if is_line else 'ST_Perimeter', 'TRUE'],
                    }

        spl_sql = sql.SimpleSQL(self, keep_fields = keep_fields, keep_geom = keep_geom)

        for name, (set_par, fun, have_par) in base_funs.items():
            if set_par:
                out_mame = name if set_par is True else str(set_par)
                spl_sql.add_geom_fun(fun, pars = have_par, new_name = out_mame)

        glayer = spl_sql.execute(tran_opts = kwargs)
        return glayer

    def calculate_statistics(self, statistics, case = None, where = None, **kwargs):
        '''
        Calculates summary statistics for fields in a table.

        Parameters
        ----------
        statistics: dict, list or str.
            Conduct statistical analysis on selected fields according to the predefined
            statistical methods.

            Format 1: Statistics = {Method: [Field0, Field1, ...]}

                All fields will undergo Method(Field) and will be stored in Field_Method
                field.

                Example: Statistics = {'sum': ['field0', 'field1']}

            Format 2: Statistics = {Method: {Field0: NewName0, Field1: NewName1, ...}}

                All fields will undergo Method(Field) and will be stored in NewName
                field.

                Example:
                    Statistics: {'sum': {'field0': 'NewName0sum', ' f i e l d 1 ' : ' N
                    e w N a m e 1 s u m ' } }

            Format 3: Statistics = 'Field0 + Field1 AS sum_result'

                Calculate the sum of Field0 and Field1 as "sum_result".

            If it is a list, it must be a list of str in the format 3.

            Including statistics types: 'min', 'max', 'sum', 'avg', 'count', 'total',
            ... For more, see SQLite grammar.

        Optional
        --------
        case = str, list or None. Default None.
            The field or fields in the input that will be used to calculate statistics
            separately for each unique attribute value (or combination of attribute
            values when multiple fields are specified).

        where = str or None. Default None.
            The SQL query string expressions to evaluate. For example:
                where = 'ROWID = 1 OR Name IN ("GMA", "Layer")' 'ROWID' and 'Name' are
                the Layer field names.

            Supported Rules:

            Comparison Operators: =, !=, <>, <, >, <=, >=

            Logical Operators: AND, OR, NOT

            Wildcard Search Symbols: LIKE

            Range Condition: BETWEEN, IN, NOT IN

            Null-Value Check Operators: IS NULL, IS NOT NULL

            Regular expression matching: REGEXP

        **kwargs
            Other parameters of the translation.

        Returns
        --------
        Layer
            The result layer.
        '''
        if case is not None:
            case = self._get_sel_fields_(case)
            fields = case
        else:
            fields = False

        spl_sql = sql.SimpleSQL(self, group_by = case, keep_fields = fields,
                                keep_geom = False)
        spl_sql.add_stats_fun(statistics)
        if where:
            spl_sql.set_where(where)

        glayer = spl_sql.execute(tran_opts = kwargs)

        return glayer

    def centroid(self, **kwargs):
        '''
        The points representing the centroid of each geometry.

        Optional
        --------
        **kwargs
            Other parameters of the translation.

        Returns
        --------
        Layer
            The result layer.
        '''
        spl_sql = sql.SimpleSQL(self)
        spl_sql.set_geom_fun('ST_Centroid')
        glayer = spl_sql.execute(gtype = 'Point', tran_opts = kwargs)

        return glayer

    def clip(self, other, **kwargs):
        '''
        Clip off areas that are not covered by the method layer.

        Parameters
        ----------
         other: Layer.
            Another GMA Layer!

        Optional
        --------
        **kwargs
            Other parameters passed to io.CreateLayer.

        Returns
        --------
        Layer
            The result layer.
        '''
        mlayer = self._norm_mlayer_(other, copy_to_vsi = True)
        ext = mlayer.extent()

        if len(ext) > 0:
            eft = ext.get_feature()
            self.set_spatial_filter(eft)

        glayer = self._copy_empty_layer_(**kwargs)
        opt = env.VectorConfig.get('overlay.options', []).copy()

        self._ffi.overlay('clip', mlayer, glayer, options = opt,
                          callback = env.GeoCallBack)
        glayer._flush_()

        self.set_spatial_filter(None)

        return glayer

    def closest_point(self, other, **kwargs):
        '''
        Calculate the closest point on the tow layer.

        Parameters
        ----------
        other: Layer.
            Another GMA Layer!

        Optional
        --------
        **kwargs
            Other parameters of the translation.

        Returns
        --------
        Layer
            The result layer.
        '''

        mlayer = self._norm_mlayer_(other)
        nor_sql = sql.NormalizeSQL(self, mlayer)

        s_fid, m_fid = self.fid_col, other.fid_col
        nor_fid0, nor_fid1 = nor_sql._info['fids']
        nor_sql._out_geomfun_res = [f'{nor_fid0} AS self_{s_fid}',
                                   f'{nor_fid1} AS other_{m_fid}']

        nor_sql.set_where_fun('ST_Equals', const = '= 0')
        nor_sql.set_geom_fun('ST_ClosestPoint')

        glayer = nor_sql.execute(gtype = 'Point', tran_opts = kwargs)

        return glayer

    def collect(self, use_field = None, keep_fields = True, **kwargs):
        '''
        Collect features based on field values.

        Optional
        --------
        use_field = str, list or None. Default None.
            The field name(s) used to merge Features! If it's None, then dissolve all
            features.

        keep_fields = bool or list. Default False.
            Whether to retain attribute table fields. If list, it specifies the field
            names to be retained.

        **kwargs
            Other parameters of the translation.

        Returns
        --------
        Layer
            The result layer.
        '''
        if use_field is None:
            group = None
        else:
            group = self._get_sel_fields_(use_field)

        spl_sql = sql.SimpleSQL(self, keep_fields = keep_fields, group_by = group)
        spl_sql.set_geom_fun('ST_Collect')

        multi_gtype = self.gtype.multi_type
        glayer = spl_sql.execute(gtype = multi_gtype, tran_opts = kwargs)

        return glayer

    def concave_hull(self, **kwargs):
        '''
        The concave hull of a geometry is the smallest concave Polygon containing all
        the points in each geometry.

        Optional
        --------
        **kwargs
            Other parameters of the translation.

        Returns
        --------
        Layer
            The result layer.
        '''

        spl_sql = sql.SimpleSQL(self, keep_fields = False)
        spl_sql.set_geom_fun('ST_ConcaveHull')
        glayer = spl_sql.execute(gtype = 'MultiPolygon', tran_opts = kwargs)

        return glayer

    def convex_hull(self, **kwargs):
        '''
        The convex hull of a geometry is the smallest convex Polygon containing all the
        points in each geometry.

        Optional
        --------
        **kwargs
            Other parameters of the translation.

        Returns
        --------
        Layer
            The result layer.
        '''
        spl_sql = sql.SimpleSQL(self, keep_fields = False)
        spl_sql.set_geom_fun('ST_ConvexHull')
        glayer = spl_sql.execute(gtype = 'MultiPolygon', tran_opts = kwargs)

        return glayer

    def delaunay_triangulation(self, edges_only = False, tolerance = 0, **kwargs):
        '''
        Return a Delaunay triangulation of the vertices of the geometry.

        Optional
        --------
        tolerance = float. Default 0.0.
            Snapping tolerance to use for improved robustness.

        edges_only = bool. Default False.
            Whether the output geometry should be filled polygons(False) or just
            boundary lines(True).

        **kwargs
            Other parameters of the translation.

        Returns
        --------
        Layer
            The result layer.
        '''

        spl_sql = sql.SimpleSQL(self, keep_fields = False)
        spl_sql.set_geom_fun('ST_Collect')
        spl_sql.set_geom_fun('ST_DelaunayTriangulation', [edges_only, tolerance])

        kwargs['explode_collections'] = True
        glayer = spl_sql.execute(gtype = 'MultiPolygon', tran_opts = kwargs)

        return glayer

    def dissolve(self, use_field = None, keep_fields = True, **kwargs):
        '''
        Dissolve features based on field values.

        Optional
        --------
        use_field = str, list or None. Default None.
            The field name(s) used to dissolve Features! If it's None, then dissolve all
            features.

        keep_fields = bool or list. Default False.
            Whether to retain attribute table fields. If list, it specifies the field
            names to be retained.

        **kwargs
            Other parameters of the translation.

        Returns
        --------
        Layer
            The result layer.
        '''

        if use_field is None:
            group = None
        else:
            group = self._get_sel_fields_(use_field)

        spl_sql = sql.SimpleSQL(self, keep_fields = keep_fields, group_by = group)
        spl_sql.set_geom_fun('ST_Union')

        multi_gtype = self.gtype.multi_type
        glayer = spl_sql.execute(gtype = multi_gtype, tran_opts = kwargs)

        return glayer

    def distance(self, other, method = None, densify_fract = 0.1, **kwargs):
        '''
        Calculates the distance between all geometric shapes within two Layers.

        Parameters
        ----------
        other: Layer.
            Another GMA Layer!

        Optional
        --------
        method = str or None. Default None.
            Calculate method. May be None(normal distance), 'Hausdorff' or 'Frechet'.

        densify_fract = float. Default 0.1.
            A value between 0 and 1, that splits each subsegment of a line string into
            equal length segments, making the approximation less coarse. A densify value
            of 0.5 will add a point halfway between each pair of points. A densify value
            of 0.25 will add a point every quarter of the way between each pair of
            points.

        **kwargs
            Other parameters of the translation.

        Returns
        --------
        Layer
            The result layer.
        '''

        mlayer = self._norm_mlayer_(other)
        nor_sql = sql.NormalizeSQL(self, mlayer)

        m_fid, s_fid = other.fid_col, self.fid_col
        nor_fid0, nor_fid1 = nor_sql._info['fids']
        nor_sql._fields += [f'{nor_fid0} AS self_{s_fid}',
                           f'{nor_fid1} AS other_{m_fid}']

        if method is None:
            method = 'ST_Distance'
            pars = 'True' if 'geographic' in self.crs.type else ''

        elif method in ['Hausdorff', 'Frechet']:
            if not (0 < densify_fract < 1):
                raise ValueError('DensifyFract must be between 0 and 1.')
            pars = densify_fract
            method = f'ST_{method}Distance'
        else:
            raise error.ParameterError(errors = method,
                                    all_sels = ['Hausdorff', 'Frechet'])

        nor_sql.add_geom_fun(method, pars = pars, new_name = 'distance')
        nor_sql._geom = ''

        glayer = nor_sql.execute(tran_opts = kwargs)

        return glayer

    def envelope(self, union = False, **kwargs):
        '''
        The envelope of a geometry is the bounding rectangle.

        Optional
        --------
        union = bool. Default True.
            Whether to first integrate all elements before calculating.

        **kwargs
            Other parameters of the translation.

        Returns
        --------
        Layer
            The result layer.
        '''

        spl_sql = sql.SimpleSQL(self)
        if union:
            spl_sql.set_geom_fun('ST_Union')
            spl_sql._fields = ''
        spl_sql.set_geom_fun('ST_Envelope')
        glayer = spl_sql.execute(gtype = 'MultiPolygon', tran_opts = kwargs)

        return glayer

    def erase(self, other, **kwargs):
        '''
        Remove areas that are covered by the method layer.

        Parameters
        ----------
        other: Layer.
            Another GMA Layer!

        **kwargs
            Other parameters passed to io.CreateLayer.

        Returns
        --------
        Layer
            The result layer.
        '''

        mlayer = self._norm_mlayer_(other, copy_to_vsi = True)

        glayer = self._copy_empty_layer_(**kwargs)
        opt = env.VectorConfig.get('overlay.options', []).copy()
        self._ffi.overlay('erase', mlayer, glayer, options = opt,
                          callback = env.GeoCallBack)
        glayer._flush_()

        return glayer

    def explode(self, **kwargs):
        '''
        Separate a selected multipart feature into its individual.

        Optional
        --------
        **kwargs
            Other parameters of the translation.

        Returns
        --------
        Layer
            The result layer.
        '''
        kwargs['explode_collections'] = True
        glayer = vector_translate(self, **kwargs)

        return glayer

    def extent(self, **kwargs):
        '''
        The extent of a geometry is the bounding rectangle.

        Optional
        --------
        **kwargs
            Other parameters of the translation.

        Returns
        --------
        Layer
            The result layer.
        '''
        spl_sql = sql.SimpleSQL(self, keep_fields = False)
        spl_sql.set_geom_fun('Extent')
        glayer = spl_sql.execute(gtype = 'Polygon', tran_opts = kwargs)

        return glayer

    def exterior_ring(self, **kwargs):
        '''
        Returns a list of LinearRings representing the outer bounds of each polygon.

        Optional
        --------
        **kwargs
            Other parameters of the translation.

        Returns
        --------
        Layer
            The result layer.
        '''
        spl_sql = sql.SimpleSQL(self, keep_fields = False)
        spl_sql.set_geom_fun('ST_ExteriorRing')
        glayer = spl_sql.execute(gtype = 'MultiLineString', tran_opts = kwargs)

        return glayer

    def find_overlaps(self, **kwargs):
        '''
        Find overlapping features in Layer.

        Optional
        --------
        **kwargs
            Other parameters of the translation.
        '''

        nor_sql = sql.NormalizeSQL(self, self)
        fid0, fid1 = nor_sql._info['fids']
        m_geom = nor_sql._geom
        in_geoms = (f'ST_Overlaps({m_geom}) OR ST_Within({m_geom}) '
            f'OR ST_Contains({m_geom})')
        nor_sql._where = f'({in_geoms}) AND {fid0} < {fid1}'
        nor_sql.set_geom_fun('ST_Intersection')
        nor_sql._fields = f"{fid0} AS RAW_FID, {fid1} AS OV_FID"

        glayer = nor_sql.execute(gtype = self.gtype, tran_opts = kwargs)

        return glayer

    def fix_geometry(self, **kwargs):
        '''
        Fix invalid geometric features in Layer.

        Returns
        --------
        Layer
            The result layer.
        '''

        spl_sql = sql.SimpleSQL(self)
        spl_sql.set_geom_fun('ST_MakeValid')
        glayer = spl_sql.execute(gtype = self.gtype, tran_opts = kwargs)

        return glayer

    def gen_grid(self, grid_type = 'Square', size = 1, **kwargs):
        '''
        Gen a grid of cells (having the edge length of size) precisely covering the
        input Layer.

        Optional
        --------
        grid_type = str. Default 'Square'.
            Grid type.Can be 'Square', 'Triangular', 'Hexagonal'.

        **kwargs
            Other parameters of the translation.

        Returns
        --------
        Layer
            The result layer.
        '''

        if grid_type == 'Square':
            fun = 'ST_SquareGrid'
        elif grid_type == 'Triangular':
            fun = 'ST_TriangularGrid'
        elif grid_type == 'Hexagonal':
            fun = 'ST_HexagonalGrid'
        else:
            raise error.ParameterError(
                errors = grid_type,
                all_sels = ['Square', 'Triangular', 'Hexagonal'])

        spl_sql = sql.NormalizeSQL(self)
        spl_sql.set_geom_fun('ST_Union')
        spl_sql.set_geom_fun(fun, size)

        kwargs['explode_collections'] = True
        glayer = spl_sql.execute(gtype = 'MultiPolygon', tran_opts = kwargs)

        return glayer

    def geom_to_str(self, wkt = True, gml = False, kml = False, json = False,
                    ewkb = False, ewkt = False, svg = False, **kwargs):
        '''
        Converts geometry to string.

        Optional
        --------
        wkt = bool. Default True.
            Whether to convert to WTK string.

        gml = bool. Default False.
            Whether to convert to Gml string.

        kml = bool. Default False.
            Whether to convert to Kml string.

        json = bool. Default False.
            Whether to convert to GeoJSON string.

        ewkb = bool. Default False.
            Whether to convert to EWKB string.

        ewkt = bool. Default False.
            Whether to convert to EWKT string.

        svg = bool. Default False.
            Whether to convert to SVG string.

        **kwargs
            Other parameters of the translation.

        Returns
        --------
        Layer
            The result layer.
        '''

        spl_sql = sql.SimpleSQL(self, keep_fields = False)
        if wkt:
            spl_sql.add_geom_fun('AsText', new_name = 'WKT')
        if gml:
            spl_sql.add_geom_fun('AsGml', new_name = 'Gml')
        if kml:
            spl_sql.add_geom_fun('AsKml', new_name = 'Kml')
        if json:
            spl_sql.add_geom_fun('AsGeoJSON', new_name = 'GeoJSON')
        if ewkb:
            spl_sql.add_geom_fun('AsEWKB', new_name = 'EWKB')
        if ewkt:
            spl_sql.add_geom_fun('AsEWKT', new_name = 'EWKT')
        if svg:
            spl_sql.add_geom_fun('AsSVG', new_name = 'SVG')

        glayer = spl_sql.execute(tran_opts = kwargs)

        return glayer

    def geom_self_test(self):
        '''
        Geometry self-test. Include: Empty, Simple, Valid, 3D, Measured, Valid Reason,
        Polygon Clockwise Rule(Counter- Clockwise Rule).

        Returns
        --------
        Layer
            In this context, 0 indicates False, 1 indicates True, -1 indicates that the
            input geometry object is not of the required type.
        '''
        spl_sql = sql.SimpleSQL(self, keep_fields = False)

        spl_sql.add_geom_fun('ST_IsEmpty', new_name = 'IsEmpty')
        spl_sql.add_geom_fun('ST_IsSimple', new_name = 'IsSimple')
        spl_sql.add_geom_fun('ST_IsValid', new_name = 'IsValid')
        spl_sql.add_geom_fun('ST_IsValidReason', new_name = 'IsValidReason')
        spl_sql.add_geom_fun('ST_IsRing', new_name = 'IsRing')
        spl_sql.add_geom_fun('ST_Is3D', new_name = 'Is3D')
        spl_sql.add_geom_fun('ST_IsMeasured', new_name = 'IsMeasured')
        spl_sql.add_geom_fun('ST_IsPolygonCW', new_name = 'IsPolygonCW')
        spl_sql.add_geom_fun('ST_IsPolygonCCW', new_name = 'IsPolygonCCW')

        glayer = spl_sql.execute()

        return glayer

    def identity(self, other, o_prefix = 'L1_', **kwargs):
        '''
        Identify the features of this layer with the ones from the identity layer.

        Parameters
        ----------
        other: Layer.
            Another GMA Layer!

        Optional
        --------
        o_prefix = str. Default 'L1_'.
            Set a prefix for the field names that will be created from the fields of the
            method layer.

        **kwargs
            Other parameters passed to io.CreateLayer.

        Returns
        --------
        Layer
            The result layer.
        '''

        mlayer = self._norm_mlayer_(other, copy_to_vsi = True)
        glayer = self._copy_empty_layer_(**kwargs)


        opt = env.VectorConfig.get('overlay.options', []).copy()
        if o_prefix:
            opt.append(f'METHOD_PREFIX={o_prefix}')

        self._ffi.overlay('identity', mlayer, glayer, options = opt,
                          callback = env.GeoCallBack)
        glayer._flush_()

        return glayer

    def interior_ring(self, n = 1, **kwargs):
        '''
        Returns a list of LinearRings representing the inner bounds of each polygon.

        Optional
        --------
        n = int. Default 1.
            Extracted inner ring index (starting from 1).

        **kwargs
            Other parameters of the translation.

        Returns
        --------
        Layer
            The result layer.
        '''

        spl_sql = sql.SimpleSQL(self, keep_fields = False)
        spl_sql.set_where_fun('ST_NumInteriorRing', const = f'>={n}')
        spl_sql.set_geom_fun('ST_InteriorRingN', n)

        glayer = spl_sql.execute(gtype = 'MultiLineString', tran_opts = kwargs)

        return glayer

    def intersection(self, other, o_prefix = 'L1_', **kwargs):
        '''
        Intersection of two layers.

        Parameters
        ----------
        other: Layer.
            Another GMA Layer!

        Optional
        --------
        o_prefix = str. Default 'L1_'.
            Set a prefix for the field names that will be created from the fields of the
            method layer.

        **kwargs
            Other parameters passed to io.CreateLayer.

        Returns
        --------
        Layer
            The result layer.
        '''
        mlayer = self._norm_mlayer_(other, copy_to_vsi = True)

        ext = mlayer.extent()

        if len(ext) > 0:
            eft = ext.get_feature()
            self.set_spatial_filter(eft)

        glayer = self._copy_empty_layer_(**kwargs)

        opt = env.VectorConfig.get('overlay.options', []).copy()
        if o_prefix:
            opt.append(f'METHOD_PREFIX={o_prefix}')

        self._ffi.overlay('intersection', mlayer, glayer, options = opt,
                          callback = env.GeoCallBack)

        glayer._flush_()

        self.set_spatial_filter(None)

        return glayer

    def join(self, other, spatial_join = None, left_on = None, right_on = None,
             one_to_one = True, suffixes = '', ext_cond = None, **kwargs):
        '''
        Join the attribute table of RLayer into the first Layer.

        Parameters
        ----------
        other: Layer.
            Another GMA Layer!

        Optional
        --------
        spatial_join = str. Default None.
            Spatial join method. Supported 'Intersects', 'Disjoint', 'Within', 'Equals',
            'Touches'. Default(None) no spatial join.

        left_on = str, list or None. Default None.
            Feild names to join on in the self Layer. Can also be a list of the length
            of the self Layer. Default(None) using self FID column if spatial_join is
            None.

        right_on = str, list or None. Default None.
            Feild names to join on in the other Layer. Can also be a list of the length
            of the other Layer. Default(None) using other FID column if spatial_join is
            None.

        one_to_one = bool. Default False.
            Whether to keep only one feature in the second layer for each feature in the
            first layer.

        suffixes = str. Default ''.
            Extended character used to mark the second layer column.

        ext_cond = str or None. Default None.
            Additional SQL conditions for joining the two layers. For example:
                ext_cond = 'a0.field0 > 10 AND a1.field1 < 20'. a0 and a1 are the
                aliases of the self and other layers, respectively.

        **kwargs
            Other parameters of the translation.

        Returns
        --------
        Layer
            The result layer.
        '''

        keep_fields_layer = {0: '', 1:suffixes}

        con_list = []
        if spatial_join is not None: # 空间链接需要调整坐标系
            spatial_funs = ['Intersects', 'Disjoint', 'Within', 'Equals', 'Touches']
            if str(spatial_join).capitalize() not in spatial_funs:
                raise error.ParameterError(errors = [spatial_join],
                    all_sels = spatial_funs)

            other = self._norm_mlayer_(other, copy_to_vsi = True)
            nor_sql = sql.NormalizeSQL(
                self, other, keep_fields_layer_id = keep_fields_layer)
            con_list.append(f'ST_{spatial_join}({nor_sql._geom})')
        else:
            nor_sql = sql.NormalizeSQL(
                self, other, keep_fields_layer_id = keep_fields_layer)

        if not (con_list and left_on is None and right_on is None):
            if left_on is None:
                left_on = [self.fid_col]
            else:
                left_on = self._get_sel_fields_(left_on)

            if right_on is None:
                right_on = [other.fid_col]
            else:
                right_on = other._get_sel_fields_(right_on)
            con_list += [f'a0.{l} IS a1.{r}' for l, r in zip(left_on, right_on)]

        if ext_cond is not None:
            con_list.append(ext_cond)

        on = ' AND '.join(con_list)
        a0, a1 = nor_sql._info['layers']
        nor_sql._layer = (f'{a0} LEFT JOIN {a1} ON {on} = 1')
        nor_sql._geom = nor_sql._info['geoms'][0]

        if one_to_one:
            nor_sql._group_by = nor_sql._info["fids"][0]

        glayer = nor_sql.execute(tran_opts = kwargs)

        return glayer

    def line_equidistant_points(self, length, keep_fields = True, **kwargs):
        '''
        Generate equidistant points along the line geometry.

        Parameters
        ----------
        length: float.
            Distance between points.

        Optional
        --------
        keep_fields = bool. Default True.
            Whether to retain attribute table fields.

        **kwargs
            Other parameters of the translation.

        Returns
        --------
        Layer
            The result layer.
        '''

        spl_sql = sql.SimpleSQL(self, keep_fields = keep_fields)

        gtype = self.gtype
        if gtype.is_polygon():
            spl_sql.set_geom_fun('ST_Boundary')

        spl_sql.set_geom_fun('ST_Line_Interpolate_Equidistant_Points', length)

        glayer = spl_sql.execute(gtype = 'MultiPoint', tran_opts = kwargs)
        return glayer

    def merge(self, *others, **kwargs):
        '''
        Merge all layers.

        Parameters
        ----------
        *others: Layer or list of Layer.
            Other GMA Layers!

        Optional
        --------
        **kwargs
            Other parameters of the translation.

        Returns
        --------
        Layer
            The result layer.
        '''

        mlayers = [self._norm_mlayer_(mly) for mly in others]

        vrt_ds = vrt.VRTGeoDatabase()
        vrt_ds.union_layer(self, *mlayers)

        glayer = vrt_ds.open_vector(**kwargs)

        return glayer

    def min_bounding_circle(self, **kwargs):
        '''
        Constructs the Minimum Bounding Circle for a generic geometry.

        Optional
        --------
        **kwargs
            Other parameters of the translation.

        Returns
        --------
        Layer
            The result layer.
        '''
        spl_sql = sql.SimpleSQL(self)
        spl_sql.set_geom_fun('GEOSMinimumBoundingCircle')
        glayer = spl_sql.execute(gtype = 'MultiPolygon', tran_opts = kwargs)

        return glayer

    def min_rotated_rectangle(self, **kwargs):
        '''
        Calculate the minimum rotated rectangular polygon which encloses the input
        geometry.

        Optional
        --------
        **kwargs
            Other parameters of the translation.

        Returns
        --------
        Layer
            The result layer.
        '''
        spl_sql = sql.SimpleSQL(self)
        spl_sql.set_geom_fun('GEOSMinimumRotatedRectangle')
        glayer = spl_sql.execute(gtype = 'MultiPolygon', tran_opts = kwargs)

        return glayer

    def min_width(self, **kwargs):
        '''
        Calculate the LINESTRING geometry which represents the minimum diameter of the
        geometry.

        Optional
        --------
        **kwargs
            Other parameters of the translation.

        Returns
        --------
        Layer
            The result layer.
        '''
        spl_sql = sql.SimpleSQL(self)
        spl_sql.set_geom_fun('GEOSMinimumWidth')
        glayer = spl_sql.execute(gtype = 'MultiLineString', tran_opts = kwargs)

        return glayer

    def multi(self, **kwargs):
        '''
        Make single part geometry into their multi counterpart.

        Optional
        --------
        **kwargs
            Other parameters of the translation.

        Returns
        --------
        Layer
            The result layer.
        '''
        spl_sql = sql.SimpleSQL(self)
        spl_sql.set_geom_fun('ST_Multi')
        multi_gtype = self.gtype.multi_type
        glayer = spl_sql.execute(gtype = multi_gtype, tran_opts = kwargs)

        return glayer

    def order_by(self, fields, ascending = True, **kwargs):
        '''
        Sort by field.

        Parameters
        ----------
        fields: str or list.
            Fields or list of fields to be sorted.

        Optional
        --------
        ascending = bool or list. Default True.
            Sort order, which can be True(ascending) or False(descending).

        **kwargs
            Other parameters of the translation.

        Returns
        --------
        Layer
            The result layer.
        '''

        sel_fields = self._get_sel_fields_(fields)

        order_by = tools.resize_items(ascending, len(sel_fields))
        direct = ['ASC' if d else 'DESC' for d in order_by]
        order = [f'{f} {d}' for f, d in zip(sel_fields, direct)]

        spl_sql = sql.SimpleSQL(self, keep_geom = True)
        spl_sql._other = f'ORDER BY\n    {spl_sql._concat_items_(order)}'

        glayer = glayer = spl_sql.execute(gtype = self.gtype, tran_opts = kwargs)

        return glayer

    def point_on_surface(self, **kwargs):
        '''
        Computes a point guaranteed to lie in a polygon, or on a geometry.

        Optional
        --------
        **kwargs
            Other parameters of the translation.

        Returns
        --------
        Layer
            The result layer.
        '''
        spl_sql = sql.SimpleSQL(self)
        spl_sql.set_geom_fun('ST_PointOnSurface')
        glayer = spl_sql.execute(gtype = 'MultiPoint', tran_opts = kwargs)

        return glayer

    def query(self, expr, tran_opts = None, **kwargs):
        '''
        Query the data with a full SpatiaLite SQL expression.

        Parameters
        ----------
        expr: str.
            The query string to evaluate.

        Optional
        --------
        tran_opts = dict. Default None.
            Vector translate options. None for an empty option.

        **kwargs
            Other parameters passed to the layer creation.

        Returns
        --------
        Layer
            The result layer.
        '''
        tran_opts = {} if tran_opts is None else dict(tran_opts)

        vrt_ds = vrt.VRTGeoDatabase()
        vrt_ds.add_layer(self, src_sql = expr, **kwargs)
        glayer = vrt_ds.open_vector(**tran_opts)

        return glayer

    def rotate(self, angle = 90, **kwargs):
        '''
        Rotate an angle of the layer.

        Parameters
        ----------
        Angle: float. Default 90.
            Rotation angle (In Degrees) with the point [0, 0] as the origin.

        Optional
        --------
        **kwargs
            Other parameters of the translation.

        Returns
        --------
        Layer
            The result layer.
        '''

        spl_sql = sql.SimpleSQL(self)
        spl_sql.set_geom_fun('RotateCoords', angle)
        glayer = spl_sql.execute(gtype = self.gtype, tran_opts = kwargs)

        return glayer

    def sanitize(self, **kwargs):
        '''
        Sanitize geometry. Including removing duplicate points and ensuring closed
        rings.

        Optional
        --------
        **kwargs
            Other parameters of the translation.

        Returns
        --------
        Layer
            The result layer.
        '''
        spl_sql = sql.SimpleSQL(self)
        spl_sql.set_geom_fun('SanitizeGeometry')
        glayer = spl_sql.execute(gtype = self.gtype, tran_opts = kwargs)

        return glayer

    def scale(self, factor = 1, **kwargs):
        '''
        Scales the coordinates of each feature by the given factors.

        Optional
        --------
        factor = float or list. Default 1.
            X, Y scale factors. If a single value is provided, it is assumed that X = Y.

        **kwargs
            Other parameters of the translation.

        Returns
        --------
        Layer
            The result layer.
        '''

        factor = tools.resize_items(factor, 2)
        spl_sql = sql.SimpleSQL(self)
        spl_sql.set_geom_fun('ScaleCoords', factor)
        glayer = spl_sql.execute(gtype = self.gtype, tran_opts = kwargs)

        return glayer

    def select(self, where = '', keep_fields = True, keep_geom = True, **kwargs):
        '''
        Using SQL WHERE expressions to filter features by attribute table fields.

        Optional
        --------
        where = str. Default ''.
            The SQL query string expressions to evaluate. For example:
                Where = 'ROWID = 1 OR Name IN ("GMA", "Layer")' 'ROWID' and 'Name' are
                the Layer field names.

            Supported Rules:

            Comparison Operators: =, !=, <>, <, >, <=, >=

            Logical Operators: AND, OR, NOT

            Wildcard Search Symbols: LIKE

            Range Condition: BETWEEN, IN, NOT IN

            Null-Value Check Operators: IS NULL, IS NOT NULL

            Regular expression matching: REGEXP

        keep_fields = bool or list. Default False.
            Whether to retain attribute table fields. If list, it specifies the field
            names to be retained.

        keep_geom = bool. Default True.
            Whether to retain geometry field.

        **kwargs
            Other parameters of the translation.

        Returns
        --------
        Layer
            The result layer.
        '''

        spl_sql = sql.SimpleSQL(self, keep_fields = keep_fields, keep_geom = keep_geom)
        if where:
            spl_sql.set_where(where)

        glayer = spl_sql.execute(gtype = self.gtype, tran_opts = kwargs)

        return glayer

    def select_overlay(self, other, method = 'Intersects', **kwargs):
        '''
        Select features that conform to the overlay rule.

        Parameters
        ----------
        other: Layer.
            Another GMA Layer!

        Optional
        --------
        method = str. Default 'Intersects'.
            Overlay method. Supported methods include: 'Intersects', 'Disjoint',
            'Within', 'Equals', 'Touches'.

        **kwargs
            Other parameters of the translation.

        Returns
        --------
        Layer
            The result layer.
        '''

        mlayer = self._norm_mlayer_(other)

        nor_sql = sql.NormalizeSQL(self, mlayer, keep_fields_layer_id = 0)
        nor_sql.set_where_fun(f'ST_{method}')
        nor_sql._geom = nor_sql._info['geoms'][0]

        glayer = nor_sql.execute(gtype = self.gtype, tran_opts = kwargs)

        return glayer

    def shift(self, distance = 1, **kwargs):
        '''
        Shifts the coordinates of each feature by the given distance.

        Optional
        --------
        distance = float or list. Default 1.
            X, Y shift distance. If a single value is provided, it is assumed that X =
            Y.

        **kwargs
            Other parameters of the translation.

        Returns
        --------
        Layer
            The result layer.
        '''

        dis = tools.resize_items(distance, 2)
        spl_sql = sql.SimpleSQL(self)
        spl_sql.set_geom_fun('ShiftCoords', dis)
        glayer = spl_sql.execute(gtype = self.gtype, tran_opts = kwargs)

        return glayer

    def shared_paths(self, other, **kwargs):
        '''
        Calculate the shared paths between two layers.

        Parameters
        ----------
        other: Layer.
            Another GMA Layer!

        Optional
        --------
        **kwargs
            Other parameters of the translation.

        Returns
        --------
        Layer
            The result layer.
        '''
        mlayer = self._norm_mlayer_(other)

        nor_sql = sql.NormalizeSQL(self, mlayer)
        nor_sql.set_geom_fun('ST_SharedPaths')
        glayer = nor_sql.execute(gtype = 'MultiLineString', tran_opts = kwargs)

        return glayer

    def shortest_line(self, other, **kwargs):
        '''
        Calculate the shortest line between the geometries of tow layers.

        Parameters
        ----------
        other: Layer.
            Another GMA Layer!

        Optional
        --------
        **kwargs
            Other parameters of the translation.

        Returns
        --------
        Layer
            The result layer.
        '''
        mlayer = self._norm_mlayer_(other)

        nor_sql = sql.NormalizeSQL(self, mlayer)
        nor_sql.set_geom_fun('ST_ShortestLine')
        glayer = nor_sql.execute(gtype = 'MultiLineString', tran_opts = kwargs)

        return glayer

    def simplify(self, tolerance = 0, preserve_topology = False, **kwargs):
        '''
        Simplify geometries in the Layer.

        Optional
        --------
        tolerance = float. Default 0.0.
            Tolerance allowed when simplifying geometric features.

        preserve_topology = bool. Default False.
            Simplify the geometry while preserving topology.

        **kwargs
            Other parameters of the translation.

        Returns
        --------
        Layer
            The result layer.
        '''

        if preserve_topology:
            fun = 'ST_SimplifyPreserveTopology'
        else:
            fun = 'ST_Simplify'

        spl_sql = sql.SimpleSQL(self)
        spl_sql.set_geom_fun(fun, tolerance)
        glayer = spl_sql.execute(gtype = self.gtype, tran_opts = kwargs)

        return glayer

    def snap(self, other = None, tolerance = 0, **kwargs):
        '''
        Snap vertices to the nearest vertices of another geometry.

        Optional
        --------
        other = None or Layer. Default None.
            Another GMA Layer! If None, snap to the grid.

        tolerance = float. Default 0.0.
            Tolerance allowed when processing features. If snapped to the grid, this
            parameter represents the size of the grid. All points and vertices will be
            aligned to a grid defined by its origin and size.

        **kwargs
            Other parameters of the translation.

        Returns
        --------
        Layer
            The result layer.
        '''

        if other is not None:
            mlayer = self._norm_mlayer_(other)
            base_sql = sql.NormalizeSQL(self, mlayer, keep_fields_layer_id = 0)
            base_sql.set_geom_fun('ST_Snap', tolerance)
        else:
            base_sql = sql.SimpleSQL(self)
            base_sql.set_geom_fun('ST_SnapToGrid', tolerance)

        glayer = base_sql.execute(gtype = self.gtype, tran_opts = kwargs)

        return glayer

    def sym_difference(self, other, o_prefix = 'L1_', **kwargs):
        '''
        Symmetrical difference of two layers.

        Parameters
        ----------
        other: Layer.
            Another GMA Layer!

        Optional
        --------
        o_prefix = str. Default 'L1_'.
            Set a prefix for the field names that will be created from the fields of the
            method layer.

        **kwargs
            Other parameters passed to io.CreateLayer.

        Returns
        --------
        Layer
            The result layer.
        '''

        mlayer = self._norm_mlayer_(other)
        glayer = self._copy_empty_layer_(**kwargs)

        opt = env.VectorConfig.get('overlay.options', []).copy()
        if o_prefix:
            opt.append(f'METHOD_PREFIX={o_prefix}')

        self._ffi.overlay('sym_difference', mlayer, glayer, options = opt,
                          callback = env.GeoCallBack)

        glayer._flush_()

        return glayer

    def to_crs(self, crs = 'WGS84', **kwargs):
        '''
        Reproject to another coordinate system.

        Optional
        --------
        crs = str, int or class. Default 'WGS84'.
            The output coordinate system. Can be EPSG, WKT, Proj4, and other types of
            coordinate characters.

        Optional
        --------
        **kwargs
            Other parameters of the translation.

        Returns
        --------
        Layer
            The result layer.
        '''
        crs = CoordinateReferenceSystem(crs)

        if crs == self.crs:
            return self.copy(**kwargs)
        else:
            warp_opts = {'target_crs': crs.to_str()}
            if self.crs.type == '':
                warp_opts['src_crs'] = crs.to_str()

            vrt_ds = vrt.VRTGeoDatabase()
            vrt_ds.warp_layer(self, **warp_opts)
            glayer = vrt_ds.open_vector(**kwargs)

            return glayer

    def to_dim(self, dim = 'XY', z = None, m = None, **kwargs):
        '''
        Casting space dimension of Layer.

        Optional
        --------
        dim = str. Default 'XY'.
            Space dimensions. Can be 'XY', 'XYZ', 'XYM' or 'XYZM'.

        z = float or None. Default None.
            Z value. Only valid when SDIM is in 'XYZ', 'ZYZM' and layer SDIM is 'XY'.

        m = float or None. Default None.
            M value. Only valid when SDIM is in 'XYM', 'ZYZM' and layer SDIM is 'XY'.

        **kwargs
            Other parameters of the translation.

        Returns
        --------
        Layer
            The result layer.
        '''
        gtype_name = self.gtype.base_type

        dim = str(dim).upper()
        if dim == 'XY':
            fun_pars = None
        elif dim == 'XYM':
            fun_pars = None if m is None else m
            gtype_name = 'Measured' + gtype_name
        elif dim == 'XYZ':
            fun_pars = None if z is None else z
            gtype_name = '3D' + gtype_name
        elif dim == 'XYZM':
            gtype_name = '3DMeasured' + gtype_name
            if z is None and m is None:
                fun_pars = None
            else:
                fun_pars = [0 if m is None else z, 0 if z is None else m]
        else:
            raise error.ParameterError(errors = dim,
                                       all_sels = ['XY', 'XYM', 'XYZ', 'XYZM'])

        spl_sql = sql.SimpleSQL(self)
        spl_sql.set_geom_fun(f'CastTo{dim}', fun_pars)
        glayer = spl_sql.execute(gtype = gtype_name, tran_opts = kwargs)
        return glayer

    def to_gtype(self, gtype = 'MultiPolygon', **kwargs):
        '''
        Change the geometric type of Layer.

        Optional
        --------
        gtype = str. Default 'MultiPolygon'.
            Output geometry type. Supported geometry type include:

                'Point', 'MultiPoint', 'Line', 'MultiLine', 'Polygon', 'MultiPolygon'.

        **kwargs
            Other parameters of the translation.

        Returns
        --------
        Layer
            The result layer.
        '''
        s_gtype = self.gtype
        gtype = dtypes.get_gtype(gtype)

        if s_gtype.is_multi():
            gtype_name = gtype.multi_type
        else:
            gtype_name = gtype.base_type

        dim = gtype.dim
        kwargs['geometry_type'], kwargs['dim'] = gtype_name, dim

        glayer = vector_translate(self, **kwargs)
        return glayer

    def union(self, other, o_prefix = 'L1_', **kwargs):
        '''
        Union of two layers.

        Parameters
        ----------
        other: Layer.
            Another GMA Layer!

        Optional
        --------
        o_prefix = str. Default 'L1_'.
            Set a prefix for the field names that will be created from the fields of the
            method layer.

        **kwargs
            Other parameters passed to io.CreateLayer.

        Returns
        --------
        Layer
            The result layer.
        '''
        mlayer = self._norm_mlayer_(other, copy_to_vsi = True)
        glayer = self._copy_empty_layer_(**kwargs)

        opt = env.VectorConfig.get('overlay.options', []).copy()
        if o_prefix:
            opt.append(f'METHOD_PREFIX={o_prefix}')

        self._ffi.overlay('union', mlayer, glayer, options = opt,
                          callback = env.GeoCallBack)

        glayer._flush_()

        return glayer

    def update(self, other, **kwargs):
        '''
        Update this layer with features from the update layer.

        Parameters
        ----------
        other: Layer.
            Another GMA Layer!

        Optional
        --------
        **kwargs
            Other parameters passed to io.CreateLayer.

        Returns
        --------
        Layer
            The result layer.
        '''
        mlayer = self._norm_mlayer_(other, copy_to_vsi = True)
        glayer = self._copy_empty_layer_(**kwargs)

        opt = env.VectorConfig.get('overlay.options', []).copy()
        self._ffi.overlay('update', mlayer, glayer, options = opt,
                          callback = env.GeoCallBack)

        glayer._flush_()

        return glayer

    def vertices_to_points(self, **kwargs):
        '''
        Creates points generated from specified vertices or locations.

        Optional
        --------
        **kwargs
            Other parameters of the translation.

        Returns
        --------
        Layer
            The result layer.
        '''
        spl_sql = sql.SimpleSQL(self)
        spl_sql.set_geom_fun('ST_DissolvePoints')
        glayer = spl_sql.execute(gtype = 'MultiPoint', tran_opts = kwargs)

        return glayer

    def voronoi_diagram(self, ext_frame_size = 5, edges_only = False, **kwargs):
        '''
        Return a geometric object representing the Voronoi Diagram corresponding to the
        input Geometry.

        Optional
        --------
        ext_frame_size = float. Default 5(%).
            Allows to arbitrarily set the percent extension of the bounding frame.

        edges_only = bool. Default False.
            Whether the output geometry should be filled polygons(False) or just
            boundary lines(True).

        **kwargs
            Other parameters of the translation.

        Returns
        --------
        Layer
            The result layer.
        '''

        spl_sql = sql.SimpleSQL(self)
        spl_sql.set_geom_fun('ST_Collect')
        # 几何函数名取 GEOS 的拼法，与 Python 侧的方法名不同，不可一并更正
        spl_sql.set_geom_fun('ST_VoronojDiagram', [edges_only, ext_frame_size])

        kwargs['explode_collections'] = True
        gtype = 'MultiLineString' if edges_only else 'MultiPolygon'
        glayer = spl_sql.execute(gtype = gtype, tran_opts = kwargs)

        return glayer

    def xy_table_to_point(self, x_field, y_field, crs = 'WGS84', **kwargs):
        '''
        Creates a point Layer based on X, Y-coordinates from a table.

        Parameters
        ----------
        x_field: str.
            The field in the input table that contains the x-coordinates (or longitude).

        y_field: str.
            The field in the input table that contains the y-coordinates (or latitude).

        Optional
        --------
        crs = str, int, class or None. Default 'WGS84'.
            The output coordinate system. Can be EPSG, WKT, Proj4, and other types of
            coordinate characters.

        **kwargs
            Other parameters of the translation.

        Returns
        --------
        Layer
            The result layer.
        '''
        x_field, y_field = self._get_sel_fields_([x_field, y_field])

        proj_wkt = CoordinateReferenceSystem(crs).to_str()

        spl_sql = sql.SimpleSQL(self)
        point_sql = (f'ST_GeomFromText(printf("POINT (%f %f)", '
            f'"{x_field}", "{y_field}")) AS geom')
        spl_sql._out_geomfun_res = [point_sql]

        glayer = spl_sql.execute(gtype = 'Point', layer_crs = proj_wkt,
                                 tran_opts = kwargs)

        return glayer

class TableStats:

    '''Statistics and math operations on the attribute table.'''
    def __init__(self, layer):
        '''
        Initialize a TableStats object.

        Parameters
        ----------
        layer: Layer.
            The layer whose attribute table is used.
        '''
        if isinstance(layer, Layer):
            self._layer = layer
        else:
            self._layer = Layer(layer)

    def __repr__(self):
        '''A string representation of the table.'''
        return f'<Table:{self._layer.name}>'

    def __str__(self):
        '''A string representation of the table.'''
        return f'<Table:{self._layer.name}>'

    def _get_stats_fields_(self, fields):

        '''规整要统计的字段。'''
        if fields is None:
            sel_fields = self._layer.ftypes.names
        else:
            sel_fields = self._layer._get_sel_fields_(fields)

        return sel_fields

    def _tb_math_(self, agg_fun, fields = None, agg_fun_pars = None,
                  group_by = None, **kwargs):

        '''对每个选中字段套一个数学函数。'''
        spl_sql = sql.SimpleSQL(self._layer, group_by = group_by,
                                keep_fields = group_by, keep_geom = False)

        agg_fun_pars = tools.concat_items(agg_fun_pars)
        fields = self._get_stats_fields_(fields)

        for sf in fields:
            pars = spl_sql._concat_items_([sf, agg_fun_pars])
            fun = f'{agg_fun}({pars})'
            spl_sql._fields.append(f'{fun} AS "{sf}"')

        table = spl_sql.execute(tran_opts = kwargs)

        return table

    def _tb_stats_(self, agg_fun, agg_fun_pars = None, fields = None, axis = 0,
                   group_by = None, **kwargs):

        '''对选中字段套一个统计函数。'''
        if axis == 0:
            return self._tb_math_(agg_fun, fields, agg_fun_pars, group_by, **kwargs)

        spl_sql = sql.SimpleSQL(self._layer, group_by = group_by,
                                keep_fields = group_by, keep_geom = False)
        fields = self._get_stats_fields_(fields)
        if agg_fun in sql.SQL_OPERATORS:

            fun = spl_sql._concat_items_(fields, sql.SQL_OPERATORS.get(agg_fun))
            spl_sql._fields.append(f'{fun} AS "{agg_fun}"')
        else:
            fun = spl_sql._concat_items_(fields)
            spl_sql._fields.append(f'{agg_fun}({fun}) AS "{agg_fun}"')

        table = spl_sql.execute(tran_opts = kwargs)

        return table

    def abs(self, fields = None, **kwargs):

        '''
        Compute the absolute value of the selected fields.

        Optional
        --------
        fields = str, int, list or None. Default None.
            The fields to compute. Defaults to all fields of the table.

        **kwargs
            Other parameters of the table query.

        Returns
        --------
        Layer
            The table with the computed values.
        '''
        return self._tb_math_('Abs', fields, **kwargs)

    def acos(self, fields = None, **kwargs):

        '''
        Compute the arc cosine of the selected fields.

        Optional
        --------
        fields = str, int, list or None. Default None.
            The fields to compute. Defaults to all fields of the table.

        **kwargs
            Other parameters of the table query.

        Returns
        --------
        Layer
            The table with the computed values.
        '''
        return self._tb_math_('Acos', fields, **kwargs)

    def asin(self, fields = None, **kwargs):

        '''
        Compute the arc sine of the selected fields.

        Optional
        --------
        fields = str, int, list or None. Default None.
            The fields to compute. Defaults to all fields of the table.

        **kwargs
            Other parameters of the table query.

        Returns
        --------
        Layer
            The table with the computed values.
        '''
        return self._tb_math_('Asin', fields, **kwargs)

    def atan(self, fields = None, **kwargs):

        '''
        Compute the arc tangent of the selected fields.

        Optional
        --------
        fields = str, int, list or None. Default None.
            The fields to compute. Defaults to all fields of the table.

        **kwargs
            Other parameters of the table query.

        Returns
        --------
        Layer
            The table with the computed values.
        '''
        return self._tb_math_('Atan', fields, **kwargs)

    def ceil(self, fields = None, **kwargs):

        '''
        Round the selected fields up to the nearest integer.

        Optional
        --------
        fields = str, int, list or None. Default None.
            The fields to compute. Defaults to all fields of the table.

        **kwargs
            Other parameters of the table query.

        Returns
        --------
        Layer
            The table with the computed values.
        '''
        return self._tb_math_('Ceil', fields, **kwargs)

    def cos(self, fields = None, **kwargs):

        '''
        Compute the cosine of the selected fields.

        Optional
        --------
        fields = str, int, list or None. Default None.
            The fields to compute. Defaults to all fields of the table.

        **kwargs
            Other parameters of the table query.

        Returns
        --------
        Layer
            The table with the computed values.
        '''
        return self._tb_math_('Cos', fields, **kwargs)

    def cotan(self, fields = None, **kwargs):

        '''
        Compute the cotangent of the selected fields.

        Optional
        --------
        fields = str, int, list or None. Default None.
            The fields to compute. Defaults to all fields of the table.

        **kwargs
            Other parameters of the table query.

        Returns
        --------
        Layer
            The table with the computed values.
        '''
        return self._tb_math_('Cot', fields, **kwargs)

    def count_by(self, fields = None, **kwargs):

        '''
        Count the records of each unique value combination.

        Optional
        --------
        fields = str, int, list or None. Default None.
            The fields to group by. Defaults to all fields of the table.

        **kwargs
            Other parameters of the table query.

        Returns
        --------
        Layer
            The table of results, with a 'count' field.
        '''
        fields = self._get_stats_fields_(fields)
        spl_sql = sql.SimpleSQL(self._layer, group_by = fields,
                                keep_fields = fields, keep_geom = False)

        spl_sql._fields.append('Count() AS count')
        table = spl_sql.execute(tran_opts = kwargs)

        return table

    def degrees(self, fields = None, **kwargs):

        '''
        Convert the selected fields from radians to degrees.

        Optional
        --------
        fields = str, int, list or None. Default None.
            The fields to compute. Defaults to all fields of the table.

        **kwargs
            Other parameters of the table query.

        Returns
        --------
        Layer
            The table with the computed values.
        '''
        return self._tb_math_('Degrees', fields, **kwargs)

    def exp(self, fields = None, **kwargs):

        '''
        Compute the exponential of the selected fields.

        Optional
        --------
        fields = str, int, list or None. Default None.
            The fields to compute. Defaults to all fields of the table.

        **kwargs
            Other parameters of the table query.

        Returns
        --------
        Layer
            The table with the computed values.
        '''
        return self._tb_math_('Exp', fields, **kwargs)

    def floor(self, fields = None, **kwargs):
        '''
        Round the selected fields down to the nearest integer.

        Optional
        --------
        fields = str, int, list or None. Default None.
            The fields to compute. Defaults to all fields of the table.

        **kwargs
            Other parameters of the table query.

        Returns
        --------
        Layer
            The table with the computed values.
        '''
        return self._tb_math_('Floor', fields, **kwargs)

    def log(self, b, fields = None, **kwargs):
        '''
        Compute the logarithm of the selected fields.

        Parameters
        ----------
        b: float.
            The base of the logarithm.

        Optional
        --------
        fields = str, int, list or None. Default None.
            The fields to compute. Defaults to all fields of the table.

        **kwargs
            Other parameters of the table query.

        Returns
        --------
        Layer
            The table with the computed values.
        '''
        return self._tb_math_('Log', fields, agg_fun_pars = b, **kwargs)

    def max(self, fields = None, group_by = None, **kwargs):

        '''
        Compute the maximum of the selected fields.

        Optional
        --------
        fields = str, int, list or None. Default None.
            The fields to compute. Defaults to all fields of the table.

        group_by = str, int, list or None. Default None.
            The fields to group by. By default (None), all records are treated as one
            group.

        **kwargs
            Other parameters of the table query.

        Returns
        --------
        Layer
            The table of results, one row per group.
        '''
        return self._tb_stats_('Max', None, fields, 0, group_by, **kwargs)

    def mean(self, fields = None, group_by = None, **kwargs):
        '''
        Compute the mean of the selected fields.

        Optional
        --------
        fields = str, int, list or None. Default None.
            The fields to compute. Defaults to all fields of the table.

        group_by = str, int, list or None. Default None.
            The fields to group by. By default (None), all records are treated as one
            group.

        **kwargs
            Other parameters of the table query.

        Returns
        --------
        Layer
            The table of results, one row per group.
        '''
        return self._tb_stats_('AVG', None, fields, 0, group_by, **kwargs)

    def min(self, fields = None, group_by = None, **kwargs):

        '''
        Compute the minimum of the selected fields.

        Optional
        --------
        fields = str, int, list or None. Default None.
            The fields to compute. Defaults to all fields of the table.

        group_by = str, int, list or None. Default None.
            The fields to group by. By default (None), all records are treated as one
            group.

        **kwargs
            Other parameters of the table query.

        Returns
        --------
        Layer
            The table of results, one row per group.
        '''
        return self._tb_stats_('Min', None, fields, 0, group_by, **kwargs)

    def power(self, p, fields = None, **kwargs):

        '''
        Raise the selected fields to a power.

        Parameters
        ----------
        p: float.
            The exponent.

        Optional
        --------
        fields = str, int, list or None. Default None.
            The fields to compute. Defaults to all fields of the table.

        **kwargs
            Other parameters of the table query.

        Returns
        --------
        Layer
            The table with the computed values.
        '''
        return self._tb_math_('Power', fields, agg_fun_pars = p, **kwargs)

    def radians(self, fields = None, **kwargs):

        '''
        Convert the selected fields from degrees to radians.

        Optional
        --------
        fields = str, int, list or None. Default None.
            The fields to compute. Defaults to all fields of the table.

        **kwargs
            Other parameters of the table query.

        Returns
        --------
        Layer
            The table with the computed values.
        '''
        return self._tb_math_('Radians', fields, **kwargs)

    def sign(self, fields = None, **kwargs):

        '''
        Get the sign of the selected fields.

        Optional
        --------
        fields = str, int, list or None. Default None.
            The fields to compute. Defaults to all fields of the table.

        **kwargs
            Other parameters of the table query.

        Returns
        --------
        Layer
            The table with the computed values.
        '''
        return self._tb_math_('Sign', fields, **kwargs)

    def sin(self, fields = None, **kwargs):

        '''
        Compute the sine of the selected fields.

        Optional
        --------
        fields = str, int, list or None. Default None.
            The fields to compute. Defaults to all fields of the table.

        **kwargs
            Other parameters of the table query.

        Returns
        --------
        Layer
            The table with the computed values.
        '''
        return self._tb_math_('Sin', fields, **kwargs)

    def sqrt(self, fields = None, **kwargs):

        '''
        Compute the square root of the selected fields.

        Optional
        --------
        fields = str, int, list or None. Default None.
            The fields to compute. Defaults to all fields of the table.

        **kwargs
            Other parameters of the table query.

        Returns
        --------
        Layer
            The table with the computed values.
        '''
        return self._tb_math_('Sqrt', fields, **kwargs)

    def stddev(self, fields = None, method = 'pop', group_by = None, **kwargs):

        '''
        Compute the standard deviation of the selected fields.

        Optional
        --------
        fields = str, int, list or None. Default None.
            The fields to compute. Defaults to all fields of the table.

        method = str. Default 'pop'.
            'pop' for the population standard deviation, 'samp' for the sample.

        group_by = str, int, list or None. Default None.
            The fields to group by. By default (None), all records are treated as one
            group.

        **kwargs
            Other parameters of the table query.

        Returns
        --------
        Layer
            The table of results, one row per group.
        '''
        agg_fun = 'Stddev_pop' if method == 'pop' else 'Stddev_samp'
        return self._tb_stats_(agg_fun, None, fields, 0, group_by, **kwargs)

    def sum(self, fields = None, group_by = None, **kwargs):

        '''
        Compute the sum of the selected fields.

        Optional
        --------
        fields = str, int, list or None. Default None.
            The fields to compute. Defaults to all fields of the table.

        group_by = str, int, list or None. Default None.
            The fields to group by. By default (None), all records are treated as one
            group.

        **kwargs
            Other parameters of the table query.

        Returns
        --------
        Layer
            The table of results, one row per group.
        '''
        return self._tb_stats_('Sum', None, fields, 0, group_by, **kwargs)

    def tan(self, fields = None, **kwargs):

        '''
        Compute the tangent of the selected fields.

        Optional
        --------
        fields = str, int, list or None. Default None.
            The fields to compute. Defaults to all fields of the table.

        **kwargs
            Other parameters of the table query.

        Returns
        --------
        Layer
            The table with the computed values.
        '''
        return self._tb_math_('Tan', fields, **kwargs)

    def var(self, fields = None, method = 'pop', group_by = None, **kwargs):

        '''
        Compute the variance of the selected fields.

        Optional
        --------
        fields = str, int, list or None. Default None.
            The fields to compute. Defaults to all fields of the table.

        method = str. Default 'pop'.
            'pop' for the population variance, 'samp' for the sample.

        group_by = str, int, list or None. Default None.
            The fields to group by. By default (None), all records are treated as one
            group.

        **kwargs
            Other parameters of the table query.

        Returns
        --------
        Layer
            The table of results, one row per group.
        '''
        agg_fun = 'Var_pop' if method == 'pop' else 'Var_samp'

        return self._tb_stats_(agg_fun, None, fields, 0, group_by, **kwargs)

class Layer(SpatialiteMixin):
    '''
    A vector layer of features.
    '''

    def __init__(self, data = None, name = None, gtype = None, ftypes = None,
                 crs = None, **kwargs):
        '''
        Initialize a Layer object.

        Optional
        --------
        data = Layer, Geometry, Feature, list or None. Default None.
            The source of the layer: a Layer, a Geometry or a Feature, a list of them,
            or None for an empty layer.

        name = str or None. Default None.
            The name of the layer. It can not be set when data is a Layer.

        gtype = str or None. Default None.
            The geometry type, such as 'Point', 'MultiPoint', 'Line', 'MultiLine',
            'Polygon' or 'MultiPolygon'. By default (None), the type of the data is
            used. It can not be set when data is a Layer.

        ftypes = FieldType, list, dict or None. Default None.
            The field types of the layer, as a FieldType, a list of them, or a dict of
            field name and field type. It can not be set when data is a Layer.

        crs = str, int, class or None. Default None.
            The coordinate reference system of the layer, as an EPSG code, WKT, Proj4
            and other forms. It can not be set when data is a Layer.

        **kwargs
            Other parameters passed to the geodatabase creation.

        Examples
        --------
        >>> from gma import gio, sample_data
        >>> ly = gio.open_vector(sample_data.path('counties'))
        >>> print(ly.name, len(ly), ly.gtype)
        vec_counties 6 Polygon
        '''

        def _to_layer_(data):
            '''把输入拆成所属数据库与图层。'''

            if isinstance(data, dict):
                gdb, layer = data['gdb'], data['layer']
            elif isinstance(data, Layer):
                gdb, layer = data._ffi.gdb, data._ffi
            elif isinstance(data, LayerFfi):
                gdb, layer = data.gdb, data
            else:
                gdb, layer = None, None

            return gdb, layer

        gdb, layer = _to_layer_(data)
        self._ffi = LayerFfi(layer, gdb, exact = False)

        if self._ffi._h_:
            if (name is not None or gtype is not None or ftypes or crs is not None):
                raise error.FieldError(
                    'If data is a Layer, name, gtype, ftypes and crs '
                    'can not be set!')
        else:
            from .geodatabase import GeoDatabase
            gdb = GeoDatabase(**kwargs)

            if gtype is None:
                gtype = 'MultiPolygon'
                if data is not None:
                    first = tools.keep_iterable(data)[0]
                    if isinstance(first, (Feature, Geometry)):
                        gtype = first.gtype
                    elif isinstance(first, str):
                        gtype = Geometry(first).gtype

            if crs is None:
                crs = 'WGS84'

            layer = gdb.create_layer(name, crs, gtype)

            self._ffi = layer._ffi

            ftypes = FieldTypes(ftypes)
            for ftype in ftypes:
                self.add_field(ftype)

            if data is not None:
                datas = tools.keep_iterable(data)
                self.add_feature(*datas)

        self._row_num_feature = {}
        self._giot = GIOTemporary(self)

    def __del__(self):
        '''Close the layer when the object is deleted.'''
        giot = getattr(self, '_giot', None)
        if giot is not None:
            giot.close_opened()

    def __getitem__(self, indices):
        '''Sclice[index, columns] Layer. -> Layer'''

        if isinstance(indices, int):
            while indices < 0:
                indices += len(self)
            ft = self.get_feature(indices)
            return ft
        elif isinstance(indices, str):
            sly = self.select(keep_fields = indices)
            return sly

        sel_cols, sel_rows = self.ftypes.names, []
        if isinstance(indices, (slice, list)):
            slice_row = indices
            sel_rows = self._get_slice_(slice_row, axis = 'row')
        elif isinstance(indices, tuple):
            slice_row = indices[0]
            sel_rows = self._get_slice_(slice_row, axis = 'row')
            if len(indices) > 1:
                sel_cols = self._get_slice_(indices[1], axis = 'col')

        sel_cols = self._get_sel_fields_(sel_cols)

        where = ''
        if len(sel_rows) != len(self):
            if isinstance(slice_row, slice):
                where = self._get_limit_(slice_row, sel_rows)
            if where == '':
                if len(sel_rows) < len(self) / 2:
                    sel_rows = ','.join(sel_rows)
                    where = f'''WHERE {self.fid_col} IN ({sel_rows})'''
                else:
                    first_fid = self._first_fid
                    features = len(self)
                    sel_all = np.arange(first_fid, features + first_fid).astype('<U11')
                    un_sel_rows = set(sel_all) - set(sel_rows)
                    un_sel_rows = ','.join(un_sel_rows)
                    where = (f'WHERE {self.fid_col} ' f'NOT IN ({un_sel_rows})')

        sel_col = [f'"{col}"' for col in sel_cols]
        sel_all = tools.concat_items([self.geom_col] + sel_col, ', ')

        expr = (f'''SELECT {sel_all} FROM "{self.name}" {where}''')

        glayer = self.query(expr = expr) # tran_opts = dict(copy = False))

        return glayer

    def __setitem__(self, indices, values):
        '''Update [index, columns] values'''

        fields = self.ftypes.names
        rows = np.arange(len(self))

        if isinstance(indices, int): # 按行（单行）
            while indices < 0:
                indices += len(self)
            sel_cols, sel_rows = fields, rows[[indices]]
        elif isinstance(indices, str): # 按列（单列）
            sel_cols, sel_rows = [indices], rows
        elif isinstance(indices, (slice, list)): # 按行
            sel_rows, sel_cols = rows[indices], fields
        elif isinstance(indices, tuple): # 按行列
            if len(indices) != 2:
                raise
            sel_rows = tools.keep_iterable(rows[indices[0]])
            sel_cols = tools.keep_iterable(indices[1])
        else:
            raise

        ## 1.初始化数据
        fill_values = np.atleast_2d(values)
        loc_shape = (len(sel_rows), len(sel_cols))
        if fill_values.ndim != 2:
            raise ValueError('The shape is inconsistent!')
        if fill_values.size == 1:
            v = fill_values.flatten()[0]
            fill_values = np.full(loc_shape, v)
        elif fill_values.shape == loc_shape:
            pass
        elif fill_values.shape == loc_shape[::-1]:
            fill_values = fill_values.T
        else:
            raise ValueError('The shape is inconsistent!')

        ## 2.新增列
        new_fields = set(sel_cols) - set(fields)
        if new_fields:
            # numpy 把字符串存成 <Uxx / |Sxx，pandas 里这类列是 object，按后者推断字段类型
            add_dtype = fill_values.dtype
            if add_dtype.kind in ('U', 'S'):
                add_dtype = np.dtype('O')
            for n in new_fields:
                fdtype = dtypes.get_field_dtype(add_dtype)
                self.add_field(n, fdtype.code)

        ## 3.修改并写入字段
        # 批量写：首 FID 只取一次，要素从族层直接取（跳过每行重建要素与每行落盘），
        # 末尾统一落盘。逐行 set_feature 会为每行规范化并 sync 一次，行数一多就成倍慢。
        self._row_num_feature = {}
        first_fid = self._first_fid
        col_names = list(sel_cols)
        fill_data = fill_values.tolist()

        for i, row_num in enumerate(sel_rows):
            row_num = int(row_num)
            sel_num = row_num + first_fid

            feature = None
            raw_ft = self._ffi.feature(sel_num)
            if raw_ft:
                if FeatureFfi.parse(raw_ft).fid() == sel_num:
                    feature = Feature(raw_ft)
            if feature is None:
                # FID 不连续或带删除时回退到按行号定位
                feature = self.get_feature(row_num)

            row_values = fill_data[i]
            for j, name in enumerate(col_names):
                value = row_values[j]
                # 族层的 SetField 只认 Python 原生标量，numpy 标量要先取出
                if isinstance(value, np.generic):
                    value = value.item()
                feature[name] = value

            self._ffi.set_feature(feature)

        self._flush_()

    def __iter__(self):

        '''Iterate over the features of the layer.'''
        for bft in self._iter_base_():
            yield Feature(bft)

    def __len__(self):
        '''The number of features in the layer.'''
        l = self._ffi.count()
        return l if l >=0 else 0

    def __repr__(self):
        '''A string representation of the layer.'''
        return f'<Layer:{self.name}({id(self)})>'

    def __str__(self):
        '''A string representation of the layer.'''
        return f'<Layer:{self.name}({id(self)})>'

    def _close_(self):
        '''关闭图层并写出待写改动。'''
        ...

    def _copy_empty_layer_(self, **kwargs):
        '''复制一个同字段定义的空图层。'''
        glayer = Layer(crs = self.crs, gtype = self.gtype, **kwargs)
        return glayer

    @property
    def _first_fid(self):
        '''图层第一个要素的 FID。'''
        self._reset_()
        ft = self._ffi.next_feature()
        res = FeatureFfi.parse(ft).fid()
        return res

    def _flush_(self):
        '''把图层的待写改动写盘。'''
        self._ffi.reset_reading()
        self._ffi.sync_to_disk()
        self._row_num_feature = {}

    def _get_limit_(self, slice_row, sel_rows):

        '''从关键字参数取行数上限。'''
        if not sel_rows:
            return ''
        step = slice_row.step
        if step not in [None, 1, -1]:
            return ''
        elif step == -1:
            sel_rows = sorted(sel_rows)

        st = int(sel_rows[0])
        if st is None:
            st = self._first_fid
        return f'LIMIT {len(sel_rows)} OFFSET {st - self._first_fid}'

    def _get_rows_(self, st = 0, en = -1):

        '''取给定要素的行号。'''
        if en < 0:
            en = en + len(self)
            if en < 0:
                en = len(self)

        if st < 0:
            st = st + len(self)
            if st < 0:
                st = 0

        if en == st:
            raise error.ParameterError('The start can not eq end!')

        fts = []
        for i, bft in enumerate(self._iter_base_()):
            if (st <= i < en):
                fts.append(Feature(bft))
            if i >= en:
                break

        return fts

    def _get_sel_fields_(self, fields):
        '''规整选中的字段名。'''
        sel_fields = tools.keep_iterable(fields)
        all_fields = self.ftypes.names + [self.geom_col, self.fid_col]

        error_names = [f for f in sel_fields if f not in all_fields]
        if error_names:
            raise error.FieldError(errors = error_names, all_sels = all_fields)

        return sel_fields

    def _get_slice_(self, indice, axis = 'row'):
        '''取切片对应的行与字段选择。'''
        if axis == 'row':
            first_fid = self._first_fid
            features = len(self)
            sel_all = [str(i) for i in range(first_fid, features + first_fid)]
        else:
            sel_all = self.ftypes.names

        if isinstance(indice, slice):
            sel = sel_all[indice]
        elif isinstance(indice, int):
            sel = sel_all[slice(indice, indice + 1)]
        elif isinstance(indice, str):
            sel = [indice] if indice in sel_all else []
        elif isinstance(indice, list):
            # sel_all 是字符串、调用方传的常是整数索引，统一成字符串后按 sel_all 顺序过滤
            wanted = set(str(i) for i in indice)
            sel = [item for item in sel_all if item in wanted]
        else:
            sel = []
        return sel

    def _get_sql_pragma_function_list_(self, **kwargs):
        '''取 SQLite 支持的全部函数清单 -> Layer.'''
        return self.query(
            'SELECT DISTINCT * FROM pragma_function_list ORDER BY name',
            tran_opts = kwargs)

    def _is_vsi_(self):
        '''图层是否存放在虚拟文件系统。'''
        return self.link.lower().startswith(
            ('/vsi', '/vsicurl', '/vsizip', '/vsimem', '/vsigzip', '/vsitar'))

    def _iter_base_(self):
        '''遍历图层的原始要素。'''
        self._reset_()
        while True:
            base_ft = self._ffi.next_feature()
            if not base_ft:
                break
            yield base_ft

    @property
    def _jupyter_info(self):
        '''Jupyter Notebook 用的图层信息表。'''
        gtype = self.gtype

        crs = self.crs
        crs_name = crs.name

        if gtype != 'None':
            gname = 'Geometries'
        else:
            gname = 'Rows'
            gtype = ''

        return [gtype, f"{len(self)} ({gname}) × {len(self.ftypes)} (Fields)",
                crs_name, self.geom_col, self.fid_col]



    def _norm_feature_(self, feature):
        '''把要素规整成图层定义。'''
        self_crs = self.crs
        self_ftypes = self.ftypes
        if not isinstance(feature, Feature):
            if isinstance(feature, Geometry):
                if feature.crs != self_crs:
                    feature = feature.to_crs(self_crs)
                new_ft  = Feature(feature, ftypes = self_ftypes)
            elif isinstance(feature, str):
                new_ft = Feature(feature, ftypes = self_ftypes, crs = self_crs)
            else:
                new_ft = Feature(feature, gtype = self.gtype,
                                 ftypes = self_ftypes,
                                 crs = self_crs)
        else:
            new_ft = Feature(ftypes = self_ftypes)
            new_ft.update(feature)
            new_ft.set_fid(feature.fid)

            new_crs = new_ft.crs
            if new_crs != self_crs:
                new_ft.geom.to_crs(self_crs, False)

        return new_ft

    def _norm_mlayer_(self, mlayer, copy_to_vsi = False):
        '''把输入图层规整成本工作区的图层。'''

        self_crs = self.crs
        if not isinstance(mlayer, Layer):
            mlayer = Layer(mlayer, crs = self_crs)
        elif self_crs != mlayer.crs:
            mlayer = mlayer.to_crs(self_crs)

        if copy_to_vsi:
            if not mlayer._is_vsi_():
                mlayer = mlayer.copy()

        return mlayer

    def _repr_html_(self):
        '''Jupyter Notebook 中的 HTML 样式。'''
        ######################################################################
        ft_count = len(self)

        ftypes = self.ftypes
        field_names = ftypes.names
        field_count = len(field_names)

        max_rows, max_cols = env.JupyterShowMaxShape

        sel_fid_range, _ = get_sel(ft_count, max_rows)
        sel_fields_range, l_fields = get_sel(field_count, max_cols)

        l_info = 1
        table = gdata.GMAHTMLTable(l_fields, l_info, 0, False)

        if self.gtype != 'None':
            base_infos = {# 'Name':self.name,
                          'Coordinate Reference System':self.crs.name,
                          'Driver':self.driver.name,
                          'Geom Type':self.gtype,
                          'Bounds': self.bounds}
            table.set_base_info(base_infos)
            table.add_text(f'{ft_count} Geometries × {field_count} Fields')
        else:
            table.add_text(f'{ft_count} Rows × {field_count} Fields')

        ### 数据
        def get_fields(i, sel_fields_range):
            '''Get the row values of a feature.'''
            rowi = self.get_feature(i)
            fid = rowi.fid
            all_fields = [v for _, v in rowi]
            sel_fields = get_sel_from_list(sel_fields_range, all_fields)
            return [fid] + sel_fields

        def set_items(sel_fid_range, sel_fields_range):
            '''Add the selected rows to the table.'''
            fid_range0 = sel_fid_range[0]
            for i in range(*fid_range0):
                table.add_row(get_fields(i, sel_fields_range))

            fid_range1 = sel_fid_range[1]
            if fid_range1 != (0, 0):
                table.add_row(['...'] * (l_info + l_fields))
                for i in range(*fid_range1):
                    table.add_row(get_fields(i, sel_fields_range))

        ### 表格内容
        set_items(sel_fid_range, sel_fields_range)

        #### 表头
        head_fields = [self.fid_col] + get_sel_from_list(sel_fields_range, field_names)
        table.add_head(head_fields)

        #### 数据类型
        table.add_type(get_sel_from_list(sel_fields_range, ftypes.ftypes))

        return table.to_html()

    def _reset_(self):
        '''复位图层的读取游标。'''
        self._ffi.reset_reading()

    def add_feature(self, *features):
        '''
        Add features to Layer.

        Parameters
        ----------
        *features: Feature.
            One or more vector features.
        '''
        if not self._writable:
            raise error.LayerError(
                f'Cannot add features to a read-only layer: "{self.name}" at '
                f'{self.link}. Please open the file for update, or copy it to a '
                'writable location.')

        for ft in features:
            new_ft = self._norm_feature_(ft)
            new_ft.set_fid(-1)
            self._ffi.create_feature(new_ft)

        self._flush_()

    def add_field(self, name = None, dtype = 'UNKNOWN', width = None,
                  precision = None):
        '''
        Add a field to Layer.

        Optional
        --------
        name = str or None. Default None.
            The name of the field. None for dtype name.

        dtype = str. Default 'UNKNOWN'.
            The data type of the field. See `dtypes.DefinedFieldDataTypes` for valid
            types.

        width = int or None. Default None.
            Width of the field in characters. None to keep the width the data type
            gives by default.

        precision = int or None. Default None.
            Number of decimal digits of the field. None to keep the precision the
            data type gives by default. It takes effect on numeric fields only.

        Examples
        --------
        >>> from gma import gio
        >>> ly = gio.Layer(gtype = 'Point')
        >>> ly.add_field('HIGHT', 'Real', width = 12, precision = 3)
        >>> print(ly.ftypes[0])
        "HIGHT" - Type:"Real", Width:12, Precision:3
        '''
        if not self._writable:
            raise error.LayerError(
                f'Cannot add fields to a read-only layer: "{self.name}" at '
                f'{self.link}. Please open the file for update, or copy it to a '
                'writable location.')

        ftype = FieldType(name, dtype)
        if width is not None:
            ftype.set_width(width)
        if precision is not None:
            ftype.set_precision(precision)

        self._ffi.create_field(ftype)

        if width is not None or precision is not None:
            # 建字段这一层会丢掉宽精度，只能建完再改一次
            self._ffi.alter_field(len(self.ftypes) - 1, ftype)

        self._flush_()

    @property
    def bounds(self):
        '''
        The bounds of the layer.

        Returns
        --------
        tuple
            The bounds of the layer, as (left, bottom, right, top). An empty layer
            gives (0, 0, 0, 0).

        Note
        --------
        The bounds are read from the data set holding the layer, so they are in the
        coordinate reference system of that data set.
        '''
        bou = self._ffi.extent()
        bou = (bou[0], bou[2], bou[1], bou[3])
        return bou

    def copy(self, **kwargs):
        '''
        Copy replica to default driver.

        Optional
        --------
        **kwargs
            Other parameters of the translation.

        Returns
        --------
        Layer
            The result layer.
        '''
        if 'preserve_fid' not in kwargs:
            kwargs['preserve_fid'] = None

        return vector_translate(self, **kwargs)

    @property
    def crs(self):
        '''
        The coordinate reference system of the layer.

        Returns
        --------
        CoordinateReferenceSystem
            The coordinate reference system of the layer.
        '''
        sr = self._ffi.spatial_ref()
        return CoordinateReferenceSystem(sr)

    @property
    def driver(self):
        '''
        The driver of the layer.

        Returns
        --------
        VectorDriver
            The driver that opened the layer.
        '''
        dr = self._ffi.driver()
        if dr:
            return VectorDriver(dr)
        else:
            return VectorDriver('memory')

    def drop(self, rows = None, fields = None):
        '''
        Drop specified features or fields.

        Optional
        --------
        rows = int, list or None. Default None.
            List of FIDs to be deleted.

        fields = str, list or None. Default None.
            List of field names to be deleted.
        '''

        if fields is not None:
            columns = tools.keep_iterable(fields)
            for c in columns:
                if not isinstance(c, int):
                    field_id = self._ffi.find_field(str(c))
                    if field_id == -1:
                        raise error.FieldError(f'Field `{c}` not found!')
                else:
                    field_id = c
                self._ffi.delete_field(field_id)
            self._flush_()

        if rows is not None:
            rows = tools.keep_iterable(rows)
            for r in rows:
                ft = self.get_feature(r)
                fid = ft.fid
                self._ffi.delete_feature(fid)
            self._flush_()

    @property
    def fid_col(self):
        '''
        The name of the FID field of the layer.

        Returns
        --------
        str
            The name of the FID field.
        '''
        _fid_c = self._ffi.fid_column()
        if _fid_c == '':
            _fid_c = 'RowID'
        return _fid_c

    @property
    def ftypes(self):
        '''
        The field types of the layer.

        Returns
        --------
        FieldTypes
            The field types of the layer.
        '''
        ldf = self._ffi.defn()
        return FieldTypes(ldf)

    @property
    def geom_col(self):
        '''
        The name of the geometry field of the layer.

        Returns
        --------
        str
            The name of the geometry field.
        '''
        _geom_c = self._ffi.geometry_column()
        if _geom_c == '':
            if self.gtype not in (None, 'None'):
               _geom_c = 'geometry'

        return _geom_c

    def get_feature(self, row_num = 0):
        '''
        Fetch a feature by its identifier.

        Optional
        --------
        row_num = int. Default 0.
            The feature number of the feature to read.

        Returns
        --------
        Feature
            A new feature, owned by the caller.
        '''

        self._row_num_feature = getattr(self, '_row_num_feature', {})

        if row_num in self._row_num_feature:
            return self._row_num_feature[row_num]

        sel_num = row_num + self._first_fid
        ft = self._ffi.feature(sel_num)
        if ft:
            if FeatureFfi.parse(ft).fid() == sel_num:
                res_ft = Feature(ft)
                self._row_num_feature[row_num] = res_ft
                return res_ft

        fts = self._get_rows_(row_num, row_num + 1)
        if fts:
            return fts[0]
        else:
            raise error.LayerError(f'Unable to read {row_num} feature!')

    @property
    def gtype(self):
        '''
        The geometry type of the layer.

        Returns
        --------
        GeometryType
            The geometry type, such as 'Point' or 'Polygon'.
        '''
        gcode = self._ffi.geom_type()
        return dtypes.get_gtype(gcode)

    def interpolation(self, v_field, bounds = None, resolution = None,
                      method = 'idw',
                      ipt_opts = None, **kwargs):
        '''
        Interpolate points into raster dataset.

        Parameters
        ----------
        v_field: str.
            The field to be interpolated.

        Optional
        --------
        bounds = tuple. Default None.
            The four boundaries of the interpolation result are the minimum longitude
            (left), the minimum latitude (bottom), the maximum longitude (right), and
            the maximum latitude (top). The default (None) is to extract the range from
            the input coordinate points.

        resolution = float. Default None.
            The resolution of the interpolation result. The default (None) is 1/10 of
            the minimum bounds X and Y difference.

        method = str. Default 'idw'.
            Interpolation method. Can be 'b_spline', 'idw', 'kriging',
            'natural_neighbor', 'nearest', 'rbf' and 'trend'. For more, see smc.interp.

        ipt_opts = dict or None. Default None.
            Interpolation parameters. Corresponding to the interpolation method.

        **kwargs
            Other parameters of the raster translation.

        Returns
        --------
        Dataset, dict Contains the raster dataset and other interpolation results. The
        keys are the names of the results, and the values are the corresponding raster
        datasets or other results.
        '''

        ipt_opts = {} if ipt_opts is None else ipt_opts
        # 检查输入图层
        gtype = self.gtype
        if (not gtype.is_point()) or (gtype.is_multi()): # 不是点或者是多几何体
            raise error.GeomError(
                f'Input layer({self.gtype}) must be point and cannot be '
                'multi. Please use ".centroid" method to get the center '
                'point.')

        # 检查输入字段
        v_field = self._get_sel_fields_(v_field)[0]

        # 方法检查
        ip_methods = ['b_spline', 'idw', 'kriging', 'natural_neighbor',
                      'nearest', 'rbf', 'trend', 'anusplin']
        method = method.lower()
        if method not in ip_methods:
            raise error.ParameterError(errors = method, all_sels = ip_methods)

        from ..spmis import interp

        # 提取数据
        ily = self.calculate_statistics([f'ST_X({self.geom_col}) as X',
                                         f'ST_Y({self.geom_col}) as Y',
                                         v_field])

        df = ily.to_pandas()
        points = df[['X', 'Y']].values
        values = df[v_field].values


        x_ipt_opts = {}
        x_ipt_opts.update(ipt_opts)
        x_ipt_opts['crs'] = self.crs
        x_ipt_opts['bounds'] = bounds
        x_ipt_opts['resolution'] = resolution

        res = interp.interpolate_by(points, values, method, **x_ipt_opts)

        ## 保存到栅格
        from .dataset import Dataset
        z = res.data
        x_kwargs = {}
        x_kwargs.update(kwargs)
        x_kwargs['data'] = z
        x_kwargs['crs'] = self.crs
        x_kwargs['geo_transform'] = res.geo_transform

        if 'nodata' not in x_kwargs:
            ## 只有部分插值方法（如 anusplin）返回 nodata
            x_kwargs['nodata'] = getattr(res, 'nodata', None)

        ds = Dataset(**x_kwargs)

        name = ds.name
        link = ds.link
        basename = os.path.basename(link)

        o_datas = {}
        for n, x_data in zip(res._fields, res):
            if n in ['geo_transform', 'data']:
                continue
            if isinstance(x_data, np.ndarray):
                if x_data.shape == z.shape:
                    x_kwargs['data'] = x_data
                    x_name = basename.replace(name, f'{name}_{n}')
                    x_kwargs['out_dst'] = link.replace(basename, x_name)
                    o_ds = Dataset(**x_kwargs)
                    o_datas[n] = o_ds
            else:
                o_datas[n] = x_data

        return ds, o_datas

    @property
    def link(self):
        '''
        The path of the layer.

        Returns
        --------
        str
            The path of the layer.
        '''
        path = self._ffi.path()
        return path

    @property
    def name(self):
        '''
        The name of the layer.

        Returns
        --------
        str
            The name of the layer.
        '''
        res = self._ffi.name()
        return res

    def plot(self, ax = None, **kwargs):
        '''
        Make plots of Layer.

        Optional
        --------
        ax = None or matplotlib.axes.Axes. Default None.
            A matplotlib subplot. If None, a default axes will be created.

        **kwargs
            Other plotting parameters. For more, see:
                matplotlib.collections.PolyCollection, LineCollection or
                PointCollection.

        Returns
        --------
        matplotlib.axes.Axes The axes the layer is plotted on.
        '''

        from ..carto import utils

        # 交由 init_axes 统一校验：传入非 Axes 时给 ParameterError，而不是拖到 transData
        ax = utils.init_axes(ax)

        datas = {'polygon':[[], []], 'line':[[], []], 'point': [[], []]}
        for ft in self:
            geom = ft.geom
            if geom.is_empty():
                continue
            verts_and_codes = geom.to_points(node = True)

            for ptype, (verts, codes) in verts_and_codes.items():
                datas[ptype][0].append(verts)
                datas[ptype][1].append(codes)

        verts_p, codes_p = datas['polygon']
        col = []
        if verts_p != []:
            if 'facecolor' not in kwargs:
                kwargs['facecolor'] = '#BED2FF'
            if 'edgecolor' not in kwargs:
                kwargs['edgecolor'] = '#B2B2B2'
            col = utils.PolyCollection(verts_p, codes_p, **kwargs)
            ax.add_collection(col)

        verts_l, codes_l = datas['line']
        if verts_l != []:
            if 'edgecolor' not in kwargs:
                kwargs['edgecolor'] = '#B2B2B2'
            col = utils.LineCollection(verts_l, codes_l, **kwargs)
            ax.add_collection(col)

        verts_t, _ = datas['point']
        if verts_t != []:
            if 'sizes' not in kwargs:
                kwargs['sizes'] = 10
            col = utils.PointCollection(None, verts_t, ax = ax, **kwargs)
            ax.add_collection(col)

        if col:
            ax.autoscale(tight = True)

        return ax

    def set_feature(self, feature, fid = None):
        '''
        Rewrite an existing feature.

        The feature is created when the fid does not exist.

        Parameters
        ----------
        feature: Feature.
            A vector feature.

        Optional
        --------
        fid = int or None. Default None.
            The FID added to the layer. Defaults to the feature's FID.
        '''
        new_ft = self._norm_feature_(feature)

        if fid is None:
            fid = new_ft.fid

        if fid != new_ft.fid:
            new_ft.set_fid(fid)

        if fid == -1:
            self._ffi.create_feature(new_ft)
        else:
            self._ffi.set_feature(new_ft)
        self._flush_()

    def set_spatial_filter(self, geom = None):
        '''
        Set the spatial filter of the layer.

        Optional
        --------
        geom = Geometry, Feature or None. Default None.
            The geometry used as the spatial filter. By default (None), the spatial
            filter is cleared.
        '''
        if geom is None:
            pass
        elif not isinstance(geom, (Feature, Geometry)):
            raise error.GeomError(f'{geom} is not a Geometry.')
        elif isinstance(geom, Feature):
            geom = geom.geom

        self._ffi.set_spatial_filter(geom)

    @property
    def spatial_filter(self):
        '''
        The spatial filter of the layer.

        Returns
        --------
        Geometry
            The geometry used as the spatial filter.
        '''
        sf_geom = self._ffi.spatial_filter()
        return Geometry(sf_geom)

    @property
    def tb(self):
        '''
        The table statistics of the layer.

        Returns
        --------
        TableStats
            The table statistics of the layer.
        '''
        return TableStats(self)

    @property
    def _writable(self):
        '''本图层是否可写。'''
        res = bool(self._ffi.test_capability('RandomWrite'))
        return res

    def to_file(self, out_dst, driver = 'ESRI Shapefile', layer_name = None,
                mode = None,
                **kwargs):
        '''
        Save Layer as a vector file.

        Parameters
        ----------
        out_dst: str.
            The output vector file path.

        Optional
        --------
        driver = str. Default 'ESRI Shapefile'.
            Output file driver. For other drivers, see the driver classes.

        layer_name = str or None. Default None.
            Output layer name. Default(None) is the self name.

        mode = str or None. Default None.
            Access mode. Default(None) is 'creation', other supported modes are
            'update', 'append', 'upsert' and 'overwrite'.

        **kwargs
            Other parameters of the translation.
        '''

        ## 新图层名
        kwargs['dst_layer'] = layer_name
        ## 保存模式
        kwargs['access_mode'] = mode
        vector_translate(self, out_dst, driver,
                         optional = {'return_result': False}, **kwargs)

    def to_dataset(self, resolution = 1, field = None, bounds = None,
                   nodata = None, **kwargs):
        '''
        Translate this layer into a dataset.

        Optional
        --------
        resolution = float. Default 1.
            Resolution of the dataset.

        field = str or None. Default None.
            The field to be translated. By default (None), the dataset will be generated
            with 0 and 1.

        bounds = tuple. Default None.
            The four boundaries of the result are the minimum longitude (left), the
            minimum latitude (bottom), the maximum longitude (right), and the maximum
            latitude (top). The default (None) is the bounds of the input Layer.

        nodata = float or None. Default None.
            The output dataset nodata value. By default (None), the nodata value is
            automatically calculated.

        **kwargs
            Other parameters passed to the raster creation.

        Returns
        --------
        Dataset
            The dataset converted from the layer.
        '''
        from .dataset import Dataset
        from ._ffi import (rasterize)
        from .base import (get_xy_resolution)

        res_x, res_y = get_xy_resolution(resolution)

        # 1 计算 X, Y 分辨率，并配置仿射变换
        if bounds is None:
            x_min, y_min, x_max, y_max = self.bounds
        else:
            x_min, y_min, x_max, y_max = bounds

        hrx = res_x * 0.5
        hry = res_y * 0.5

        x_min, y_min, x_max, y_max = (
            x_min - hrx, y_min + hry, x_max - hrx, y_max + hry)

        if res_x > (x_max - x_min) or res_y > (y_max - y_min):
            raise error.ParameterError(r'Result is empty!')

        geo_transform = (x_min, res_x, 0, y_max, 0, -res_y)

        x_lon = int(np.ceil((x_max - x_min) / res_x))
        y_lat = int(np.ceil((y_max - y_min) / res_y))

        # 2 构建转换参数
        options = dict(callback = env.GeoCallBack)
        if field is None:
            options['burn_values'] = [1]
            dtype = dtypes.get_raster_dtype('Byte')
        else:
            ftype = self.ftypes._get_(field)
            if ftype is None:
                raise error.FieldError(errors = field, all_sels = self.ftypes.names)

            f_dtype = dtypes.get_field_dtype(ftype.ftype)
            dtype = f_dtype.to_ra_dtype()
            options['options'] = [f'ATTRIBUTE={ftype.name}']

        nodata = dtype.default if nodata is None else nodata

        # 2.3 创建栅格数据集
        gdataset = Dataset(shape = (1, y_lat, x_lon), dtype = dtype,
                           crs = self.crs, geo_transform = geo_transform,
                           nodata = nodata, **kwargs)

        rasterize(gdataset._ffi._h_, [1], self._ffi._h_, **options)

        return gdataset

    def to_bytearray(self, keep_geom = False, keep_fields = True):
        '''
        Read vector attribute table to a bytearray.

        Optional
        --------
        keep_geom = bool. Default False.
            Whether to export the geometry in WKT format.

        keep_fields = bool or list. Default True.
            Whether to retain attribute table fields. If list, it specifies the field
            names to be retained.

        Returns
        --------
        bytearray
            The layer in bytes.
        '''
        if keep_fields is True:
            fields = self.ftypes.names
        elif keep_fields is not False:
            fields = self._get_sel_fields_(keep_fields)
        else:
            fields = []

        if not keep_geom and not keep_fields:
            return bytearray(b'')

        co = {}
        if keep_geom:
            co['GEOMETRY'] = 'AS_WKT'
            if self.gtype != 'None':
                co['GEOMETRY_NAME'] = self.geom_col

        # 本底数据直接读取
        dr_name = self.driver.name.lower()
        # 虚拟文件系统中的数据
        if (dr_name == 'csv' and keep_fields is True
            and keep_geom is False): # csv 文件
            vir_csv_path = self.link
        else: # 转换为 csv 数据
            vir_csv_path = mem_temp_path('csv')
            ve_driver = VectorDriver('CSV')
            ve_driver.set_creation_options(**co)
            self.to_file(vir_csv_path, driver = ve_driver, select_fields = fields)

        from .base import (vsi_read, unlink)
        atio = vsi_read(vir_csv_path)

        if dr_name != 'csv':
            unlink(vir_csv_path)

        return atio

    def to_pandas(self, keep_geom = False, keep_fields = True, **kwargs):
        '''
        Read vector attribute table to a pandas DataFrame.

        Optional
        --------
        keep_geom = bool. Default False.
            Whether to export the geometry in WKT format.

        keep_fields = bool or list. Default True.
            Whether to retain attribute table fields. If list, it specifies the field
            names to be retained.

        **kwargs
            Other parameters passed to pd.read_csv.

        Returns
        --------
        DataFrame
            The layer as a pandas DataFrame.
        '''

        def_kwargs = dict(engine = 'c', low_memory = False, keep_default_na = False)
        def_kwargs.update(kwargs)

        atio = self.to_bytearray(keep_geom, keep_fields)
        if atio:
            res_df = pd.read_csv(io.BytesIO(atio), **def_kwargs)
        else:
            res_df = pd.DataFrame()

        return res_df
