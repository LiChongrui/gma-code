"""Derive slope from a DEM and print the grid metadata.

Usage:
    python 01_slope_from_dem.py <dem.tif> [slope.tif]
"""

import sys

import gma
from gma import etools, gio


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 2

    src = argv[1]
    dst = argv[2] if len(argv) > 2 else "slope.tif"

    etools.slope(src, dst)                  # Horn, degrees by default
    ds = gio.open_raster(dst)

    bands, rows, cols = ds.shape
    x_res, y_res = ds.resolution
    print(f"slope written to {dst}")
    print(f"grid  : {rows} x {cols}, {bands} band(s)")
    print(f"pixel : {x_res} x {y_res}")
    print(f"crs   : {ds.crs}")
    print(f"nodata: {ds.nodata}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
