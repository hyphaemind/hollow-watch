# Hollow Watch G3 - v3 Boss Hunt and Descent calibration

**Development only. G3 remains open.** The diagnostic sum is 96.10581%; the independent natural run returned 95.86485%. Neither establishes the 96.00% target to within 0.05 percentage points. No default config, real-money launch, release artifact or public demo was changed.

## What changed

- `probe_headroom.py` computes exact payout distributions for Boss Hunt and The Descent. Positive awards are monotone through both features, so credit at positive remaining headroom is the minimum of the terminal amount and that headroom. A Base-cap board suppresses the feature and credits zero. The probe samples only Base headroom; it integrates out continuation randomness. Tests check the exact standalone means, clipping and priority classes against the separate reference programs. Recorded cap probabilities are conditional estimates, not production odds. The 37-test suite passed.
- `probe_night.py` now supports priority strata for Boss Hunt and The Descent as well as Night Watch. Prior Night JSON retains the source hashes for the original code. Those Night estimates used an identical Base and Night Watch configuration to v3; Boss Hunt and The Descent never run in those conditioned Night samples.
- `candidate-v3.json` takes the Night trial as its starting point, transfers one firing-weight ticket from Boss Z2 to blank, and sets regular Descent ammo amounts to 83% of their prior value, rounded to hundredths. The jackpot floor, coverage, state transitions, cap, Base and Night Watch stay unchanged. The original/default and all prior candidates remain on disk.

## A3.3 and A3.4 - measured stages

| Stage | Seed | Conditional sample count | Credited contribution | 95% half-width |
| --- | ---: | ---: | ---: | ---: |
| Base + Quickdraw | 770073 | 1,500,000 | 57.16660 pp | 0.57852 pp, approximate normal |
| Night Watch | 770041 | 360,000 | 25.96123 pp | 1.16132 pp, approximate normal |
| Boss Hunt | 770081 | 180,000 | 6.94696 pp | 0.04622 pp, conservative bounded-mean |
| The Descent | 770081 | 180,000 | 6.03102 pp | 0.03390 pp, conservative bounded-mean |
| Sum of stage estimates | | | 96.10581% | Not a validated 96% model |

Each row is weighted to the natural Base law; conditional samples are not natural event counts. The direct, separate seed 770083 used 1,000,000 natural paid rounds and measured 95.86485% (approximate 95% interval 88.88343% to 102.84627%). The comparison uses a complete natural run and separate seeded component probes, not observed odds for the short sample. The raw natural report captures the full split, trigger counts, win buckets and observed caps; two cap hits are not enough for reliable odds.

## Run it

```sh
G=games/hollow-watch/math/g3
P=.venv/Scripts/python.exe
$P -B -m unittest discover -s "$G" -q
$P -B "$G/probe_headroom.py" --config "$G/candidate-night-trial-w320.json" --seed 770071 --n 40000 --workers 6
$P -B "$G/probe_quickdraw.py" --config "$G/candidate-night-trial-w320.json" --seed 770073 --n 300000 --workers 5
$P -B "$G/probe_headroom.py" --config "$G/candidate-v3.json" --seed 770081 --n 30000 --workers 5
$P -B "$G/simulate.py" --config "$G/candidate-v3.json" --seed 770083 --n 1000000 --workers 6
```

JSON logs include indexed-run seeds and hashes. `v3-headroom-770081.json` includes per-class empirical headroom histograms so the exact curves can be reapplied. V3 config SHA-256: `9a2e10981237f9401eb699eea12bd1455b2a65e85c53b0965ce9155235444540`.

## Gate remaining

Base and Night Watch dominate the remaining uncertainty. Prioritize within-class variance reduction and exact or sampled tail decomposition before committing v3 or scaling to the master prompt's natural-run minimum. The full-scale tolerance, SDK round-trip, exact paying-board distribution and robust cap odds remain open. G4 variants and buy prices are not in scope.
