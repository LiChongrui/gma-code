# -*- coding: utf-8 -*-
'''
Spatial coordinate transformation and measurement; the public layer only builds the
carrier object and returns its result.
'''

from .._algos.spmis import meatran as _mt


def coord_transform(points, in_crs = 'WGS84', out_crs = 'EPSG:4490'):
    '''
    Transform input points into the coordinates of the target system.

    Parameters
    ----------
    points: list, tuple or array.
        The X (longitude), Y (latitude) coordinates (and Z (elevation), if any) of the
        point (or multiple points) to be transformed.

    Optional
    --------
    in_crs = str, int or CoordinateReferenceSystem. Default 'WGS84'.
        Coordinate system. Can be EPSG, WKT, Proj4, and other types of coordinate
        characters or CoordinateReferenceSystem class.

    out_crs = str, int or CoordinateReferenceSystem. Default 'EPSG:4490'.
        Coordinate system. Can be EPSG, WKT, Proj4, and other types of coordinate
        characters or CoordinateReferenceSystem class.

    Returns
    --------
    array. Shape is (n, 2); a single point returns a (1, 2) array The result.

    Examples
    --------
    >>> from gma.smc import query

    >>> pts = [(93.98, 39.49), (94.01, 39.51)]
    >>> utm = query.coord_transform(pts, out_crs = 'EPSG:32646')
    >>> print(utm.round(1))
    [[ 584272.3 4371613.1]
     [ 586827.2 4373861.2]]
    '''

    return _mt.SpatialMeasure(points, in_crs).transform_points(out_crs)


def calculate_distance(points, in_crs = 'WGS84', unit = 'meter'):
    '''
    Calculate the distance between two or more input points.

    Parameters
    ----------
    points: list, tuple or array.
        The X (longitude), Y (latitude) coordinates of two points (or multiple points)
        for which distances need to be calculated.

    Optional
    --------
    in_crs = str, int or CoordinateReferenceSystem. Default 'WGS84'.
        Coordinate system. Can be EPSG, WKT, Proj4, and other types of coordinate
        characters or CoordinateReferenceSystem class.

    unit = str. Default 'meter'.
        The unit in which to calculate the distance result.

        Other supported units: 'decimeter', 'centimeter', 'millimeter', 'micron',
        'picometer', 'fermi', 'kilometer', 'inch', 'foot', 'yard', 'mile', 'mil',
        'point', 'survey foot', 'survey mile', 'nautical mile', 'angstrom',
        'astronomical unit', 'light year', 'parsec'.

    Returns
    --------
    float
        The result.

    Note
    --------
    Coordinates must be expressed in in_crs. Distance is measured as great-circle arc
    length on the ellipsoid mean-radius sphere for a geographic CRS, and as planar
    Euclidean length for a projected CRS. A conformal projection such as Web Mercator
    therefore overestimates length at latitude phi by about 1/cos(phi).

    Examples
    --------
    >>> from gma.smc import query

    >>> pts = [(93.98, 39.49), (94.01, 39.49)]
    >>> dist = query.calculate_distance(pts)
    >>> print(round(dist, 1), 'm')
    2573.0 m
    '''

    return _mt.SpatialMeasure(points, in_crs).distance(unit)


def calculate_area(points, in_crs = 'WGS84', unit = 'square meter'):
    '''
    Calculate the area of the polygon formed by the input multipoints.

    Parameters
    ----------
    points: list, tuple or array.
        The X (longitude), Y (latitude) coordinates of the vertices of the polygon need
        to be calculated.

    Optional
    --------
    in_crs = str, int or CoordinateReferenceSystem. Default 'WGS84'.
        Coordinate system. Can be EPSG, WKT, Proj4, and other types of coordinate
        characters or CoordinateReferenceSystem class.

    unit = str. Default 'square meter'.
        The unit in which to calculate the area result.

        Other supported units: 'square meter', 'square millimeter', 'square centimeter',
        'square decimeter', 'square kilometer', 'hectare', 'acre', 'mu'.

    Returns
    --------
    float
        The result.

    Note
    --------
    Coordinates must be expressed in in_crs. Area is measured as spherical excess area
    on the ellipsoid mean-radius sphere for a geographic CRS, and as planar shoelace
    area for a projected CRS. A conformal projection such as Web Mercator therefore
    overestimates area at latitude phi by about 1/cos(phi)**2.

    Examples
    --------
    >>> from gma.smc import query

    >>> pts = [(93.98, 39.49), (94.01, 39.49), (94.01, 39.51), (93.98, 39.51)]
    >>> area = query.calculate_area(pts, unit = 'hectare')
    >>> print(round(area, 1), 'ha')
    571.8 ha
    '''

    return _mt.SpatialMeasure(points, in_crs).area(unit)
