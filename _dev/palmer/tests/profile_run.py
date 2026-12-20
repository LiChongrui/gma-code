# -*- coding: utf-8 -*-
'''按函数看时间花在哪里。'''

import cProfile
import pstats
import sys

import numpy as np

sys.path.insert(0, ".")

from gmapalmer import PalmersBase, ScpdsiBase  # noqa: E402

RNG = np.random.default_rng(7)
YEARS = 50
N = YEARS * 12


def make(cells):
    wet = np.array([20, 25, 40, 55, 75, 110, 150, 140, 90, 55, 30, 22], dtype = float)
    pet = np.array([15, 20, 40, 70, 110, 150, 175, 160, 110, 60, 30, 15], dtype = float)
    pre = wet[None, :] * (1.0 + 0.35 * RNG.standard_normal((N // 12, 12)))

    p = pre.reshape(N)
    shape = (N,) if cells == 1 else (N, cells)

    return (
        np.tile(p[:, None], (1, cells)).reshape(shape),
        np.tile(pet[None, :].repeat(N // 12, axis = 0).reshape(N)[:, None], (1, cells)).reshape(shape),
    )


for cells in (1, 200):
    pre, pet = make(cells)

    for name, run in (
        ("PDSI", lambda: PalmersBase(pre, pet, 150.0).calculate()),
        ("scPDSI", lambda: ScpdsiBase(pre, pet, 150.0).calculate()),
    ):
        profiler = cProfile.Profile()
        profiler.enable()
        run()
        profiler.disable()

        print("\n%s, %d cells" % (name, cells))
        pstats.Stats(profiler).sort_stats("tottime").print_stats(10)
