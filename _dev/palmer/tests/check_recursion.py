# -*- coding: utf-8 -*-
"""The working recursions against their dictionary-based references."""

import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "tests"))

from gmapalmer.recursion import (  # noqa: E402
    _Factors, palmer_factors, pdi_recursion, wells_recursion,
)
from reference_recursions import pdi_recursion_reference, wells_recursion_reference  # noqa: E402


def cases():
    rng = np.random.default_rng(5)
    months = 600
    phase = 2.0 * np.pi * (np.arange(months) % 12) / 12.0
    for scale in (0.4, 1.0, 2.5):
        z = scale * (3.0 * np.cos(phase) + rng.standard_normal(months))
        yield "scale %.1f" % scale, z
    z = 3.0 * np.cos(phase) + rng.standard_normal(months)
    z[200:230] = np.nan
    yield "gap", z
    yield "drought run", np.full(months, -2.0)
    yield "wet run", np.full(months, 2.0)
    yield "zeros", np.zeros(months)


def main():
    factors = palmer_factors()
    worst_pdi = worst_wells = 0.0
    for name, z in cases():
        mine = pdi_recursion(z, factors)
        theirs = pdi_recursion_reference(z, factors)
        pdi_delta = max(np.nanmax(np.abs(a - b)) if np.any(np.isfinite(a - b)) else 0.0
                        for a, b in zip(mine, theirs))
        worst_pdi = max(worst_pdi, pdi_delta)
        if pdi_delta > 1e-12:
            for name2, a, b in zip(("pdsi", "phdi", "pmdi"), mine, theirs):
                bad = np.where(~np.isclose(a, b, atol=1e-12, equal_nan=True))[0]
                if bad.size:
                    print("    %s gaps %s: mine %s theirs %s"
                          % (name2, bad[:4], np.round(a[bad[:4]], 6), np.round(b[bad[:4]], 6)))

        wf = _Factors(0.3093, 2.691, 0.3093, 2.691, wells = True)
        mine = wells_recursion(z, wf)
        theirs = wells_recursion_reference(z, wf)
        wells_delta = max(np.nanmax(np.abs(a - b)) if np.any(np.isfinite(a - b)) else 0.0
                          for a, b in zip(mine, theirs))
        worst_wells = max(worst_wells, wells_delta)
        print("  %-12s pdi %.3e   wells %.3e" % (name, pdi_delta, wells_delta))

    print("\nworst pdi %.3e, worst wells %.3e" % (worst_pdi, worst_wells))
    print("OK" if max(worst_pdi, worst_wells) == 0.0 else "DIFFERS")


if __name__ == "__main__":
    main()

