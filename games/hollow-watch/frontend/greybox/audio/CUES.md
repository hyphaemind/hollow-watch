# Harbor-noir cue sheet

`../audio-sheet.mjs` is the executable cue sheet. Offsets are measured from the recorded beat and gains below are linear before bus/master gain. A blank offset means immediate. No audio changes the book, payout, order, or beat duration.

| Recorded trigger | Layers and offsets | Gain and variants |
| --- | --- | --- |
| `advance` | Brass click; cylinder cock at +55 ms | .54 UI / .63 SFX |
| `land`, columns 0–4 | Shutter slam and 172→100 Hz body; 435→285 Hz accent at +25 ms | .79 / .19 / .092 SFX; all pitched +1 semitone per column with a common random ±4% flutter per spin |
| `anticipate` | 66→127 Hz riser; two pulses at +80 and +510 ms | .16 / .17 / .20 music, rain duck |
| `aim` / `fire` / `impact` | `aim` silent; revolver on `fire` at +0 ms; Base `impact` silent, no duplicate report | .74 SFX Base and Night / .66 Boss; rain duck |
| `hit` | Wood impact for a recorded Base or Night hit, never a miss | .62 SFX |
| `tier` at or below 1.00x | Single soft 140→114 Hz tone; no ticks, resolution, or bell | .075 UI |
| `tier` above 1.00x | Brass ticks begin at +40 ms, spaced more closely toward the end and ending before the chord | .384→.48 UI; +6 semitones across the count, starting +.65 semitone per result rank. Skip cancels pending ticks; reduced motion has no count ticks. |
| `award` (when count completes or is skipped) | D-minor-colored resolving chord, voices staggered 28 ms; ship bell at +0 ms from Big up | Higher and fuller at each rank: +1 semitone and wider voicing per rank; bell .54–.78 music and 1.0–1.135× rate; rain duck |
| `settled` / `subtotal` | Silent | The result is already resolved. |
| `night-start` / `descent-start` | Foghorn at +0 ms | .34 music after the horn's separate attenuation; rate 1.0 / .87; rain duck |
| `night-spin` | Brass click + soft shutter | .39 UI and .36 SFX at 1.18× |
| `night-win` / `night-marks` | Three light ticks for a visible Night tally above 1.00x; low brass click on a marks update | Night tally +40 ms through +360 ms, .248→.31 UI; marks .32 UI at .78× |
| `night-retrigger` | Ship bell; rising tones at +70 and +250 ms | .58 music at 1.08× / .15 / .155; rain duck |
| `night-checkpoint` / `night-end` | Silent | No sound implying an omitted spin or a new payout. |
| `descent-floor` | Ammo: cylinder then click at +85 ms. Lurker: low procedural 106→56 Hz thump | Ammo .47 SFX at 1.10× / .39 UI at 1.13×; lurker .24 SFX, no report or hit |
| `descent-checkpoint` / `descent-end` | Silent | The final tier resolves the recorded amount. |
| `boss-breach` | Heavy shutter; foghorn only on tier-one entry | .66 SFX at .84× / .34 music at .78×; rain duck |
| `boss-grid` | Short cylinder | .34 SFX at 1.18× |
| `boss-impact` | Canvas tear only when recorded damage is positive | .76 SFX at 1.00 / .96 / .92× by Boss tier; rain duck |
| `boss-clear` / `boss-exit` | Closing shutter on clear only; exit silent | .45 SFX at .77× |

The ambience, music, effects, and UI buses feed one master limiter. The rain runs whenever sound is on and the tab is visible; ducking bottoms out at −6 dB, holds while key cues overlap, and recovers over 400 ms. Sound is off by default and remembers the toggle. Decoding happens once, after a user gesture, from inline data; no runtime requests are needed. Recorded acknowledgements replayed as snapshots stay silent. Missing or undecodable takes use procedural substitutes.
