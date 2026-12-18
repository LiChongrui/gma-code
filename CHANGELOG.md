# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [3.0.6.1] - 2026-12-18

Code in `gma 3.0.x/gma` synced with these changes; `Trend` and `trend` now both
default to `order=2`.

### Changed

- `smc.interp.b_spline` now handles a geographic CRS as a sphere: the spline is
  fitted on an equal-area azimuthal projection about the station centroid
  (longitude circular mean, latitude mean) and evaluated point by point, instead
  of being fitted on raw longitude/latitude degrees. Planar results are
  unchanged; across the 180° meridian the spherical result becomes continuous.
- Neighbour count renamed `search_radius` → `n_neighbors` on `idw`, `rbf` and
  `kriging`. The old name is still read from `**kwargs` and raises a
  `DeprecationWarning`; internally it is stored as `_n_neighbors`.
- `smc.interp.natural_neighbor` gained `bounds`, so the output grid can be set
  explicitly instead of always following the station extent. Positional callers
  beware: the third positional argument is now `bounds`, then `resolution`.
- `**kwargs` removed from `natural_neighbor` and `anusplin`, which never
  forwarded it — unexpected keywords now raise `TypeError`. `kriging` keeps
  `**kwargs` only to read the deprecated neighbour-count name.
- `smc.interp.trend` now defaults to `order=2`, the same as the `Trend` class and
  `anusplin`; previously the function defaulted to 1 while the class defaulted to
  2. Results change for callers who relied on the function default.

### Fixed

- `kriging`: `init_variogram_parameters` no longer walks a long branch chain;
  the default parameter sets are resolved from `variogram_model` directly.

### Packaging

- `gma-pyd/setup.py` now declares the distribution non-pure and
  platform-specific (`bdist_wheel` subclass with `root_is_pure = False`), so the
  wheel file name and the `WHEEL` metadata agree: `Tag: cpXY-cpXY-win_amd64`,
  `Root-Is-Purelib: false`. The post-build file renaming is gone.

### Documentation

- `kriging`: documented the accepted `variogram_model` values and the
  `variogram_parameters` dictionary layout (`Linear` → Slope, Nugget;
  `Power` → Scale, Exponent, Nugget; `Gaussian` / `Spherical` / `Exponential` /
  `HoleEffect` → PSill, Range, Nugget).
- Documented the planar and spherical behaviour of every interpolation method.

## [3.0.6] - 2026

### Changed

- Wheels for CPython 3.12 – 3.15 on Windows x64 (`cp312` … `cp315`,
  `win_amd64`), built from `gma 3.0.x/` with `build_ext.py` + `run.py`.

### Notes

- `gma 3.0.x/gma` is Cythonised: every module is compiled to `.pyd` at build
  time and the `.py` sources are for development only.

## [3.0.0] - 2026

### Added

- Raster and vector I/O with a bundled GDAL/PROJ runtime (`gio`, `driver`).
- CRS, datum, ellipsoid and projection objects (`crs`, `carto`).
- Terrain and image tools: slope, aspect, TPI, TRI, roughness, hillshade, merge,
  mosaic, translate, orthorectification, pansharpen (`etools`).
- Spectral indices NDVI, EVI, NDWI, NDBI, TVDI (`rsvi`).
- Spatial interpolation — nearest, IDW, RBF, kriging (ordinary/universal),
  natural neighbour, ANUSPLIN-style thin-plate spline, polynomial trend and
  B-spline — each with a planar and a spherical branch (`smc.interp`).
- Spatial query and extraction: distance, area, coordinate transform, point
  extraction, zonal statistics (`smc.query`, `smc.extraction`).
- Reference evapotranspiration, drought and climate indices, trend tests, solar
  geometry (`climet`).
- Evaluation metrics, preprocessing, smoothing, stretching, correction and
  kernel aggregation (`math`).
