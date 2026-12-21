gma
===

**Geographic and Meteorological Analysis** — a Python toolbox where the
geography comes first and the meteorology follows: rasters and vectors on top
of GDAL, coordinate reference systems as objects, terrain and spectral
indices, map cartography, spatial sampling and interpolation, and the
climatological indices that sit on the measured series.

The point is the glue. A nationwide, multi-year job usually spends most of its
time opening files, chasing grid geometry, reprojecting, resampling and looping
over stations. ``gma`` keeps that work in one place, so the analysis itself
stays a few dozen lines.

gma is built for Windows x64 and Python 3.12 – 3.15. The wheels carry the
GDAL/PROJ runtime and the PROJ data, so nothing has to be installed on the side.

Installation
------------

.. code:: console

    pip install gma

Documentation: http://gma.luosgeo.com/

Requires
--------

* numpy >= 2.4.1
* pandas >= 3.0.3
* scipy >= 1.17.0
* matplotlib >= 3.10.8

``xarray`` is needed by ``Dataset.to_xarray``, and ``dask`` by its ``chunks=``
argument. Nothing else is optional.

Layout
------

.. list-table::
   :header-rows: 1
   :widths: 16 84

   * - Module
     - What it holds
   * - ``gma.gio``
     - One door for raster and vector files: ``Dataset``, ``Layer``,
       ``Feature``, ``GeoDatabase``, reprojection, array access, plotting.
   * - ``gma.carto``
     - The plotting stack: ``MapFrame``, ``TextStyles``, ``GeometryStyles``,
       north arrows, scale bars, markers, graticules.
   * - ``gma.crs``
     - CRS, datum, ellipsoid, projection method and unit objects, accepted by
       every ``crs=`` argument in the package.
   * - ``gma.etools``
     - Terrain and image work: slope, aspect, hillshade, TPI, TRI, roughness,
       merge, mosaic, translate, orthorectification, pansharpen.
   * - ``gma.rsvi``
     - Spectral indices on arrays: NDVI, EVI, SAVI, NDWI, MNDWI, NDBI, NDMI,
       TVDI and the rest.
   * - ``gma.smc``
     - Spatial work: distance and area, coordinate transformation, sampling a
       raster at points, zonal statistics, eight interpolators.
   * - ``gma.climet``
     - ET0, drought and wetness indices, trend and change point tests, solar
       geometry.
   * - ``gma.math``
     - Smoothing, evaluation metrics, nodata filling, stretching, kernel
       aggregation.
   * - ``gma.driver``
     - Raster and vector driver metadata, creation options, statistics.

Submodules are imported explicitly, ``import gma`` alone does not expose them:

.. code:: python

    from gma import gio, carto, etools, rsvi, smc, climet, crs

Quick start
-----------

.. code:: python

    import numpy as np
    from gma import gio, etools, rsvi, smc

    # 1. a raster in, a terrain product out
    etools.slope("dem.tif", "slope.tif", use_degree=True, algos="Horn")

    dem = gio.open_raster("dem.tif")       # Dataset, nothing read yet
    dem.shape                              # (bands, rows, cols)
    dem.resolution, dem.crs, dem.bounds

    # 2. a spectral index from two bands
    red = gio.open_raster("red.tif").to_numpy()[0]
    nir = gio.open_raster("nir.tif").to_numpy()[0]
    ndvi = rsvi.index.NDVI(red, nir)       # same shape as the input

    # 3. sample the raster at gauge points
    table = smc.extraction.extract_values(points, dem)      # DataFrame

    # 4. put the samples back on a grid
    res = smc.interp.idw(points, table["value"], bounds=dem.bounds,
                         resolution=0.01, crs=dem.crs,
                         n_neighbors=12)    # named tuple (data, geo_transform)

    gio.Dataset(res.data, crs=dem.crs,
                geo_transform=res.geo_transform).to_file("idw.tif")

Reading, writing and geometry
-----------------------------

``gio.open_raster`` hands back a ``Dataset`` whose properties are lazy, so the
file is opened once and read only when asked:

.. code:: python

    ds = gio.open_raster("landcover.tif")

    arr = ds.to_numpy()               # ndarray, nodata untouched
    wgs = ds.to_crs(4326)             # reprojected Dataset
    wgs.to_file("landcover_wgs84.tif", COMPRESS="DEFLATE")

    sub = ds.clip(geometry)           # by a polygon
    xar = ds.to_xarray(chunks=512)    # dask backed, blocks read on demand

Vectors take the same road: ``gio.open_vector`` for a ``Layer`` or a
``Feature``, ``gio.read_dataframe`` for a table that already has a geometry
column, and ``to_file`` / ``to_layer`` on the way out.

Cartography
-----------

``Dataset.plot`` returns a GeoAxes framed on the raster. ``MapFrame`` wraps that
axes and takes the map furniture — it accepts any registered appearance by
name, or the class itself:

.. code:: python

    from gma.carto.plot import MapFrame

    ax = ds.plot(cmap="terrain")
    mf = MapFrame(ax=ax, crs=ds.crs, bounds=ds.bounds)

    mf.add_appearance("CompassStar", loc=(0.04, 0.84), size=0.12)
    mf.add_appearance("ScaleBarAlternating", loc=(0.05, 0.05), size=0.42,
                      app_kwargs={"unit": "km", "divisions": 4, "subdivisions": 1})

    ax.figure.savefig("map.png", dpi=300)

``loc`` is the lower left corner as a fraction of the axes, ``size`` is the
width of the appearance as a fraction of the map frame width, and every
constructor parameter of the appearance goes through ``app_kwargs``.

Eight north arrows ship with the package, in ``carto.inres.Composs``:

``Arrow``, ``Bullseye``, ``Chevron``, ``Cross``, ``Dial``, ``Needle``,
``Rose``, ``Star``.

and seven scale bars, in ``carto.inres.ScaleBar``:

``Ticks``, ``Alternating``, ``DoubleAlternating``, ``Hollow``, ``Stepped``,
``Division``, ``DoubleDivision``.

Each one is a class, so it can be passed instead of its name:
``mf.add_appearance(inres.Composs.Dial, app_kwargs={"ticks": 16})``. For your
own compass or scale bar, subclass ``carto.appearance.MapAppearanceBase``,
implement ``build``, register the class with
``carto.appearance.register_appearance``, and call it by class name.

Spatial interpolation
---------------------

The eight interpolators share one signature:
``f(points, values, bounds=None, resolution=None, crs=None, ...)``.

* ``bounds`` — ``(left, bottom, right, top)`` in CRS units. ``None`` takes the
  extent of the points.
* ``resolution`` — grid spacing in CRS units. ``None`` derives it from the
  point spacing.
* ``crs`` — EPSG code, WKT, PROJ string or a ``gma.crs`` object. ``None``
  means EPSG:3857.
* ``n_neighbors`` — neighbours per estimate.
* The result is a named tuple ``(data, geo_transform)``, ready for
  ``gio.Dataset``.

.. list-table::
   :header-rows: 1
   :widths: 18 24 28 30

   * - Function
     - Method
     - Planar mode
     - Spherical mode
   * - ``nearest``
     - Nearest neighbour
     - 2D Euclidean
     - 3D Cartesian chord
   * - ``idw``
     - Inverse distance weighting
     - 2D Euclidean
     - 3D Cartesian chord
   * - ``rbf``
     - Radial basis function
     - 2D Euclidean, local system
     - 3D Cartesian chord
   * - ``kriging``
     - Ordinary or Universal
     - 2D Euclidean, variogram
     - 3D Cartesian chord
   * - ``natural_neighbor``
     - Natural neighbour, Sibson
     - Delaunay weights
     - Equal area azimuthal
   * - ``anusplin``
     - Thin plate spline
     - 2D, covariates allowed
     - Unit sphere kernel
   * - ``trend``
     - Polynomial trend surface
     - 2 variables
     - 3 variables
   * - ``b_spline``
     - B-spline
     - 2 variables
     - Equal area azimuthal

The mode is decided once per call from the CRS: a projected CRS (or
``crs=None``) gives planar handling with ``resolution`` in metres, a geographic
CRS gives spherical handling with ``resolution`` in degrees. Longitude and
latitude handed to a planar call is not something the package can detect.

Climate and meteorology
-----------------------

.. code:: python

    from gma import climet

    et0 = climet.et0.Hargreaves(tmax, tmin, lat=34.6)                 # mm/day
    et0 = climet.et0.PenmanMonteith(prs, win, tmax, tmin, rhu, ssh,
                                    lat, day, ele)

    spi  = climet.index.SPI(pre, scale=3)
    spei = climet.index.SPEI(pre, et0, scale=6)

    mk = climet.diagnosis.MannKendall(series)      # forward and reverse
    climet.diagnosis.Pettitt(series)

Series may be 1-D or n-D; ``axis=`` selects the time axis, so a grid of station
series is one call.

Array math
----------

.. code:: python

    from gma import math as gm

    gm.evaluation.R2(obs, sim), gm.evaluation.RMSE(obs, sim)
    gm.smooth.moving_average(series, window_size=5, edge_mode="interp")
    gm.prepro.fill_nodata(arr, method="linear")
    gm.stretch.percentage(arr, min_per=2, max_per=98)
    gm.correction.gamma(arr, gamma_v=0.8)

Coordinate reference systems
----------------------------

``gma.crs`` builds the objects — ``CoordinateReferenceSystem``,
``ProjectedCoordinateSystem``, ``GeographicCoordinateSystem``, ``Datum``,
``Ellipsoid``, projection methods, angular and linear units — from an EPSG
code, WKT, PROJ string or another CRS object. Every ``crs=`` argument accepts
either an object or one of those strings.

Settings
--------

Runtime options are plain module attributes in ``gma.env``:

.. code:: python

    import gma

    gma.env.WorkSpace = r"D:\tmp"        # scratch directory
    gma.env.RasterConfig["creation.options"]["GTiff"]["COMPRESS"] = "DEFLATE"
    gma.env.Interp["krige.n_lags"] = 12  # variogram lag bins
    gma.env.MaxPT = 2e6                  # elements per chunk

Authors and license
-------------------

gma is developed by Li Chongrui (858998723@qq.com) and Nie Xuemei
(173123407886@163.com). Source, issues and the full changelog:
https://github.com/LiChongrui/gma-code

MIT for the gma source. The bundled binaries under ``gma/_lib`` and
``gma/_data`` keep their own upstream licenses: GDAL and PROJ under MIT/X11,
GEOS under LGPL-2.1, HDF5 under a BSD style licence, SQLite in the public
domain, OpenSSL under Apache-2.0.
