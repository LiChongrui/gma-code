# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [Unreleased]

## [3.0.6.3a2] - 2026-12-24

Second alpha of the 3.0.6.3 line.

### Changed

- `carto.inres.MarkerPath` is now a catalog of marker classes rather than five
  methods of one instance. `Flower`, `Gear`, `Heart`, `Infinity`, `Pin`, `Spiral`
  and `Star` each declare their own parameters in `__init__` over
  `MarkerPathBase`, an instance is a matplotlib marker that still exposes
  `.vertices` and `.codes`, `str` gives the member name, and equal shapes merge in
  a geometry style. `Gear` takes `teeth`, `radius`, `inner` and `depth`; `Flower`
  is a cosine rosette so it still reads as a flower at map size. `MARKERS` and
  `register_marker` are the entry point for a shape written by hand.

- `carto.inres.MarkerGear` no longer takes a ring radius: normalising a path
  divides the radius out, so the parameter could never change the shape. `inner`
  and `depth` now read as fractions of the ring itself.

## [3.0.6.3a1] - 2026-12-21

First alpha of the 3.0.6.3 line, a preview of the appearance work.

### Added

- `carto.inres.MarkerPath` grew `Pin` and `Star` besides the five shapes, and the
  shapes became classes: `Flower`, `Gear`, `Heart`, `Infinity`, `Pin`, `Spiral` and
  `Star` each declare their own parameters in `__init__`, over a `MarkerPathBase` that
  keeps `size` and `rotate`. An instance is a matplotlib marker itself, so
  `pointmarkers` takes it directly, and it still exposes `.vertices` and `.codes`.
  `str`/`repr` give the member name, so the style table groups identical shapes and a
  legend reads `Heart` instead of a path repr.

- `carto.inres.register_marker(*markers, overwrite = False)` and `MARKERS` register a
  shape written by hand, and `pointmarkers = 'MarkerDiamond'` then resolves the name
  back to the class. `MarkerPathBase` is exported with them, which is all a custom
  shape needs.

- `Dataset.to_xarray(chunks = ...)` reads a raster in windows instead of loading it
  whole: the variable becomes a dask array whose blocks are fetched from the file
  only when computed. Sizes may be an int for every dimension, a tuple in variable
  order, a dict keyed by dimension name, or `'auto'`. dask is imported for this path
  only and stays optional; the eager path is unchanged and still needs xarray alone.

- `carto.inres.ScaleBar` grew six segmented bars besides `Ticks`: `Alternating`,
  `DoubleAlternating`, `Hollow`, `Stepped`, `Division` and `DoubleDivision`, after the
  ArcGIS Pro scale bar styles. All six share `height`, `divisions`, `subdivisions`,
  `colors`, `numbers` and `labels`; `marks` and `midpoint` tune the two line styles and
  `step` tunes `Stepped`. Only the first division is subdivided, as in most printed
  maps. `ScaleBarBase` is untouched; the shared segmentation lives in a private
  `_SegmentBar` base.

- `carto.inres.Composs` grew five compasses besides `Arrow`, `Star` and `Rose`:
  `Bullseye`, `Chevron`, `Cross`, `Dial` and `Needle`. `Bullseye` takes `rings` for the
  radii of its two outlines; `Dial` takes `ticks` (a multiple of 4) and `tick_size`,
  and returns the rim and the arrow in `base` with its ticks in `mark`. The catalog now
  has eight members, so a map picks a compass by shape instead of assembling one.

- `MapFrame.add_appearance(app_kwargs = ...)` and `MapAppearance(app_kwargs = ...)`
  pass constructor parameters to the appearance class, so
  `mf.add_appearance(inres.ScaleBar.Alternating, app_kwargs = {'divisions': 5})` works.
  Before, such keywords were silently dropped when a class or a registered name was
  given, and only an instance kept them.

- `gma.carto.appearance` is now a public module and the contract of every decoration.
  `MapAppearanceBase` holds `mtype`, the two default style tables and `build`, plus the
  `_frame_span_` helper that turns the footprint of an appearance into frame
  coordinates; `CompassBase` and `ScaleBarBase` build on it. `register_appearance`
  adds a class to `MAP_APPS`, so a class name works in `add_appearance` like a built-in
  one. `MAP_APPS`, `LineCollection`, `PolyCollection` and `PlotText` are exported with
  them, which is all a custom compass or scale bar needs. The site has a new page
  `carto/Appearance` with the contract and one worked example of each.

### Changed

- `inres.MarkerPath` is a catalog of classes rather than an instance of a factory of
  methods, the same shape as `Composs` and `ScaleBar`. `inres.MarkerPath.Heart(size = 2)`
  still returns the shape and `.vertices` still gives `(100, 2)`.
- `MarkerGear` parameters renamed: `n_teeth`, `outer_r`, `inner_r` and `tooth_depth`
  are now `teeth`, `inner` and `depth`, the last two read as fractions of the ring the
  teeth sit on. The old names are removed, not deprecated, and so is the ring radius:
  normalisation divides it out, so it could only ever be a parameter that does nothing.
- Every marker path is normalised to an extent of `size` from its centre, so the
  members keep their proportions. `size` no longer changes how large a point is drawn,
  since matplotlib resizes a custom marker to the marker box; `pointsizes` does.
- `MarkerFlower` is a cosine rosette instead of six wedges joined at the centre, so it
  reads as a flower at map size rather than a star with spokes.
- `ScaleBar.Normal1` renamed `ScaleBar.Ticks`, and the class `ScaleBarNormal1` renamed
  `ScaleBarTicks`, matching the other members whose catalog name is the class name
  without the `ScaleBar` prefix. The old name is removed, not deprecated.
- The scale bar `scale_height` parameter renamed `height`, and the misspelled
  `minor_ticks` key `'hight'` renamed `'height'`.
- `Composs.Normal1`, `Normal2` and `Normal3` renamed `CompassArrow`, `CompassStar` and
  `CompassRose`, with the catalog members `Composs.Arrow`, `Star` and `Rose`. Both the
  classes and the members follow the same rule as the scale bars, the name describes
  the shape instead of an ordinal. `MapFrame.add_appearance` defaults to `'CompassArrow'`.
  The old names are removed, not deprecated.
- `ScaleBarBase` takes `length` rather than `size` for the bar length, so the keyword
  `size` is free for the font size, as it already was for the compasses. Both families
  now read the text keywords of `TextStyles` the same way.
- `Layer.voronoj_diagram` renamed `voronoi_diagram`. The internal `ST_VoronojDiagram`
  is the GEOS function name and keeps its spelling.
- `ScaleBarAlternating`, `ScaleBarDoubleAlternating`, `ScaleBarHollow`,
  `ScaleBarStepped`, `ScaleBarDivision` and `ScaleBarDoubleDivision` declare their
  parameters in `__init__` instead of taking `**kwargs`, so the signature shows what
  each member accepts. The defaults are unchanged and every keyword that worked before
  still works.

### Removed

- `Dataset.stats`, use `Dataset.statistics`.
- `Band.get_statistics()`, use `Band.statistics()`.
- `Geometry.get_area()`, use `Geometry.calculate_area()`.
- `Geometry.get_length()`, use `Geometry.calculate_length()`.
- The misspelled `MapBoundary` members `targe_bounds`, `frame_in_targe` and
  `world_in_targe`. The class was never exported; `target_bounds`, `frame_in_target`
  and `world_in_target` stay.
- `gma.climet.thermo` and its seven entry points (`SaturationVaporPressure`,
  `VaporPressure`, `DewPoint`, `RelativeHumidity`, `WetBulbTemperature`,
  `PotentialTemperature`, `LCL`). The engine under `gma._algos.climet.thermo` is
  kept as a private module; nothing in `gma.climet` exposes it.

These four aliases only ever said "Deprecated" in their docstring and never raised a
warning, so code using them now fails with `AttributeError` instead of drifting along.

### Fixed

- The direction text of every `carto.inres.Composs` member is now centred on the
  vertical axis of its shape. The glyph path was placed with its left edge on the axis,
  so `Cross`, `Needle` and `Chevron` carried the label half a character to the right;
  `Arrow`, `Star`, `Rose`, `Bullseye` and `Dial` already centred it and are unchanged.
- The `Members` heading of the `carto.inres.Composs`, `carto.inres.ScaleBar`,
  `carto.inres.MarkerPath`, `WorldLayer` and `WorldDataset` docstrings ran into the
  first entry on one line, so `help()` showed `Members -------- Arrow: ...`. All five
  are a heading again, with the entries under it.
- The `WorldDataset.NaturalEarth` docstring broke a word into `n atural earth`.

### Packaging

- The wheel metadata follows PEP 639: `License-Expression: MIT` replaces the free
  text license field, a `LICENSE` file travels in the wheel, and keywords, project
  URLs and classifiers are filled in, so the current PyPI page renders without the
  deprecated fields.
- `README.rst` is rewritten for that page: docutils directives only, so every code
  block is a code block on PyPI rather than an unknown directive, and the text now
  leads with the geographic side and the cartography, the meteorology follows.

## [3.0.6.2] - 2026-12-20

### Added

- `carto` graded rendering: a vector layer can be filled by classes of a field,
  with `quantile`, `equal`, `jenks` and `unique` breaks. Defaults live in
  `Carto.vector.classed.*` (`quantile`, 5 classes, `YlOrRd`).
- `carto` label de-overlap: `labels(avoid = True)` moves labels off one another
  and off the frame. Radii, padding and the dedupe grid are the `avoid.*` keys
  under `Carto`.
- `carto` decorations stack: `add_graticule` and `add_appearance` keep every
  call instead of replacing the previous one, the same way layers behave.

- `climet` distribution `GLO`, the generalized logistic of Hosking (1997), usable
  wherever a distribution name is accepted (`SPI`, `SPEI`, `SWAP`). Parameters
  are estimated in closed form from L-moments (`LMOM`) or by maximum likelihood
  (`MLE`, optimized internally since scipy has no such distribution). `Fisk` is
  its restricted case at shape `k = -1 / beta` and covers only one sign of
  skewness; `GLO` covers both. Against `climate_indices` (which uses the same
  Hosking distribution) `SPEI` agrees to `3e-13` at `scale=3`.

### Changed

- `carto` graticule tick labels are placed from the frame boundary the tick
  starts on rather than from the bounding rectangle: on a near-vertical edge the
  label is centred along the edge and pushed outward, on a near-horizontal edge
  the other way round, and at a corner both axes point outward. Labels no longer
  land on curved frame edges or in the corners.
- `_algos.core.dtypes` builds its code lookup tables once at import
  (`_first_by_code_`) instead of walking `dir()` on every call.
- `climet` distribution `LogLogistic` renamed `Fisk`: the implementation is the
  three-parameter log-logistic, `F(x) = 1 / (1 + (alpha / (x - gamma1)) ** beta)`,
  not the generalized logistic it was named after. `SPEI` now defaults to
  `distribution='Fisk'`. The old name is kept as an alias through the new
  `DistributionBase.aliases` mechanism, so `'LogLogistic'` still resolves and
  returns identical results.

### Fixed

- `Gamma.cdf` turned zero-precipitation points into `nan` before evaluating the
  CDF, which swallowed the zero-mass mixing term and made `SPI` return `nan` for
  every series containing zeros. Zeros now enter the mixture as `F = 0`
  directly; non-zero points are unchanged bit for bit, and zero points match
  `climate_indices` exactly.
- A series with no positive value at all (fully dry station) no longer returns a
  misleading `+3.29`: the parameters are undefined, so the result stays `nan`.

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
