"""Smoke tests that run against an installed gma.

Kept deliberately small — a few dozen points and 20x20 grids — and forgiving
about exact values, since several methods depend on BLAS/thread behaviour.
Features that exist only in the development tree are skipped when the installed
build does not expose them, so the same file works for released wheels.
"""

import importlib
import inspect

import numpy as np
import pytest

import gma
from gma import gio, smc


def make_points(n=40, seed=0):
    rng = np.random.default_rng(seed)
    points = np.column_stack([rng.uniform(100.0, 110.0, n), rng.uniform(30.0, 40.0, n)])
    values = 20.0 - 0.8 * (points[:, 1] - 30.0) + rng.normal(0.0, 0.5, n)
    return points, values


def supports_bounds(func):
    return "bounds" in inspect.signature(func).parameters


def test_version_is_exposed():
    assert isinstance(gma.__version__, str) and gma.__version__ not in ("", "unknown")


def test_public_modules_are_reachable():
    # Submodules are not imported by `import gma`; they must still resolve.
    for name in ("gio", "carto", "crs", "driver", "etools", "rsvi", "smc", "climet", "math"):
        assert importlib.import_module(f"gma.{name}") is not None, name
    assert callable(gio.open_raster)
    assert set(("interp", "query", "extraction")) <= set(dir(smc))


def test_idw_grid_geometry():
    points, values = make_points()
    res = smc.interp.idw(points, values, bounds=(100, 30, 110, 40), resolution=0.5, crs=4326)

    assert res.data.shape == (20, 20)
    assert np.isfinite(res.data).all()
    assert res.geo_transform[0] == pytest.approx(100.0)
    assert res.geo_transform[1] == pytest.approx(0.5)
    assert res.geo_transform[3] == pytest.approx(40.0)
    assert 0 < res.data.min() < res.data.max() < 30


@pytest.mark.skipif(
    not supports_bounds(smc.interp.natural_neighbor),
    reason="natural_neighbor(bounds=...) only exists in the development tree",
)
def test_natural_neighbor_honours_bounds():
    points, values = make_points()
    tight = smc.interp.natural_neighbor(
        points, values, bounds=(102, 32, 108, 38), resolution=0.5, crs=4326
    )
    assert tight.data.shape == (12, 12)

    derived = smc.interp.natural_neighbor(points, values, resolution=0.5, crs=4326)
    assert derived.data.ndim == 2
    assert derived.data.shape != tight.data.shape


@pytest.mark.skipif(
    "n_neighbors" not in inspect.signature(smc.interp.idw).parameters,
    reason="n_neighbors only exists in the development tree",
)
def test_n_neighbors_and_old_name_agree():
    points, values = make_points()
    new = smc.interp.idw(points, values, resolution=0.5, crs=4326, n_neighbors=6)
    with pytest.warns(DeprecationWarning):
        old = smc.interp.idw(points, values, resolution=0.5, crs=4326, search_radius=6)
    assert np.allclose(new.data, old.data, equal_nan=True)


def test_methods_run_in_both_modes():
    """Every planar/spherical branch returns a grid.

    ANUSPLIN is left to scripted runs: its knot search makes it too slow for a
    smoke test.
    """
    points, values = make_points(60, seed=1)
    planar = points * 111_000.0  # metres, as if in a projected CRS

    methods = [
        smc.interp.nearest,
        smc.interp.idw,
        smc.interp.rbf,
        smc.interp.kriging,
        smc.interp.natural_neighbor,
        smc.interp.trend,
        smc.interp.b_spline,
    ]
    for func in methods:
        planar_res = func(planar, values, resolution=2000.0, crs=3857)
        sphere_res = func(points, values, resolution=0.2, crs=4326)
        assert planar_res.data.ndim == 2, func.__name__
        assert sphere_res.data.ndim == 2, func.__name__
        assert np.isfinite(sphere_res.data).any(), func.__name__


def test_dataset_roundtrip(tmp_path):
    points, values = make_points()
    res = smc.interp.idw(points, values, bounds=(100, 30, 110, 40), resolution=0.5, crs=4326)
    ds = gio.Dataset(res.data, crs=4326, geo_transform=res.geo_transform)

    out = tmp_path / "idw.tif"
    ds.to_file(str(out))
    assert out.exists() and out.stat().st_size > 0

    back = gio.open_raster(str(out))
    assert back.shape == (1, 20, 20)
    assert np.allclose(back.to_numpy()[0], res.data, equal_nan=True)


def _multiband_source(tmp_path):
    """Write a three-band raster whose first band carries nodata."""
    rng = np.random.default_rng(3)
    stack = rng.integers(1, 500, (3, 20, 20)).astype("int16")
    stack[0, :4, :4] = -9999
    path = tmp_path / "mb.tif"
    gio.Dataset(stack, crs=4326, geo_transform=(100.0, 0.05, 0.0, 40.0, 0.0, -0.05),
                nodata=-9999).to_file(str(path))
    return str(path), stack


@pytest.mark.skipif(
    "chunks" not in inspect.signature(gio.Dataset.to_xarray).parameters,
    reason="chunks= only exists in the development tree",
)
def test_to_xarray_matches_eager(tmp_path):
    pytest.importorskip("dask")
    pytest.importorskip("xarray")
    path, stack = _multiband_source(tmp_path)
    ds = gio.open_raster(path)

    eager = ds.to_xarray(mask=True, band_dim="band", y_dim="y", x_dim="x")
    lazy = ds.to_xarray(mask=True, band_dim="band", y_dim="y", x_dim="x", chunks=8)

    assert lazy["data"].chunks is not None
    assert np.array_equal(lazy["data"].compute().values,
                          eager["data"].values, equal_nan=True)
    assert tuple(lazy["data"].shape) == stack.shape


@pytest.mark.skipif(
    "chunks" not in inspect.signature(gio.Dataset.to_xarray).parameters,
    reason="chunks= only exists in the development tree",
)
def test_to_xarray_chunks_are_lazy(tmp_path):
    pytest.importorskip("dask")
    pytest.importorskip("xarray")
    path, _ = _multiband_source(tmp_path)
    ds = gio.open_raster(path)

    calls = []
    original = type(ds).to_numpy

    def counting(self, *args, **kwargs):
        calls.append(args)
        return original(self, *args, **kwargs)

    type(ds).to_numpy = counting
    try:
        lazy = ds.to_xarray(band_dim="band", y_dim="y", x_dim="x", chunks={"y": 5, "x": 5})
        assert calls == [], "construction must not touch the file"
        lazy["data"].isel(y=slice(0, 5), x=slice(0, 5)).compute()
        assert len(calls) == 1, "one read per spatial chunk"
    finally:
        type(ds).to_numpy = original


@pytest.mark.skipif(
    "chunks" not in inspect.signature(gio.Dataset.to_xarray).parameters,
    reason="chunks= only exists in the development tree",
)
def test_to_xarray_chunks_rejects_bad_values(tmp_path):
    path, _ = _multiband_source(tmp_path)
    ds = gio.open_raster(path)

    with pytest.raises(Exception):
        ds.to_xarray(band_dim="band", y_dim="y", x_dim="x", chunks=0)
    with pytest.raises(Exception):
        ds.to_xarray(band_dim="band", y_dim="y", x_dim="x", chunks=(4, 4))


def _stub_frame(left=93.9, bottom=39.4, right=94.4, top=39.65):
    class _Ax:
        def get_xlim(self):
            return (left, right)

        def get_ylim(self):
            return (bottom, top)

    class _Frame:
        ax = _Ax()
        crs = "EPSG:4326"

    return _Frame()


BAR_NAMES = ("Ticks", "Alternating", "DoubleAlternating", "Hollow", "Stepped",
             "Division", "DoubleDivision")


def test_scale_bar_catalog_names():
    from gma.carto import inres

    for name in BAR_NAMES:
        app = getattr(inres.ScaleBar, name)
        assert app.__name__ == f"ScaleBar{name}"
    assert not hasattr(inres.ScaleBar, "Normal1")


def test_scale_bar_styles_build():
    from gma.carto import inres

    for name in BAR_NAMES:
        app = getattr(inres.ScaleBar, name)(map_frame=_stub_frame())
        items = app.build()
        assert items["label"], name
        assert items["unit"].s == "km", name
        assert ("main" in items) or ("fill" in items), name


def test_scale_bar_divisions_and_labels():
    from gma.carto import inres

    app = inres.ScaleBar.Alternating(map_frame=_stub_frame(), divisions=4,
                                     subdivisions=2, decimals=0)
    items = app.build()

    assert len(items["fill"]._paths) == 5
    assert len(items["label"]) == 6
    assert items["label"][0].s == "0"
    assert float(items["label"][-1].s) == pytest.approx(13, abs = 1)

    app = inres.ScaleBar.Alternating(map_frame=_stub_frame(), divisions=4,
                                     numbers="ends")
    assert len(app.build()["label"]) == 2


def test_scale_bar_rejects_bad_values():
    from gma.carto import inres

    for bad in ({"divisions": 0}, {"subdivisions": -1},
                {"colors": ("black",)}, {"numbers": "all"},
                {"labels": "top"}):
        with pytest.raises(Exception):
            inres.ScaleBar.Alternating(map_frame=_stub_frame(), **bad)


def test_scale_bar_skips_empty_collections():
    from gma.carto import inres

    items = inres.ScaleBar.Hollow(map_frame=_stub_frame(),
                                  divisions=1).build()
    assert "main" not in items

    items = inres.ScaleBar.DoubleDivision(map_frame=_stub_frame(),
                                          divisions=5).build()
    assert "minor" not in items
    assert len(items["main"]._paths) == 2 + 6


def test_map_appearance_forwards_app_kwargs():
    from gma.carto import inres
    from gma._algos.carto.appearance import MapAppearance

    ma = MapAppearance(inres.ScaleBar.Alternating, _stub_frame(), size=0.4,
                       app_kwargs={"unit": "m", "divisions": 5})

    assert ma._ma._unit == "m"
    assert ma._ma._divisions == 5
    assert ma.name == "ScaleBarAlternating"


COMPASS_NAMES = ("Arrow", "Bullseye", "Chevron", "Cross", "Dial", "Needle", "Rose",
                 "Star")


def test_compass_catalog_names():
    from gma.carto import appearance, inres

    for name in COMPASS_NAMES:
        app = getattr(inres.Composs, name)
        assert app.__name__ == f"Compass{name}"
        assert issubclass(app, appearance.MapAppearanceBase)
        assert app.mtype == "compass"

    for old in ("Normal1", "Normal2", "Normal3"):
        assert not hasattr(inres.Composs, old)


def test_compass_styles_build():
    from gma.carto import appearance, inres

    counts = {"Arrow": 3, "Bullseye": 4, "Chevron": 2, "Cross": 5, "Needle": 4,
              "Rose": 6, "Star": 3}
    for name, count in counts.items():
        app = getattr(inres.Composs, name)(map_frame=_stub_frame())
        norths = app.build()
        assert isinstance(norths, appearance.PolyCollection), name
        assert len(norths._paths) == count, name

        facecolors = app._def_geom_style["base"]["facecolors"]
        if not isinstance(facecolors, str):
            assert len(facecolors) == count, name


def test_compass_dial_groups():
    from gma.carto import appearance, inres

    app = inres.Composs.Dial(map_frame=_stub_frame())
    groups = app.build()
    assert sorted(groups) == ["base", "mark"]
    assert isinstance(groups["base"], appearance.PolyCollection)
    assert isinstance(groups["mark"], appearance.LineCollection)
    assert len(groups["base"]._paths) == 3
    assert len(groups["mark"]._paths) == 12

    with pytest.raises(Exception):
        inres.Composs.Dial(ticks=10)

    assert len(inres.Composs.Dial(ticks=16).build()["mark"]._paths) == 16


def test_compass_bullseye_rings():
    from gma.carto import inres

    app = inres.Composs.Bullseye(map_frame=_stub_frame())
    assert list(app._rings) == [1.0, 0.72]
    assert len(app.build()._paths) == 4

    narrow = inres.Composs.Bullseye(rings=(1.0, 0.5)).build()
    assert len(narrow._paths) == 4


def test_compass_rose_labels():
    from gma.carto import inres

    app = inres.Composs.Rose()
    assert app._texts == ["N", "W", "S", "E"]
    assert len(app._def_geom_style["base"]["facecolors"]) == 6

    app = inres.Composs.Rose(texts="N")
    assert len(app._texts) == 4
    assert len(app.build()._paths) == 6


def test_compass_text_centred():
    """方位文字要落在竖直轴线上，除 Rose 外的图形左右对称。"""
    from gma.carto import inres

    for name in ("Arrow", "Bullseye", "Chevron", "Cross", "Dial", "Needle", "Star"):
        norths = getattr(inres.Composs, name)().build()
        paths = norths._paths if hasattr(norths, "_paths") else norths["base"]._paths
        verts = np.concatenate([np.asarray(p.vertices) for p in paths])
        xs = verts[:, 0]

        text = np.asarray(paths[0].vertices)
        tex = text[:, 0]

        assert abs((tex.max() + tex.min()) / 2
                   - (xs.max() + xs.min()) / 2) < 1e-9, name


def test_appearance_base_is_shared():
    from gma.carto import appearance, inres
    from gma._algos.carto.appearance import ScaleBarBase

    assert issubclass(ScaleBarBase, appearance.MapAppearanceBase)
    assert issubclass(inres.Composs.Arrow, appearance.MapAppearanceBase)

    with pytest.raises(NotImplementedError):
        appearance.MapAppearanceBase().build()
    assert appearance.MapAppearanceBase().mtype == "custom"


def test_register_appearance():
    import matplotlib.path as mpath

    from gma.carto import appearance, inres

    class CompassTick(appearance.MapAppearanceBase):
        mtype = "compass"

        def build(self):
            norths = appearance.PolyCollection()
            norths._paths = [mpath.Path([(0, 0), (1, 1)], [1, 2])]
            return norths

    assert appearance.register_appearance(CompassTick) == ("CompassTick",)
    assert appearance.MAP_APPS["CompassTick"] is CompassTick

    ma = appearance.MapAppearance("CompassTick", _stub_frame(), size=0.1)
    assert ma.name == "CompassTick"
    assert ma.mtype == "compass"

    for bad in (object(), "CompassArrow", type("NoBuild", (), {})):
        with pytest.raises(Exception):
            appearance.register_appearance(bad)

    shadow = type("CompassArrow", (appearance.MapAppearanceBase,),
                  {"build": lambda self: None})
    with pytest.raises(Exception):
        appearance.register_appearance(shadow)
    assert appearance.register_appearance(shadow, overwrite=True) == ("CompassArrow",)
    assert appearance.MAP_APPS["CompassArrow"] is shadow

    assert appearance.register_appearance(inres.Composs.Arrow,
                                          overwrite=True) == ("CompassArrow",)
    assert appearance.MAP_APPS["CompassArrow"] is inres.Composs.Arrow

