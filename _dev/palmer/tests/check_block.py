# -*- coding: utf-8 -*-
"""整块推进与逐站循环在整包层面的一致性。

站点数跨过门槛后 _calc_ 改走向量化分支。把门槛临时抬高，同一批数据再逐站算一遍，
两边的四个输出必须相同。
"""

import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)

from gmapalmer import PalmersBase, ScpdsiBase  # noqa: E402
from gmapalmer import palmer as palmer_module  # noqa: E402

MONTHS = 600
FAMILY_CELLS = 600
SCPDSI_CELLS = 1300
AWC_MM = 150.0


def make(cells, seed = 5):
    rng = np.random.default_rng(seed)
    phase = 2.0 * np.pi * (np.arange(MONTHS) % 12) / 12.0
    pre = rng.uniform(40.0, 90.0, (MONTHS, cells)) * (1.0 + 0.6 * np.cos(phase))[:, None]
    pre += rng.gamma(2.0, 15.0, (MONTHS, cells))
    pet = 40.0 + 45.0 * (1.0 - np.cos(phase))[:, None] + rng.normal(0.0, 4.0, (MONTHS, cells))

    ## 留几列缺测，覆盖标定不完整的站被整块跳过的那条路径
    pre[10:20, 3] = np.nan
    pet[10:20, 3] = np.nan

    return np.maximum(pre, 0.0), np.maximum(pet, 0.0)


def scalar_result(builder, pre, pet):
    original = palmer_module.BLOCK_MIN_CELLS
    original_wells = palmer_module.WELLS_BLOCK_MIN_CELLS

    palmer_module.BLOCK_MIN_CELLS = 10 ** 9
    palmer_module.WELLS_BLOCK_MIN_CELLS = 10 ** 9

    try:
        return builder(pre, pet, AWC_MM)
    finally:
        palmer_module.BLOCK_MIN_CELLS = original
        palmer_module.WELLS_BLOCK_MIN_CELLS = original_wells


def compare(name, blocked, stepped):
    worst = 0.0

    for key in blocked:
        difference = np.abs(np.asarray(blocked[key]) - np.asarray(stepped[key]))
        worst = max(worst, float(np.nanmax(difference)) if np.isfinite(difference).any() else 0.0)

    print("  %-8s max|d| %.3e  identical %s" % (name, worst, worst == 0.0))
    assert worst == 0.0, name


def main():
    pre, pet = make(FAMILY_CELLS)

    print("standard family, %d cells" % FAMILY_CELLS)
    blocked = PalmersBase(pre, pet, AWC_MM).calculate()
    compare("family", blocked, scalar_result(lambda a, b, c: PalmersBase(a, b, c).calculate(), pre, pet))

    pre, pet = make(SCPDSI_CELLS, seed = 9)

    print("self-calibrated, %d cells" % SCPDSI_CELLS)
    blocked = ScpdsiBase(pre, pet, AWC_MM).calculate()
    compare("scpdsi", {"scPDSI": blocked}, scalar_result(lambda a, b, c: {"scPDSI": ScpdsiBase(a, b, c).calculate()}, pre, pet))

    print("OK")


if __name__ == "__main__":
    main()
