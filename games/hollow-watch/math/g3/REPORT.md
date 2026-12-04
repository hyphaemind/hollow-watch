# Hollow Watch G3: first natural baseline

**Status: historical baseline, development only. The unchanged G2 candidate misses the 96% target by a wide margin. G3 is not complete.** Do not serve this configuration or start variant or buy work from these numbers. The separate [v2 calibration report](REPORT-V2.md) records the follow-up without replacing this baseline.

## Reproduce from the repository root (Git Bash)

```bash
.venv/Scripts/python.exe -B -m unittest discover -s games/hollow-watch/math/g3
.venv/Scripts/python.exe -B games/hollow-watch/math/g3/simulate.py --seed 24701 --n 100000
.venv/Scripts/python.exe -B games/hollow-watch/tools/check-feature-reference.py
```

The baseline is 100,000 natural paid Base rounds at 1x debit, seed 24701, logical indices [0, 100000). Python 3.12.10. A second execution produced byte-identical output. `baseline-24701.json` contains the exact aggregate credits and counts, symbol and multiplier splits, trigger and cap counts, payout bins, Boss tiers, and Night Watch hole histograms by cell and row. Its SHA-256 is `537364db9a115075fd736e6cd8271874fb62baca36166e16dc6cb84f9d3a7dce`; the JSON includes the source and config hashes. The first run took 12.316 seconds on one process. The local suite ran 23 tests and returned `OK`.

## Observations versus the design budget

All contributions below are from credited hundredths divided by all paid rounds and expressed as percentage points of the base stake. Stage intervals use `1.96 * sample SD / sqrt(N)` on stage credit per paid round, including zero where not paid. The total interval uses round totals directly and is not the sum of stage intervals. These are approximate Monte Carlo intervals, not exact, served, or reliability/compliance claims.

| Stage | G2 target (pp) | Observed contribution (pp) | 95% half-width (pp) | Eligible / awarded | Awarded frequency |
| --- | ---: | ---: | ---: | ---: | ---: |
| Base incl. Quickdraw | 57.00 | 1657.54377 | 95.27413 | Not applicable | Not applicable |
| Night Watch | 26.00 | 3843.60192 | 353.56251 | 660 / 660 | 1 in 151.52 |
| The Descent | 6.00 | 24.28900 | 5.32229 | 319 / 314 | 1 in 318.47 |
| Boss Hunt | 7.00 | 11.20000 | 3.98502 | 225 / 225 | 1 in 444.44 |
| **Total** | **96.00** | **5536.63469** | **365.73331** | | |

- Total mean's approximate 95% interval: **[5170.90138%, 5902.36800%]**. Credited sum: 553,663,469 hundredths. Sample SD: 590.07666x stake; descriptive volatility index (`1.96 * SD`): 1156.55026x stake.
- Positive paid-round hit rate: **48.839%** (target 22% to 28%). Positive at or below 1x: 15.437% of all rounds or 31.60794% of hits; above 1x: 33.402% of all rounds.
- Quickdraw: 2,593 attempts and 7,414 mutations; its credits remain in Base. Night Watch awarded too often versus 1 in 180 to 250 and paid a mean 5823.63927x per awarded entry. It used 7,956 spins with 77 retrigger requests in the sample. No 3+ Elder entry was observed naturally. Descent and Boss point frequencies fall within their target bands, but their contributions did not meet budget.
- Max payout observed: 10,000x. 261 cap hits (sample 1 in 383.14, 95% Wilson rate interval [0.23123%, 0.29459%]): 259 Night Watch, 2 Base, 0 Boss, 0 Descent. Night Watch accounts for 99.23372% of sampled caps (flag: exceeds 80%). Entire cap-paid rounds contributed 2610.0 pp to the sample return; this includes prior credits from other stages on those rounds and is not the credited split. Zero sampled caps from a feature is not evidence of zero probability. Tests exercise positive-weight cap paths in Base and all three features.
- The independent G2 reference checker, run read-only, reports 1 in 512 Boss eligibility before cap, full-headroom bounty 52.6864x, and tier entry-to-kill rates of 41.1144%, 13.9550%, 1.1997%. The natural sample saw 49.77778x per awarded Boss and 94/225, 13/94, 0/13 kills given tier entry. All three exact standalone kill rates are inside the corresponding sample Wilson intervals. The reference Descent mean is 97.4996x at full headroom, with cap probability 0.155830%; the awarded sample mean was 77.35350x with no sampled Descent caps. These are different headroom laws and the natural conditional sample is sparse; do not treat those means as a matched-distribution test.

## Implementation assumptions and verification

- `candidate.json` uses integer weights and money in exact hundredths of the base bet. Geometry and priority are implemented in `model.py`; no strips, rerolls, quota weighting, or language-default outcome RNG. All simulations call the same local round driver tested here, not an independently reimplemented simulator. Neither the pinned SDK nor a game server is wired to this driver yet.
- Offline RNG: SHA-256 counter blocks keyed by domain, Base mode, explicit unsigned seed, and logical round index. Read unsigned big-endian 32-bit words and reject the incomplete range at the top of the word domain before applying modulo. This is reproducibility plumbing, not a certified RNG or an Engine interface. Per-round indexing and mergeable integer tallies let disjoint worker ranges give the same result regardless of merge order; the CLI currently runs one worker.
- Coordinates are flattened reel-first (zero-based internally). A giant's anchor and shared cell record identify its footprint. Uniform subsets are sequential draws without replacement from sorted candidates; the full subset and blocked proposals need no tickets. Quickdraw selects the full target subset before drawing its replacements. Paytable insertion order is the tie-break before applying a way multiplier. Giant shot aim is its lowest participating coordinate across credited ways, not its anchor unless that coordinate participated. Eligibility is tallied from the finished Base grid even at a Base cap; feature award and subsequent draws are suppressed at cap.
- Unit cases cover row locks, H1/H2/H3 structure, blocked sticky geometry, adjacent H3 identity, overlapping substitute tuples, giant holes, Quickdraw before Z1, canonical shots, exact-hit and overshoot clip, no post-cap draws, sticky hole persistence, madness/retrigger order, Descent shield and cap bank, and Boss timeouts/tier advancement/clipping. A Base-only cap witness draws natural H3 on reels 1 to 4 and three x10 Z2 on reel 5; it suppresses an otherwise eligible Boss entry. Scripted witnesses are excluded from sample statistics.

## Feasibility and remaining G3 scope

- The current baseline is not close to calibration: all stage point contributions exceed their budgets, with Base and Night Watch requiring structural attention first. Investigate the contribution of H3 correlation, explosive substitute way counts, Z2 values, and the Night Watch feedback between sticky W and hole growth. Use stage credit and trigger/headroom diagnostics to decide which reviewed design levers to change. Do not tune by rescaling sampled numbers or hide tails with forced criteria.
- The brief's 100,000,000-round natural baseline and 1,000,000-round config regression are outstanding. At this run's one-process speed, a linear projection for 100,000,000 rounds is 12,316 seconds. At the observed SD, the same sample size would still have an approximate 11.56550 pp half-width, and reaching 0.05 pp would project 5,350,434,040,671 rounds. These projections are for the uncalibrated candidate, not a measured capacity or a plan to brute-force it. First revise the candidate, validate a profiling sample and uncertainty, then shard indexed streams, benchmark, re-estimate N, and check exact or stratified tail methods separately.
- Outstanding: reduced/full exact weighted-board mass and joint award/headroom law; exact feature recurrences across measured headroom with matched-distribution validation (reference currently full-headroom); cap-source risk reconciliation beyond the initial sample; regression thresholds; pinned SDK hook and book encoding/replay. No integration, recovery or release gate has been exercised by this work. No 94%/92% variants, buy pricing, or G4 work.
