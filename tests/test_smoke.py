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
from gma import carto, gio, smc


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
    ds = carto.Dataset(res.data, crs=4326, geo_transform=res.geo_transform)

    out = tmp_path / "idw.tif"
    ds.to_file(str(out))
    assert out.exists() and out.stat().st_size > 0

    back = gio.open_raster(str(out))
    assert back.shape == (1, 20, 20)
    assert np.allclose(back.to_numpy()[0], res.data, equal_nan=True)
