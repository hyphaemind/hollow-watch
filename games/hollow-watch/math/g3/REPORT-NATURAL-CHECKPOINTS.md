# Hollow Watch G3 — natural simulation checkpoints

**Development only. G3 remains open.** This pass preserves v3 weights and outcome code. It adds config validation and restartable natural runs; neither replaces the minimum natural sample or the precision check in A3.4.

## Config contract

`candidate.schema.json` defines the shape, required tables, fixed mechanics, and integer-hundredths amounts. `check_config.py` uses the studio's existing `jsonschema` dependency and also rejects duplicate JSON keys or weight categories, decimal tokens, empty weighted draws, proposal weights above their denominator, and illegal Night Watch sigil weights. All four archived candidates passed. A candidate passing this check does not establish a valid RTP or any release approval.

## Restartable run

`checkpoint_natural.py` uses the same `simulate.py` outcome path and indexes, not sampled or forced feature strata. Each completed chunk is written atomically with its exact integer counters, the seed, index span, config/source hashes, and a digest of the counters. A malformed, foreign or corrupt saved chunk aborts instead of being ignored. An interrupted run reuses finished chunks and schedules only missing fixed ranges. Use one writer per directory; a different seed, config, outcome source or chunk size needs a separate directory. Worker count can change. The aggregate report keeps the existing simulator's format and computes intervals from merged moments, not from the separate chunk averages.

```sh
G=games/hollow-watch/math/g3
P=.venv/Scripts/python.exe
OUT=artifacts/hollow-watch/math/g3/checkpoints/v3-770083
$P -B "$G/check_config.py" "$G/candidate-v3.json"
$P -B -m unittest discover -s "$G" -q
$P -B "$G/checkpoint_natural.py" --config "$G/candidate-v3.json" --seed 770083 --directory "$OUT" --n 3000000 --chunk 250000 --workers 5
```

| Check | Result |
| --- | --- |
| Archived seed replay | 1,000,000 rounds; every JSON field matched the prior full-run report. |
| Extension | Reused the first 4 chunks and added 8 trailing chunks without re-running the original indexes. |
| Read-back | Reused all 12 chunks; the aggregate report matched byte-for-byte. |
| Test suite | 46 tests passed, including foreign/corrupt checkpoint rejection and malformed config cases. |

## A3.3 / A3.4 — extended v3 natural sample

| Metric | Result |
| --- | ---: |
| Natural paid rounds | 3,000,000 |
| Observed RTP | 95.70566% |
| Approximate 95% interval | 92.00820%–99.40312% |
| Approximate 95% half-width | 3.69746 pp |
| Positive payout | 27.62533% |
| Payout above stake | 5.14290% |
| Sample payout standard deviation | 32.67441x |
| Observed cap hits | Base 2; Night Watch 1; The Descent 2; Boss Hunt 0 |

`v3-natural-3m-770083.json` contains the stage/symbol/boost split, bucket counts, trigger rates, and the source and config hashes. It contains, rather than supplements, the earlier natural seed 770083 run: never pool those reports as independent samples. These few cap observations are not reliable max-win odds. The wider statistical gate, certified RNG, and SDK book round-trip remain unverified. No public demo or platform release accompanies this step.

## Independent Night Watch confirmation

`v3-night-confirm-770111.json` records 1,440,000 conditioned boards on the unchanged v3 config. The prior Night run is used only to allocate samples; no earlier observations are pooled with the new result. The new confirmation gives **26.54050 pp** of Night Watch credit with an approximate 95% half-width of **0.19255 pp**. Combining this point estimate with the earlier Base and Boss/Descent component estimates gives **96.31375%** as a stage-sum diagnostic, not a direct natural RTP estimate or a confidence statement. It is not used to declare v3 in tolerance.

```sh
$P -B "$G/refine_night.py" --config "$G/candidate-v3.json" --pilot-config "$G/candidate-v3.json" --pilot "$G/v3-night-refined-770091.json" --seed 770111 --total 1440000 --workers 9
```
