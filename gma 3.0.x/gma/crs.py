# -*- coding: utf-8 -*-
'''
Coordinate reference systems and the parts they are built from. A coordinate reference
system is created from an EPSG code, a WKT string, a Proj4 string, or another
CoordinateReferenceSystem, and it reports its own properties, such as its name, type,
area of use and projection parameters.

Classes -------- CoordinateReferenceSystem A crs of any type, created from code or
string. GeographicCoordinateSystem A geographic crs built from unit, prime meridian and
ellipsoid. ProjectedCoordinateSystem A projected crs built from a projection method, a
linear unit and a geographic crs. Ellipsoid An ellipsoid of a semi-major axis and an
inverse flattening. Datum A datum, an ellipsoid with a name. Ellips Built-in ellipsoids,
such as Ellips.WGS_84. Primems Built-in prime meridians, such as Primems.Greenwich.
LinearUnits Built-in linear units, such as LinearUnits.METRE. AngleUnits Built-in
angular units, such as AngleUnits.DEGREE. ProjMethods Built-in projection methods, such
as ProjMethods.AlbersConicEqualArea.

Examples
--------
>>> from gma import crs
>>> c = crs.CoordinateReferenceSystem(4326)
>>> print(c.name, c.type)
WGS 84 geographic
>>> print(crs.Ellips.WGS_84['semi_major'])
6378137.0
'''

from ._algos.geo.crs import (CoordinateReferenceSystem, Datum, Ellipsoid,
                             AngleUnits, LinearUnits, Primems, ProjMethods,
                             Ellips, GeographicCoordinateSystem,
                             ProjectedCoordinateSystem
                             )
