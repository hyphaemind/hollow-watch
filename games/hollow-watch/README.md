# Hollow Watch

The browser demo replays 18 recorded cases. The studio integration and production math remain under review (`LEGAL_REVIEW_PENDING`).

[Play on GitHub Pages](https://arrojchino.github.io/hollow-watch/) · [Demo build and QA](frontend/greybox/README.md) · [Gameplay media](docs/media/)

## Design and development checkpoints

- [Game design summary](design/GDD.md)
- [Technical design summary](design/TECHNICAL_DESIGN.md)
- [G2 candidate math design](design/MATH_DESIGN.md)
- [P1 mock RGS and recorded outcomes](mock/README.md)
- [Approval questions](docs/G1_QUESTIONS.md)
- [Decision log](docs/DECISIONS.md)
- [G1 report](docs/G1_REPORT.md)
- [G2 and P1 checkpoint report](docs/G2_P1_REPORT.md)
- [G3 and P2 start](docs/G3_P2_START.md)
- [G3 and P2 first runnable checkpoint](docs/G3_P2_CHECKPOINT.md)
- [G3 Night Watch conditional calibration](math/g3/REPORT-NIGHT.md)
- [G3 v2 calibration and reproducible development results](math/g3/REPORT-V2.md)
- [G3 v3 Boss Hunt and Descent calibration](math/g3/REPORT-V3.md)
- [G3 v3 precision and variance reduction](math/g3/REPORT-V3-REFINED.md)
- [G3 config validation and restartable natural simulation](math/g3/REPORT-NATURAL-CHECKPOINTS.md)
- [G3 v4 Quickdraw calibration and holdout](math/g3/REPORT-V4.md)
- [P2 Boss Hunt checkpoint and browser verification](docs/P2_BOSS_CHECKPOINT.md)
- [P2 progressive win count and result controls](docs/P2_WIN_COUNT_CHECKPOINT.md)
- [P2 Base reveal, impact and audio checkpoint](docs/P2_BASE_CUES_CHECKPOINT.md)
- [P2 Base landing and settlement timing, with browser captures](docs/P2_BASE_TIMELINE_CHECKPOINT.md)
- [Original brief](docs/brief/01-MASTER-PROMPT.md) and [authoritative layout](layout/hollow-watch-layout.json)

## Studio scaffold

The `game.yaml`, generated reel sets, factory frontend entrypoint and factory fixture stubs are studio template data. Their paytable, RTP, level settings, renderer and game rules do not apply to Hollow Watch. Do not run the factory math, start its demo or package the template for release. G3 and P2 have started; candidate math is not calibrated.

From the studio root, verify the scaffold:

```sh
.venv/Scripts/python -m studio_cli validate hollow-watch --profile development
```

A pass verifies the factory template only, not the proposed game, math or compliance. The review archive contains the design and layout, not a game build.
