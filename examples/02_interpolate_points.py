"""Interpolate scattered station values onto a grid and save a GeoTIFF.

Runs on synthetic data, so no input files are needed.

Usage:
    python 02_interpolate_points.py [method]     # idw (default), nearest, rbf,
                                                 # kriging, natural_neighbor,
                                                 # trend, b_spline
"""

import sys

import numpy as np

import gma
from gma import carto, smc

METHODS = {
    "nearest": smc.interp.nearest,
    "idw": smc.interp.idw,
    "rbf": smc.interp.rbf,
    "kriging": smc.interp.kriging,
    "natural_neighbor": smc.interp.natural_neighbor,
    "trend": smc.interp.trend,
    "b_spline": smc.interp.b_spline,
}


def demo_points(n=80, seed=1):
    """Station-like points over a 10° x 10° window, value = f(lat) + noise."""
    rng = np.random.default_rng(seed)
    lon = rng.uniform(100.0, 110.0, n)
    lat = rng.uniform(30.0, 40.0, n)
    values = 20.0 - 0.8 * (lat - 30.0) + rng.normal(0.0, 0.5, n)
    return np.column_stack([lon, lat]), values


def main(argv):
    name = argv[1] if len(argv) > 1 else "idw"
    if name not in METHODS:
        print(f"unknown method {name!r}; choose from: {', '.join(METHODS)}")
        return 2

    points, values = demo_points()
    res = METHODS[name](
        points,
        values,
        bounds=(100, 30, 110, 40),   # left, bottom, right, top
        resolution=0.05,             # degrees, because crs=4326
        crs=4326,
    )

    grid = carto.Dataset(res.data, crs=4326, geo_transform=res.geo_transform)
    out = f"{name}.tif"
    grid.to_file(out)

    print(f"{name}: {grid.shape} grid -> {out}")
    print(f"range : {np.nanmin(res.data):.2f} .. {np.nanmax(res.data):.2f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
