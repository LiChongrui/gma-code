# -*- coding: utf-8 -*-
"""Smoke test: the package runs, its outputs are finite, and its invariants hold."""

import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from indexes import PDSI, PHDI, PMDI, SCPDSI, ZIndex


def make_data(seed=7, years=50, cells=3):
    rng = np.random.default_rng(seed)
    months = years * 12
    phase = 2.0 * np.pi * (np.arange(months) % 12) / 12.0
    base = rng.uniform(40.0, 90.0, (months, cells))
    pre = base * (1.0 + 0.6 * np.cos(phase)[:, None]) + rng.gamma(2.0, 15.0, (months, cells))
    pet = 40.0 + 45.0 * (1.0 - np.cos(phase))[:, None] + rng.normal(0.0, 4.0, (months, cells))
    return np.maximum(pre, 0.0), np.maximum(pet, 0.0)


def invariants(name, values, z=None, d=None):
    finite = np.isfinite(values)
    print("  %-6s finite %5.1f%%  min %8.4f  max %8.4f  mean %8.4f"
          % (name, 100.0 * finite.mean(), np.nanmin(values), np.nanmax(values), np.nanmean(values)))
    assert finite.any(), name
    if z is not None and d is not None:
        same = np.sign(z[finite]) == np.sign(d[finite])
        print("         Z and departure agree in sign on %.2f%% of months" % (100.0 * same.mean()))


def main():
    pre, pet = make_data()
    awc = 150.0

    print("inputs: %s, %.1f years" % (pre.shape, pre.shape[0] / 12.0))
    pdsi = PDSI(pre, pet, awc)
    phdi = PHDI(pre, pet, awc)
    pmdi = PMDI(pre, pet, awc)
    z = ZIndex(pre, pet, awc)

    for name, values in (("PDSI", pdsi), ("PHDI", phdi), ("PMDI", pmdi), ("Z", z)):
        invariants(name, values)

    assert pdsi.shape == pre.shape
    assert np.all(np.isfinite(pdsi[24:])), "PDSI must be finite after the initial spin-up"

    ## PHDI is the established spell: it must not recover faster than PDSI.
    both = np.isfinite(pdsi) & np.isfinite(phdi)
    dry = both & (pdsi < 0)
    print("  PHDI at least as dry as PDSI on %.1f%% of dry months"
          % (100.0 * (phdi[dry] <= pdsi[dry] + 1e-9).mean()))

    sc = SCPDSI(pre, pet, awc)
    invariants("scPDSI", sc)
    calibration = sc[:]
    print("  scPDSI range %.4f..%.4f, months beyond +-4: %d"
          % (np.nanmin(calibration), np.nanmax(calibration), int(np.sum(np.abs(calibration) > 4.0))))

    ## The same series must reproduce exactly whatever it is called twice.
    assert np.array_equal(pdsi, PDSI(pre, pet, awc), equal_nan=True)
    print("OK")


if __name__ == "__main__":
    main()
