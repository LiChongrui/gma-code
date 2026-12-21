# -*- coding: utf-8 -*-

'''几何对象：点线面与集合的构造、投影与序列化。'''

from . import (np, gdata, error, dtypes, tools)
from ._ffi import (GeometryFfi, ogr_error_info, OVERLAY_TYPES, PREDICATE_TYPES)
from .base import (create_bou)
from .crs import CoordinateReferenceSystem, CoordinateTransformation

def to_mpl_verts_and_codes(points):

    '''Convert points of each type to matplotlib vertices and codes.'''
    res = {}
    for gtype, points in points.items():
        if not points:
            continue
        ps_len = np.array([len(ps) for ps in points])
        geom_p_len = np.cumsum(ps_len)
        ps_len_sum = ps_len.sum()

        if 'Polygon' == gtype:
            ptype = 'polygon'
            codes = np.full(ps_len_sum, 2)
            codes[geom_p_len - 1] = 79
            codes[geom_p_len - ps_len] = 1
        elif 'LineString' == gtype:
            ptype = 'line'
            codes = np.full(ps_len_sum, 2)
            codes[geom_p_len - ps_len] = 1
        else:
            ptype = 'point'
            codes = np.full(ps_len_sum, 1)

        points = np.concatenate(points)
        res[ptype] = [points, codes]

    return res

def base_geom_to_points(geom_base, ndim = 2):
    '''Get all points of a basic geometry.'''
    pts = geom_base._ffi.points(ndim)
    return pts


class Geometry:
    '''Geometry of vector data: a point, a line, a polygon or a collection.'''

    def __init__(self, data = None, gtype = None, crs = None):
        '''
        Create a Geometry object.

        Optional
        --------
        data = str, bytes, list, tuple, np.ndarray or None. Default None.
            Input of the geometry: - None: an empty geometry of type gtype. - str: WKT,
            GeoJSON or GML text. - bytes: well-known binary. - list, tuple or
            np.ndarray: coordinates of the geometry.

        gtype = str or int. Default None.
            Geometry type, e.g. 'Point', 'LineString' or 'Polygon'. Required when data
            holds coordinates.

        crs = str, int or None. Default None.
            Coordinate system of the geometry. None for no coordinate system.

        Examples
        --------
        >>> from gma import gio, sample_data
        >>> ly = gio.open_vector(sample_data.path('counties'))
        >>> gm = ly[0].geom
        >>> print(gm, gm.gtype, [round(v) for v in gm.bounds])
        <Geometry: Polygon> Polygon [584180, 4372740, 585380,
        4374540]
        '''

        this = GeometryFfi(data)
        if this._h_:
            if crs or gtype:
                raise error.FieldError(
                    'Cannot set crs or gtype, since data is a Geometry!')
            self._ffi = this
            return

        if isinstance(data, str):
            if gtype is not None:
                raise error.FieldError('Cannot set gtype, since data is a str!')
        else:
            if gtype is None:
                gtype = 3

        self._ffi = GeometryFfi.build(data, gtype)

        if crs:
            self.set_crs(crs)

    def __getitem__(self, indices):
        '''Get one sub-geometry by its index.'''

        indices = tools.keep_iterable(indices)
        if len(indices) == 1:
            i = indices[0]
            if i < len(self):
                geom = self._wrap_geom_(self._ffi.geometry_ref(indices[0]))
                return geom
            raise error.GeomError(f'Index {i} is out of range, max is {len(self) - 1}.')
        else:
            raise error.GeomError('Only one index can be used at a time.')

    def __iter__(self):
        '''Iterate over the sub-geometries.'''
        geom_count = len(self)
        if geom_count >= 1:
            for i in range(geom_count):
                yield self[i]
        else:
            yield self

    def __len__(self):
        '''Number of sub-geometries.'''
        return self._ffi.geometry_count()

    def __repr__(self):
        '''Readable text of this geometry.'''
        return self.__str__()

    def __setitem__(self, indices, values):
        '''Set one point of this geometry.'''

        def _set_point_(geom, i, point):
            '''设置几何的一个点。'''
            if len(geom) > 1:
                raise error.GeomError(
                    'Cannot set a point of a geometry with sub-geometries!')

            geom._ffi.set_point(geom.dim, i, *point)

        values = tools.keep_iterable(values)
        _set_point_(self, indices, values)

    def __str__(self):
        '''Readable text of this geometry.'''
        return f'<Geometry: {self.gtype}>'


    def _wrap_geom_(self, res):
        '''把原始结果包成本几何的 crs 的几何。'''
        if isinstance(res, int):
            er = ogr_error_info.get(res, None)
            if er:
                raise error.GeomError(er)

        geom = Geometry(res)
        if geom.crs.type == '' and self.crs.type != '':
            geom.set_crs(self.crs)

        return geom

    def _iter_sub_geom_(self, geom, fun):

        '''遍历几何并对每个基本几何调用 fun。'''
        if geom.is_empty():
            return

        gt_name = geom.gtype.name

        if ('Collection' in gt_name or 'Surface' in gt_name
            or 'Curve' in gt_name or 'Multi' in gt_name):
            for igeom in geom:
                self._iter_sub_geom_(igeom, fun)
        else:

            if gt_name in ['Polygon', '3DPolygon', 'MeasuredPolygon',
                           '3DMeasuredPolygon']:
                fun(geom, 'Polygon')
            elif gt_name in ['LineString', 'MeasuredLineString',
                             '3DLineString', '3DMeasuredLineString']:
                fun(geom, 'LineString')
            elif gt_name in ['Point', 'MeasuredPoint', '3DPoint', '3DMeasuredPoint']:
                fun(geom, 'Point')
            else:
                raise error.GeomError(f'Unsupported geometry type: {gt_name}!')

    def _norm_geom_(self, other):
        '''把 other 包成几何并投影到本几何的 crs。'''
        other = Geometry(other)

        self_crs = self.crs
        if self_crs.type != '' and other.crs != self_crs:
            other = other.to_crs(self_crs)

        return other

    def _overlay_(self, other, how = 'intersection'):

        '''与另一几何做叠加。'''
        other = self._norm_geom_(other)

        how = str(how).lower()
        if how not in OVERLAY_TYPES:
            raise error.ParameterError(errors = how, all_sels = OVERLAY_TYPES)

        res = self._wrap_geom_(self._ffi.overlay(how, other))
        if res.crs != self.crs:
            res.set_crs(self.crs)

        return res

    def _relationships_(self, other, how = 'intersects'):

        '''判断两个几何的空间关系。'''
        other = self._norm_geom_(other)

        how = str(how).lower()
        if how not in PREDICATE_TYPES:
            raise error.ParameterError(errors = how, all_sels = PREDICATE_TYPES)

        res = self._ffi.relate(how, other)

        return bool(res)

    def _repr_html_(self):

        '''主要信息的 HTML 表与预览图。'''
        tb = gdata.GMAHTMLTable(0, 0, 0, False)

        base_infos = {'Geom Type': self.gtype, 'Sub Geoms': len(self),
                      'Coordinate Reference System': self.crs.name,
                      'Bounds': self.bounds}
        tb.set_base_info(base_infos)

        if self.is_empty():
            tb._base += f'<p class="base_info">&ensp;&ensp;{self.to_str()}</p>'
        else:
            ########################################################
            from ..carto import to_bytes_io
            ax = self.plot()
            encoded = to_bytes_io(ax)
            fig_data = f"data:image/png;base64,{encoded}"

            ########################################################
            img = (f'<img src="{fig_data}" class="img" ' 'width="auto" height="200px">')
            tb.add_container(img)

        return tb.to_html()

    def add_geometry(self, other):
        '''
        Add a geometry to this geometry.

        Parameters
        ----------
        other: Geometry.
            The other geometry to add.
        '''
        other = self._norm_geom_(other)

        return self._ffi.add_geometry(other)

    def add_point(self, point):
        '''
        Add a point to this geometry.

        Parameters
        ----------
        point: list or tuple.
            Coordinates of the point, with 2, 3 or 4 values according to the dimension
            of the geometry.
        '''
        self._ffi.add_point(self.dim, *point)

    def buffer(self, distance, quadsecs = 30):
        '''
        Compute the buffer of this geometry.

        Parameters
        ----------
        distance: float.
            Buffer distance, in the unit of the geometry coordinates.

        Optional
        --------
        quadsecs = int. Default 30.
            Number of segments used to approximate a quarter circle.

        Returns
        --------
        Geometry:
            The buffer polygon.
        '''
        return self._wrap_geom_(self._ffi.buffer(distance, quadsecs))

    @property
    def bounds(self):
        '''
        Bounding box of this geometry.

        Returns
        --------
        tuple of float:
            minx, miny, maxx, maxy
        '''
        if self.dim in ('XY', 'XYM'):
            bou = self._ffi.envelope()
        else:
            bou = self._ffi.envelope_3d()

        return bou[0], bou[2], bou[1], bou[3]

    @property
    def boundary(self):
        '''
        Compute the boundary of this geometry.

        Returns
        --------
        Geometry:
            The boundary.
        '''
        return self._wrap_geom_(self._ffi.boundary())

    def centroid(self):
        '''
        Compute the centroid of this geometry.

        Returns
        --------
        Geometry:
            The centroid.
        '''
        return self._wrap_geom_(self._ffi.centroid())

    def copy(self):
        '''
        Make a copy of this object.

        Returns
        --------
        Geometry:
            The copy of the geometry with the same spatial reference system as the
            original.
        '''
        return self._wrap_geom_(self._ffi.clone())

    def close_rings(self):
        '''Force the rings of the polygon to be closed.'''
        self._ffi.close_rings()

    def concave_hull(self, ratio = 0.0, allow_holes = True):
        '''
        Compute the concave hull of this geometry.

        Optional
        --------
        ratio = float. Default 0.0.
            Ratio between the area of the hull and the area of its convex hull.

        allow_holes = bool. Default True.
            Whether the hull may contain holes.

        Returns
        --------
        Geometry:
            The concave hull.
        '''
        return self._wrap_geom_(self._ffi.concave_hull(ratio, allow_holes))

    def contains(self, other):
        '''
        Test for containment.

        Parameters
        ----------
        other: Geometry.
            the other geometry to compare.

        Returns
        --------
        bool:
            True if this contains the other geometry, otherwise False.
        '''
        return self._relationships_(other, how = 'contains')

    def convex_hull(self):
        '''
        Compute the convex hull of this geometry.

        Returns
        --------
        Geometry:
            The convex hull.
        '''
        return self._wrap_geom_(self._ffi.convex_hull())

    def crosses(self, other):
        '''
        Test for crossing.

        Parameters
        ----------
        other: Geometry.
            the other geometry to compare.

        Returns
        --------
        bool:
            True if they are crossing, otherwise False.
        '''
        return self._relationships_(other, how = 'crosses')

    @property
    def crs(self):
        '''Coordinate system of this geometry.'''
        crs = self._ffi.srs()
        return CoordinateReferenceSystem(crs)

    def delaunay_triangulation(self, tolerance = 0.0, only_edges = True):
        '''
        Return a Delaunay triangulation of the vertices.

        Optional
        --------
        tolerance = float. Default 0.
            Snapping tolerance used for robustness.

        only_edges = bool. Default True.
            True for a multi line string of edges, False for a collection of triangles.

        Returns
        --------
        Geometry:
            The triangulation.
        '''
        return self._wrap_geom_(
            self._ffi.delaunay_triangulation(tolerance, only_edges))

    def difference(self, other):
        '''
        Perform spatial difference between two Geometries.

        Parameters
        ----------
        other: Geometry.
            The other geometry to overlay.

        Returns
        --------
        Geometry:
            A new geometry.
        '''
        return self._overlay_(other, how = 'difference')

    @property
    def dim(self):
        '''Coordinate dimension: 'XY', 'XYZ', 'XYM' or 'XYZM'.'''
        gt_name = self.gtype.name
        g_dim = 'XY'
        if '3D' in gt_name:
            g_dim += 'Z'
        if 'Measured' in gt_name:
            g_dim += 'M'
        return g_dim

    def disjoint(self, other):
        '''
        Test for disjointness.

        Parameters
        ----------
        other: Geometry.
            The other geometry to compare.

        Returns
        --------
        bool:
            True if they are disjoint, otherwise False.
        '''
        return self._relationships_(other, how = 'disjoint')

    def distance(self, other):
        '''
        Compute the distance between two geometries.

        Parameters
        ----------
        other: Geometry.
            The other geometry to measure against.

        Returns
        --------
        float:
            Distance between the two geometries.
        '''
        other = self._norm_geom_(other)

        is_3d = self.dim not in ('XY', 'XYM')
        return self._ffi.distance(other, is_3d)

    def empty(self):
        '''Remove all points from this geometry.'''
        self._ffi.empty()

    def equals(self, other):
        '''
        Returns True if two geometries are equivalent.

        Parameters
        ----------
        other: Geometry.
            The other geometry to test against.

        Returns
        --------
        bool:
            True if equivalent or False otherwise.
        '''
        return self._relationships_(other, how = 'equals')

    def extent(self):
        '''
        Bounding rectangle of this geometry.

        Returns
        --------
        Geometry:
            The bounding rectangle as a polygon.
        '''

        bounds = self.bounds
        bous = create_bou(*bounds)

        new_geom = Geometry(bous, crs = self.crs)

        return new_geom

    def flatten(self):
        '''Convert the geometry to strictly 2D.'''
        self._ffi.flatten_to_2d()

    def calculate_area(self, geodesic = False):
        '''
        Compute the area of this geometry.

        Optional
        --------
        geodesic = bool. Default False.
            Whether to measure on the ellipsoid of the coordinate system.

        Returns
        --------
        float:
            The area, negative for unsupported geometry types.
        '''
        if geodesic:
            area = self._ffi.geodesic_area()
        else:
            area = self._ffi.area()

        return area

    def get_area(self, geodesic = False):
        '''Deprecated alias of `calculate_area`.'''
        area = self.calculate_area(geodesic)
        return area

    def calculate_length(self, geodesic = False):
        '''
        Compute the length of this geometry.

        Optional
        --------
        geodesic = bool. Default False.
            Whether to measure on the ellipsoid of the coordinate system.

        Returns
        --------
        float:
            The length, negative for unsupported geometry types.
        '''
        if geodesic:
            length = self._ffi.geodesic_length()
        else:
            length = self._ffi.length()

        return length

    def get_length(self, geodesic = False):
        '''Deprecated alias of `calculate_length`.'''
        length = self.calculate_length(geodesic)
        return length

    @property
    def gtype(self):
        '''Geometry type of this geometry.'''
        stype = self._ffi.type_code()
        return dtypes.get_gtype(stype)

    def intersection(self, other):
        '''
        Perform spatial intersection between two Geometries.

        Parameters
        ----------
        other: Geometry.
            The other geometry to overlay.

        Returns
        --------
        Geometry:
            A new geometry.
        '''
        return self._overlay_(other, how = 'intersection')

    def intersects(self, other):
        '''
        Determines whether two geometries intersect.

        Parameters
        ----------
        other: Geometry.
            The other geometry to test against.

        Returns
        --------
        bool:
            True if the geometries intersect, otherwise False.
        '''

        return self._relationships_(other, how = 'intersects')

    def is_empty(self):
        '''
        Test if the geometry is empty.

        Returns
        --------
        bool:
            True if the geometry has no point, otherwise False.
        '''
        return bool(self._ffi.is_empty())

    def is_measured(self):
        '''
        Test if the geometry is measured.

        Returns
        --------
        bool:
            True if the geometry has M values, otherwise False.
        '''
        return bool(self._ffi.is_measured())

    def is_ring(self):
        '''
        Test if the geometry is a ring.

        Returns
        --------
        bool:
            True if the geometry is a closed ring, otherwise False.
        '''
        return bool(self._ffi.is_ring())

    def is_simple(self):
        '''
        Test if the geometry is simple.

        Returns
        --------
        bool:
            True if the geometry is simple, otherwise False.
        '''
        return bool(self._ffi.is_simple())

    def is_valid(self):
        '''
        Test if the geometry is valid.

        Returns
        --------
        bool:
            True if the geometry is valid, otherwise False.
        '''
        return bool(self._ffi.is_valid())

    def make_valid(self, options = None):
        '''
        Make an invalid geometry valid without losing vertices.

        Optional
        --------
        options = list of str. Default [].
            Options of the operation, e.g. ['METHOD=STRUCTURE'].

        Returns
        --------
        Geometry:
            A new valid geometry.
        '''
        options = [] if options is None else options
        return self._wrap_geom_(self._ffi.make_valid(options))

    def normalize(self):
        '''
        Put the geometry into canonical form.

        Returns
        --------
        Geometry:
            A new normalized geometry.
        '''
        return self._wrap_geom_(self._ffi.normalize())

    def overlaps(self, other):
        '''
        Test for overlap.

        Parameters
        ----------
        other: Geometry.
            the other geometry to compare.

        Returns
        --------
        bool:
            True if they are overlapping, otherwise False.
        '''

        return self._relationships_(other, how = 'overlaps')

    def plot(self, ax = None, **kwargs):
        '''
        Plot this geometry.

        Optional
        --------
        ax = matplotlib.axes.Axes or None. Default None.
            Axes to draw on. None for a new one.

        **kwargs
            Other plotting parameters, passed to matplotlib.collections.

        Returns
        --------
        matplotlib.axes.Axes The axes with the geometry drawn on it.
        '''

        from ..carto import utils

        # 交由 init_axes 统一校验：传入非 Axes 时给 ParameterError，而不是拖到 transData
        ax = utils.init_axes(ax)

        verts_and_codes = self.to_points(node = True)

        pl_kwargs = kwargs.copy()

        if 'facecolors' not in pl_kwargs:
            pl_kwargs['facecolors'] = '#BED2FF'
        if 'edgecolors' not in kwargs:
            pl_kwargs['edgecolors'] = '#B2B2B2'

        ln_kwargs = kwargs.copy()
        if 'edgecolors' not in ln_kwargs:
            ln_kwargs['edgecolors'] = '#B2B2B2'

        pt_kwargs = kwargs.copy()
        if 'sizes' not in pt_kwargs:
            pt_kwargs['sizes'] = 10

        for ptype, (verts, codes) in verts_and_codes.items():

            if ptype == 'polygon':
                pl_col = utils.PolyCollection([verts], [codes], **pl_kwargs)
                ax.add_collection(pl_col)
            elif ptype == 'line':
                ln_col = utils.LineCollection([verts], [codes], **ln_kwargs)
                ax.add_collection(ln_col)
            else:
                pt_col = utils.PointCollection(None, [verts], ax = ax, **pt_kwargs)
                ax.add_collection(pt_col)

        ax.autoscale(tight = True)

        return ax

    def point_on_surface(self):
        '''
        Compute a point that is guaranteed to lie inside this geometry.

        Returns
        --------
        Geometry:
            The point on the surface.
        '''
        return self._wrap_geom_(self._ffi.point_on_surface())

    def remove_geometry(self, i):
        '''
        Remove one sub-geometry.

        Parameters
        ----------
        i: int.
            Id of the sub-geometry.
        '''
        self._ffi.remove_geometry(i)

    def remove_lower_dimension_sub_geoms(self):
        '''Remove sub-geometries of lower dimension.'''
        self._ffi.remove_lower_dimension_sub_geoms()

    def segmentize(self, max_length):
        '''
        Cut segments so that none is longer than max_length.

        Parameters
        ----------
        max_length: float.
            The maximum length of a segment after segmentization.
        '''
        self._ffi.segmentize(max_length)

    def set_crs(self, crs):
        '''
        Set the coordinate system of this geometry.

        Parameters
        ----------
        crs: str, int or CoordinateReferenceSystem.
            The coordinate system to assign.
        '''
        crs = CoordinateReferenceSystem(crs)
        if crs != self.crs:
            self._ffi.assign_crs(crs)

    def set_dim(self, dim = 'XY'):
        '''
        Set the space dimension of the geometry.

        Optional
        --------
        dim = str. Default 'XY'.
            Space dimension: 'XY', 'XYZ', 'XYM' or 'XYZM'.
        '''

        dim = dim.lower()

        zdim = True if 'z' in dim else False
        measured = True if 'm' in dim else False

        self._ffi.set_dim(zdim, measured)

    def simplify(self, tolerance, preserve_topology = False):
        '''
        Compute a simplified geometry.

        Parameters
        ----------
        tolerance: float.
            The distance tolerance of the simplification.

        Optional
        --------
        preserve_topology = bool. Default False.
            Simplify the geometry while preserving topology.

        Returns
        --------
        Geometry:
            The simplified geometry.
        '''
        return self._wrap_geom_(self._ffi.simplify(tolerance, preserve_topology))

    def swap(self):
        '''Swap x and y coordinates.'''
        self._ffi.swap_xy()

    def sym_difference(self, other):
        '''
        Perform spatial symmetric difference between two Geometries.

        Parameters
        ----------
        other: Geometry.
            The other geometry to overlay.

        Returns
        --------
        Geometry:
            A new geometry.
        '''
        return self._overlay_(other, how = 'sym_difference')

    def to_bytearray(self, stype = 'wkb'):
        '''
        Convert the geometry into well-known binary.

        Optional
        --------
        stype = str. Default 'wkb'.
            Binary form: 'wkb' or 'iso_wkb'.

        Returns
        --------
        bytes
            The binary form of the geometry.
        '''
        stype = str(stype).lower()
        if stype == 'iso_wkb':
            return self._ffi.to_iso_wkb()
        elif stype == 'wkb':
            return self._ffi.to_wkb()
        else:
            types = ['iso_wkb', 'wkb']
            raise error.ParameterError(errors = stype, all_sels = types)

    def to_crs(self, crs, copy = True):
        '''
        Reproject this geometry to another coordinate system.

        Parameters
        ----------
        crs: str, int or CoordinateReferenceSystem.
            The target coordinate system.

        Optional
        --------
        copy = bool. Default True.
            Whether to return a copy, otherwise change this geometry in place.

        Returns
        --------
        Geometry or None:
            The reprojected geometry when copy is True.
        '''

        t_crs = CoordinateReferenceSystem(crs)

        geom = self.copy() if copy else self
        in_crs = geom.crs
        if in_crs.type == '':
            raise error.GeomError(
                'Cannot reproject a geometry without coordinate system, '
                'set one with set_crs first.')

        elif in_crs != t_crs:
            transform = CoordinateTransformation(in_crs, t_crs)
            geom._ffi.transform(transform)

        if copy:
            return geom

    def to_geom_base(self):
        '''
        Split complex geometry into basic geometries.

        Returns
        --------
        dict of list of Geometry:
            A dictionary of basic geometries grouped by type: 'Polygon', 'LineString',
            and 'Point'.
        '''
        geoms = {'Polygon':[], 'LineString':[], 'Point':[]}

        def _add_geom_(geom, gtype):
            '''收进一个基本几何。'''
            geoms[gtype].append(geom)

        self._iter_sub_geom_(self, _add_geom_)

        return {gtype:geoms for gtype, geoms in geoms.items() if geoms}

    def to_points(self, ndim = 2, node = False):
        '''
        Get all points of this geometry.

        Optional
        --------
        ndim = int. Default 2.
            Number of dimensions of each point: 2, 3 or 4.

        node = bool. Default False.
            True for matplotlib vertices and codes, False for plain points.

        Returns
        --------
        list or dict:
            The points, or the vertices and codes of each geometry type.
        '''
        def _get_points_(geom, gtype):
            '''取一个基本几何的点。'''
            c_geom = len(geom)
            if c_geom == 0:
                pts = geom._ffi.points(ndim)
                points[gtype].append(pts)
            else:
                for i in range(c_geom):
                    sub_geom = geom[i]
                    _get_points_(sub_geom, gtype)

        points = {'Polygon':[], 'LineString':[], 'Point':[]}

        self._iter_sub_geom_(self, _get_points_)

        if node:
            return to_mpl_verts_and_codes(points)
        else:
            return sum(points.values(), [])

    def to_precision(self, precision):
        '''
        Set the precision of the geometry coordinates.

        Parameters
        ----------
        precision: float.
            Coordinate precision, e.g. 0.001.

        Returns
        --------
        Geometry:
            A new geometry with the given precision.
        '''
        geom = self._wrap_geom_(self._ffi.set_precision(precision))
        return geom

    def to_str(self, stype = 'wkt'):
        '''
        Convert the geometry into text.

        Optional
        --------
        stype = str. Default 'wkt'.
            Text form: 'wkt', 'iso_wkt', 'json', 'kml' or 'gml'.

        Returns
        --------
        str
            The text form of the geometry.
        '''
        stype = str(stype).lower()
        if stype == 'iso_wkt':
            return self._ffi.to_iso_wkt()
        elif stype == 'json':
            return self._ffi.to_json()
        elif stype == 'kml':
            return self._ffi.to_kml()
        elif stype == 'wkt':
            return self._ffi.to_wkt()
        elif stype == 'gml':
            return self._ffi.to_gml()
        else:
            stypes = ['iso_wkt', 'json', 'kml', 'gml', 'wkt']
            raise error.ParameterError(errors = stype, all_sels = stypes)

    def touches(self, other):
        '''
        Test for touching.

        Parameters
        ----------
        other: Geometry.
            the other geometry to compare.

        Returns
        --------
        bool:
            True if they are touching, otherwise False.
        '''
        return self._relationships_(other, how = 'touches')

    def unary_union(self):
        '''
        Union all sub-geometries into one geometry.

        Returns
        --------
        Geometry
            The union.
        '''
        return self._wrap_geom_(self._ffi.unary_union())

    def union(self, other):
        '''
        Perform spatial union between two Geometries.

        Parameters
        ----------
        other: Geometry.
            The other geometry to overlay.

        Returns
        --------
        Geometry:
            A new geometry.
        '''
        return self._overlay_(other, how = 'union')

    def within(self, other):
        '''
        Test for containment.

        Parameters
        ----------
        other: Geometry.
            the other geometry to compare.

        Returns
        --------
        bool:
            True if this is within other, otherwise False.
        '''
        return self._relationships_(other, how = 'within')

    def wkb_size(self):
        '''
        Size of the well-known binary form of this geometry.

        Returns
        --------
        int
            Number of bytes.
        '''
        return self._ffi.wkb_size()
