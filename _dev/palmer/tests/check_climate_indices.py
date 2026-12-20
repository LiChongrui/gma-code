# -*- coding: utf-8 -*-
"""Cross-check against climate_indices 3.4.0, the reference implementation."""

import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "tests"))
sys.path.insert(0, r"C:\Users\suppe\AppData\Local\Temp\bench_libs")

from indexes import PDSI, PHDI, PMDI, SCPDSI, ZIndex

from climate_indices.drought import palmer as ci_palmer

INCH = 25.4
START_YEAR = 1961
AWC_MM = 150.0


def make_series(seed=11, years=50, cells=1):
    rng = np.random.default_rng(seed)
    months = years * 12
    phase = 2.0 * np.pi * (np.arange(months) % 12) / 12.0
    base = rng.uniform(40.0, 90.0, (months, cells))
    pre = base * (1.0 + 0.6 * np.cos(phase)[:, None]) + rng.gamma(2.0, 15.0, (months, cells))
    pet = 40.0 + 45.0 * (1.0 - np.cos(phase))[:, None] + rng.normal(0.0, 4.0, (months, cells))
    return np.maximum(pre, 0.0), np.maximum(pet, 0.0)


def compare(name, mine, theirs):
    delta = np.abs(mine - theirs)
    both = np.isfinite(mine) & np.isfinite(theirs)
    finite_delta = delta[both]
    equal = np.isclose(mine, theirs, rtol=0.0, atol=1e-9, equal_nan=True)
    print("  %-6s max|d| %.3e  mean|d| %.3e  identical %6.2f%%"
          % (name, finite_delta.max() if finite_delta.size else np.nan,
             finite_delta.mean() if finite_delta.size else np.nan,
             100.0 * equal.mean()))
    return bool(equal.all())


def run_case(label, pre, pet, cal_start, cal_end, cells):
    print(label)
    years = pre.shape[0] // 12
    cal_start_year = START_YEAR + cal_start
    cal_end_year = START_YEAR + cal_end
    calibration = (cal_start, cal_end) if (cal_start, cal_end) != (0, years - 1) else None

    mine = {name: fn(pre, pet, AWC_MM, calibration=calibration)
            for name, fn in (("PDSI", PDSI), ("PHDI", PHDI), ("PMDI", PMDI), ("Z", ZIndex))}
    mine_sc = SCPDSI(pre, pet, AWC_MM, calibration=calibration)

    ok = True
    for cell in range(cells):
        their = ci_palmer.pdsi(
            pre[:, cell] / INCH, pet[:, cell] / INCH, AWC_MM / INCH,
            START_YEAR, cal_start_year, cal_end_year,
        )
        their_sc = ci_palmer.scpdsi(
            pre[:, cell] / INCH, pet[:, cell] / INCH, AWC_MM / INCH,
            START_YEAR, cal_start_year, cal_end_year,
        )
        for offset, name in enumerate(("PDSI", "PHDI", "PMDI", "Z")):
            ok &= compare("%s[%d]" % (name, cell), mine[name][:, cell], their[offset])
        ok &= compare("scPDSI[%d]" % cell, mine_sc[:, cell], their_sc[0])
    return ok


def main():
    pre, pet = make_series()
    years = pre.shape[0] // 12

    results = []
    results.append(run_case("single location, calibration = whole record",
                            pre, pet, 0, years - 1, 1))
    results.append(run_case("single location, calibration = 1966..2005",
                            pre, pet, 5, years - 6, 1))

    pre3, pet3 = make_series(seed=23, cells=3)
    results.append(run_case("three locations, calibration = whole record",
                            pre3, pet3, 0, years - 1, 3))

    print()
    print("all cases identical:", all(results))


if __name__ == "__main__":
    main()
