"""Time-series side of gma: aridity index, ET0 and model metrics.

Usage:
    python 05_climet_and_metrics.py
"""

import numpy as np

import gma
from gma import climet, math as gm


def main():
    rng = np.random.default_rng(7)

    # 40 years of monthly precipitation (mm) and potential ET
    pre = rng.gamma(shape=2.0, scale=30.0, size=480)
    pet = rng.gamma(shape=2.0, scale=70.0, size=480)

    spi = climet.index.SPI(pre, scale=3)
    spei = climet.index.SPEI(pre, pet, scale=6)
    print(f"SPI-3  (last 3) : {np.round(spi[-3:], 2)}")
    print(f"SPEI-6 (last 3) : {np.round(spei[-3:], 2)}")

    # daily ET0 from temperature extremes at 34.6 N
    tmax = rng.normal(30, 4, 365)
    tmin = tmax - rng.uniform(8, 14, 365)
    et0 = climet.et0.Hargreaves(tmax, tmin, lat=34.6)
    print(f"ET0    : {et0.sum():.0f} mm/yr, mean {et0.mean():.2f} mm/day")

    # trend test and scoring
    series = np.linspace(0, 1, 30) + rng.normal(0, 0.1, 30)
    uf, ub = climet.diagnosis.MannKendall(series)
    print(f"MK     : forward {np.round(uf[-1], 2)}, reverse {np.round(ub[0], 2)}")

    obs = rng.normal(100, 15, 120)
    sim = obs + rng.normal(0, 6, 120)
    print(f"R2 {gm.evaluation.R2(obs, sim):.3f}  "
          f"RMSE {gm.evaluation.RMSE(obs, sim):.2f}  "
          f"NRMSE {gm.evaluation.NRMSE(obs, sim):.3f}")
    print(f"smoothed first 3: {np.round(gm.smooth.moving_average(obs, 5)[:3], 2)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
