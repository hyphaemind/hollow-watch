# Hollow Watch G3 - v4 Quickdraw size calibration

Development candidate only. G3 remains open. The natural simulation is not within the master prompt's required precision and is not a certification.

## What changed

`candidate-v4.json` differs from v3 only in its version and Quickdraw size weights. It moves 9 of 10,000 conditional size tickets from 5 mutations to 3. Counts 2, 3, 4 and 5 remain reachable, activation stays 1 in 40, replacement stays 75:25 Wild/Z2, and the model's 10,000x cap is unchanged. The default remains `candidate.json`. The v2 through v4 scripted Base-cap witness still reaches the cap and suppresses the higher-priority follow-on feature before any bonus draws.

`reweight_quickdraw.py` validates the source config hash and every class probability, then applies v4 weights to the same v3 Base class moments. This is valid because only the class law changes, not the payout law conditioned on a size and Colossus class. The estimated shift uses differences of the weights, so its paired uncertainty is not the uncertainty of either full mean. Exact entry geometry is independent of the requested size and Quickdraw cannot alter scatters. A worst-case bound on the change in total feature credit is the Quickdraw probability mass moved times the pre-cap feature entry probability times the round cap; this is a bound, not a measured change in bonus RTP.

## Checks and measurements

| Evidence | Output |
| --- | --- |
| Schema and cap | v4 config valid; integer weights; Base cap witness passes |
| Projection using Base seed 770095 | 56.47490 pp, a change of -0.32039 pp with approximate paired 95% half-width 0.00174 pp |
| Change in continuation credit | At most 0.21052 pp in either direction, worst case |
| Projection retaining v3 feature estimates | 95.99337% diagnostic; does not measure v4 feature contributions |
| Independent Base confirmation, seed 770131 | 1,500,000 conditioned boards; 56.64950 pp, approximate 95% half-width 0.22479 pp |
| Diagnostic with independent Base and prior feature estimates | 96.16797%, before any feature effect; not a measured total |
| Independent full natural run, seed 770127 | 2,000,000 paid rounds; 94.85971% observed, approximate 95% interval 90.36071% to 99.35871% |
| Positive payouts in natural run | 27.58025% overall; 22.47165% at or below stake |
| Natural cap observations | Base 2; Boss 0; Descent 0; Night 3. This is not enough to estimate max-win odds reliably. |
| Checkpoint read-back | Reused all 8 chunks and matched the archived natural output byte-for-byte after newline normalization |

V4 config SHA-256: `0e4c04bec0214fe4f0abfa12957d242563d753e7e43858aacb7a6fc695388612`. Keep the v3 and v4 runs separate. The natural result has a 4.49900 pp half-width; do not tune from its point estimate alone. A tighter paired estimate of the downstream effects of the changed Quickdraw branch would be more informative than the worst-case bound. The 100 million minimum, 0.05 pp tolerance, production RNG and SDK checks remain open. No G4 or publication work was performed.

## Reproduce from the studio root

```sh
G=games/hollow-watch/math/g3
P=.venv/Scripts/python.exe
$P -B -m unittest discover -s "$G" -q
$P -B "$G/check_config.py" "$G/candidate-v4.json"
$P -B "$G/reweight_quickdraw.py" --original "$G/candidate-v3.json" --sample "$G/v3-base-refined-770095.json" --output-config "$TMPDIR/hw-v4-reproduce.json" --version g3-candidate-v4 --source 5 --target 3 --tickets 9 --scale 100
$P -B "$G/refine_base.py" --config "$G/candidate-v4.json" --pilot-seed 770129 --seed 770131 --pilot-per-class 2000 --total 1500000 --workers 5
$P -B "$G/checkpoint_natural.py" --config "$G/candidate-v4.json" --seed 770127 --directory artifacts/hollow-watch/math/g3/checkpoints/v4-770127 --n 2000000 --chunk 250000 --workers 6
```

Use a new output path for the projection config; the utility refuses to replace existing files. The raw JSON logs linked by seed retain hashes, exact moments, distributions, caps and trigger counts.
