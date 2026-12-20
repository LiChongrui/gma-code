# -*- coding: utf-8 -*-
"""探测：wells_recursion_block 与 wells_recursion 的对拍与计时。"""

import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)

from gmapalmer.recursion import _Factors, wells_recursion, wells_recursion_block  # noqa: E402


def series(months, seed):
    rng = np.random.default_rng(seed)
    phase = 2.0 * np.pi * (np.arange(months) % 12) / 12.0

    return 3.0 * np.cos(phase) + rng.standard_normal(months)


def main():
    months = 600
    factors = _Factors(0.3093, 2.691, 0.3093, 2.691, wells = True)

    print("identity")

    for seed in (1, 2, 3):
        block = np.stack([series(months, seed + step) for step in range(6)], axis = 1)
        block[100:140, 2] = np.nan
        block[:, 4] = -2.0

        got = wells_recursion_block(block, factors)

        for column in range(block.shape[1]):
            want = wells_recursion(block[:, column], factors)

            for name, mine, theirs in zip(("pdsi", "phdi", "pmdi"), got, want):
                worst = np.nanmax(np.abs(mine[:, column] - theirs)) if np.isfinite(theirs).any() else 0.0
                assert worst == 0.0 or worst < 1e-12, (seed, column, name, worst)

        print("  seed %d  ok" % seed)

    print("mixed factors")

    mixed = [factors] * 6
    mixed[1] = _Factors(0.25, 3.1, 0.2, 2.2, wells = True)
    mixed[3] = _Factors(0.4, 2.0, 0.35, 1.8, wells = True)

    block = np.stack([series(months, 21 + step) for step in range(6)], axis = 1)
    got = wells_recursion_block(block, mixed)

    for column in range(6):
        want = wells_recursion(block[:, column], mixed[column])
        worst = np.nanmax(np.abs(got[0][:, column] - want[0]))
        assert worst < 1e-12, (column, worst)

    print("  per-location factors  ok")

    print("timing")
    print("  %6s %12s %12s %8s" % ("cells", "scalar ms", "block ms", "ratio"))

    for cells in (1, 10, 50, 200, 500, 1000, 2000):
        block = np.stack([series(months, 7 + step) for step in range(cells)], axis = 1)

        start = time.perf_counter()
        for column in range(cells):
            wells_recursion(block[:, column], factors, trace = False)
        scalar_ms = (time.perf_counter() - start) * 1000.0

        best = float("inf")

        for _ in range(2):
            start = time.perf_counter()
            wells_recursion_block(block, factors, trace = False)
            best = min(best, (time.perf_counter() - start) * 1000.0)

        print("  %6d %12.1f %12.1f %8.2f" % (cells, scalar_ms, best, scalar_ms / best))


if __name__ == "__main__":
    main()
