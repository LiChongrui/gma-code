# -*- coding: utf-8 -*-

'''坐标参考系与制图边界：投影、变换与经纬度网格。'''

from . import (error, gdata, sqlite3, GMA_Data, init_data)
from ._ffi import (SpatialReferenceFfi, CoordinateTransformationFfi)
from .base import (create_bou)
from .static import (UNIT_DEG_X, UNIT_DEG_Y, DEFAULT_BOU_MIN_X,
                     DEFAULT_BOU_MIN_Y, DEFAULT_BOU_MAX_X, DEFAULT_BOU_MAX_Y,
                     PLANETS_RADIUS)

def _init_lon_(cor, vmax = 180):
    while cor < -vmax:
        cor += vmax * 2
    while cor > vmax:
        cor -= vmax * 2
    return cor

def _init_lat_(cor, vmax = 90):
    while cor < -vmax:
        cor += (abs(cor) - vmax) * 2
    while cor > vmax:
        cor -= (cor - vmax) * 2
    return cor

def _init_bbox_(left, bottom, right, top):

    left = max([DEFAULT_BOU_MIN_X, left])
    right = min([DEFAULT_BOU_MAX_X, right])
    bottom = max([DEFAULT_BOU_MIN_Y, bottom])
    top = min([DEFAULT_BOU_MAX_Y, top])

    return [left, bottom, right, top]

def _gen_bous_(left, bottom, right, top):

    left, right = _init_lon_(left), _init_lon_(right)
    bottom, top = _init_lat_(bottom), _init_lat_(top)

    left, bottom, right, top = _init_bbox_(left, bottom, right, top)

    if round(right, 6) <= round(left, 6):
        right = right + 360

    return [left, bottom, right, top]

def _split_bous_(split_longs):
    '''创建变更经线的分隔面'''
    splits = []
    for long in split_longs:
        bous = create_bou(long - UNIT_DEG_X, -90 + UNIT_DEG_Y,
                          long + UNIT_DEG_X,  90 - UNIT_DEG_Y)
        splits.append([bous])

    return splits

def _difference_longs_(geom, longs = None):
    '''按照 longs 分隔 geom'''
    from .geometry import Geometry
    longs = [] if longs is None else longs
    split_bous = _split_bous_(longs)
    if split_bous:
        split = Geometry(split_bous, gtype = 'MultiPolygon')
        geom = geom.difference(split)

    return geom

def create_ext(left, bottom, right, top, crs = None):

    from .geometry import Geometry
    bous = create_bou(left, bottom, right, top)
    world = Geometry([bous], gtype = 'Polygon', crs = crs)

    return world

class MapBoundary:

    def __init__(self, bounds = None, crs = 4490):
        self.crs = CoordinateReferenceSystem(crs)

        ##### 范围处理
        crs_bounds = self.crs.area_of_use
        if bounds is None:
            bounds = crs_bounds
        self._bounds = tuple(bounds) # 保留传入的原始范围，供报错时回指
        self.target_bounds = _gen_bous_(*bounds)
        self._crs_bounds = _gen_bous_(*crs_bounds)
        self._init_target_bounds_()

        #####
        change_longitude = self.crs.change_longitude
        self._c_longitudes = [change_longitude, change_longitude + 360]

    def _frame_empty_(self, bounds=None):

        '''抛「框为空」：带上目标范围、坐标系适用范围与坐标系名，便于判断是否选错了坐标系。-> None'''

        bounds = self._bounds if bounds is None else tuple(bounds)

        raise error.ParameterError(
            'Frame is empty: the bounds {} do not intersect the area of use '
            '{} of {}.'.format(bounds, self.crs.area_of_use, self.crs.name))

    def _crosses_date_line_(self, left, right):

        '''框是否覆盖 180 度经线（卡边到 179.99 也算越过）。-> bool'''

        return left < 180 and right >= 180 - 2 * UNIT_DEG_X

    def _init_target_bounds_(self):
        s_left, s_right = self._crs_bounds[0], self._crs_bounds[2]
        left, right = self.target_bounds[0], self.target_bounds[2]

        if s_left < left < right < s_right:
            pass
        elif left < right < s_left < s_right:
            left += 360
            right += 360
            if left > s_right:
                self._frame_empty_()
            elif right < s_right:
                self.target_bounds[2] = right
            else:
                self.target_bounds[2] = s_right
            self.target_bounds[0] = left
        elif s_left < s_right < left < right:
            self._frame_empty_()
        elif left < s_left < right < s_right:
            self.target_bounds[0] = s_left
            if right - left >= 360 - 2 * UNIT_DEG_X: # 近全球框：右边界接到坐标系另一端
                self.target_bounds[2] = s_right

        elif s_left < left < s_right < right:
            if self._crosses_date_line_(left, right) and s_right <= 180:
                raise error.ParameterError(
                    'Frame crosses the date line and is discontinuous.')

            self.target_bounds[2] = s_right

        elif left < s_left < s_right < right:
            self.target_bounds[0] = left
            self.target_bounds[2] = right

    def _check_edge_(self, *longs):
        longs = [lon for lon in longs if lon in self._c_longitudes]
        return longs

    def _check_longs_(self, longs, left = -180, right = 180):
        longs = [lon for lon in longs if left <= lon <= right]
        return longs

    def _create_(self, bounds):
        world = create_ext(*bounds)
        ###################################### 判断左右边界是否卡位变更线
        longs = self._check_edge_(bounds[0], bounds[2])
        world = _difference_longs_(world, longs)
        ###################################### 判断左右边界是否卡位变更线
        return world

    def _init_world_in_84_(self, geom):
        if geom.bounds[2] > 180:
            geom = geom.to_crs(3857).to_crs(4326)
        return geom

    def _world_in_crs_(self):

        world_in_crs = getattr(self, '_world_in_crs', None)
        if world_in_crs:
            return world_in_crs

        world_in_crs = self._create_(self._crs_bounds) # 目标范围
        self._world_in_crs = world_in_crs

        return world_in_crs

    def _world_in_target_(self):

        world_in_target = getattr(self, '_world_in_target', None)
        if world_in_target:
            return world_in_target

        world_in_target = self._create_(self.target_bounds) # 目标范围
        if self.target_bounds != self._crs_bounds: # 坐标系范围
            world_in_crs = self._create_(self._crs_bounds)
            world_in_target = world_in_crs.intersection(world_in_target)

        self._world_in_target = world_in_target
        return world_in_target

    def _world_(self, wtype = 'crs'):

        if wtype == 'crs':
            world_in = self._world_in_crs_()
            left, right = self._crs_bounds[0], self._crs_bounds[2]
        else:
            world_in = self._world_in_target_()
            left, right = self.target_bounds[0], self.target_bounds[2]

        longs = self._check_longs_([180, -180], left, right)
        world = _difference_longs_(world_in, longs)
        world = self._init_world_in_84_(world)

        return world

    def _frame_(self, wtype = 'crs'):

        if wtype == 'crs':
            world_in = self._world_in_crs_()
        else:
            world_in = self._world_in_target_()

        frame = world_in.to_crs(self.crs)

        return frame

    @property
    def world_in_crs(self):
        return self._world_(wtype = 'crs')

    @property
    def frame_in_crs(self):
        ###### 无切割制图范围
        return self._frame_(wtype = 'crs')

    @property
    def frame_in_target(self):
        ###### 无切割制图范围
        return self._frame_(wtype = 'target')

    @property
    def world_in_target(self):
        return self._world_(wtype = 'target')

    ###### 拼写错误的旧名，保留供旧代码引用
    @property
    def targe_bounds(self):
        '''Deprecated alias of `target_bounds`.'''
        return self.target_bounds

    @property
    def frame_in_targe(self):
        '''Deprecated alias of `frame_in_target`.'''
        return self.frame_in_target

    @property
    def world_in_targe(self):
        '''Deprecated alias of `world_in_target`.'''
        return self.world_in_target

    @property
    def frame(self):
        use_frame = getattr(self, '_use_frame', None)
        if use_frame:
            return use_frame

        ###### 无切割制图范围
        frame_in_target = self.frame_in_target
        frame_in_crs = self.frame_in_crs
        use_frame = frame_in_crs.intersection(frame_in_target.extent())

        self._use_frame = use_frame
        return use_frame

    @property
    def world(self):
        use_world = getattr(self, '_use_world', None)
        if use_world:
            return use_world
        world_in_crs = self.world_in_crs
        world_same_frame = self.frame.intersection(world_in_crs)
        use_world = world_same_frame.to_crs(4326)

        self._use_world = use_world
        return use_world

###############################################################################

class CoordinateReferenceSystem:
    '''Coordinate reference system of any type, created from code or text.'''

    def __init__(self, crs = 'WGS84'):
        '''
        Create a coordinate reference system of any type.

        Optional
        --------
        crs = str, int or CoordinateReferenceSystem. Default 'WGS84'.
            Coordinate system. Can be EPSG, WKT, Proj4, and other types of coordinate
            characters or a CoordinateReferenceSystem class.

        Examples
        --------
        >>> from gma import crs
        >>> c = crs.CoordinateReferenceSystem(4326)
        >>> print(c, c.name, c.type)
        <CoordinateReferenceSystem:WGS 84> WGS 84 geographic
        '''

        self._ffi = SpatialReferenceFfi.build(crs)

    def __eq__(self, crs):
        '''
        Test whether the two spatial references are the same. -> bool
        '''
        if isinstance(crs, CoordinateReferenceSystem):
            return self.to_str() == crs.to_str()
        else:
            if isinstance(crs, int):
                if self.WKID[0] == str(crs):
                    return True
                return False
            crs = str(crs)
            if self.name == crs:
                return True

            return self.to_str() == crs

    def __repr__(self):
        return f'<CoordinateReferenceSystem:{self.name}>'

    def __str__(self):
        return f'<CoordinateReferenceSystem:{self.name}>'

    @property
    def _central_longitude(self):
        '''中央经线的经度。'''
        if 'projected' not in self.type:
            cen_lon = self.primem[0]
        else:
            cen_lon = 0
            proj_parms = self.get_proj_parms()
            cen_lon_names = ['Longitude of natural origin',
                             'Longitude of projection centre',
                             'Longitude of origin',
                             'Longitude of false origin']

            for n in cen_lon_names:
                if n in proj_parms:
                    cen_lon = proj_parms[n]['value']
                    break

        return cen_lon



    def _repr_html_(self):
        '''Jupyter Notebook 中的 HTML 样式。'''

        tb = gdata.GMAHTMLTable(2, 1, 1, True)
        planet = self.planet

        base_infos = {'Name':self.name, 'Area Of Use': self.area_of_use,
                      'Type': self.type, 'Planet': planet}
        wkid = self.WKID
        if wkid[0]:
            base_infos['Well-known ID'] = '%s(%s)' % tuple(wkid)

        tb.set_base_info(base_infos)
        tb.add_head(['', 'Item', 'Value', 'Type'])

        if 'projected' in self.type.lower():
            proj_parms = self.get_proj_parms()

            tb.add_group_row(
                ['ProjCS', 'Project Method', self.proj_method, ''],
                             len(proj_parms) + 2)
            tb.add_row(['Linear Unit', *self.linear_units])

            for k, v in proj_parms.items():

                pn = k.replace('_', ' ').title()
                u = v.get('value', '')
                un = v.get('unit', '')
                if isinstance(un, dict):
                    un = un.get('name', '')
                tb.add_row([pn, u, un])

        crs_gcs = self.gcs
        if crs_gcs:
            tb.add_group_row(['GeogCS', 'Name', crs_gcs.name, ''], 8)
            tb.add_row(['Angular Unit', *crs_gcs.angular_units])
            tb.add_row(['Primem', *crs_gcs.primem])

            tb.add_row(['Datum', crs_gcs.datum_name, ''])
            tb.add_row(['Spheroid', crs_gcs.spheroid_name, ''])
            tb.add_row(['SemiMajor', crs_gcs.semi_major, ''])
            tb.add_row(['SemiMinor', crs_gcs.semi_minor, ''])
            tb.add_row(['InvFlattening', crs_gcs.inv_flattening, ''])

        from ..carto import to_bytes_io
        ax = self.plot()
        encoded = to_bytes_io(ax)
        fig_data = f"data:image/png;base64,{encoded}"

        img = f'<img src="{fig_data}" class="img" width="auto" height="200px">'
        table1 = gdata.GMAHTMLTable(1, 0, 0, False)
        table1.add_head([f'Area Of Use In {planet}'])
        table1.add_row([img])

        tb.add_container(table1.to_html())

        return tb.to_html()

    @property
    def angular_units(self):
        '''Angular unit factor and its name. -> tuple(float, str)'''
        value, units = self._ffi.angular_units()
        return value, units

    @property
    def area_of_use(self):
        '''
        Get the area where the coordinate system is used. -> tuple(West, South, East,
        North in degree).
        '''

        aou = self._ffi.area_of_use()

        if aou is None:
            wkid = self.WKID
            if wkid[0]:
                ncrs = CoordinateReferenceSystem(int(wkid[0]))
                aou = ncrs.area_of_use

        if aou is None:
            cen_lon = self._central_longitude
            west = cen_lon - 180
            east = cen_lon + 180
            south = -90
            north = 90
        else:
            west, south, east, north = aou

        def tran_deg(deg, vmax = 180):
            if (vmax >= deg >= -vmax):
                return deg
            elif deg > vmax:
                return (deg - vmax) % (vmax * 2) - vmax
            else:
                return (deg + vmax) % (-vmax * 2) + vmax

        west = tran_deg(west, 180)
        east = tran_deg(east, 180)
        south = tran_deg(south, 90)
        north = tran_deg(north, 90)

        return west, south, east, north

    @property
    def area_of_interest(self):
        '''The area of use's geometry of the crs in WGS84. -> Geometry.'''
        mb = MapBoundary(self.area_of_use, crs = self)
        return mb.world_in_crs

    @property
    def axes_count(self):
        '''Number of coordinate axes. -> int'''
        return self._ffi.axes_count()

    @property
    def central_longitude(self):
        '''Longitude of the central meridian, in degree. -> float'''
        if 'geographic' in self.type:
            return self.primem[0]
        else:
            proj_pars = self.get_proj_parms()
            c_lon_names = ['Longitude of natural origin',
                           'Longitude of projection centre',
                           'Longitude of origin',
                           'Longitude of false origin']

            for n in c_lon_names:
                if n in proj_pars:
                    return proj_pars[n]['value']

            return 0

    @property
    def change_longitude(self):
        '''
        Offset from the central meridian to the date line, in degree. -> float
        '''
        edge_lon = self.central_longitude - 180
        while edge_lon <= -180:
            edge_lon += 360
        while edge_lon > 180:
            edge_lon -= 360
        return edge_lon

    def copy(self):
        '''Clone crs. -> CoordinateReferenceSystem'''
        return CoordinateReferenceSystem(self._ffi.clone())

    @property
    def datum_name(self):
        '''Datum name. -> str'''
        return self._ffi.attr_value('DATUM')

    @property
    def gcs(self):
        '''
        The geographic coordinate system the projected one is based on. ->
        CoordinateReferenceSystem
        '''
        return CoordinateReferenceSystem(self._ffi.geog_cs())

    def get_proj_parms(self):
        '''
        Get projection parameters.

        Returns
        --------
        dict
        '''
        parms = {}
        if 'projected' in self.type:
            proj_json = self.to_dict()

            conversion = proj_json.get('conversion', None)
            if not conversion:
                try:
                    components = proj_json.get('components')
                    conversion = components[0].get('conversion')
                except (KeyError, IndexError, TypeError):
                    # 没有 components，或首项不是带 conversion 的字典，按无参数处理
                    conversion = {}

            parms_list = conversion.get('parameters', [])
        else:
            parms_list = []

        for p in parms_list:
            if 'name' in p:
                name = p.pop('name')
                parms[name] = p
        return parms

    @property
    def inv_flattening(self):
        '''Inverse flattening. -> float'''
        return self._ffi.inv_flattening()

    @property
    def linear_units(self):
        '''Linear unit factor and its name. -> tuple(float, str)'''
        value, units = self._ffi.linear_units()
        return value, units

    @property
    def name(self):
        '''Name of the coordinate system. -> str'''
        crs_name = self._ffi.name()
        if crs_name is None:
            crs_name = ''
        return crs_name

    @property
    def planet(self):
        '''The planet of the coordinate system. -> str'''

        radius = self.semi_major

        for n, rad in PLANETS_RADIUS.items():
            if abs(radius - rad) <= 0.01 * rad:
                return n

        return 'Unknown'


    def plot(self, ax = None, **kwargs):
        '''
        Make area of use of the CoordinateReferenceSystem in world.

        Optional
        --------
        ax = None or matplotlib.axes.Axes. Default None.
            A matplotlib subplot. If None, a default axes will be created.

        **kwargs
            Other plotting parameters of the coordinate system's geometry. For more,
            see: matplotlib.collections.PolyCollection.

        Returns
        --------
        matplotlib.axes.Axes
        '''

        if self.planet == 'Earth':

            from ..carto import resources
            ly_world = resources.WorldLayer().Country
            ax = ly_world.plot(ax, facecolors = '#E6E6FA',
                               edgecolors = 'lightgray', linewidth = 0.1)

        # 非地球体没有世界底图可画，但调用方传入的 ax 必须原样沿用，不能置 None
        geom_area = self.area_of_interest
        def_kwargs = {'facecolor': [1, 0.84, 0, 0.4], 'edgecolors': 'gray',
                      'linewidth': 0.2}
        ax = geom_area.plot(ax, **def_kwargs)

        return ax

    @property
    def primem(self):
        '''The prime meridian and name. -> tuple(float, str)'''
        value = self._ffi.attr_value('PRIMEM', 1)
        value = 0 if value is None else float(value)
        name = self._ffi.attr_value('PRIMEM', 0)
        return value, name

    @property
    def proj_method(self):
        '''The projection method name. -> str'''
        return self._ffi.attr_value('PROJECTION')

    @property
    def radius(self):
        '''Mean radius of the ellipsoid, in metre. -> float'''
        return (self.semi_major + self.semi_minor) * 0.5

    @property
    def semi_major(self):
        '''Semi-major axis. -> float'''
        return self._ffi.semi_major()

    @property
    def semi_minor(self):
        '''Semi-minor axis. -> float'''
        return self._ffi.semi_minor()

    @property
    def spheroid_name(self):
        '''Spheroid name. -> str'''
        return self._ffi.attr_value('SPHEROID')

    def to_str(self, ctype = 'Wkt'):
        '''
        Export projection to string.

        Optional
        --------
        ctype = str. Default 'Wkt'.
            Export format. Can be 'MICoordSys', 'PrettyWkt', 'Proj4', 'Wkt', 'XML'.

        Returns
        --------
        str
        '''
        ctype = str(ctype).lower()
        if ctype == 'micoordsys':
            return self._ffi.to_mi_coord_sys()
        elif ctype == 'prettywkt':
            return self._ffi.to_pretty_wkt()
        elif ctype == 'proj4':
            return self._ffi.to_proj4()
        elif ctype == 'wkt':
            return self._ffi.to_wkt()
        elif ctype == 'xml':
            return self._ffi.to_xml()
        else:
            ctypes = ['MICoordSys', 'PrettyWkt', 'Proj4', 'Wkt', 'XML']
            raise error.ParameterError(errors = ctype, all_sels = ctypes)

    def to_list(self, ctype = 'PCI'):
        '''
        Export projection to list.

        Optional
        --------
        ctype = str. Default 'PCI'.
            Export format. Can be 'PCI', 'USGS'.

        Returns
        --------
        list
        '''
        ctype = str(ctype).lower()
        if ctype == 'pci':
            return self._ffi.to_pci()
        elif ctype == 'usgs':
            return self._ffi.to_usgs()
        else:
            ctypes = ['PCI', 'USGS']
            raise error.ParameterError(errors = ctype, all_sels = ctypes)

    def to_dict(self):
        '''
        Export projection to dict(json).

        Returns
        --------
        dict
        '''
        try:
            crs_str = self._ffi.to_projjson()
            import json
            crs_dict = json.loads(crs_str)
        except Exception as E:
            raise error.SpatRefError(str(E)) from None

        return crs_dict

    @property
    def type(self):
        '''
        Type of the coordinate system: geographic, projected or custom. -> str
        '''
        stype = []
        if self._ffi.is_compound() == 1:
            stype.append('compound')
        if self._ffi.is_derived_geographic() == 1:
            stype.append('derivedGeographic')
        if self._ffi.is_geocentric() == 1:
            stype.append('geocentric')
        if self._ffi.is_geographic() == 1:
            stype.append('geographic')
        if self._ffi.is_local() == 1:
            stype.append('local')
        if self._ffi.is_projected() == 1:
            stype.append('projected')
        if self._ffi.is_vertical() == 1:
            stype.append('vertical')

        stype = '/'.join(stype)

        return stype

    @property
    def WKID(self):
        '''Well-known ID code and its authority. -> tuple(str, str)'''
        if self._ffi.auto_identify_epsg() == 0:
            sr_id = self._ffi.attr_value('AUTHORITY', 1)
            sr_name = self._ffi.attr_value('AUTHORITY', 0)
        else:
            sr_id, sr_name = '', ''

        return sr_id, sr_name

###############################################################################

class CoordinateTransformation:
    '''Coordinate transformation object.'''

    def __init__(self, in_crs, out_crs):
        '''
        Create a CoordinateTransformation class.

        Parameters
        ----------
        in_crs: CoordinateReferenceSystem source spatial reference system

        out_crs: CoordinateReferenceSystem target spatial reference system
        '''

        self._ffi = CoordinateTransformationFfi.build(in_crs, out_crs)

    def transform_points(self, points):
        '''
        Transform multiple points.

        Parameters
        ----------
        points: list, tuple, array A list of tuples, or a 2xN, 3xN, or 4xN numpy array

        Returns
        --------
        list
            A list of tuples of (x, y, z) or (x, y, z, t) values, depending on the
            input.
        '''
        tr_pt = self._ffi.transform_points(points)

        return tr_pt

class ProjData:
    '''Reader of the built-in proj.db, the definition table of the library.'''

    def __init__(self):
        '''Open the built-in proj.db. -> None'''
        proj_db = f'{GMA_Data}/proj.db'
        self._conn = sqlite3.connect(proj_db)
        self._conn.row_factory = sqlite3.Row
        self._cursor = self._conn.cursor()

    def execute(self, sql):
        '''Run a SQL query on proj.db. -> sqlite3.Cursor'''
        return self._cursor.execute(sql)

proj_data = ProjData()

@init_data
class Ellips:
    '''Default ellipsoids.'''

    def __init__(self):
        '''
        Load the built-in ellipsoids.

        Members -------- WGS_84, CGCS2000, GRS_1980, ...
            Ellipsoid parameters, a dict of 'semi_major' and 'inv_flattening', keyed by
            the upper case ellipsoid name.

        Examples
        --------
        >>> from gma import crs
        >>> crs.Ellips.WGS_84
        {'semi_major': 6378137.0, 'inv_flattening': 298.257223563}
        '''
        sql = "SELECT name, semi_major_axis, inv_flattening FROM ellipsoid"
        res = proj_data.execute(sql)

        for row in res:
            name, semi_major_axis, inv_flattening = list(row)

            if not semi_major_axis or not inv_flattening:
                continue
            name = name.replace(' ', '_').replace('-', '')

            if '.' in name or '(' in name or "'" in name:
                continue
            if name[0] in ['0123456789']:
                continue
            if 'IAU' in name:
                continue

            names_per = name.split('_')
            if len(names_per) > 2:
                continue
            name = '_'.join([n.upper() for n in names_per])

            value = {'semi_major': semi_major_axis, 'inv_flattening': inv_flattening}

            self.__dict__[name] = value

class Ellipsoid:
    '''Ellipsoid object.'''

    def __init__(self, name='GMA Ellipsoid', semi_major=6378137.0,
                 inv_flattening=298.2572236):
        '''
        Define an ellipsoid.

        Optional
        --------
        name = str. Default 'GMA Ellipsoid'.
            Name of the new ellipsoid.

        semi_major = float or None. Default 6378137.0.
            The semi-major axis of the ellipsoid.

        inv_flattening = float. Default 298.2572236.
            The inverse flattening of the ellipsoid.

        Examples
        --------
        >>> from gma import crs
        >>> el = crs.Ellipsoid('WGS 84', 6378137.0, 298.257223563)
        >>> print(el.ellipsoid_name, el.semi_major)
        WGS 84 6378137.0
        '''
        self._ellipsoid = {'name': str(name), 'semi_major': float(semi_major),
                           'inv_flattening': float(inv_flattening)}

    @property
    def ellipsoid_name(self):
        '''Name of the ellipsoid. -> str'''
        return self._ellipsoid['name']

    @property
    def semi_major(self):
        '''Semi-major axis in metre. -> float'''
        return self._ellipsoid['semi_major']

    @property
    def inv_flattening(self):
        '''Inverse flattening. -> float'''
        return self._ellipsoid['inv_flattening']

    def __repr__(self):
        return self.__str__()

    def __str__(self):
        return str(dict(self._ellipsoid))

class Datum(Ellipsoid):
    '''Datum object.'''
    def __init__(self, name='GMA Datum', ellipsoid='GMA Ellipsoid',
                 semi_major=6378137.0, inv_flattening=298.2572236):
        '''
        Define a datum.

        Optional
        --------
        name = str. Default 'GMA Datum'.
            Name of the new datum.

        ellipsoid = str or Ellipsoid. Default 'GMA Ellipsoid'.
            Name of the ellipsoid. If ellipsoid is an Ellipsoid object, then semi_major,
            inv_flattening will be ignore.

        semi_major = float or None. Default 6378137.0.
            The semi-major axis of the ellipsoid.

        inv_flattening = float. Default 298.2572236.
            The inverse flattening of the ellipsoid.

        Examples
        --------
        >>> from gma import crs
        >>> dt = crs.Datum('WGS 84', 'WGS_84')
        >>> print(dt.datum_name, dt.semi_major)
        WGS 84 6378137.0
        '''

        self.datum_name = name
        if isinstance(ellipsoid, Ellipsoid):
            super().__init__(**ellipsoid._ellipsoid)
        else:
            name = str(ellipsoid)
            ell = getattr(Ellips, ellipsoid, None)
            if ell:
                semi_major = ell['semi_major']
                inv_flattening = ell['inv_flattening']
            super().__init__(name, semi_major, inv_flattening)

    def __repr__(self):
        return self.__str__()

    def __str__(self):
        return f'{self.datum_name} - ellipsoid: {str(dict(self._ellipsoid))}'

@init_data
class Primems:
    '''Primems object.'''

    def __init__(self):
        '''
        Load the built-in prime meridians.

        Members -------- Greenwich, Paris, Ferro, ...
            Longitude of the prime meridian, in degree.

        Examples
        --------
        >>> from gma import crs
        >>> crs.Primems.Greenwich
        0.0
        '''
        sql = "SELECT name, longitude FROM prime_meridian"
        res = proj_data.execute(sql)

        for row in res:
            name, value = list(row)
            if value is None:
                continue

            if '_' in name or ' ' in name:
                continue
            name = name.capitalize()
            self.__dict__[name] = value

        self.__dict__['Luoyang'] = 112.5522641

@init_data
class LinearUnits:
    '''Linear units object.'''
    def __init__(self):
        '''
        Load the built-in linear units.

        Members -------- METRE, KILOMETRE, FOOT, ...
            Conversion factor of the unit to metre.

        Examples
        --------
        >>> from gma import crs
        >>> crs.LinearUnits.KILOMETRE
        1000.0
        '''
        sql = ("SELECT name, conv_factor FROM 'unit_of_measure' "
            "WHERE type = 'length'")
        res = proj_data.execute(sql)

        for row in res:
            name, value = list(row)
            if value is None:
                continue
            if ('.' in name or '(' in name or "'" in name
                or ' ' in name or '-' in name):
                continue
            name = name.upper()
            self.__dict__[name] = value

@init_data
class AngleUnits:
    '''Angle units object.'''
    def __init__(self):
        '''
        Load the built-in angular units.

        Members -------- DEGREE, RADIAN, GON, ...
            Conversion factor of the unit to radian.

        Examples
        --------
        >>> from gma import crs
        >>> round(crs.AngleUnits.DEGREE, 12)
        0.01745329252
        '''
        sql = ("SELECT name, conv_factor FROM 'unit_of_measure' " "WHERE type = 'angle'"
            )
        res = proj_data.execute(sql)

        for row in res:
            name, value = list(row)
            if value is None:
                continue
            if '.' in name or '(' in name:
                continue
            name = name.replace('-', '_').replace(' ', '_').upper()
            if name.count('_') > 1:
                continue

            self.__dict__[name] = value

class GeographicCoordinateSystem(CoordinateReferenceSystem):
    '''Geographic coordinate system, in degrees on an ellipsoid.'''

    def __init__(self, name='GMA GCS', angular_unit='degree',
                 primem='Greenwich', ellipsoid='WGS_84', datum=None):
        '''
        Create a geographic coordinate system.

        Optional
        --------
        name = str. Default 'GMA GCS'.
            Name of the new geographical coordinate system.

        angular_unit = float or str. Default 'degree'.
            Angular unit value. See the default angular units in the AngleUnits class.
            If you need to customize the unit, enter a real number.

        primem = float or str. Default 'Greenwich'.
            Prime meridian. See more default prime meridians: Primems class! If you need
            to customize the prime meridian, enter a real number.

        ellipsoid = str or Ellipsoid. Default 'WGS_84'.
            Ellipsoid. See more default ellipsoids: Ellips class! If you need to
            customize the ellipsoid, use the Ellipsoid class.

        datum = None or Datum. Default None.
            Datum. If None, the ellipsoid is automatically configured based on the
            datum. If it is a Datum, the ellipsoid parameter is ignored.

        Returns
        --------
        CoordinateReferenceSystem.

        Examples
        --------
        >>> from gma import crs
        >>> gcs = crs.GeographicCoordinateSystem('WGS 84')
        >>> print(gcs.name, gcs.type)
        WGS 84 geographic
        '''

        ## 1. 角度单位
        if isinstance(angular_unit, str):
            angular_unit_name = angular_unit
            angular_unit = getattr(AngleUnits, str(angular_unit).upper())
        else:
            angular_unit_name = 'degree'
            angular_unit = float(angular_unit)

        ## 1. 子午线
        if isinstance(primem, str):
            primem_name = primem
            primem = getattr(Primems, primem)
        else:
            primem_name = 'GMA Primem'
            primem = float(primem)

        ## 3. 椭球体&基准面/若配置了基准面则自动忽略椭球体参数
        if datum is None:
            if isinstance(ellipsoid, Ellipsoid):
                ellps = ellipsoid
            else:
                ellps = Ellipsoid(name = ellipsoid)
            ellps_name = ellps.ellipsoid_name
            semi_major = ellps.semi_major
            inv_flattening = ellps.inv_flattening
            datum_name = ellps_name
        elif isinstance(datum, Datum):
            ellps_name = datum.ellipsoid_name
            semi_major = datum.semi_major
            inv_flattening = datum.inv_flattening
            datum_name = datum.datum_name
        else:
            raise error.SpatRefError(f'"{datum}" is not a GMA Datum.')

        wkt = (' GEOGCS["%s",DATUM["%s",SPHEROID["%s",%s,%s]],'
            'PRIMEM["%s",%s],UNIT["%s",%s]]')
        wkt = wkt % (name, datum_name, ellps_name, semi_major, inv_flattening,
                     primem_name, primem, angular_unit_name, angular_unit)

        super().__init__(wkt)

class ProjectedCoordinateSystem(CoordinateReferenceSystem):

    '''Projected coordinate system, in linear units on a plane.'''

    def __init__(self, name='GMA PCS', linear_unit='metre',
        proj_method='AlbersConicEqualArea', gcs='WGS84'):
        '''
        Create a projected coordinate system.

        Optional
        --------
        name = str. Default 'GMA PCS'.
            Name of the new projected coordinate system.

        linear_unit = float or str. Default 'metre'.
            Linear unit value. See the default linear units in the LinearUnits class. If
            you need to customize the linear unit, enter a real number.

        proj_method = ProjMethodUtil or str. Default 'AlbersConicEqualArea'.
            A projection method, or the class name of one, which then takes that
            method's default parameters. The methods are listed in ProjMethods.

        gcs = str, int or CoordinateReferenceSystem. Default 'WGS84'.
            Geographic coordinate system of the projected coordinate system. Can be
            EPSG, WKT, Proj4, and other types of coordinate characters or a
            CoordinateReferenceSystem class.

        Examples
        --------
        >>> from gma import crs
        >>> pcs = crs.ProjectedCoordinateSystem('Albers')
        >>> print(pcs.name, pcs.type)
        Albers projected
        '''

        ## 1. 投影方法
        if isinstance(proj_method, str):
            try:
                proj_method = getattr(ProjMethods, proj_method)()
            except Exception:
                raise error.SpatRefError(
                    f'`{proj_method}` is not the default '
                    f'projection.') from None

        proj_par = getattr(proj_method, '_proj_par_in_wkt', None)
        if proj_par is None:
            raise error.SpatRefError(f'`{proj_method}` is not the default projection.')

        ## 2. 线性单位
        if isinstance(linear_unit, str):
            linear_unit_name = linear_unit
            linear_unit = getattr(LinearUnits, str(linear_unit).upper())
        else:
            linear_unit_name = 'meter'
            linear_unit = float(linear_unit)

        ## 3. 地理坐标系
        if not isinstance(gcs, CoordinateReferenceSystem):
            gcs = CoordinateReferenceSystem(gcs)
        gcs_wkt = gcs.gcs.to_str()

        wkt = (' PROJCS["%s",%s,%s,UNIT["%s",%s],'
            'AXIS["Easting",EAST],AXIS["Northing",NORTH]]')

        wkt = wkt % (name, gcs_wkt, proj_par, linear_unit_name, linear_unit)

        super().__init__(wkt)

class ProjMethodUtil:
    '''All projection method.'''

    def __init__(self, name, **kwargs):
        '''
        Build the WKT fragment of a projection method.

        Parameters
        ----------
        name: str.
            Name of the projection method.

        **kwargs
            Projection parameters, such as central_meridian = 0.
        '''
        self._pars = kwargs

        pars = [self._get_proj_par_(n, v) for n, v in self._pars.items()]

        self._par_in_wkt = ','.join(pars)
        self._proj_par_in_wkt =  f'PROJECTION["{name}"],' + self._par_in_wkt

    _all_proj_pars = {'longitude_of_center': [-180, 180],
                      'latitude_of_center': [-90, 90],
                      'false_easting':[None, None],
                      'false_northing':[None, None],
                      'standard_parallel_1': [-90, 90],
                      'standard_parallel_2': [-90, 90],
                      'scale_factor':[None, None],
                      "latitude_of_origin":[-90, 90],
                      "central_meridian": [-180, 180],
                      }

    def _get_proj_par_(self, n, v):

        vmin, vmax = self._all_proj_pars.get(n)

        if vmin is None:
            pass
        elif (vmin <= v <= vmax):
            pass
        else:
            raise error.SpatRefError(f'`{n}` must be between {vmin}° and {vmax}°.')

        return f'PARAMETER["{n}",{v}]'

    @property
    def name(self):
        '''Name of the projection method class. -> str'''
        return self.__class__.__name__

    @property
    def pars(self):
        '''Parameters of the projection method. -> dict'''
        return self._pars

    def __str__(self):
        return f'<ProjMethod:{self.name}>'

    def __repr__(self):
        return f'<ProjMethod:{self.name}>'

@init_data
class ProjMethods:
    '''
    Built-in projection method classes. Such as AlbersConicEqualArea and
    TransverseMercator.
    '''

    class AlbersConicEqualArea(ProjMethodUtil):
        '''Albers Conic Equal Area projection method.'''

        def __init__(self, longitude_of_center=0, latitude_of_center=0,
                     false_easting=0, false_northing=0, standard_parallel_1=25,
                     standard_parallel_2=47):
            '''
            Albers Conic Equal Area projection method.

            Optional
            --------
            longitude_of_center = float. Default 0.
                The central longitude.

            latitude_of_center = float. Default 0.
                The central latitude.

            false_easting = float. Default 0.
                X offset from planar origin.

            false_northing = float. Default 0.
                Y offset from planar origin.

            standard_parallel_1 = float. Default 25.
                The first standard parallels latitude of correct scale.

            standard_parallel_2 = float. Default 47.
                The second standard parallels latitude of correct scale.
            '''

            super().__init__('Albers_Conic_Equal_Area',
                             longitude_of_center=longitude_of_center,
                             latitude_of_center=latitude_of_center,
                             false_easting=false_easting,
                             false_northing=false_northing,
                             standard_parallel_1=standard_parallel_1,
                             standard_parallel_2=standard_parallel_2)

    class TransverseMercator(ProjMethodUtil):
        '''Transverse Mercator projection method.'''

        def __init__(self, central_meridian=0, latitude_of_origin=0,
                     false_easting=0, false_northing=0, scale_factor=1):
            '''
            Transverse Mercator projection method.

            Optional
            --------
            central_meridian = float. Default 0.
                The central meridian.

            latitude_of_origin = float. Default 0.
                The origin latitude.

            false_easting = float. Default 0.
                X offset from planar origin.

            false_northing = float. Default 0.
                Y offset from planar origin.

            scale_factor = float. Default 1.
                The scale factor
            '''

            super().__init__('Transverse_Mercator',
                             latitude_of_origin=latitude_of_origin,
                             central_meridian=central_meridian,
                             false_easting=false_easting,
                             false_northing=false_northing,
                             scale_factor=scale_factor)

    class Aitoff(ProjMethodUtil):
        '''Aitoff projection method.'''

        def __init__(self, central_meridian=0, false_easting=0, false_northing=0):
            '''
            Aitoff projection method.

            Optional
            --------
            central_meridian = float. Default 0.
                The central meridian.

            false_easting = float. Default 0.
                X offset from planar origin.

            false_northing = float. Default 0.
                Y offset from planar origin.
            '''

            super().__init__('Aitoff', central_meridian=central_meridian,
                             false_easting=false_easting,
                             false_northing=false_northing)

    class AzimuthalEquidistant(ProjMethodUtil):
        '''Azimuthal equidistant projection method.'''

        def __init__(self, longitude_of_center=0, latitude_of_center=90,
                     false_easting=0, false_northing=0):
            '''
            Azimuthal equidistant projection method.

            Optional
            --------
            longitude_of_center = float. Default 0.
                The central longitude.

            latitude_of_center = float. Default 90.
                The central latitude.

            false_easting = float. Default 0.
                X offset from planar origin.

            false_northing = float. Default 0.
                Y offset from planar origin.
            '''

            super().__init__('Azimuthal_Equidistant',
                             longitude_of_center=longitude_of_center,
                             latitude_of_center=latitude_of_center,
                             false_easting=false_easting,
                             false_northing=false_northing)

    class CylindricalEqualArea(ProjMethodUtil):
        '''Cylindrical equal area projection method.'''

        def __init__(self, central_meridian=0, standard_parallel_1=30,
                     false_easting=0, false_northing=0):
            '''
            Cylindrical equal area projection method.

            Optional
            --------
            central_meridian = float. Default 0.
                The central meridian.

            standard_parallel_1 = float. Default 30.
                The first standard parallels latitude of correct scale.

            false_easting = float. Default 0.
                X offset from planar origin.

            false_northing = float. Default 0.
                Y offset from planar origin.
            '''

            super().__init__('Cylindrical_Equal_Area',
                             central_meridian=central_meridian,
                             standard_parallel_1=standard_parallel_1,
                             false_easting=false_easting,
                             false_northing=false_northing)

    class Bonne(ProjMethodUtil):
        '''Bonne projection method.'''

        def __init__(self, central_meridian=0, standard_parallel_1=60,
                     false_easting=0, false_northing=0):
            '''
            Bonne projection method.

            Optional
            --------
            central_meridian = float. Default 0.
                The central meridian.

            standard_parallel_1 = float. Default 60.
                The first standard parallels latitude of correct scale.

            false_easting = float. Default 0.
                X offset from planar origin.

            false_northing = float. Default 0.
                Y offset from planar origin.
            '''

            super().__init__('Bonne', central_meridian=central_meridian,
                             standard_parallel_1=standard_parallel_1,
                             false_easting=false_easting,
                             false_northing=false_northing)

    class CassiniSoldner(ProjMethodUtil):
        '''Cassini soldner projection method.'''

        def __init__(self, central_meridian=0, latitude_of_origin=0,
                     false_easting=0, false_northing=0):
            '''
            Cassini soldner projection method.

            Optional
            --------
            central_meridian = float. Default 0.
                The central meridian.

            latitude_of_origin = float. Default 0.
                The origin latitude.

            false_easting = float. Default 0.
                X offset from planar origin.

            false_northing = float. Default 0.
                Y offset from planar origin.
            '''

            super().__init__('Cassini_Soldner',
                             latitude_of_origin=latitude_of_origin,
                             central_meridian=central_meridian,
                             false_easting=false_easting,
                             false_northing=false_northing)

    class CompactMiller(ProjMethodUtil):
        '''Compact Miller projection method.'''

        def __init__(self, central_meridian=0, false_easting=0, false_northing=0):
            '''
            Compact Miller projection method.

            Optional
            --------
            central_meridian = float. Default 0.
                The central meridian.

            false_easting = float. Default 0.
                X offset from planar origin.

            false_northing = float. Default 0.
                Y offset from planar origin.
            '''

            super().__init__('Compact_Miller',
                             central_meridian=central_meridian,
                             false_easting=false_easting,
                             false_northing=false_northing)

    ######################
    class Robinson(ProjMethodUtil):
        '''Robinson projection method.'''

        def __init__(self, longitude_of_center=0, false_easting=0, false_northing=0):
            '''
            Robinson projection method.

            Optional
            --------
            longitude_of_center = float. Default 0.
                The central longitude.

            false_easting = float. Default 0.
                X offset from planar origin.

            false_northing = float. Default 0.
                Y offset from planar origin.
            '''

            super().__init__('Robinson',
                             longitude_of_center=longitude_of_center,
                             false_easting=false_easting,
                             false_northing=false_northing)

    class Mollweide(ProjMethodUtil):
        '''Mollweide projection method.'''

        def __init__(self, longitude_of_center=0, false_easting=0, false_northing=0):
            '''
            Mollweide projection method.

            Optional
            --------
            longitude_of_center = float. Default 0.
                The central longitude.

            false_easting = float. Default 0.
                X offset from planar origin.

            false_northing = float. Default 0.
                Y offset from planar origin.
            '''

            super().__init__('Mollweide',
                             longitude_of_center=longitude_of_center,
                             false_easting=false_easting,
                             false_northing=false_northing)

    class EckertI(ProjMethodUtil):
        '''Eckert I projection method.'''

        def __init__(self, central_meridian=0, false_easting=0, false_northing=0):
            '''
            Eckert I projection method.

            Optional
            --------
            central_meridian = float. Default 0.
                The central meridian.

            false_easting = float. Default 0.
                X offset from planar origin.

            false_northing = float. Default 0.
                Y offset from planar origin.
            '''

            super().__init__('Eckert_I', central_meridian=central_meridian,
                             false_easting=false_easting,
                             false_northing=false_northing)

    class EckertII(ProjMethodUtil):
        '''Eckert II projection method.'''

        def __init__(self, central_meridian=0, false_easting=0, false_northing=0):
            '''
            Eckert II projection method.

            Optional
            --------
            central_meridian = float. Default 0.
                The central meridian.

            false_easting = float. Default 0.
                X offset from planar origin.

            false_northing = float. Default 0.
                Y offset from planar origin.
            '''

            super().__init__('Eckert_II', central_meridian=central_meridian,
                             false_easting=false_easting,
                             false_northing=false_northing)

    class EckertIII(ProjMethodUtil):
        '''Eckert III projection method.'''

        def __init__(self, central_meridian=0, false_easting=0, false_northing=0):
            '''
            Eckert III projection method.

            Optional
            --------
            central_meridian = float. Default 0.
                The central meridian.

            false_easting = float. Default 0.
                X offset from planar origin.

            false_northing = float. Default 0.
                Y offset from planar origin.
            '''

            super().__init__('Eckert_III', central_meridian=central_meridian,
                             false_easting=false_easting,
                             false_northing=false_northing)

    class EckertIV(ProjMethodUtil):
        '''Eckert IV projection method.'''

        def __init__(self, central_meridian=0, false_easting=0, false_northing=0):
            '''
            Eckert IV projection method.

            Optional
            --------
            central_meridian = float. Default 0.
                The central meridian.

            false_easting = float. Default 0.
                X offset from planar origin.

            false_northing = float. Default 0.
                Y offset from planar origin.
            '''

            super().__init__('Eckert_IV', central_meridian=central_meridian,
                             false_easting=false_easting,
                             false_northing=false_northing)

    class EckertV(ProjMethodUtil):
        '''Eckert V projection method.'''

        def __init__(self, central_meridian=0, false_easting=0, false_northing=0):
            '''
            Eckert V projection method.

            Optional
            --------
            central_meridian = float. Default 0.
                The central meridian.

            false_easting = float. Default 0.
                X offset from planar origin.

            false_northing = float. Default 0.
                Y offset from planar origin.
            '''

            super().__init__('Eckert_V', central_meridian=central_meridian,
                             false_easting=false_easting,
                             false_northing=false_northing)

    class EckertVI(ProjMethodUtil):
        '''Eckert VI projection method.'''

        def __init__(self, central_meridian=0, false_easting=0, false_northing=0):
            '''
            Eckert VI projection method.

            Optional
            --------
            central_meridian = float. Default 0.
                The central meridian.

            false_easting = float. Default 0.
                X offset from planar origin.

            false_northing = float. Default 0.
                Y offset from planar origin.
            '''

            super().__init__('Eckert_VI', central_meridian=central_meridian,
                             false_easting=false_easting,
                             false_northing=false_northing)

    class Equirectangular(ProjMethodUtil):
        '''Equirectangular projection method.'''

        def __init__(self, central_meridian=0, standard_parallel_1=0,
                     false_easting=0, false_northing=0):
            '''
            Equirectangular projection method.

            Optional
            --------
            central_meridian = float. Default 0.
                The central meridian.

            standard_parallel_1 = float. Default 0.
                The first standard parallels latitude of correct scale.

            false_easting = float. Default 0.
                X offset from planar origin.

            false_northing = float. Default 0.
                Y offset from planar origin.
            '''

            super().__init__('Equirectangular',
                             central_meridian=central_meridian,
                             standard_parallel_1=standard_parallel_1,
                             false_easting=false_easting,
                             false_northing=false_northing)

    class WinkelI(ProjMethodUtil):
        '''Winkel I projection method.'''

        def __init__(self, central_meridian=0, standard_parallel_1=60,
                     false_easting=0, false_northing=0):
            '''
            Winkel I projection method.

            Optional
            --------
            central_meridian = float. Default 0.
                The central meridian.

            standard_parallel_1 = float. Default 60.
                The first standard parallels latitude of correct scale.

            false_easting = float. Default 0.
                X offset from planar origin.

            false_northing = float. Default 0.
                Y offset from planar origin.
            '''

            super().__init__('Winkel_I', central_meridian=central_meridian,
                             standard_parallel_1=standard_parallel_1,
                             false_easting=false_easting,
                             false_northing=false_northing)

    class WinkelII(ProjMethodUtil):
        '''Winkel II projection method.'''

        def __init__(self, central_meridian=0, standard_parallel_1=60,
                     false_easting=0, false_northing=0):
            '''
            Winkel II projection method.

            Optional
            --------
            central_meridian = float. Default 0.
                The central meridian.

            standard_parallel_1 = float. Default 60.
                The first standard parallels latitude of correct scale.

            false_easting = float. Default 0.
                X offset from planar origin.

            false_northing = float. Default 0.
                Y offset from planar origin.
            '''

            super().__init__('Winkel_II', central_meridian=central_meridian,
                             standard_parallel_1=standard_parallel_1,
                             false_easting=false_easting,
                             false_northing=false_northing)

    class WinkelTripel(ProjMethodUtil):
        '''Winkel Tripel projection method.'''

        def __init__(self, central_meridian=0, standard_parallel_1=60,
                     false_easting=0, false_northing=0):
            '''
            Winkel Tripel projection method.

            Optional
            --------
            central_meridian = float. Default 0.
                The central meridian.

            standard_parallel_1 = float. Default 60.
                The first standard parallels latitude of correct scale.

            false_easting = float. Default 0.
                X offset from planar origin.

            false_northing = float. Default 0.
                Y offset from planar origin.
            '''

            super().__init__('Winkel_Tripel',
                             central_meridian=central_meridian,
                             standard_parallel_1=standard_parallel_1,
                             false_easting=false_easting,
                             false_northing=false_northing)

    class EquidistantConic(ProjMethodUtil):
        '''Equidistant Conic projection method.'''

        def __init__(self, longitude_of_center=0, latitude_of_center=0,
                     false_easting=0, false_northing=0, standard_parallel_1=60,
                     standard_parallel_2=60):
            '''
            Equidistant Conic projection method.

            Optional
            --------
            longitude_of_center = float. Default 0.
                The central longitude.

            latitude_of_center = float. Default 0.
                The central latitude.

            false_easting = float. Default 0.
                X offset from planar origin.

            false_northing = float. Default 0.
                Y offset from planar origin.

            standard_parallel_1 = float. Default 60.
                The first standard parallels latitude of correct scale.

            standard_parallel_2 = float. Default 60.
                The second standard parallels latitude of correct scale.
            '''

            super().__init__('Equidistant_Conic',
                             longitude_of_center=longitude_of_center,
                             latitude_of_center=latitude_of_center,
                             false_easting=false_easting,
                             false_northing=false_northing,
                             standard_parallel_1=standard_parallel_1,
                             standard_parallel_2=standard_parallel_2)

    class Sinusoidal(ProjMethodUtil):
        '''Sinusoidal projection method.'''

        def __init__(self, longitude_of_center=0, false_easting=0, false_northing=0):
            '''
            Sinusoidal projection method.

            Optional
            --------
            longitude_of_center = float. Default 0.
                The central longitude.

            false_easting = float. Default 0.
                X offset from planar origin.

            false_northing = float. Default 0.
                Y offset from planar origin.
            '''

            super().__init__('Sinusoidal',
                             longitude_of_center=longitude_of_center,
                             false_easting=false_easting,
                             false_northing=false_northing)

    class VanDerGrinten(ProjMethodUtil):
        '''Van der Grinten projection method.'''

        def __init__(self, central_meridian=0, false_easting=0, false_northing=0):
            '''
            Van der Grinten projection method.

            Optional
            --------
            central_meridian = float. Default 0.
                The central meridian.

            false_easting = float. Default 0.
                X offset from planar origin.

            false_northing = float. Default 0.
                Y offset from planar origin.
            '''

            super().__init__('VanDerGrinten',
                             central_meridian=central_meridian,
                             false_easting=false_easting,
                             false_northing=false_northing)


    class Polyconic(ProjMethodUtil):
        '''Polyconic projection method.'''

        def __init__(self, central_meridian=0, latitude_of_origin=0,
                     false_easting=0, false_northing=0):
            '''
            Polyconic projection method.

            Optional
            --------
            central_meridian = float. Default 0.
                The central meridian.

            latitude_of_origin = float. Default 0.
                The origin latitude.

            false_easting = float. Default 0.
                X offset from planar origin.

            false_northing = float. Default 0.
                Y offset from planar origin.
            '''

            super().__init__('Polyconic',
                             latitude_of_origin=latitude_of_origin,
                             central_meridian=central_meridian,
                             false_easting=false_easting,
                             false_northing=false_northing)

    class Times(ProjMethodUtil):
        '''Times projection method.'''

        def __init__(self, central_meridian=0, false_easting=0, false_northing=0):
            '''
            Times projection method.

            Optional
            --------
            central_meridian = float. Default 0.
                The central meridian.

            false_easting = float. Default 0.
                X offset from planar origin.

            false_northing = float. Default 0.
                Y offset from planar origin.
            '''

            super().__init__('Times', central_meridian=central_meridian,
                             false_easting=false_easting,
                             false_northing=false_northing)

    class GallStereographic(ProjMethodUtil):
        '''Gall Stereographic projection method.'''

        def __init__(self, central_meridian=0, false_easting=0, false_northing=0):
            '''
            Gall Stereographic projection method.

            Optional
            --------
            central_meridian = float. Default 0.
                The central meridian.

            false_easting = float. Default 0.
                X offset from planar origin.

            false_northing = float. Default 0.
                Y offset from planar origin.
            '''

            super().__init__('Gall_Stereographic',
                             central_meridian=central_meridian,
                             false_easting=false_easting,
                             false_northing=false_northing)

    class GoodeHomolosine(ProjMethodUtil):
        '''Goode Homolosine projection method.'''

        def __init__(self, central_meridian=0, false_easting=0, false_northing=0):
            '''
            Goode Homolosine projection method.

            Optional
            --------
            central_meridian = float. Default 0.
                The central meridian.

            false_easting = float. Default 0.
                X offset from planar origin.

            false_northing = float. Default 0.
                Y offset from planar origin.
            '''

            super().__init__('Goode_Homolosine',
                             central_meridian=central_meridian,
                             false_easting=false_easting,
                             false_northing=false_northing)

    class LambertAzimuthalEqualArea(ProjMethodUtil):
        '''Lambert Azimuthal Equal Area projection method.'''

        def __init__(self, longitude_of_center=0, latitude_of_center=90,
                     false_easting=0, false_northing=0):
            '''
            Lambert Azimuthal Equal Area projection method.

            Optional
            --------
            longitude_of_center = float. Default 0.
                The central longitude.

            latitude_of_center = float. Default 90.
                The central latitude.

            false_easting = float. Default 0.
                X offset from planar origin.

            false_northing = float. Default 0.
                Y offset from planar origin.
            '''

            super().__init__('Lambert_Azimuthal_Equal_Area',
                             longitude_of_center=longitude_of_center,
                             latitude_of_center=latitude_of_center,
                             false_easting=false_easting,
                             false_northing=false_northing)

    class LambertConformalConic2SP(ProjMethodUtil):
        '''Lambert Conformal Conic 2SP projection method.'''

        def __init__(self, central_meridian=0, latitude_of_origin=0,
                     false_easting=0, false_northing=0, standard_parallel_1=60,
                     standard_parallel_2=60):
            '''
            Lambert Conformal Conic 2SP projection method.

            Optional
            --------
            central_meridian = float. Default 0.
                The central meridian.

            latitude_of_origin = float. Default 0.
                The origin latitude.

            false_easting = float. Default 0.
                X offset from planar origin.

            false_northing = float. Default 0.
                Y offset from planar origin.

            standard_parallel_1 = float. Default 60.
                The first standard parallels latitude of correct scale.

            standard_parallel_2 = float. Default 60.
                The second standard parallels latitude of correct scale.
            '''

            super().__init__('Lambert_Conformal_Conic_2SP',
                             central_meridian=central_meridian,
                             latitude_of_origin=latitude_of_origin,
                             false_easting=false_easting,
                             false_northing=false_northing,
                             standard_parallel_1=standard_parallel_1,
                             standard_parallel_2=standard_parallel_2)

    class Loximuthal(ProjMethodUtil):
        '''Loximuthal projection method.'''

        def __init__(self, central_meridian=0, latitude_of_origin=0,
                     false_easting=0, false_northing=0):
            '''
            Loximuthal projection method.

            Optional
            --------
            central_meridian = float. Default 0.
                The central meridian.

            latitude_of_origin = float. Default 0.
                The origin latitude.

            false_easting = float. Default 0.
                X offset from planar origin.

            false_northing = float. Default 0.
                Y offset from planar origin.
            '''

            super().__init__('Loximuthal', central_meridian=central_meridian,
                             latitude_of_origin=latitude_of_origin,
                             false_easting=false_easting,
                             false_northing=false_northing)

    class Mercator(ProjMethodUtil):
        '''Mercator 1sp projection method.'''

        def __init__(self, central_meridian=0, false_easting=0,
                     false_northing=0, scale_factor=1):
            '''
            Mercator 1sp projection method.

            Optional
            --------
            central_meridian = float. Default 0.
                The central meridian.

            false_easting = float. Default 0.
                X offset from planar origin.

            false_northing = float. Default 0.
                Y offset from planar origin.

            scale_factor = float. Default 1.
                The scale factor.
            '''

            super().__init__('Mercator_1SP', central_meridian=central_meridian,
                             false_easting=false_easting,
                             false_northing=false_northing,
                             scale_factor=scale_factor)

    class Mercator2SP(ProjMethodUtil):
        '''Mercator 2SP projection method.'''

        def __init__(self, central_meridian=0, standard_parallel_1=60,
                     false_easting=0, false_northing=0):
            '''
            Mercator 2SP projection method.

            Optional
            --------
            central_meridian = float. Default 0.
                The central meridian.

            standard_parallel_1 = float. Default 60.
                The first standard parallels latitude of correct scale.

            false_easting = float. Default 0.
                X offset from planar origin.

            false_northing = float. Default 0.
                Y offset from planar origin.
            '''

            super().__init__('Mercator_2SP', central_meridian=central_meridian,
                             standard_parallel_1=standard_parallel_1,
                             false_easting=false_easting,
                             false_northing=false_northing)

    class NaturalEarth(ProjMethodUtil):
        '''Natural earth projection method.'''

        def __init__(self, central_meridian=0, false_easting=0, false_northing=0):
            '''
            Natural earth projection method.

            Optional
            --------
            central_meridian = float. Default 0.
                The central meridian.

            false_easting = float. Default 0.
                X offset from planar origin.

            false_northing = float. Default 0.
                Y offset from planar origin.
            '''

            super().__init__('Natural_Earth',
                             central_meridian=central_meridian,
                             false_easting=false_easting,
                             false_northing=false_northing)

    class NaturalEarthII(ProjMethodUtil):
        '''Natural earth II projection method.'''

        def __init__(self, central_meridian=0, false_easting=0, false_northing=0):
            '''
            Natural earth II projection method.

            Optional
            --------
            central_meridian = float. Default 0.
                The central meridian.

            false_easting = float. Default 0.
                X offset from planar origin.

            false_northing = float. Default 0.
                Y offset from planar origin.
            '''

            super().__init__('Natural_Earth_II',
                             central_meridian=central_meridian,
                             false_easting=false_easting,
                             false_northing=false_northing)
