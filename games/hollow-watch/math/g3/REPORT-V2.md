# Hollow Watch G3: v2 calibration checkpoint

**Development only. G3 remains open.** Two natural runs of the frozen v2 config total 2,000,000 paid Base rounds. The pooled RTP estimate is **93.80888%** with an approximate 95% interval of **[89.26155%, 98.35620%]**. It does not establish 96.00% within 0.05 percentage points. Do not publish these weights, open G4, price buys, or enable real-money play on these results.

## What changed

- `candidate-v2.json` is opt-in. `candidate.json` is still the default; rerunning the original seed and size reproduced its config hash and every baseline statistic. The archived baseline's source hash differs from the new CLI's, and the CLI now also emits the config version.
- Base reduces the chance of edge Colossi and natural substitutes, rebalances low and row-locked fill, and makes large Quickdraw mutations less common. The Quickdraw attempt rate and replacement choices are unchanged. The H3 five-of-a-kind still pays 25x per way before multipliers. Quickdraw probes diagnosed excess payout from the joint effect of large mutations and five-reel H3 ways, not from normal boards alone.
- Night Watch narrows the natural supply of sticky wilds and other special symbols. Its entry spins, Elder seeding, marked openings, doubling, threshold grants, and retrigger rules are unchanged. Boss Hunt changes its firing weights, not HP or bounties. The Descent changes its provisional banks and floor-ten odds, not the shield/termination rules or the existence of a final-floor cap route.
- The 10,000x aggregate cap and one-feature priority are unchanged. A v2 scripted positive-weight witness reaches the cap in Base and suppresses an otherwise eligible Boss Hunt. This is a reachability proof, not an observed natural rate.
- `simulate.py` accepts versioned configs and splits indexed draws over processes. Integer counters merge before estimation; changing the worker count preserves the report for an uneven tested index range. `probe_quickdraw.py` separately estimates the Base credit with exact stratum weights. `tools/check-entry-reference.py` enumerates geometry independently of the round model; `tools/check-feature-reference.py` independently solves standalone Boss and Descent outcomes.

## Reproduce from the studio root (Git Bash)

```bash
G=games/hollow-watch
P=.venv/Scripts/python.exe
$P -B -m unittest discover -s "$G/math/g3"
$P -B "$G/math/g3/simulate.py" --config "$G/math/g3/candidate-v2.json" --seed 508127 --n 1000000 --workers 8
$P -B "$G/math/g3/simulate.py" --config "$G/math/g3/candidate-v2.json" --seed 619349 --n 1000000 --workers 8
$P -B "$G/math/g3/probe_quickdraw.py" --config "$G/math/g3/candidate-v2.json" --seed 904177 --n 150000 --workers 5
$P -B "$G/tools/check-entry-reference.py" "$G/math/g3/candidate-v2.json"
$P -B "$G/tools/check-feature-reference.py" --config "$G/math/g3/candidate-v2.json"
```

`v2-508127.json` and `v2-619349.json` carry the seed, index start, integer sums and source/config hashes. Config SHA-256: `21d611c631bb388f3a868289e7de4cf3376e084b4a23baa4d3d12771a78c15d2`. Natural simulation source SHA-256: `efb87e27488511d781c77714dc7701cf67187199ce0922f3f3411a36e87c847d`. The probe also logs its own source hash in `v2-quickdraw-904177.json`.

## A3.1 and A3.3: credited return and natural entry

| Paid-run seed | Rounds | Observed RTP | Approximate 95% half-width |
| --- | ---: | ---: | ---: |
| 508127 | 1,000,000 | 94.49931% | 6.62070 pp |
| 619349 | 1,000,000 | 93.11844% | 6.23530 pp |
| Pooled | 2,000,000 | 93.80888% | 4.54732 pp |

The pooled interval uses the combined integer sums and sums of squares, not the average of the separate interval endpoints. Sample payout SD is 32.81064x. Positive payout occurred on 27.63225% of paid rounds, of which 22.50490 percentage points of all paid rounds were wins at or below stake. The raw JSON records the above-stake count split, descriptive volatility, per-symbol and multiplier credits, and final hole histograms.

| Stage | Credited pp | Eligible | Awarded | Observed award frequency | Exact priority frequency before Base cap |
| --- | ---: | ---: | ---: | ---: | ---: |
| Base + Quickdraw | 55.237868 | — | — | — | — |
| Night Watch | 23.552089 | 9,300 | 9,300 | 1 in 215.05 | 1 in 216.70 |
| The Descent | 7.021418 | 5,957 | 5,926 | 1 in 337.50 | 1 in 331.80 |
| Boss Hunt | 7.997500 | 3,458 | 3,458 | 1 in 578.37 | 1 in 578.70 |

The exact entry enumeration gets unit probability mass and takes precedence into account, but does not model the Base-credit/headroom distribution. Its rates are upper bounds on awards under the same rules. Exact standalone Boss conditional clears at full headroom are 39.3544%, 12.3650%, and 0.8912%; the mean bounty is 46.1763x. Standalone Descent mean is 23.7811x and its full-headroom cap probability is 0.015583%. These are feature-conditional references, not independent estimates of the paid-mode return.

| Natural paid payout bucket (x stake) | Pooled count |
| --- | ---: |
| 0 | 1,447,355 |
| (0,1] | 450,098 |
| (1,2] | 58,221 |
| (2,5] | 20,226 |
| (5,10] | 8,738 |
| (10,50] | 11,250 |
| (50,100] | 1,845 |
| (100,1000] | 2,070 |
| (1000,5000] | 177 |
| (5000,10000) | 18 |
| Cap | 2 |

The sample saw one Night Watch cap and one Descent cap. The sample cap frequency is 1 in 1,000,000; two events are not a reliable cap probability or source mix. The zero counts for Base and Boss do not prove that those cap paths are impossible.

## A3.4: Base variance check

A separate indexed probe samples no attempt and each possible requested Quickdraw size. It applies the exact config probabilities to the conditional Base means and combines weighted sample variances. Its draws are excluded from every natural metric above. The narrower result is **57.52240 pp** with an approximate 95% half-width of **1.02552 pp**, for Base credit only.

| Requested mutations | Exact branch probability | Draws in the probe | Conditional mean Base pp |
| --- | ---: | ---: | ---: |
| No attempt | 97.500% | 150,000 | 14.13612 |
| 2 | 1.525% | 150,000 | 350.82513 |
| 3 | 0.675% | 150,000 | 1599.65006 |
| 4 | 0.200% | 150,000 | 5751.90355 |
| 5 | 0.100% | 150,000 | 16088.15666 |

## Assumptions and open risks

- All quoted Monte Carlo intervals are normal approximations. Rare cap and high-credit paths can move the estimate. At the pooled estimated variance, 100,000,000 natural rounds would still give approximately 0.64309 pp half-width; naively reaching 0.05 pp would project 16,542,518,886 rounds. These are variance projections, not executed throughput or evidence of convergence.
- Next resolve the joint law of Base payout/headroom and award class, then condition continuation on that headroom. Oversampling Quickdraw helped Base; it does not yet resolve Night Watch or the tail. The minimum large-run requirement and tolerance-based config regression have not passed.
- The exact entry enumeration marginalizes geometry but does not enumerate every paying board or replicate the settlement ledger. Aggregate cap-source probability, a separately validated production RNG, SDK book round-trip, and the live outcome/RGS integration remain open. No production RTP or approved math claim follows from the two natural runs.
