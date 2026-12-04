# Hollow Watch G3 - Night Watch conditional calibration

**G3 remains open.** The trial is development-only and separate from the published recorded-round demo. No default weights, game rules, paytable, cap, or release artifacts changed.

## What changed

`probe_night.py` weights each Night Watch entry class by its exact natural Base probability, given priority over Descent and below Boss Hunt, before any Base cap. Given a class, it samples compatible giant layouts and scatter patterns in their natural conditional proportions, places scatters on uniformly sampled open cells, and fills the other cells with the model's weights. It then plays real Quickdraw and Base settlement before running the feature against the remaining cap headroom. Suppressed entries count as zero Night Watch credit. Conditioned sample counts and cap counts must not enter natural RTP or observed-odds reports.

`test_probe_night.py` compares every class probability with the independent entry enumerator, checks the real sampled boards and tests the weighted estimator. The 33-test G3 suite passed.

`candidate-night-trial-w320.json` differs from the frozen v2 candidate only in its version and the natural Wild fill weight during Night Watch (290 to 320). The entry law, sticky Wild behavior, holes, retriggers, paid cap and all other stages are unchanged. The check confirmed that difference against both JSON files.

## A3.3 and A3.4 - measurements

| Run | Seed | Sample | Measured contribution | Approximate 95% interval |
| --- | ---: | ---: | ---: | --- |
| Frozen v2 Night, pooled | 770031 and 770033 | 540,000 conditioned rounds | 22.67918 pp | 21.80723 to 23.55113 pp |
| Wild trial Night | 770041 | 360,000 conditioned rounds | 25.96123 pp | 24.79991 to 27.12255 pp |
| Wild trial, natural full model | 770063 | 1,000,000 paid rounds | 95.31269% total | 88.84230% to 101.78307% |

The pooled Night baseline has 15 exact entry strata; estimates pool sums and squares within each class before weighting. Priority entry is exactly equivalent to 1 in 216.70 before Base-cap suppression (rounded display). The three-lantern, zero-Elder class contributes 17.40031 pp in the frozen v2 estimate. Allocate more trials to variance-dominant common classes if tightening that interval. The trial's natural run observed 27.62470% positive payouts and one Night Watch cap; one cap is not a reliable source-odds estimate.

The trial reaches the neighborhood of the 26 pp design allocation without changing rules, but does not establish the total 96.00% target. The interval still exceeds the 0.05 pp tolerance by a wide margin. Preserve the trial separately; resolve the other stages and tail variance before committing a calibrated config or starting the G4 variants and buys.

## Reproduce

From the studio root:

```sh
G=games/hollow-watch/math/g3
P=.venv/Scripts/python.exe
$P -B -m unittest discover -s "$G"
$P -B "$G/probe_night.py" --config "$G/candidate-v2.json" --seed 770031 --n 12000 --workers 8
$P -B "$G/probe_night.py" --config "$G/candidate-v2.json" --seed 770033 --n 24000 --workers 8
$P -B "$G/probe_night.py" --config "$G/candidate-night-trial-w320.json" --seed 770041 --n 24000 --workers 8
$P -B "$G/simulate.py" --config "$G/candidate-night-trial-w320.json" --seed 770063 --n 1000000 --workers 8
```

The adjacent JSON reports carry seeds, integer moments, sample sizes, disjoint indexed ranges for the strata, and source/config hashes. The natural report is the source for the usual full-model stage, trigger, win bucket, and cap counts. Intervals are normal approximations, not certification. No full-scale run or SDK replay was used for this checkpoint.
