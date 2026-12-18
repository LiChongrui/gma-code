# gma

**G**eographic and **M**eteorological **A**nalysis — a Python toolbox for the repetitive half of geoscience work: raster and vector I/O, coordinate systems, terrain and spectral indices, spatial sampling and geometry, spatial interpolation, climatological indices, and array-level metrics.

[![PyPI](https://img.shields.io/pypi/v/gma.svg)](https://pypi.org/project/gma/)
[![Python](https://img.shields.io/pypi/pyversions/gma.svg)](https://pypi.org/project/gma/)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Platform](https://img.shields.io/badge/platform-Windows%20x64-lightgrey.svg)](#installation)
[![CI](../../actions/workflows/ci.yml/badge.svg)](../../actions/workflows/ci.yml)

A nationwide, multi-year workflow normally spends most of its time on glue code — opening files, chasing grid geometry, reprojecting, resampling, looping over stations. `gma` keeps that glue in one place, so the analysis itself stays a few dozen lines.

## What is inside

| Module | Scope |
| --- | --- |
| `gma.gio` | `open_raster`, `open_vector`, `read_dataframe`; `Dataset`, `Feature`, `Layer`, `GeoDatabase`, `VirtualRasterDataset` wrappers |
| `gma.driver` | Driver-level raster/vector metadata, creation options, band statistics |
| `gma.carto` | Array↔raster conversion, plotting (`Dataset.plot`), north arrow, scale bar, map boundary helpers |
| `gma.crs` | `CoordinateReferenceSystem`, `ProjectedCoordinateSystem`, `GeographicCoordinateSystem`, datum, ellipsoid, unit objects |
| `gma.etools` | `slope`, `aspect`, `hillshade`, `tpi`, `tri`, `roughness`, `merge`, `mosaic`, `translate`, `orthorectification`, `pansharpen` |
| `gma.rsvi` | `NDVI`, `EVI`, `NDWI`, `NDBI`, `TVDI` |
| `gma.smc.extraction` | `extract_values` (raster → table at points), `zonal_statistics` (raster × polygon) |
| `gma.smc.query` | `calculate_distance`, `calculate_area`, `coord_transform` |
| `gma.smc.interp` | Eight interpolation methods, planar and spherical |
| `gma.climet.et0` | `PenmanMonteith`, `Hargreaves`, `Thornthwaite` |
| `gma.climet.index` | `SPI`, `SPEI`, `PAP`, `PCI`, `RMI`, `CWDI`, `SWAP` |
| `gma.climet.diagnosis` | `MannKendall`, `Pettitt`, `Buishand`, `SNHT` |
| `gma.climet.astronomy` | Declination, time angle, day length, extraterrestrial radiation |
| `gma.math` | `evaluation` (R², RMSE, MAE, NRMSE, D, corrcoef), `prepro`, `smooth`, `stretch`, `correction`, `kernel` |

## Installation

```bash
pip install gma
```

* Windows x64, Python 3.12 or newer (the released wheels cover CPython 3.12 – 3.15).
* Wheels bundle the GDAL/PROJ runtime and PROJ data — no separate GDAL installation (conda-forge, OSGeo4W, …) is needed, and none should be on `PATH`.
* Dependencies (installed automatically, minimum versions enforced by the package metadata):

| Package | Minimum |
| --- | --- |
| `python` | 3.12 |
| `pandas` | 3.0.3 |
| `numpy` | 2.4.1 |
| `scipy` | 1.17.0 |
| `matplotlib` | 3.10.8 |

* Documentation and usage notes: <http://gma.luosgeo.com/>

Submodules are imported explicitly; `import gma` alone does not expose them:

```python
import gma
from gma import gio, etools, smc, carto
```

## Quick tour

```python
import numpy as np
import gma
from gma import gio, etools, rsvi, smc, carto

# 1. raster in, terrain out
etools.slope("dem.tif", "slope.tif")
dem = gio.open_raster("dem.tif")           # Dataset
print(dem.shape, dem.resolution, dem.crs)  # (bands, rows, cols), (x, y)

# 2. spectral index from two bands
red, nir = gio.open_raster("red.tif").to_numpy()[0], gio.open_raster("nir.tif").to_numpy()[0]
ndvi = rsvi.NDVI(red, nir)                 # ndarray, same shape

# 3. sample a raster at gauge points -> table
points = np.column_stack([lon, lat])       # (n, 2) in the raster CRS
table = smc.extraction.extract_values(points, dem)   # DataFrame: X, Y, Band_1

# 4. interpolate those points back onto a grid
res = smc.interp.idw(points, values, bounds=(100, 30, 110, 40),
                     resolution=0.1, crs=4326)       # named tuple
carto.Dataset(res.data, crs=4326, geo_transform=res.geo_transform).to_file("idw.tif")
```

## Raster and vector I/O

`gio` opens a path and hands back a `Dataset`; properties are lazy, so nothing is read until you ask for it.

```python
from gma import gio, carto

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
```

Vector data goes through the same door: `gio.open_vector` for a `Layer`/`Feature`, `gio.read_dataframe` to turn a table with a geometry column into a layer, and `to_layer`/`to_file` on the layer side.

## Terrain and image tools

```python
from gma import etools

etools.slope("dem.tif", "slope.tif", use_degree=True, algos="Horn")
etools.aspect("dem.tif", "aspect.tif", trigonometric=True)
etools.hillshade("dem.tif", "hillshade.tif", azimuth=315, altitude=45)
etools.mosaic(["tile_1.tif", "tile_2.tif"], "mosaic.tif")
```

They share the `(in_src, out_dst, ...)` shape, take `band=` for a single band of a stack, and pass GDAL creation options through `**kwargs`.

## Spectral indices

`rsvi` works on arrays (2-D or 3-D) and returns an array of the same shape:

```python
from gma import rsvi

ndvi = rsvi.NDVI(red, nir)
evi  = rsvi.EVI(blue, red, nir)
ndwi = rsvi.NDWI(green, nir)
tvdi = rsvi.TVDI(ndvi, lst, vi_range=[0.2, 0.8], lst_range=[280, 320])
```

Nodata is handled per index (`vi_nodata=`, `lst_nodata=`, `out_nodata=`), so a masked stack stays masked.

## Sampling, zonal statistics and geometry

```python
from gma import smc

table = smc.extraction.extract_values(points, ds)      # DataFrame: X, Y, Band_1…
stats = smc.extraction.zonal_statistics(layer, ds)     # one row per polygon

smc.query.calculate_distance(track)                    # path length, metres
smc.query.calculate_area(ring)                         # polygon area, m²
smc.query.coord_transform(points, in_crs=4326, out_crs=3857)
```

`calculate_distance` and `calculate_area` default to geodesic computation on WGS84; pass `in_crs=` when the coordinates are already projected. Both accept 1-D or stacked inputs and an `unit=` argument.

## Spatial interpolation

Eight methods share one signature convention:

```python
f(points, values, bounds=None, resolution=None, crs=None, <method arguments>)
```

* `bounds` — `(left, bottom, right, top)` in CRS units; `None` derives the extent from the points.
* `resolution` — grid spacing in CRS units; `None` derives it from the point spacing.
* `crs` — EPSG code, WKT, PROJ string or a `gma.crs` object; `None` means EPSG:3857.
* The result is a named tuple `(data, geo_transform)`, not a `Dataset` — wrap it with `carto.Dataset` when you need a file or a plot.
* Neighbour count is `n_neighbors` (renamed from `search_radius` in 3.0.6.1). The old name is still read from `**kwargs` and raises a `DeprecationWarning`.

| Function | Method | Planar mode | Spherical mode |
| --- | --- | --- | --- |
| `nearest` | Nearest neighbour | 2D Euclidean | 3D Cartesian chord |
| `idw` | Inverse distance weighting | 2D Euclidean | 3D Cartesian chord |
| `rbf` | Radial basis function | 2D Euclidean, local system per point | 3D Cartesian chord |
| `kriging` | Ordinary / Universal | 2D Euclidean, variogram on planar distances | 3D Cartesian chord throughout (neighbourhood tree, variogram fit, γ blocks) |
| `natural_neighbor` | Natural neighbour (Sibson) | Delaunay + Voronoi weights | Equal-area azimuthal projection about the station centroid, then planar |
| `anusplin` | Thin-plate spline (ANUSPLIN-style) | 2D thin-plate spline, optional covariates | Unit sphere with a spherical kernel (`env.Interp['anusplin.lmax']`) |
| `trend` | Polynomial trend surface | 2 variables (x, y) | 3 variables (x, y, z on the sphere) |
| `b_spline` | B-spline | 2 variables (x, y) | Equal-area azimuthal projection about the station centroid |

The spatial mode is decided once per call from the CRS you pass: `crs=None` → EPSG:3857 planar, projected CRS → planar (`resolution` in metres), geographic CRS → spherical (`resolution` in degrees). Handing longitude/latitude to a planar method is not something the package can detect for you.

## Climate and meteorology

```python
from gma import climet

et0 = climet.et0.Hargreaves(tmax, tmin, lat=34.6)      # mm/day, same shape as input
pet = climet.et0.PenmanMonteith(prs, win, tmax, tmin, rhu, ssh, lat, Day, ele)

spi  = climet.index.SPI(pre, scale=3)
spei = climet.index.SPEI(pre, pet, scale=6)
pap  = climet.index.PAP(pre)

uf, ub = climet.diagnosis.MannKendall(series)          # forward / reverse series
climet.diagnosis.Pettitt(series)
```

Series may be 1-D or n-D; `axis=` selects the time axis, so a grid of station series is one call.

## Array math

```python
from gma import math as gm

gm.evaluation.R2(obs, sim), gm.evaluation.RMSE(obs, sim)
gm.evaluation.MAE(obs, sim), gm.evaluation.NRMSE(obs, sim)
gm.evaluation.D(obs, sim), gm.evaluation.corrcoef(obs, sim)
gm.smooth.moving_average(series, window_size=5, edge_mode="interp")
gm.prepro.fill_nodata(arr, method="linear")
gm.stretch.percentage(arr, min_per=2, max_per=98)
gm.correction.gamma(arr, gamma_v=0.8)
```

Metrics accept `axis=` and broadcast over leading dimensions, so a cube of model runs can be scored in one call.

## Coordinate systems

`gma.crs` builds CRS objects — `CoordinateReferenceSystem`, `ProjectedCoordinateSystem`, `GeographicCoordinateSystem`, `Datum`, `Ellipsoid`, projection methods and units — and accepts the usual textual forms (EPSG code, WKT, PROJ). Every `crs=` argument in the package takes either an object or a string.

## Global settings

Runtime options live in `gma.env` as plain module attributes:

```python
import gma

gma.env.WorkSpace = r"D:\tmp"                 # scratch directory (default "/vsimem")
gma.env.RasterConfig["creation.options"]["GTiff"]["COMPRESS"] = "DEFLATE"
gma.env.Interp["krige.n_lags"] = 12           # variogram lag bins
gma.env.MaxPT = 2e6                           # max elements per processing chunk
```

`gma.env.Interp` also holds the default kernel parameters for interpolation (`nn.idw.*`, `anusplin.*`, `krige.*`); a change affects later calls only.

## Repository layout

This repository is the source and build archive of `gma`; each release line has its own folder.

```
gma-code/
├── gma 1.x/            # archived 1.x sources
├── gma 2.1.x/
├── gma 2.2.x/
├── gma 3.0.0/
├── gma 3.0.x/          # current 3.0 series
│   ├── gma/            # pure-Python sources (compiled to .pyd at build time)
│   ├── gma-pyd/        # packaging: setup.py, MANIFEST.in, dist/ wheels
│   ├── osgeo/          # GDAL/PROJ runtime and python bindings copied into gma/_lib
│   ├── build_ext.py    # Cythonise gma/**/*.py, rename and lay out .pyd files
│   └── run.py          # build wheels for every conda environment
├── examples/           # runnable snippets
├── tests/              # smoke tests against an installed gma
└── .github/workflows/  # CI
```

## Authors and citation

`gma` is developed by **Li Chongrui** and **Nie Xuemei**. If it contributes to published work, cite it via [`CITATION.cff`](CITATION.cff):

> Li Chongrui & Nie Xuemei. (2026). gma: Geographic and Meteorological Analysis (Version 3.0.6.1) [Computer software]. http://gma.luosgeo.com/

## Contributing

Bug reports and pull requests are welcome — see [`CONTRIBUTING.md`](CONTRIBUTING.md). User-visible changes are recorded in [`CHANGELOG.md`](CHANGELOG.md).

## License

MIT for the `gma` source — see [`LICENSE`](LICENSE). The bundled binaries under `gma/_lib` and `gma/_data` remain under their own upstream licenses.
