# -*- coding: utf-8 -*-

from ..algos.spmis import meatran as _mt

def TRANCoordinate(Points, InProjection = 'WGS84', OutProjection = 'EPSG:4490'):
    '''
    Transform the coordinates of the input point to the coordinates of the target coordinate system.

    Parameters
    ----------
    Points: list, tuple or array.
        The X (longitude), Y (latitude) coordinates (and Z (elevation), if any) of the point 
        (or multiple points) to be transformed.

        For example: Points = [(130.1, 45.2), (131.5, 40.2)]

    **Optional
    ----------
    InProjection = str, int or a class of gma SpatialReference. Default 'WGS84'.
        Coordinate system. Can be EPSG, WKT, Proj4, and other types of coordinate
        characters or SpatialReference class.

    OutProjection = str, int or a class of gma SpatialReference. Default 'WGS84'.
        Coordinate system. Can be EPSG, WKT, Proj4, and other types of coordinate
        characters or SpatialReference class.

    Returns
    ----------
    Type：array.

    '''

    return _mt.Miscellaneous(Points, InProjection).TRANCoordinate(OutProjection)

def CALDistance(Points, Projection = 'WGS84', Unit = 'meter'):
    '''
    Calculate the distance between two or more input points.

    Parameters
    ----------
    Points: list, tuple or array.
        The X (longitude), Y (latitude) coordinates of two points (or multiple points) for 
        which distances need to be calculated. 

        For example: Points = [(130.1, 45.2), (131.5, 40.2)]
        
    **Optional
    ----------
    Projection = str, int or a class of gma SpatialReference. Default 'WGS84'.
        Coordinate system. Can be EPSG, WKT, Proj4, and other types of coordinate
        characters or SpatialReference class.

    Unit = str. Default 'meter'.
        The unit in which to calculate the distance result.

        Other supported units: 'decimeter', 'centimeter', 'millimeter', 'micron', 'picometer',
        'fermi', 'kilometer', 'inch', 'foot', 'yard', 'mile', 'mil', 'point', 'survey foot',
        'survey mile', 'nautical mile', 'angstrom', 'astronomical unit', 'light year', 'parsec'.

    Returns
    ----------
    Type：array.

    '''

    return _mt.Miscellaneous(Points, Projection).CALDistance(Unit = Unit)


def CALArea(Points, Projection = 'WGS84', Unit = 'square meter'):
    '''
    Calculate the area of the polygon formed by the input multipoints.

    Parameters
    ----------
    Points: list, tuple or array.
        The X (longitude), Y (latitude) coordinates of the vertices of the polygon 
        need to be calculated.

        For example: Points = [(130.1, 45.2), (131.5, 40.2), (131.5, 45.2)]

    **Optional
    ----------
    Projection = str, int or a class of gma SpatialReference. Default 'WGS84'.
        Coordinate system. Can be EPSG, WKT, Proj4, and other types of coordinate
        characters or SpatialReference class.

    Unit = str. Default 'square meter'.
        The unit in which to calculate the area result.
        
        Other supported units: 'square meter', 'square millimeter', 'square centimeter',
        'square decimeter', 'square kilometer', 'hectare', 'acre', 'mu'.

    Returns
    ----------
    Type：array.

    '''

    return _mt.Miscellaneous(Points, Projection).CALArea(Unit = Unit)

