# Hollow Watch - G3 and P2 first runnable checkpoint

**Status:** Verified development slice; neither phase is signed off. The G2 math candidate was not changed, the 3D prototype is a greybox and neither is a production release.

## G3: outcome simulator and candidate failure

- The 23-test suite passed. An independent rerun of 100,000 natural paid rounds at seed `24701` exactly matched `math/g3/baseline-24701.json` after newline normalization.
- The observed return was **5536.63469%**, not a 96% model. Base and Night Watch were the dominant credited stages. Night Watch supplied 259 of the 261 observed cap hits. The report in `math/g3/REPORT.md` separates these observations from the target, exact feature references and remaining statistical work.
- `math/g3/probe_candidate_drivers.py` tests one perturbation at a time in memory and confirms the candidate file stays intact. In the 20,000-round diagnostics, the H3 pay change chiefly reduced Base payouts, while removing hole multipliers reduced Night Watch credits. Lowering either mechanism alone was not sufficient; natural Z2 and board Z1 substitutions also materially changed both stages. These are treatment diagnostics with interacting effects, not final payout estimates or proposed rule removals.
- Next gate within G3: evaluate an explicitly versioned calibration candidate, preserve the 10,000x cap semantics and player-facing feature rules unless reviewed, and compare measured headroom, trigger rates and caps against this baseline. Exact full-board mass and SDK book round-trip remain unverified. Do not scale the failed candidate or open G4.

From the studio root:

```sh
.venv/Scripts/python -B -m unittest discover -s games/hollow-watch/math/g3 -v
.venv/Scripts/python -B games/hollow-watch/math/g3/simulate.py --seed 24701 --n 100000
.venv/Scripts/python -B games/hollow-watch/math/g3/probe_candidate_drivers.py --seed 24701 --n 20000
```

## P2: first playable block

A Three.js test street plays the recorded base round, including the advance, left-to-right reveal, anticipation, ordered shots, payout display and settlement. It uses play money and the loopback P1 wallet. The build and 8 timeline tests passed. A fresh headless Edge run exercised keyboard, narrow touch controls, reduced motion, count skip and close, replay without debit and resume after reload; then both test ports closed.

| Layout check | Named anchors | Minimum opening |
| --- | --- | --- |
| 1280 x 720 landscape | 15/15 | 76.70 CSS px |
| 608 x 1081 portrait | 15/15 | 67.38 CSS px |
| 360 x 640 narrow portrait | 15/15 | 45.09 CSS px |

`node games/hollow-watch/tools/check-layout.mjs` measures the real camera projection and conservative hero/HUD overlap at stop and aim. The reference coordinates remain unchanged; the portrait reflow happens in the scene. The raw screenshots and separate 50% wireframe overlays show the tested block, not production art.

WebGLRenderer and forced and automatic WebGL 2 fallback played the same recorded replay. The test browser had no native WebGPU adapter. Viewports were emulated in Edge; these are not physical Android or iPhone performance results. The Vite build reports a large Three.js chunk warning. Feature playback, full win-tier choreography, audio and the final renderer choice remain open. See `frontend/greybox/README.md` for local runs; the normal studio entrypoint was not replaced.
