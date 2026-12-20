# -*- coding: utf-8 -*-
"""空间坐标转换与量算，对外只做构造载体并取结果。"""

from .._algos.spmis import meatran as _mt


def coord_transform(points, in_crs = 'WGS84', out_crs = 'EPSG:4490'):
    '''
    Transform the coordinates of the input point to the coordinates of the target coordinate system.

    Parameters
    ----------
    points: list, tuple or array.
        The X (longitude), Y (latitude) coordinates (and Z (elevation), if any) of the point
        (or multiple points) to be transformed.

    **Optional
    ----------
    in_crs = str, int or CoordinateReferenceSystem. Default 'WGS84'.
        Coordinate system. Can be EPSG, WKT, Proj4, and other types of coordinate
        characters or CoordinateReferenceSystem class.

    out_crs = str, int or CoordinateReferenceSystem. Default 'EPSG:4490'.
        Coordinate system. Can be EPSG, WKT, Proj4, and other types of coordinate
        characters or CoordinateReferenceSystem class.

    Returns
    ----------
    Type: array. Shape is (n, 2); a single point returns a (1, 2) array.

    '''

    return _mt.SpatialMeasure(points, in_crs).transform_points(out_crs)


def calculate_distance(points, in_crs = 'WGS84', unit = 'meter'):
    '''
    Calculate the distance between two or more input points.

    Parameters
    ----------
    points: list, tuple or array.
        The X (longitude), Y (latitude) coordinates of two points (or multiple points) for
        which distances need to be calculated.

    **Optional
    ----------
    in_crs = str, int or CoordinateReferenceSystem. Default 'WGS84'.
        Coordinate system. Can be EPSG, WKT, Proj4, and other types of coordinate
        characters or CoordinateReferenceSystem class.

    unit = str. Default 'meter'.
        The unit in which to calculate the distance result.

        Other supported units: 'decimeter', 'centimeter', 'millimeter', 'micron', 'picometer',
        'fermi', 'kilometer', 'inch', 'foot', 'yard', 'mile', 'mil', 'point', 'survey foot',
        'survey mile', 'nautical mile', 'angstrom', 'astronomical unit', 'light year', 'parsec'.

    **Note
    ----------
    Coordinates must be expressed in in_crs. Distance is measured as great-circle arc
    length on the ellipsoid mean-radius sphere for a geographic CRS, and as planar
    Euclidean length for a projected CRS. A conformal projection such as Web Mercator
    therefore overestimates length at latitude phi by about 1/cos(phi).

    Returns
    ----------
    Type: float.

    '''

    return _mt.SpatialMeasure(points, in_crs).distance(unit)


def calculate_area(points, in_crs = 'WGS84', unit = 'square meter'):
    '''
    Calculate the area of the polygon formed by the input multipoints.

    Parameters
    ----------
    points: list, tuple or array.
        The X (longitude), Y (latitude) coordinates of the vertices of the polygon
        need to be calculated.

    **Optional
    ----------
    in_crs = str, int or CoordinateReferenceSystem. Default 'WGS84'.
        Coordinate system. Can be EPSG, WKT, Proj4, and other types of coordinate
        characters or CoordinateReferenceSystem class.

    unit = str. Default 'square meter'.
        The unit in which to calculate the area result.

        Other supported units: 'square meter', 'square millimeter', 'square centimeter',
        'square decimeter', 'square kilometer', 'hectare', 'acre', 'mu'.

    **Note
    ----------
    Coordinates must be expressed in in_crs. Area is measured as spherical excess area
    on the ellipsoid mean-radius sphere for a geographic CRS, and as planar shoelace area
    for a projected CRS. A conformal projection such as Web Mercator therefore
    overestimates area at latitude phi by about 1/cos(phi)**2.

    Returns
    ----------
    Type: float.

    '''

    return _mt.SpatialMeasure(points, in_crs).area(unit)
