# Palmer drought indices for gma.climet

A standalone implementation of the Palmer Drought Severity Index family, written
for `gma.climet` but **not merged into it yet**. Nothing outside this directory
is touched: the package imports numpy only, and gma is not a dependency.

## Why it is separate

The seven indices already in `gma.climet` share one pipeline: accumulate,
fold into calendar phases, fit a distribution per phase, transform to a normal
deviate. PDSI cannot use that pipeline. Its value at one month depends on the
month before it — soil moisture is carried forward, and the spell recursion is a
state machine over the whole history. Fitting anything per phase would be
meaningless.

So this is a second pipeline, not another entry in `Standardized`.

## Status

Classes only. There is no function-style front end yet: `PalmersBase` and
`ScpdsiBase` are the whole public surface, and `calculate()` returns a dict.

| Class | Members | Lineage |
| --- | --- | --- |
| `PalmersBase` | `PDSI`, `PHDI`, `PMDI`, `Z` | NCEI `pdi.f` |
| `ScpdsiBase` | `scPDSI` | Wells et al. (2004) |
| `PalmerBase` | — | shared water balance, coefficients and calibration |

`PalmersBase` returns the four standard members from a single recursion pass, so
asking for one of them costs the same as asking for all four.

Two recursions are kept because the two published lineages genuinely differ:
`pdi.f` establishes a spell at a severity of one and closes it at an abatement
probability of 100, while Wells establishes at one half and backtracks through a
bookkeeping trail. Their duration weighting also differs — `c = b / (m + b)`
against `c = 1 - m / (m + b)` — which agrees in exact arithmetic but not bitwise,
and both state machines branch on exact comparisons. Unifying them would change
results, so each keeps its own module-level implementation.

Both also come in two forms: a per-location loop and a block advance across
locations, chosen by the number of locations (see Timing). The two forms agree to
the bit.

## Usage

```python
import numpy as np
from gma.climet import Thornthwaite   # in gma; here any monthly PET will do
from gmapalmer import PalmersBase, ScpdsiBase

pet = Thornthwaite(tem, lat=34.6, start_year=1961, start_month=1)

standard = PalmersBase(pre, pet, awc=150.0).calculate()
pdsi, phdi, pmdi, z = standard["PDSI"], standard["PHDI"], standard["PMDI"], standard["Z"]

scpdsi = ScpdsiBase(pre, pet, awc=150.0, calibration=(0, 29)).calculate()
```

`pre` and `pet` are monthly series in millimetres, shaped `(time,)` or
`(time, *cells)`, with the time axis named by `axis` (default 0). `awc` is the
available water capacity of the soil in millimetres, a scalar or one value per
location. `calibration` is a pair of year indices over the folded year axis, both
inclusive, the same convention the standardized indices already use.

## Units

Inputs are millimetres. The algorithm is defined in inches, and the conversion
happens once at preparation — never inside the water balance or the coefficients.
The surface soil layer holds one inch by definition, so a capacity below 25.4 mm
leaves the bottom layer empty rather than raising.

## Reference coefficients

Palmer's fixed national duration factors are `p = 0.897`, `q = 1/3`, which give
`m = 0.3093` and `b = 2.691` for both spell signs. They are exposed as the `p`
and `q` arguments of `PalmersBase` so a regional recalibration can be passed in
without touching the code, but the defaults are what every published PDSI series
uses.

## Validation

Cross-checked against `climate_indices` 3.4.0, which is the Python reference
implementation and is itself validated against NCEI nClimDiv.

`tests/check_climate_indices.py` — single location, three locations, whole-record
calibration, and a calibration window that excludes both ends of the record:

```
                    max|d| over all cases   agree within 1e-9
PDSI                2.7e-15                 100.00%
PHDI                2.7e-15                 100.00%
PMDI                2.7e-15                 100.00%
Z                   1.8e-15                 100.00%
scPDSI              1.0e-14                 100.00%
```

The residuals are float accumulation order in the per-month mean, not an
algorithmic difference: the largest single difference anywhere is 1e-14, which is
a few units in the last place of a value near one.

`tests/check_recursion.py` — the two recursions against their earlier
dictionary-state implementations, over seven cases (scale 0.4 / 1.0 / 2.5, a gap,
a drought run, a wet run, an all-zero series): worst difference 0.0 for both.

`tests/check_block.py` — both families over the block thresholds, once through the
per-location loop and once through the block recursion: 600 locations for the
standard family, 1300 for the self-calibrating one, with a missing stretch in one
location. Both agree to the bit.

`tests/check_edges.py` — missing months, a gap inside the calibration period, soil
capacities from 10 mm to 400 mm, a record ending in July, and the spin-up:

- A missing month ends that location's record, at the same month as the reference.
- A gap inside the calibration period is refused with an explicit message instead
  of producing a half-fitted K factor.
- A capacity below one inch leaves the bottom layer empty and still matches the
  reference exactly.
- A record that does not end on December is padded and the padding is never
  computed; calibrating on the truncated year is refused, matching the reference's
  own rule.

`tests/check_smoke.py` — shapes, finiteness, sign agreement between Z and the
departure, PHDI at least as dry as PDSI through a drought, scPDSI near ±4 at the
extremes.

## Timing

50 years, single process, best of three, against `climate_indices` 3.4.0 on the
same inputs. The reference takes a spatial block as three dimensions for the
standard family but runs the self-calibrating variant one location at a time, so
the scPDSI column compares like with like.

| cells | index | this package | climate_indices | speedup |
| --- | --- | --- | --- | --- |
| 1 | PDSI | 2.2 ms | 123.3 ms | 56.2× |
| 1 | scPDSI | 3.7 ms | 63.0 ms | 16.9× |
| 10 | PDSI | 28.2 ms | 383.3 ms | 13.6× |
| 10 | scPDSI | 41.5 ms | 609.2 ms | 14.7× |
| 50 | PDSI | 54.6 ms | 755.7 ms | 13.8× |
| 50 | scPDSI | 123.8 ms | 3057.8 ms | 24.7× |
| 200 | PDSI | 149.2 ms | 1167.5 ms | 7.8× |
| 200 | scPDSI | 428.5 ms | 12337.8 ms | 28.8× |
| 500 | PDSI | 341.2 ms | 1543.7 ms | 4.5× |
| 500 | scPDSI | 1035.7 ms | 30873.0 ms | 29.8× |
| 1000 | PDSI | 436.5 ms | 1982.1 ms | 4.5× |
| 1000 | scPDSI | 2054.6 ms | 62624.3 ms | 30.5× |
| 2000 | PDSI | 619.4 ms | — | — |
| 2000 | scPDSI | 3279.1 ms | — | — |

The reference vectorizes the standard family across a spatial block, which is why
its PDSI column flattens out while ours used to grow linearly; it runs the
self-calibrating variant one location at a time, which is why that column stays
thirty times away. At two thousand locations the reference needs minutes and is
not timed.

Five things buy the time:

- The water balance is vectorized across locations, and a single location takes a
  scalar branch that keeps its monthly results in plain Python containers — at one
  location the per-month `numpy` call overhead is an order of magnitude larger
  than the arithmetic itself.
- All four members of the standard family come out of one recursion pass, and PHDI
  and PMDI are recovered from the recursion's own traces as whole columns instead
  of being assembled month by month.
- Both recursions keep their state in local floats and plain lists rather than
  arrays or dicts, with the spell statements of `pdi.f` inlined into a single loop.
- The self-calibration rolling sums are a convolution, so the ten duration windows
  cost one pass each, shared by the wet and dry sides.
- The three rescaling passes skip the candidate traces they do not read, and PDSI
  is all they keep.

The recursion is the one part that is strictly serial in time, and it has two
forms. Below `BLOCK_MIN_CELLS` (512) locations it stays a per-location Python
loop; above it, the whole block advances one month at a time, with the state
carried as arrays and every branch of the `pdi.f` statement list folded into
masks. The two forms agree to the bit — `tests/check_block.py` runs the same data
through both and `tests/block_probe.py` times the crossover.

The crossover is high because the state machine needs sixty to eighty small
`numpy` calls per month, and that fixed overhead equals what the scalar loop costs
for a few hundred locations. On synthetic series the break-even is around 220
locations; on real precipitation series the pending spells are longer and the
bookkeeping is walked layer by layer, so it takes about 500. Past that the block
form pays: 1.6× at 1000 locations, 2.1× at 2000.

The Wells recursion has a higher threshold (`WELLS_BLOCK_MIN_CELLS`, 1200) for the
same reason: no month dispatch, but the same layer-by-layer walk over pending
months. 1500 locations make it worth 1.1×, 2000 locations 1.3×, 3000 locations
1.6×.


## Where this departs from the printed equations

Three departures are deliberate, each because the published implementations agree
with each other and not with the 1965 text:

1. **Potential runoff.** `gamma = ΣRO / ΣSP`, the summed soil moisture, rather
   than `ΣRO / ΣPRO` as printed. This is the `pdi.f` definition and every
   published PDSI series is built on it.
2. **Wet-side anomaly filter.** The self-calibration discards wet rolling sums
   whose ratio to the 98th percentile reaches 1.25; the dry side is unfiltered.
3. **Percentile anchors.** The rescaling uses a truncated order statistic rather
   than an interpolated percentile, so the anchor is an observed value.

Each is commented at its site.

## Before merging into gma

- Replace `import numpy as np` with gma's `np` from `._algos.climet`, and raise
  `error.ClimetError` instead of `ValueError` where the message is user facing.
- Decide the function-style front end — one per member, or one returning the
  family — and export it from `gma/climet/__init__.py`.
- Add the module to the package's documentation build and to `CHANGELOG.md`.

## References

- Palmer, W. C. (1965). *Meteorological Drought*. U.S. Weather Bureau Research
  Paper No. 45.
- Wells, N., Goddard, S., Hayes, M. J. (2004). A self-calibrating Palmer Drought
  Severity Index. *Journal of Climate*, 17, 2335–2351.
- Heddinghaus, T. R., Sabol, P. (1991). A review of the Palmer Drought Severity
  Index and where do we go from here? *Preprints, 7th Conf. on Applied Climatology*.
