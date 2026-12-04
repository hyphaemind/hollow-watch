# Hollow Watch P2: Base landing and settle checkpoint (B6.2)

**Local development greybox only.** This verifies the base landing and settle beats, not the full P2 gate. No new outcomes, win-count changes, deployment, or G3 changes.

## What changed

- `frontend/greybox/timeline.mjs` keeps the left-to-right stop gap and gives the last base reel time to finish appearing before resolve. Boss Hunt keeps its existing timing.
- `frontend/greybox/scene.mjs` separates opening, lamp ignition, and symbol emergence. The bottom-row door proxy foreshortens toward the jamb rather than crossing the board when seen at an oblique angle. At settle, only non-winning cells dim and shut. Winners come from the recorded `winInfo` cells. The local `motion` guide informed the small-area lamp dips and immediate end poses under reduced motion.
- `frontend/greybox/main.mjs` records each reel number in the local timing trace and snaps acknowledged land/settle poses on resume. The wallet and replay calls and win tier logic are unchanged by this slice.
- `frontend/greybox/base-scene.test.mjs` covers the recorded timing, door extent, lamp and emergence order, winner/loser settle, and immediate reduced-motion poses. The original door failed the projection test by crossing outside its aperture; the corrected proxy passed at both viewports.

## Timing and browser evidence

| B6.2 beat | Greybox specification | Recorded small win, desktop / portrait |
| --- | --- | --- |
| Advance to first reel | 1,500 ms | 1,502 / 1,503 ms |
| Gaps between reel stops | 150 ms, before any recorded tease | 156 / 151 / 157 / 152 ms desktop; 154 / 157 / 157 / 155 ms portrait |
| Per-reel opening | 140 ms shutter/door; lamp lights with two local dips; symbol emerges 220 to 300 ms from its stop | Captured key frames; mesh and lamp sampled by the scene tests |
| Last reel to resolve | 300 ms plus any wallet acknowledgement delay | 310 / 323 ms |
| Settle | Dim losing lamps to 30% linear light intensity, then close by 180 ms; winning cells remain open | Both settled with only three recorded M1 labels visible; animated close skipped under reduced motion |

Edge 158.0.4370.45 ran against the locally built greybox at 1280 × 720 desktop and 360 × 640 touch emulation. Phase timings are monotonic browser trace differences, not animation-frame estimates. The portrait tease replay's extended final gap was 1,217 ms. The other local runs covered the recorded zero win, Big win (keyboard and reduced-motion touch skip/close), forced WebGL 2 fallback replay, and reload after a wallet acknowledgement. Replay left the wallet unchanged; resume issued one play and one settlement. No page or console errors were reported by the browser harness.

| Verification | Result |
| --- | --- |
| Greybox suite | 24 passed, 0 failed |
| Layout projection | 15/15 anchors in desktop and portrait; 45.09 CSS px minimum opening at 360 × 640; no hero/HUD overlap at stop or aim |
| Portrait controls | No horizontal overflow; tested interactive controls at least 44 CSS px on both axes |
| Builds | Local wallet and public-preview mode passed with the existing Three.js chunk-size warning |
| Local wallet-free preview | Desktop keyboard base rotation and phone touch Boss Hunt smoke passed; neither made wallet requests |
| Cleanup | Runner verified loopback ports 8787, 5198 and 5201 closed after their owned runs |

## Reproduce

From the repository root, see `frontend/greybox/README.md` for the local launch. Checks and build commands:

```sh
npm --prefix games/hollow-watch/frontend/greybox --workspaces=false test
node games/hollow-watch/tools/check-layout.mjs
S="$LOCALAPPDATA/hermes/cache/scratch/hwp2-browser"
npm --prefix games/hollow-watch/frontend/greybox --workspaces=false run build -- --emptyOutDir --outDir "$S/base-dist"
npm --prefix games/hollow-watch/frontend/greybox --workspaces=false run build -- --mode preview-public --emptyOutDir --outDir "$S/base-public-dist"
python "$S/run-base.py"
python "$S/base-overlay.py"
python "$S/run-base-public.py"
```

The browser report, both `*-beats.png` contact sheets, both `*-overlay50.png` layout blends, and a separate wallet-free smoke log are preserved under `artifacts/hollow-watch/p2/base-timeline/`. The full sampled frames and timestamps remain in the machine-local scratch `hwp2-browser/evidence-base/` directory. The desktop and portrait settled panel is a stable screenshot after the round, not a synthetic render. Both builds were served only on loopback.

## Assumptions and open risks

- The door is an aperture-local proxy, not a rigged physical door. The lamp and symbol assets are greybox stand-ins. This checkpoint does not certify final dust/glass effects, audio, or the final shot, advance or anticipation presentation.
- The preview run used Edge with software WebGL. The phone was emulated; no real-phone, native WebGPU, cross-browser, full recording matrix, or performance-budget signoff. Screencast samples are not a performance benchmark. Win-count and full P2 approval remain separate.
