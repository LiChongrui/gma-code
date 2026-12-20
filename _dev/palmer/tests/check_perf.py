# -*- coding: utf-8 -*-
"""Timing and memory against climate_indices, at the sizes a climate study uses."""

import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "tests"))
sys.path.insert(0, r"C:\Users\suppe\AppData\Local\Temp\bench_libs")

from indexes import PDSI, SCPDSI

from climate_indices.drought import palmer as ci_palmer

INCH = 25.4
START_YEAR = 1961
AWC_MM = 150.0
YEARS = 50


def make_series(seed=11, cells=1):
    rng = np.random.default_rng(seed)
    months = YEARS * 12
    phase = 2.0 * np.pi * (np.arange(months) % 12) / 12.0
    pre = rng.uniform(40.0, 90.0, (months, cells)) * (1.0 + 0.6 * np.cos(phase))[:, None]
    pre += rng.gamma(2.0, 15.0, (months, cells))
    pet = 40.0 + 45.0 * (1.0 - np.cos(phase))[:, None] + rng.normal(0.0, 4.0, (months, cells))
    return np.maximum(pre, 0.0), np.maximum(pet, 0.0)


def timeit(fn, repeat=3):
    best = float("inf")
    for _ in range(repeat):
        start = time.perf_counter()
        fn()
        best = min(best, time.perf_counter() - start)
    return best * 1000.0


def main():
    import platform

    print("python %s, numpy %s, %d cores" % (platform.python_version(), np.__version__, os.cpu_count()))

    ## 先热一次，避免把 numpy 与解释器的首次调用算进最小的一组
    warm_pre, warm_pet = make_series(cells=1)
    PDSI(warm_pre, warm_pet, AWC_MM)
    SCPDSI(warm_pre, warm_pet, AWC_MM)

    print("%-9s %-12s %10s %10s %8s" % ("cells", "index", "gma (ms)", "ci (ms)", "speedup"))
    for cells in (1, 10, 50, 200, 500, 1000, 2000):
        pre, pet = make_series(cells=cells)
        final_year = START_YEAR + YEARS - 1

        ## The reference reads a spatial block only as three dimensions
        ## (time, rows, columns) and only for the standard family; its
        ## self-calibrating variant runs one location at a time by design.
        def blocked(values):
            return values.reshape(-1, cells, 1) if cells > 1 else values.reshape(-1)

        def theirs_standard():
            return ci_palmer.pdsi(blocked(pre) / INCH, blocked(pet) / INCH, AWC_MM / INCH,
                                   START_YEAR, START_YEAR, final_year)[0]

        def theirs_selfcalibrated():
            return np.column_stack([
                ci_palmer.scpdsi(pre[:, c] / INCH, pet[:, c] / INCH, AWC_MM / INCH,
                                 START_YEAR, START_YEAR, final_year)[0]
                for c in range(cells)
            ])

        for name, mine_fn, theirs_fn in (
            ("PDSI", lambda: PDSI(pre, pet, AWC_MM), theirs_standard),
            ("scPDSI", lambda: SCPDSI(pre, pet, AWC_MM), theirs_selfcalibrated),
        ):
            mine = timeit(mine_fn)

            ## 两千站时参考库要跑好几分钟，只报本包的数
            if cells > 1000:
                print("%-9d %-12s %10.1f %10s %8s" % (cells, name, mine, "-", "-"))
                continue

            theirs = timeit(theirs_fn, repeat=1 if cells > 50 else 3)
            print("%-9d %-12s %10.1f %10.1f %7.2fx" % (cells, name, mine, theirs, theirs / mine))

    ## 标准族四个成员由同一趟递推算得，一次 calculate 就全拿到
    pre, pet = make_series(cells=10)

    from gmapalmer import PalmersBase

    family = timeit(lambda: PalmersBase(pre, pet, AWC_MM).calculate())
    single = timeit(lambda: PDSI(pre, pet, AWC_MM))
    print()
    print("family of four %.1f ms; a single member %.1f ms, same pass" % (family, single))

    peak = None
    try:
        import psutil

        peak = psutil.Process().memory_info().rss / 1024.0 / 1024.0
    except ImportError:
        pass
    if peak is not None:
        print("resident set of this process: %.0f MB" % peak)


if __name__ == "__main__":
    main()
