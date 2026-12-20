# -*- coding: utf-8 -*-
from .base import (np, gdata, error, dtypes, tools, ggdal, re, is_iterable,
                   create_bou, call_gdal_fun, geom_error_info)
from .crs import CoordinateReferenceSystem, CoordinateTransformation

geometry_type_to_name = ggdal.GeometryTypeToName

class GeometryShadow:

    def __init__(self, data, gtype = 'Polygon'):
        self._gtype = dtypes.get_gtype(gtype)
        self._data = data
        self.geom_shadow = self._create_geom_shadow_()

    def _try_build_(self, item, *stypes):

        for stype in stypes:
            try:
                geom_shadow = eval(f'ggdal.CreateGeometryFrom{stype}')(item)
                if geom_shadow is not None:
                    return geom_shadow
            except:
                pass

    def _create_geom_shadow_from_bytes_(self):
        geom_bytes = self._data
        geom_shadow = self._try_build_(geom_bytes, 'Wkb')

        if geom_shadow is None:
            raise error.GeomError('Cannot create the geometry from the bytes!')

        return geom_shadow
        
    def _create_geom_shadow_from_str_(self):
        '''从 str 创建'''
        geom_str = self._data
        pat_json = re.compile(r'^\s*{')
        pat_gml = re.compile(r'^\s*<')

        if bool(pat_json.match(geom_str)):
            geom_shadow = self._try_build_(geom_str, 'Json', 'EsriJson')  
        elif bool(pat_gml.match(geom_str)):
            geom_shadow = self._try_build_(geom_str, 'GML')
        else:
            geom_shadow = self._try_build_(geom_str, 'Wkt')

        if geom_shadow is None:
            raise error.GeomError('Cannot create the geometry from the string!')

        return geom_shadow

    def _check_str_startswith_(self, p_str, char = '['):

        match = re.match(fr'^(\{char}*)', p_str)
        return len(match.group(1)) if match else 0

    def _create_geom_shadow_from_points_(self):

        if isinstance(self._data, np.ndarray):
            points = self._data.tolist()
        elif isinstance(self._data, tuple):
            points = list(self._data)
        else:
            points = self._data

        table = str.maketrans({'(': '[',')': ']','{': '[','}': ']'})
        points_str = str(points).translate(table)

        ### 检查嵌套层级
        # g_level = self._gtype.level
        # if g_level != -1:
        #     p_level = self._check_str_startswith_(points_str, '[')
        #     if g_level > p_level: # 数据缺少层级，添加层级。其他情况不需要管
        #         l = g_level - p_level
        #         points_str = f'{"[" * l}{points_str}{"]" * l}'

        # jsonp = '{"type":"%s", "coordinates":%s}' % (self._gtype, points_str)
        # geom_shadow = self._try_build_(jsonp, 'Json')
        # if geom_shadow is not None:
        #     return geom_shadow

        for i in range(4):
            jsonp = '{"type":"%s", "coordinates":%s}' % (self._gtype, points_str)
            geom_shadow = self._try_build_(jsonp, 'Json')
            if geom_shadow is not None:
                return geom_shadow
            points_str = f'[{points_str}]'
        
        raise error.GeomError(f'Cannot create the `{self._gtype}` from the points!')

    def _create_geom_shadow_(self):

        if self._data is None:
            geom_shadow = ggdal.new_Geometry(self._gtype.code)
        elif isinstance(self._data, (np.ndarray, tuple, list)) is False:
            if self._gtype.name not in ['Polygon', 'None']:
                raise error.ParameterError('If data is a Geometry, then gtype must be empty!')
            if isinstance(self._data, str):
                geom_shadow = self._create_geom_shadow_from_str_()
            elif isinstance(self._data, bytes):
                geom_shadow = self._create_geom_shadow_from_bytes_()
            else:
                geom_shadow = _to_geometry_shadow_(self._data)
        else:
            geom_shadow = self._create_geom_shadow_from_points_()

        return geom_shadow





# def create_geometry_from_str(geom_str):
#     '''从 字符串创建 几何体'''
#     str_gtypes = ['Wkt', 'Json', 'EsriJson', 'GML', 'Wkb']
#     for stype in str_gtypes:
#         try:
#             ogr_geom = eval(f'ggdal.CreateGeometryFrom{stype}')(geom_str)
#             if ogr_geom is not None:
#                 return ogr_geom
#         except:
#             pass

#     raise error.GeomError('Cannot create the geometry from the string!')
    
# def create_geometry_from_points(points, gtype):
#     points_str = str(points).replace('(', '[').replace(')', ']')
#     for i in range(4):
#         jsonp = '{"type":"%s", "coordinates":%s}' % (gtype, points_str)
#         ogr_geom = ggdal.CreateGeometryFromJson(jsonp)
  
#         if ogr_geom is not None:
#             return ogr_geom
#         points_str = f'[{points_str}]'
    
#     raise error.GeomError(f'Cannot create the `{gtype}` from the points!')

# def creat_geometry(data, gtype = 'Polygon'):

#     gtype = dtypes.get_gtype(gtype)

#     if data is None:
#         geom_shadow = ggdal.new_Geometry(gtype.code)
#     elif isinstance(data, (np.ndarray, tuple, list)) is False:
#         if gtype.name not in ['Polygon', 'None']:
#             raise error.ParameterError('If data is a Geometry, then gtype must be empty!')
#         if isinstance(data, str):
#             geom_shadow = create_geometry_from_str(data)
#         else:
#             return _to_geometry_shadow_(data)
#     else:
#         if isinstance(data, np.ndarray):
#             points = data.tolist()
#         elif isinstance(data, tuple):
#             points = list(data)
#         else:
#             points = data

#         geom_shadow = create_geometry_from_points(points, gtype.base_type)

#     if geom_shadow is None:
#         raise error.GMAError('Unable to create input as Geometry!')
    
#     geom_shadow = _to_geometry_shadow_(geom_shadow)

#     return geom_shadow

def to_mpl_verts_and_codes(points):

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
    '''获取基本几何体的所有点'''
    pts = geom_base._gfun_(ggdal.Geometry_GetPoints, ndim)
    return pts

def _to_geometry_shadow_(data, exact = False):

    this = getattr(data, '_geom', None)
    if this:
        data = this

    if 'OGRGeometryShadow *' in data.__repr__():
        return data
    else:
        this = getattr(data, 'this', None)
        if this:
            if 'OGRGeometryShadow *' in this.__repr__():
                return this
    if exact:     
        raise error.GeomError(f'{data} is not GeometryShadow!')
    
class Geometry:
    '''
    Geometry object for vector data.
    '''
    def __init__(self, data = None, gtype = None, crs = None):
        '''
        Create a Geometry object.

        **Optional
        -----------
        data = str, list or None. Default None.
            The data to create the geometry from. It can be:
            - None: create an empty geometry of type gtype.
            - str: a string representation of the geometry in WKT, GeoJSON, GML, etc.
            - list, tuple or np.ndarray: a collection of points to create the geometry from.    

        gtype = str. Default None.
            The geometry type to create. It can be 'Point', 'LineString', 'Polygon', etc.
            This parameter is required if data is a list, tuple or np.ndarray.

        crs = str, int or None. Default None.
            The projection of the geometry. If None, no projection is set.

        '''

        geom = _to_geometry_shadow_(data)
        if geom:
            if crs or gtype:
                raise error.FieldError(f'If data is a Geometry, crs and gtype can not be set!')
            self._geom = geom
        else:
            if isinstance(data, str):
                if gtype is not None:
                    raise error.FieldError(f'If data is a str, gtype can not be set!')
            else:
                if gtype is None:
                    gtype = 3
            shadow = GeometryShadow(data, gtype)
            self._geom = shadow.geom_shadow

            if crs:
                self.set_crs(crs)

    def __getitem__(self, indices):
        '''Sclice[iSubGeom] Geometry. --> Geometry'''   

        indices = tools.keep_iterable(indices)
        if len(indices) == 1:
            i = indices[0]
            if i < len(self):
                geom = self._gfun_to_geom_(ggdal.Geometry_GetGeometryRef, indices[0])
                return geom
            raise error.GeomError(f'Index({i}) out of range(max:{len(self) - 1})!')
        else:
            raise error.GeomError(f'Geometry only support 1 slice!')
        
    def __iter__(self):
        geom_count = len(self)
        if geom_count >= 1:
            for i in range(geom_count):
                yield self[i]
        else:
            yield self

    def __len__(self):
        return self._gfun_(ggdal.Geometry_GetGeometryCount)
    
    def __repr__(self):
        return self.__str__()
    
    def __setitem__(self, indices, values):
        '''Geometry[iPoint] = values. '''

        def _set_point_(geom, i, point):
            if len(geom) > 1:
                raise error.GeomError('It cannot contain sub-geometries!')

            set_point_fun = geom._get_set_point_fun_()
            geom._gfun_(set_point_fun, i, *point)

        values = tools.keep_iterable(values)
        _set_point_(self, indices, values) 
    
    def __str__(self):
        return f'<Geometry: {self.gtype}>'

    def _get_set_point_fun_(self):
        
        set_point_fun = getattr(self, '_set_point_fun_', None)
        if not set_point_fun:
            dim = self.dim
            if dim == 'XY':
                set_point_fun = ggdal.Geometry_SetPoint_2D
            elif dim == 'XYZ':
                set_point_fun = ggdal.Geometry_SetPoint
            elif dim == 'XYM':
                set_point_fun = ggdal.Geometry_SetPointM
            else:
                set_point_fun = ggdal.Geometry_SetPointZM
            self._set_point_fun_ = set_point_fun
        
        return set_point_fun
    
    def _gfun_(self, func, *args, **kwargs):
        res = call_gdal_fun(func, self._geom, *args, **kwargs)
        return res
    
    def _gfun_to_geom_(self, func, *args, **kwargs):

        res = self._gfun_(func, *args, **kwargs)
        if isinstance(res, int):
            er = geom_error_info.get(res, None)
            if er:
                raise error.GeomError(er)
                 
        res = Geometry(res) 

        return res
    
    def _iter_sub_geom_(self, geom, fun):
        
        if geom.is_empty():
            return
        
        gt_name = geom.gtype.name

        if 'Collection' in gt_name or 'Surface' in gt_name or 'Curve' in gt_name or 'Multi' in gt_name:
            for igeom in geom:
                self._iter_sub_geom_(igeom, fun) 
        else:

            if gt_name in ['Polygon', '3DPolygon', 'MeasuredPolygon', '3DMeasuredPolygon']:
                fun(geom, 'Polygon')
            elif gt_name in ['LineString', 'MeasuredLineString', '3DLineString', '3DMeasuredLineString']:
                fun(geom, 'LineString')
            elif gt_name in ['Point', 'MeasuredPoint', '3DPoint', '3DMeasuredPoint']:
                fun(geom, 'Point')
            else:
                raise error.GeomError(f'Unsupported geometry type: {gt_name}!')
    
    def _norm_geom_(self, other):

        other = Geometry(other)

        if other.crs != self.crs:
            other = other.to_crs(self.crs)

        return other
    
    def _overlay_(self, other, how = 'intersection'):

        other = self._norm_geom_(other)

        funcs = {'intersection': ggdal.Geometry_Intersection, 
                 'union': ggdal.Geometry_Union,
                 'sym_difference': ggdal.Geometry_SymDifference, 
                 'difference': ggdal.Geometry_Difference}
        
        func = funcs.get(str(how).lower(), None)
        if func is None:
            raise error.GeomError(errors = how, all_sels = funcs)

        res = self._gfun_to_geom_(func, other._geom)
        if res.crs != self.crs:
            res.set_crs(self.crs)

        return res
    
    def _relationships_(self, other, how = 'intersects'):
    
        other = self._norm_geom_(other)

        funcs = {'disjoint': ggdal.Geometry_Disjoint, 
                 'crosses': ggdal.Geometry_Crosses,
                 'equals': ggdal.Geometry_Equals, 
                 'intersects': ggdal.Geometry_Intersects, 
                 'overlaps': ggdal.Geometry_Overlaps, 
                 'touches': ggdal.Geometry_Touches, 
                 'within': ggdal.Geometry_Within, 
                 'contains': ggdal.Geometry_Contains
                 }
        
        func = funcs.get(str(how).lower(), None)
        if func is None:
            raise error.GeomError(errors = how, all_sels = funcs)

        res = call_gdal_fun(func, self._geom, other._geom)

        return bool(res)
    
    def _repr_html_(self):

        tb = gdata.GMAHTMLTable(0, 0, 0, False)

        base_infos = {'Geom Type':self.gtype,'Sub Geoms': len(self), 
                      'Coordinate Reference System':self.crs.name, 'Bounds': self.bounds}
        tb.set_base_info(base_infos)

        if self.is_empty():
            tb._base += f'<p class="base_info">&ensp;&ensp;{self.to_str()}</p>'
        else:
            ########################################################
            from ..carto.utils import to_bytes_io
            ax = self.plot()
            encoded = to_bytes_io(ax)
            fig_data = f"data:image/png;base64,{encoded}"

            ########################################################
            img = f'<img src="{fig_data}" class="img" width="auto" height="200px">'
            tb.add_container(img)

        return tb.to_html()
    
    def add_geometry(self, other):
        '''
        Add a geometry to this geometry.

        Parameters
        -----------
        other: Geometry.
            The other geometry to add.

        '''  
        other = self._norm_geom_(other)

        return self._gfun_(ggdal.Geometry_AddGeometry, other._geom)
    
    def add_point(self, point):
        '''
        Add a point to this geometry.

        Parameters
        -----------
        point: list or tuple.
            The point coordinates to add. Should be a list or tuple of length
            2, 3 or 4 depending on the geometry dimension.

        '''
        add_point_fun = getattr(self, '_add_point_', None)
        if not add_point_fun:
            dim = self.dim
            if dim == 'XY':
                add_point_fun = ggdal.Geometry_AddPoint_2D
            elif dim == 'XYZ':
                add_point_fun = ggdal.Geometry_AddPoint
            elif dim == 'XYM':
                add_point_fun = ggdal.Geometry_AddPointM
            else:
                add_point_fun = ggdal.Geometry_AddPointZM
            self._add_point_ = add_point_fun

        self._gfun_(add_point_fun, *point)

    def buffer(self, distance, quadsecs = 30):
        '''
        Compute buffer of geometry.

        Parameters
        -----------
        distance: float.
            The buffer distance to be applied. Should be expressed into
            the same unit as the coordinates of the geometry.

        **Optional
        ----------  
        quadsecs = int. Default 30.
            The number of segments used to approximate a 90 degree
            (quadrant) of curvature.

        Returns
        --------
        Geometry:
            The newly created geometry.
        
        '''
        return self._gfun_to_geom_(ggdal.Geometry_Buffer, distance, quadsecs)
    
    @property
    def bounds(self):
        '''
        Computes and returns the bounds for this geometry in the
        passed psEnvelope structure.

        Returns
        --------
        list of float:
            minx, maxx, miny, maxy
        
        '''
        if self.dim in ('XY', 'XYM'):
            bou = self._gfun_(ggdal.Geometry_GetEnvelope)
        else:
            bou = self._gfun_(ggdal.Geometry_GetEnvelope3D)

        return bou[0], bou[2], bou[1], bou[3]
    
    @property
    def boundary(self):
        '''
        Compute boundary.

        Returns
        --------
        Geometry:
            A new geometry.
        
        '''
        return self._gfun_to_geom_(ggdal.Geometry_Boundary)

    def centroid(self):
        '''
        Compute the geometry centroid.

        Returns
        --------
        Geometry
        
        '''
        return self._gfun_to_geom_(ggdal.Geometry_Centroid)

    def copy(self):
        '''
        Make a copy of this object.

        Returns
        --------
        Geometry:
            The copy of the geometry with the same spatial reference system
            as the original.
        
        '''
        return self._gfun_to_geom_(ggdal.Geometry_Clone)

    def close_rings(self):
        '''Force rings to be closed. '''
        self._gfun_(ggdal.Geometry_CloseRings)

    def concave_hull(self, ratio = 0.0, allow_holes = True):
        '''
        concave_hull(double ratio, bool allowHoles) --> Geometry
        '''
        return self._gfun_to_geom_(ggdal.Geometry_ConcaveHull, ratio, allow_holes)

    def contains(self, other):
        '''
        Test for containment.

        Parameters
        -----------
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
        Compute convex hull.

        Returns
        --------
        Geometry:
            a handle to A newly allocated geometry now owned by the caller.
        
        '''
        return self._gfun_to_geom_(ggdal.Geometry_ConvexHull)
    
    def crosses(self, other):
        '''
        Test for crossing.

        Parameters
        -----------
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
        '''Geometry coordinate reference system. --> CoordinateReferenceSystem'''
        crs = self._gfun_(ggdal.Geometry_GetSpatialReference)
        return CoordinateReferenceSystem(crs)

    def delaunay_triangulation(self, tolerance = 0.0, only_edges = True):
        '''
        Return a Delaunay triangulation of the vertices of the geometry.

        **Optional
        ----------  
        dfTolerance = float, default 0.
            optional snapping tolerance to use for improved robustness

        bOnlyEdges = bool, default True.
            If True, will return a MULTILINESTRING, otherwise it will
            return a GEOMETRYCOLLECTION containing triangular POLYGONs.

        Returns
        --------
        Geometry:
            The geometry resulting from the Delaunay triangulation.
        
        '''
        return self._gfun_to_geom_(ggdal.Geometry_DelaunayTriangulation, tolerance, only_edges)

    def difference(self, other):
        '''
        Perform spatial difference between two Geometries.

        Parameters
        -----------
        other: Geometry.
            The other geometry to overlay.

        Returns
        -------
        Geometry:
            A new geometry.

        '''
        return self._overlay_(other, how = 'difference')
     
    @property
    def dim(self):
        '''The dimension of the geometry. --> str(XY(2), XYZ(3) and XYM(3), XYZM(4)).'''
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
        -----------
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
        Compute distance between two geometries.

        Parameters
        -----------
        other: Geometry.
            The other geometry to compare against.

        Returns
        --------
        float:
            The distance between the geometries or -1 if an error occurs.
        
        '''
        other = self._norm_geom_(other)

        if self.dim in ('XY', 'XYM'):
            return self._gfun_to_geom_(ggdal.Geometry_Distance, other._geom)
        else:
            return self._gfun_to_geom_(ggdal.Geometry_Distance3D, other._geom)

    def empty(self):
        '''Clear geometry information.'''
        self._gfun_to_geom_(ggdal.Geometry_Empty)

    def equals(self, other):
        '''
        Returns True if two geometries are equivalent.

        Parameters
        -----------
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
        The extent of a geometry is the bounding rectangle.
        
        Returns
        ----------
        Type: Geometry.

        '''

        bounds = self.bounds
        bous = create_bou(*bounds)

        new_geom = Geometry(bous, crs = self.crs)

        return new_geom
    
    def flatten(self):
        '''
        Convert geometry to strictly 2D.
        '''
        self._gfun_(ggdal.Geometry_FlattenTo2D)

    def get_area(self, geodesic = False):
        '''
        Compute geometry area.

        **Optional
        ----------  
        geodesic = bool. Default False.
            whether considered as a surface on the underlying ellipsoid of the SRS attached to the geometry.

        Returns
        --------
        float:
            the area in square meters, or a negative value for unsupported geometry types. 
        
        '''
        if geodesic:
            return self._gfun_(ggdal.Geometry_GeodesicArea)
        else:
            return self._gfun_(ggdal.Geometry_Area)

    def get_length(self, geodesic = False):
        '''
        Compute geometry length.

        **Optional
        ----------  
        geodesic = bool. Default False.
            whether considered as a surface on the underlying ellipsoid of the SRS attached to the geometry.

        Returns
        --------
        float:
            the area in meters, or a negative value for unsupported geometry types.
        
        '''
        if geodesic:
            return self._gfun_(ggdal.Geometry_GeodesicLength)
        else:
            return self._gfun_(ggdal.Geometry_Length)

    @property
    def gtype(self):
        '''
        Fetch WKT name for geometry type. --> str

        '''
        stype = self._gfun_(ggdal.Geometry_GetGeometryType)
        return dtypes.get_gtype(stype)
       
    def intersection(self, other):
        '''
        Perform spatial intersection between two Geometries.

        Parameters
        -----------
        other: Geometry.
            The other geometry to overlay.

        Returns
        -------
        Geometry:
            A new geometry.

        '''
        return self._overlay_(other, how = 'intersection')
 
    def intersects(self, other):
        '''
        Determines whether two geometries intersect.

        Parameters
        -----------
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
            True if the geometry has no points, otherwise False.
        
        '''
        return bool(self._gfun_(ggdal.Geometry_IsEmpty))

    def is_measured(self):
        '''
        See whether this geometry is measured.

        Returns
        --------
        bool:
            True if the geometry has M coordinates.
        
        '''
        return bool(self._gfun_(ggdal.Geometry_IsMeasured))

    def is_ring(self):
        '''
        Test if the geometry is a ring.

        Returns
        --------
        bool:
            True if the geometry has no points, otherwise False.
        
        '''
        return bool(self._gfun_(ggdal.Geometry_IsRing))

    def is_simple(self):
        '''
        Returns True if the geometry is simple.

        Returns
        --------
        bool:
            True if object is simple, otherwise False.
        
        '''
        return bool(self._gfun_(ggdal.Geometry_IsSimple))

    def is_valid(self):
        '''
        Test if the geometry is valid.

        Returns
        --------
        bool:
            True if the geometry has no points, otherwise False.
        
        '''
        return bool(self._gfun_(ggdal.Geometry_IsValid))

    def make_valid(self, options = []):
        '''
        Attempts to make an invalid geometry valid without losing vertices.

        **Optional
        ----------
        options = list[str]. Default [].
            papszOptions to be passed in. For example: ["METHOD=STRUCTURE"].

        Returns
        --------
        Geometry:
            A newly allocated geometry now owned by the caller.
        
        '''
        return self._gfun_to_geom_(ggdal.Geometry_MakeValid, options)

    def normalize(self):
        '''
        Attempts to bring geometry into normalized/canonical form.

        Returns
        --------
        Geometry:
            A newly allocated geometry now owned by the caller.
        
        '''
        return self._gfun_to_geom_(ggdal.Geometry_Normalize)

    def overlaps(self, other):
        '''
        Test for overlap.

        Parameters
        -----------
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

        from ..carto import utils

        if ax is None:
            ax = utils.init_axes()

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
        Returns a point guaranteed to lie on the surface.

        Returns
        --------
        Geometry:
            A point guaranteed to lie on the surface.
        
        '''
        return self._gfun_to_geom_(ggdal.Geometry_PointOnSurface)

    # def polygonize(self):
    #     '''
    #     Polygonizes a set of sparse edges.

    #     Returns
    #     --------
    #     Geometry:
    #         A new geometry or None on failure.
        
    #     '''
    #     return self._gfun_to_geom_(ggdal.Geometry_Polygonize)

    def remove_geometry(self, i):
        '''
        remove_geometry(int iSubGeom)

        Parameters
        -----------
        i: int
            Sub geom's id.

        '''
        self._gfun_(ggdal.Geometry_RemoveGeometry, i)
    
    def remove_lower_dimension_sub_geoms(self):
        '''
        remove lower dimension sub geoms.
        '''
        self._gfun_(ggdal.Geometry_RemoveLowerDimensionSubGeoms)
    
    def segmentize(self, max_length):
        '''
        Modify the geometry such it has no segment longer then the given
        distance.

        Parameters
        -----------
        max_length: float
            the maximum distance between 2 points after segmentization
        
        '''
        self._gfun_(ggdal.Geometry_Segmentize, max_length)

    def set_crs(self, crs):
        '''
        Set the geometry's crs.

        Parameters
        -----------
        crs: str or int.
            The output coordinate system. Can be EPSG, WKT, Proj4, and other types of coordinate
            characters. The default is no coordinate system!

        '''
        crs = CoordinateReferenceSystem(crs)
        if crs != self.crs:
            self._gfun_(ggdal.Geometry_AssignSpatialReference, crs._crs)

    def set_dim(self, dim = 'XY'):
        '''
        Set space dimension of geometry.

        **Optional
        ----------
        dim = str. Default 'XY'.
            Space dimensions. Can be 'XY', 'XYZ', 'XYM' or 'XYZM'.

        '''

        dim = dim.lower()

        zdim = True if 'z' in dim else False
        measured = True if 'm' in dim else False

        self._gfun_(ggdal.Geometry_Set3D, zdim)
        self._gfun_(ggdal.Geometry_SetMeasured, measured)

    def simplify(self, tolerance, preserve_topology = False):
        '''
        Compute a simplified geometry.

        Parameters
        -----------
        tolerance: float
            The distance tolerance for the simplification.

        **Optional
        ----------  
        preserve_topology = bool. Default False.
            Simplify the geometry while preserving topology.

        Returns
        --------
        Geometry:
            The simplified geometry or None if an error occurs.
        
        '''
        if preserve_topology:
            return self._gfun_to_geom_(ggdal.Geometry_SimplifyPreserveTopology, tolerance)
        else:
            return self._gfun_to_geom_(ggdal.Geometry_Simplify, tolerance)
        
    def swap(self):
        '''Swap x and y coordinates.'''
        self._gfun_(ggdal.Geometry_SwapXY)

    def sym_difference(self, other):
        '''
        Perform spatial symmetric difference between two Geometries.

        Parameters
        -----------
        other: Geometry.
            The other geometry to overlay.

        Returns
        -------
        Geometry:
            A new geometry.

        '''
        return self._overlay_(other, how = 'sym_difference')

    def to_bytearray(self, stype = 'wkb'):
        '''
        Convert a geometry into bytearray.

        **Optional
        ----------  
        stype = str. Default 'wkb'.
            Export string type: 'iso_wkb' or 'wkb'.

        Returns
        --------
        bytes or str
        
        '''
        stype = str(stype).lower()
        if stype == 'iso_wkb':
            return self._gfun_(ggdal.Geometry_ExportToIsoWkb)
        elif stype == 'wkb':
            return self._gfun_(ggdal.Geometry_ExportToWkb)
        else:
            types = ['iso_wkb', 'wkb']
            raise error.ParameterError(errors = stype, all_sels = types)
        
    def to_crs(self, crs, copy = True):
        '''
        Reproject geometry to new spatial reference system.

        Parameters
        -----------
        crs: CoordinateReferenceSystem
            The spatial reference system to apply.

        **Optional
        ----------  
        copy = bool. Default True.
            Whether to return a copy of the reprojected geometry.

        Returns
        --------
        Geometry(copy = True) or None(copy = False):
        
        '''

        t_crs = CoordinateReferenceSystem(crs)

        geom = self.copy() if copy else self
        in_crs = geom.crs
        if in_crs.type == '':
            geom.set_crs(in_crs)

        elif in_crs != t_crs:
            transform = CoordinateTransformation(in_crs, t_crs)
            geom._gfun_(ggdal.Geometry_Transform, transform._tran)

        if copy:
            return geom

    def to_geom_base(self):
        '''
        Split complex geometry into basic geometries.

        Returns
        --------
        dict of list of Geometry:
            A dictionary containing lists of basic geometries categorized by their types:
            'Polygon', 'LineString', and 'Point'.

        '''
        geoms = {'Polygon':[], 'LineString':[], 'Point':[]}

        def _add_geom_(geom, gtype):
            geoms[gtype].append(geom)

        self._iter_sub_geom_(self, _add_geom_)

        return {gtype:geoms for gtype, geoms in geoms.items() if geoms}
    
    def to_points(self, ndim = 2, node = False):
        '''
        Get all points from the geometry.

        Parameters
        -----------
        ndim: int. Default 0.
            The number of dimensions for each point: 2, 3 or 4. If 0, it will use the geometry's own dimension.
        
        **Optional
        ----------  
        node = bool, default False.
            Whether to add node markers for points.

        Returns
        --------
        list of x, y points, vert's codes(codes = True):
            A list containing all points in the geometry.

        '''
        def _get_points_(geom, gtype):
            c_geom = len(geom)
            if c_geom == 0:
                pts = geom._gfun_(ggdal.Geometry_GetPoints, ndim)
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
        Set the geometry's precision.

        Parameters
        -----------
        precision: float.
            Geometric coordinate precision. e.g: 0.001.

        '''
        geom = self._gfun_to_geom_(ggdal.Geometry_SetPrecision, precision)
        return geom

    def to_str(self, stype = 'wkt'):
        '''
        Convert a geometry into str / bytes.

        **Optional
        ----------  
        stype = str. Default 'wkt'.
            Export string type: 'iso_wkt', 'json', 'kml' or 'wkt'.

        Returns
        --------
        str
        
        '''
        stype = str(stype).lower()
        if stype == 'iso_wkt':
            return self._gfun_(ggdal.Geometry_ExportToIsoWkt)
        elif stype == 'json':
            return self._gfun_(ggdal.Geometry_ExportToJson)
        elif stype == 'kml':
            return self._gfun_(ggdal.Geometry_ExportToKML)
        elif stype == 'wkt':
            return self._gfun_(ggdal.Geometry_ExportToWkt)
        elif stype == 'gml':
            return self._gfun_(ggdal.Geometry_ExportToGML)
        else:
            stypes = ['iso_wkt', 'json', 'kml', 'gml', 'wkt']
            raise error.ParameterError(errors = stype, all_sels = stypes)

    def touches(self, other):
        '''
        Test for touching.

        Parameters
        -----------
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
        Union all sum Geometries.

        Returns
        -------
        Geometry

        '''
        return self._gfun_to_geom_(ggdal.Geometry_UnaryUnion)
 
    def union(self, other):
        '''
        Perform spatial union between two Geometries.

        Parameters
        -----------
        other: Geometry.
            The other geometry to overlay.

        Returns
        -------
        Geometry:
            A new geometry.

        '''
        return self._overlay_(other, how = 'union')
    
    def within(self, other):
        '''
        Test for containment.

        Parameters
        -----------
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
        Returns size of related binary representation.

        Returns
        --------
        int 
        '''
        return self._gfun_(ggdal.Geometry_WkbSize)
    
