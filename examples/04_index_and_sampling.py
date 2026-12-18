"""Spectral index + point sampling: two things that usually start a workflow.

The bands are synthesised from a DEM so the script runs without input files;
replace ``read_bands`` with your own red/nir paths for real data.

Usage:
    python 04_index_and_sampling.py <dem.tif>
"""

import sys

import numpy as np

import gma
from gma import gio, rsvi, smc


def read_bands(dem_path):
    """Fake a red/NIR pair from elevation, keeping the grid geometry.

    The two bands respond differently with height, so NDVI varies instead of
    collapsing to a constant.
    """
    dem = gio.open_raster(dem_path)
    elev = dem.to_numpy()[0].astype("float32")
    red = np.clip(elev * 0.55, 0, None)
    nir = np.clip(elev * 1.5 * (1.0 + 0.15 * np.tanh((elev - 1800.0) / 300.0)), 0, None)
    return dem, red, nir


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 2

    dem, red, nir = read_bands(argv[1])
    ndvi = rsvi.NDVI(red, nir)
    print(f"NDVI  : {np.nanmin(ndvi):.3f} .. {np.nanmax(ndvi):.3f}")

    # sample the raster at five points spread over the grid (raster CRS)
    left, bottom, right, top = dem.bounds
    xs = np.linspace(left + 1000, right - 1000, 5)
    ys = np.linspace(bottom + 1000, top - 1000, 5)
    points = np.column_stack([xs, ys])

    table = smc.extraction.extract_values(points, dem)
    print(table.head())
    print(f"sampled {len(table)} points")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
