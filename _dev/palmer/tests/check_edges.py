# -*- coding: utf-8 -*-
"""Edge cases: missing months, short records, small soil capacity, padded years."""

import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "tests"))
sys.path.insert(0, r"C:\Users\suppe\AppData\Local\Temp\bench_libs")

from indexes import PDSI

from climate_indices.drought import palmer as ci_palmer

INCH = 25.4
START_YEAR = 1961
AWC_MM = 150.0


def make_series(seed=11, years=50):
    rng = np.random.default_rng(seed)
    months = years * 12
    phase = 2.0 * np.pi * (np.arange(months) % 12) / 12.0
    pre = rng.uniform(40.0, 90.0, months) * (1.0 + 0.6 * np.cos(phase)) + rng.gamma(2.0, 15.0, months)
    pet = 40.0 + 45.0 * (1.0 - np.cos(phase)) + rng.normal(0.0, 4.0, months)
    return np.maximum(pre, 0.0), np.maximum(pet, 0.0)


def case_missing():
    """A missing month must end the record on both sides, at the same month."""
    pre, pet = make_series()
    gap = 400
    pre[gap] = np.nan

    ## The calibration period has to close before the gap, otherwise there is
    ## nothing to fit; that case is covered next.
    mine = PDSI(pre, pet, AWC_MM, calibration=(0, 29))
    theirs = ci_palmer.pdsi(pre / INCH, pet / INCH, AWC_MM / INCH,
                            START_YEAR, START_YEAR, START_YEAR + 29)[0]

    print("missing month at index %d, calibration on the first 30 years" % gap)
    print("  mine finite after gap: %d, theirs: %d"
          % (int(np.isfinite(mine[gap:]).sum()), int(np.isfinite(theirs[gap:]).sum())))
    print("  identical up to the gap: %s" % bool(np.isclose(mine[:gap], theirs[:gap], atol=1e-9).all()))


def case_calibration_gap():
    """A gap inside the calibration period leaves nothing to fit."""
    pre, pet = make_series()
    pre[100] = np.nan
    try:
        PDSI(pre, pet, AWC_MM)
        print("calibration gap: no error raised (unexpected)")
    except ValueError as error:
        print("calibration gap raises: %s" % str(error)[:70])


def case_short_capacity():
    """A capacity below the surface layer leaves the bottom layer empty."""
    pre, pet = make_series()
    years = pre.size // 12
    for awc in (10.0, 25.4, 25.5, 400.0):
        mine = PDSI(pre, pet, awc)
        theirs = ci_palmer.pdsi(pre / INCH, pet / INCH, awc / INCH,
                                START_YEAR, START_YEAR, START_YEAR + years - 1)[0]
        print("  awc %6.1f mm  identical %s  range %.3f..%.3f"
              % (awc, bool(np.isclose(mine, theirs, atol=1e-9).all()), np.nanmin(mine), np.nanmax(mine)))


def case_partial_year():
    """A record that does not end on December is padded; the padding is never computed."""
    pre, pet = make_series()
    pre, pet = pre[:-7], pet[:-7]
    full_years = pre.size // 12
    mine = PDSI(pre, pet, AWC_MM, calibration=(0, full_years - 1))
    theirs = ci_palmer.pdsi(pre / INCH, pet / INCH, AWC_MM / INCH,
                            START_YEAR, START_YEAR, START_YEAR + full_years - 1)[0]
    print("partial year: length %d, finite %d of %d, identical %s"
          % (pre.size, int(np.isfinite(mine).sum()), pre.size,
             bool(np.isclose(mine, theirs, atol=1e-9, equal_nan=True).all())))

    ## Calibrating on the truncated year is refused rather than silently biased.
    try:
        PDSI(pre, pet, AWC_MM, calibration=(0, full_years))
        print("  incomplete final calibration year: no error raised (unexpected)")
    except ValueError as error:
        print("  incomplete final calibration year raises: %s" % str(error)[:60])


def case_warmup():
    """The record starts from a full profile, so the first years are the least reliable."""
    pre, pet = make_series()
    pdsi = PDSI(pre, pet, AWC_MM)
    print("spin-up: mean |PDSI| over the first year %.4f, over years 5-50 %.4f"
          % (np.nanmean(np.abs(pdsi[:12])), np.nanmean(np.abs(pdsi[48:]))))
    print("         first month %.4f, second %.4f" % (pdsi[0], pdsi[1]))


def main():
    case_missing()
    case_calibration_gap()
    print("soil capacity:")
    case_short_capacity()
    case_partial_year()
    case_warmup()


if __name__ == "__main__":
    main()
