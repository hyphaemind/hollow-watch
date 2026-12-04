# Hollow Watch G3 - v3 variance reduction checkpoint

**Development only.** The frozen v3 rules and weights are unchanged. G3 remains open: these are conditioned estimates, not the required full-scale natural run or a certified RTP.

## What changed

- `refine_night.py` uses a separate pilot to allocate draws in proportion to exact class probability times pilot payout standard deviation, with a floor per class. The confirmation seed is disjoint. The runner verifies the pilot config hash, checks that all Base/Night inputs are the same and rejects changes to exact class mass. Work is split over disjoint logical indexes and merged as integer payment moments.
- `refine_base.py` jointly stratifies Quickdraw requested size and the initial number of Colossi on the middle and outside reels. These first full-column placements are disjoint and their binomial class probabilities are exact. Within a class, the occupied columns are drawn uniformly and the normal board, mutation and settlement logic runs. Five Quickdraw branches and twelve geometric classes produce sixty strata. The separate pilot controls allocation only; it contributes no observations to the confirmation result.
- The 41-test suite passed. Tests cover joint mass, independent priority rates, conditioned boards, required seed separation, exact sample budget and reproducibility with different worker counts.

## A3.3 and A3.4 - measurements

| Stage | Confirmation seed | Confirmation sample | Contribution | Approximate 95% half-width |
| --- | ---: | ---: | ---: | ---: |
| Base + Quickdraw | 770095 | 1,500,000 conditioned boards | 56.79528 pp | 0.19125 pp |
| Night Watch | 770091 | 720,000 conditioned boards | 26.73101 pp | 0.27614 pp |

Base's previous half-width was 0.57852 pp for the same number of final boards; the new half-width is 66.94% smaller, excluding the pilot cost. Night's previous half-width was 1.16132 pp on a smaller uniform allocation. In the new Night run 574,368 samples cover the three-lantern, zero-Elder class. The pilot predicts a 68.42% narrower interval at equal sample count; this was not a second equal-budget head-to-head run.

The refined stage estimates plus the existing Boss and Descent headroom estimates sum to 96.50427% on unchanged v3. Base and Night alone still contribute an approximate combined 0.33590 pp half-width, not counting the uncertainty on the other two stages. The reported sum is not a natural spin estimate, and the two values above do not replace cap-source, hit-frequency or distribution measurements from the natural report.

## Reproduce

```sh
G=games/hollow-watch/math/g3
P=.venv/Scripts/python.exe
$P -B -m unittest discover -s "$G" -q
$P -B "$G/refine_night.py" --config "$G/candidate-v3.json" --pilot-config "$G/candidate-night-trial-w320.json" --pilot "$G/night-trial-w320-770041.json" --seed 770091 --total 720000 --workers 10
$P -B "$G/refine_base.py" --config "$G/candidate-v3.json" --pilot-seed 770093 --seed 770095 --pilot-per-class 2000 --total 1500000 --workers 10
```

Both archived JSON reports were verified against the frozen v3 SHA-256. Continue to improve precision within the high-weight Night class and tail before choosing a new calibration candidate. The 0.05 pp gate, the required large natural run and production checks remain open; neither G4 nor the browser demo was changed.
