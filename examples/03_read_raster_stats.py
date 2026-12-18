"""Read a raster band as an array and report basic statistics.

Usage:
    python 03_read_raster_stats.py <raster.tif> [band]
"""

import sys

import numpy as np

import gma
from gma import gio


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 2

    band = int(argv[2]) if len(argv) > 2 else 1
    ds = gio.open_raster(argv[1])
    data = ds.to_numpy()
    arr = data[band - 1] if data.ndim == 3 else data

    valid = arr[np.isfinite(arr)]
    if ds.nodata is not None:
        valid = valid[valid != ds.nodata]

    print(f"file   : {argv[1]}")
    print(f"band   : {band} of {ds.shape[0]}")
    print(f"shape  : {arr.shape}")
    print(f"crs    : {ds.crs}")
    print(f"valid  : {valid.size} px ({valid.size / arr.size:.1%})")
    if valid.size:
        print(f"min/max: {valid.min():.3f} / {valid.max():.3f}")
        print(f"mean   : {valid.mean():.3f}")
        print(f"std    : {valid.std():.3f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
