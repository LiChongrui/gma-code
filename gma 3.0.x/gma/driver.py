# -*- coding: utf-8 -*-

'''Vector and raster drivers, and the statistics of their capabilities.

Classes
----------
VectorDriver      A vector driver, created from its short name.
RasterDriver      A raster driver, created from its short name.
DriverStatistics  The drivers available for each kind of operation.
'''

from ._algos.geo import driver as _dv

VectorDriver = _dv.VectorDriver
RasterDriver = _dv.RasterDriver
DriverStatistics = _dv.DriverStatistics
