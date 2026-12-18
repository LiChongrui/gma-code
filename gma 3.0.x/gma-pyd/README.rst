gma
===

**G**\ eographic and **M**\ eteorological **A**\ nalysis — a Python toolbox for
the repetitive half of geoscience work: raster and vector I/O, coordinate
systems, terrain and spectral indices, spatial sampling and geometry, spatial
interpolation, climatological indices, and array-level metrics.

A nationwide, multi-year workflow normally spends most of its time on glue
code — opening files, chasing grid geometry, reprojecting, resampling, looping
over stations. ``gma`` keeps that glue in one place, so the analysis itself
stays a few dozen lines.

Preface
-------

For most scholars of geosciences or meteorology, data processing is a big
project, which can take several hours or days. Without good tools or methods,
it is extremely difficult to analyse and research data with multiple time
series (such as time series remote sensing data) and at large scale (such as
nationwide), because data processing itself is very time-consuming and
labour-intensive.

In order to solve these problems, gma (Geographic and Meteorological Analysis)
encapsulates the data processing process.

Requires
--------

* pandas >= 3.0.3
* numpy >= 2.4.1
* scipy >= 1.17.0
* matplotlib >= 3.10.8

Windows x64, Python 3.12 or newer (released wheels cover 3.12 – 3.15). The
wheels bundle the GDAL/PROJ runtime and PROJ data, so no separate GDAL
installation is needed. Documentation: http://gma.luosgeo.com/

Included features
-----------------

* **Raster/Vector reading, writing and conversion** (``gma.gio``): open rasters
  and vectors in one call, ``Dataset`` / ``Feature`` / ``Layer`` /
  ``GeoDatabase`` wrappers, reprojection, conversion, array access, plotting.
* **Terrain and image tools** (``gma.etools``): slope, aspect, hillshade, TPI,
  TRI, roughness, merge, mosaic, translate, orthorectification, pansharpen.
* **Remote sensing indices** (``gma.rsvi``): NDVI, EVI, NDWI, NDBI, TVDI.
* **Spatial miscellany** (``gma.smc``): distance and area calculation,
  coordinate transformation, raster sampling at points, zonal statistics,
  spatial interpolation (eight methods, planar and spherical).
* **Climate and meteorology** (``gma.climet``): ET0 (Penman-Monteith,
  Hargreaves, Thornthwaite), SPI/SPEI/PAP/PCI/RMI/CWDI/SWAP, trend and
  change-point tests (Mann-Kendall, Pettitt, Buishand, SNHT), solar geometry.
* **Mathematical operations** (``gma.math``): smoothing, evaluation metrics,
  nodata filling, stretching, enhancement transformations, kernel aggregation.
* **Coordinate reference system** (``gma.crs``): CRS, datum, ellipsoid,
  projection method and unit objects, accepted wherever a ``crs=`` argument
  appears.
* **Geographic formats** (``gma.driver``): creating and modifying raster/vector
  driver metadata and statistics.
* **Cartographic tool** (``gma.carto``): raster and vector plotting, north
  arrow, scale bar, map boundary and coordinate system helpers.

Quick start
-----------

.. code-block:: python

    import numpy as np
    import gma
    from gma import gio, etools, rsvi, smc, carto

    # 1. raster in, terrain out
    etools.slope("dem.tif", "slope.tif")
    dem = gio.open_raster("dem.tif")           # Dataset
    print(dem.shape, dem.resolution, dem.crs)  # (bands, rows, cols), (x, y)

    # 2. spectral index from two bands
    red = gio.open_raster("red.tif").to_numpy()[0]
    nir = gio.open_raster("nir.tif").to_numpy()[0]
    ndvi = rsvi.NDVI(red, nir)                 # ndarray, same shape

    # 3. sample a raster at gauge points -> table
    points = np.column_stack([lon, lat])       # (n, 2) in the raster CRS
    table = smc.extraction.extract_values(points, dem)   # DataFrame

    # 4. interpolate those points back onto a grid
    res = smc.interp.idw(points, values, bounds=(100, 30, 110, 40),
                         resolution=0.1, crs=4326)       # named tuple
    carto.Dataset(res.data, crs=4326,
                  geo_transform=res.geo_transform).to_file("idw.tif")

Submodules are imported explicitly; ``import gma`` alone does not expose them.

Raster and vector I/O
---------------------

``gio`` opens a path and hands back a ``Dataset``; properties are lazy, so
nothing is read until you ask for it.

.. code-block:: python

    from gma import gio

    ds = gio.open_raster("landcover.tif")
    ds.shape        # (bands, rows, cols)
    ds.resolution   # (x, y) pixel size
    ds.bounds       # (left, bottom, right, top)
    ds.crs, ds.nodata, ds.dtype

    arr = ds.to_numpy()            # ndarray, nodata preserved as-is
    wgs = ds.to_crs(4326)          # reprojected Dataset
    wgs.to_file("landcover_wgs84.tif")

    ax = ds.plot()                 # carto drawing, returns a GeoAxes
    ax.figure.savefig("map.png", dpi=200)

Vector data goes through the same door: ``gio.open_vector`` for a
``Layer``/``Feature``, ``gio.read_dataframe`` to turn a table with a geometry
column into a layer, and ``to_layer``/``to_file`` on the layer side.

Terrain and image tools
-----------------------

.. code-block:: python

    from gma import etools

    etools.slope("dem.tif", "slope.tif", use_degree=True, algos="Horn")
    etools.aspect("dem.tif", "aspect.tif", trigonometric=True)
    etools.hillshade("dem.tif", "hillshade.tif", azimuth=315, altitude=45)
    etools.mosaic(["tile_1.tif", "tile_2.tif"], "mosaic.tif")

They share the ``(in_src, out_dst, ...)`` shape, take ``band=`` for a single
band of a stack, and pass GDAL creation options through ``**kwargs``.

Spectral indices
----------------

``rsvi`` works on arrays (2-D or 3-D) and returns an array of the same shape:

.. code-block:: python

    from gma import rsvi

    ndvi = rsvi.NDVI(red, nir)
    evi  = rsvi.EVI(blue, red, nir)
    ndwi = rsvi.NDWI(green, nir)
    tvdi = rsvi.TVDI(ndvi, lst, vi_range=[0.2, 0.8], lst_range=[280, 320])

Nodata is handled per index (``vi_nodata=``, ``lst_nodata=``,
``out_nodata=``), so a masked stack stays masked.

Sampling, zonal statistics and geometry
---------------------------------------

.. code-block:: python

    from gma import smc

    table = smc.extraction.extract_values(points, ds)      # DataFrame
    stats = smc.extraction.zonal_statistics(layer, ds)     # one row per polygon

    smc.query.calculate_distance(track)                    # path length, metres
    smc.query.calculate_area(ring)                         # polygon area, m²
    smc.query.coord_transform(points, in_crs=4326, out_crs=3857)

``calculate_distance`` and ``calculate_area`` default to geodesic computation on
WGS84; pass ``in_crs=`` when the coordinates are already projected.

Spatial interpolation
---------------------

Eight methods share one signature convention:
``f(points, values, bounds=None, resolution=None, crs=None, <method arguments>)``.

* ``bounds`` — ``(left, bottom, right, top)`` in CRS units; ``None`` derives the
  extent from the points.
* ``resolution`` — grid spacing in CRS units; ``None`` derives it from the point
  spacing.
* ``crs`` — EPSG code, WKT, PROJ string or a ``gma.crs`` object; ``None`` means
  EPSG:3857.
* The result is a named tuple ``(data, geo_transform)``, not a ``Dataset``.
* Neighbour count is ``n_neighbors`` (renamed from ``search_radius`` in
  3.0.6.1); the old name is still read from ``**kwargs`` and raises a
  ``DeprecationWarning``.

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
     - 2D Euclidean, local system per point
     - 3D Cartesian chord
   * - ``kriging``
     - Ordinary / Universal
     - 2D Euclidean, variogram on planar distances
     - 3D Cartesian chord throughout
   * - ``natural_neighbor``
     - Natural neighbour (Sibson)
     - Delaunay + Voronoi weights
     - Equal-area azimuthal projection about the station centroid
   * - ``anusplin``
     - Thin-plate spline (ANUSPLIN-style)
     - 2D thin-plate spline, optional covariates
     - Unit sphere with a spherical kernel
   * - ``trend``
     - Polynomial trend surface
     - 2 variables (x, y)
     - 3 variables (x, y, z on the sphere)
   * - ``b_spline``
     - B-spline
     - 2 variables (x, y)
     - Equal-area azimuthal projection about the station centroid

The spatial mode is decided once per call from the CRS you pass: ``crs=None`` →
EPSG:3857 planar, projected CRS → planar (``resolution`` in metres), geographic
CRS → spherical (``resolution`` in degrees). Handing longitude/latitude to a
planar method is not something the package can detect for you.

Climate and meteorology
-----------------------

.. code-block:: python

    from gma import climet

    et0 = climet.et0.Hargreaves(tmax, tmin, lat=34.6)      # mm/day
    pet = climet.et0.PenmanMonteith(prs, win, tmax, tmin, rhu, ssh, lat, Day, ele)

    spi  = climet.index.SPI(pre, scale=3)
    spei = climet.index.SPEI(pre, pet, scale=6)
    pap  = climet.index.PAP(pre)

    uf, ub = climet.diagnosis.MannKendall(series)          # forward / reverse
    climet.diagnosis.Pettitt(series)

Series may be 1-D or n-D; ``axis=`` selects the time axis, so a grid of station
series is one call.

Array math
----------

.. code-block:: python

    from gma import math as gm

    gm.evaluation.R2(obs, sim), gm.evaluation.RMSE(obs, sim)
    gm.evaluation.MAE(obs, sim), gm.evaluation.NRMSE(obs, sim)
    gm.smooth.moving_average(series, window_size=5, edge_mode="interp")
    gm.prepro.fill_nodata(arr, method="linear")
    gm.stretch.percentage(arr, min_per=2, max_per=98)
    gm.correction.gamma(arr, gamma_v=0.8)

Coordinate systems
------------------

``gma.crs`` builds CRS objects — ``CoordinateReferenceSystem``,
``ProjectedCoordinateSystem``, ``GeographicCoordinateSystem``, ``Datum``,
``Ellipsoid``, projection methods and units — and accepts the usual textual
forms (EPSG code, WKT, PROJ). Every ``crs=`` argument in the package takes
either an object or a string.

Global settings
---------------

Runtime options live in ``gma.env`` as plain module attributes:

.. code-block:: python

    import gma

    gma.env.WorkSpace = r"D:\tmp"                 # scratch directory
    gma.env.RasterConfig["creation.options"]["GTiff"]["COMPRESS"] = "DEFLATE"
    gma.env.Interp["krige.n_lags"] = 12           # variogram lag bins
    gma.env.MaxPT = 2e6                           # max elements per chunk

Authors
-------

gma is developed by Li Chongrui (858998723@qq.com) and
Nie Xuemei (173123407886@163.com). Source and build archive:
https://github.com/LiChongrui/gma-code

License
-------

MIT for the gma source. The bundled binaries under ``gma/_lib`` and
``gma/_data`` remain under their own upstream licenses (GDAL and PROJ:
MIT/X11; GEOS: LGPL-2.1; HDF5: BSD-style; SQLite: public domain; OpenSSL:
Apache-2.0).

Feedback and corrections are welcome.
