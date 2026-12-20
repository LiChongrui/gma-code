# -*- coding: utf-8 -*-
"""探测：pdi_recursion_block 与 pdi_recursion 的对拍与大站点计时。

这里用的是合成的平滑序列，待定的旱涝期短，两百站上下两条路线打平，再往上才赚
（500 站约 1.9 倍，2000 站约 4 倍）。真实降水序列的待定期长得多，回溯逐层摊开，
拐点推到五百站，一千站约 1.6 倍。保留此脚本以便复核这条曲线。
"""

import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)

from gmapalmer.recursion import palmer_factors, pdi_recursion, pdi_recursion_block  # noqa: E402


def series(months, seed):
    rng = np.random.default_rng(seed)
    phase = 2.0 * np.pi * (np.arange(months) % 12) / 12.0

    return 3.0 * np.cos(phase) + rng.standard_normal(months)


def main():
    months = 600
    factors = palmer_factors()

    print("identity")
    for seed in (1, 2, 3):
        block = np.stack([series(months, seed + step) for step in range(6)], axis = 1)
        block[100:140, 2] = np.nan
        block[:, 4] = -2.0

        got = pdi_recursion_block(block, factors)

        for column in range(block.shape[1]):
            want = pdi_recursion(block[:, column], factors)

            for name, mine, theirs in zip(("pdsi", "phdi", "pmdi"), got, want):
                worst = np.nanmax(np.abs(mine[:, column] - theirs)) if np.isfinite(theirs).any() else 0.0
                assert worst == 0.0 or worst < 1e-12, (seed, column, name, worst)

        print("  seed %d  ok" % seed)

    print("timing")
    print("  %6s %12s %12s %8s %10s" % ("cells", "scalar ms", "block ms", "ratio", "block MB"))

    for cells in (1, 10, 50, 200, 500, 1000, 2000):
        block = np.stack([series(months, 7 + step) for step in range(cells)], axis = 1)

        def scalar():
            out = np.empty((months, cells))

            for column in range(cells):
                out[:, column] = pdi_recursion(block[:, column], factors)[0]

            return out

        pdi_recursion_block(block[:, :1], factors)

        start = time.perf_counter()
        scalar()
        scalar_ms = (time.perf_counter() - start) * 1000.0

        best = float("inf")

        for _ in range(3 if cells <= 200 else 2):
            start = time.perf_counter()
            pdi_recursion_block(block, factors)
            best = min(best, (time.perf_counter() - start) * 1000.0)

        ## 账目矩阵按 (月份, 站点) 铺开，峰值随站数线增长
        peak = months * cells * 8.0 * 7 / 1024.0 / 1024.0

        print("  %6d %12.1f %12.1f %8.2f %10.1f" % (cells, scalar_ms, best, scalar_ms / best, peak))


if __name__ == "__main__":
    main()
