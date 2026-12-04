# Hollow Watch P2 - Base reveal, impact and audio checkpoint (B6.2)

Status: local greybox evidence. No new public build, payout configuration or externally generated asset was shipped.

## What changed

- A Base reel opens its shutters or door, lights inset lamps with two local dips, then reveals its recorded symbols. The first four reel gaps are 150 ms; the last opening finishes before win resolution. At settlement, losing lamps dim to 30% before the shutters close. Recorded winners stay visible.
- The Base timeline separates aim, trace, impact hold and hit. The value label belongs to the recorded credit, not to the fired shot. At or below stake the result has no reward shots or celebration. Reduced motion skips the impact hold and spatial transitions.
- `frontend/greybox/cues.mjs` is a procedural timing layer, not a production mix. The native Sound control starts muted, unlocks Web Audio from player input, and saves the preference where storage is available. Acknowledged events reconstructed during a reload do not emit sound. Browser visibility silences the bus. None of this reads or changes RNG, credits or wallet state. The `natural-interactions` and `custom-button-actions` guidelines informed native button and keyboard behavior.

| Cue | Trigger | Timing and sound |
| --- | --- | --- |
| Advance | Advance beat starts | Three short low pulses marking the walk |
| Land | Recorded reel beat starts | Low pulse and delayed latch tone; pitch rises by one semitone per column |
| Anticipate | Recorded anticipation beat starts | Two rising low tones; no unsolicited anticipation cue |
| Hit | First payoff beat after the impact hold | Short falling pulse; no cue during the hold |
| Neutral | Recorded result at or below stake | Neutral falling tone, no award cue |
| Award | Recorded result above stake | Short ascending tonal cue |
| Settled | Settlement beat starts | Short low closing cue |

## Verification

- `npm --prefix games/hollow-watch/frontend/greybox --workspaces=false test`: 23 tests passed. Real scene-pose tests exercise opening, lamp brightness, symbol emergence and settlement in the runtime scene. `node games/hollow-watch/tools/check-layout.mjs` passed all 15 openings in both camera poses. The local Vite build passed, with the existing large-chunk warning.
- A fresh static loopback server served the exact build. Edge tests in desktop and emulated portrait measured nonzero samples from Web Audio, checked gesture unlock and mute persistence, verified the neutral zero result did not play an award, and observed recorded hit cues. Anticipation cue dispatch and phase trace had the same rounded timestamp in both profiles. That measures JavaScript dispatch, not speaker latency.
- The wallet regression exercised spin, replay, skip, anticipation and resume without a second debit. The renderer variants still used WebGL 2 or its fallback in Edge; no native WebGPU or physical-phone performance claim. Owned test listeners closed.
- Scratch `hw-p2-audio-isolated/`: `browser-report.json`, portrait and desktop screenshots, motion contact sheet and `hollow-watch-audio-preview.mp4` recorded from the real canvas and audio bus. The clip is a canvas-only view, not the full HUD. Scratch `hwp2-browser/evidence-audio-regression/` contains the wallet regression.

Use `frontend/greybox/README.md` to launch. Select the two-scatter case with Sound enabled to hear advance, reel stops, anticipation and the neutral result. A licensed production sound pass, final hero animation, look development and physical device checks are not included. P2 is not signed off; G3 remains unchanged.
