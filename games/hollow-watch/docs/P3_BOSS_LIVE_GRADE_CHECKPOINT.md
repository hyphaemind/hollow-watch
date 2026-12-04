# P3 Boss Hunt grade in the live game: checkpoint (2026-11-28)

**Is it visible in an actually played or previewed round? Yes, locally.** The Boss Hunt grade now runs in the game `main.mjs` mounts. That covers the default URL on the loopback dev server (P1 wallet, CC0 materials, no `?look=`) and the `preview-public` mode the public demo is built from (recorded rounds, flat greys). Both were captured in this round. The published demo at `arrojchino.github.io/hollow-watch/` was not rebuilt or republished, so the public URL does not show the grade yet. This is a local look-development checkpoint, not P3 signoff. Nothing was committed, no other title was touched and no binaries were added to the repository.

The previous round's grade (`P3_BOSS_GRADE_CHECKPOINT.md`) lived in `harbor-look.mjs`, which `main.mjs` does not import, so no played round showed it. This round ports its **values** into the live path. `harbor-look.mjs` is unchanged and still not imported by the game.

## What changed

| File | Change |
| --- | --- |
| `frontend/greybox/boss-grade.mjs` | New. Holds the validated values (`BOSS_GRADE`: exposure 0.78, contrast 1.7, pivot 0.10, lift 0, fog `#0b0304`, density 0.034, shadow tint `#0c0103`, vignette 0.62; breach key `#ff2e12`, range 4.6 m, 6 percent from the c2 hole toward the camera; rim spot `#ffb36b`, intensity 10, 3.6 m, angle 0.24, penumbra 0.55, decay 1; firing lamp at 0.3 of the ray-cast depth, range 5.5 m). Also holds a full-frame grade pass, the halo texture (built from data, so the world still builds under node), and `liveLights()` for the B3.4 count. |
| `frontend/greybox/scene.mjs` | The Boss Hunt rig. It is driven by `state.boss` inside `pose()`, the same field the breach proxy already reads. The street lamps blow out (B6.4), and the moon and sky fill drop to 10 percent. The scene fog switches to the Boss colour and density. Pool lights 0 and 1 relight reels 1 and 2 at the ray-cast positions (`roomBank` from `harbor-lamps.mjs` sets the timing). The breach key ramps with the 550 ms breach push and drops to 35 percent on a kill. The body is emissive with an additive halo, the debris goes near black, and the rim spot lights the hero. Outside Boss Hunt, every addition is invisible or carries its Base value. `buildWorld` returns `grade`, `lights()` and `bossRig`, and accepts `{ bossGrade: false }`. |
| `frontend/greybox/main.mjs` | `draw()` renders through the grade pass when `world.grade.active` is set, and only on `WebGLRenderer`; otherwise it renders as before. Base frames never touch the pass. `diag.grade` and `diag.lights()` are exposed on the dev build only. |
| `frontend/greybox/boss-grade-review.html` | Passes `{ bossGrade: false }`, so the harbor review page still lights Boss Hunt itself and reproduces the previous round's frames exactly (see below). |
| `frontend/greybox/boss-grade.test.mjs` | New, 10 tests (5 per aspect). Every Boss beat of all four recorded hunts is graded and stays at or under 6 live lights. Every non-Boss beat of all nine cases is ungraded. Base after a hunt matches Base before it. Key ramp and kill, firing lamp placement and range are checked, and the review page opt-out is covered. |
| `frontend/greybox/qa/boss-live-capture.mjs` | New. Same style as `qa/boss-grade-capture.mjs`: Edge headless, SwiftShader, reduced motion. It loads the **game** (`/`, no parameters), presses Spin on the recorded case and holds a Playwright fake clock on the frame. It captures `boss_tier_1` at `boss-grid` (240 ms into the beat, when both firing lamps are lit), `big_win` at `aim`, and `base-after-boss` (same page, after the Boss round settles), at 1280x720 and 360x640. Each shot is saved twice: with the HUD (`-player.png`) and canvas only. |

### Where the state comes from

The state comes from the existing round state, not a new source. `main.mjs` `playRound()` walks `buildTimeline(book)`. `showBoss(step)` sets `state.boss` on each Boss beat (`boss-breach`, `boss-grid`, `aim`, `fire`, `boss-impact`, `boss-clear`, `boss-exit`) for `boss_tier_1`, `boss_tier_2`, `boss_tier_3` and `boss_failed`, and clears it on the `tier` and `settled` beats. `world.pose(state)` already read `state.boss` for the breach proxy; the grade hangs off the same read. `cues.mjs` does not read timeline state (it plays whatever `playCue(step.phase)` passes), so there was nothing to hook there.

### How the values map onto the live renderer

The review page graded a baked atlas in a custom shader, with no tone mapping on that mesh. The live game is PBR lit and tone mapped with AgX at exposure 1.45. The mapping:

| Value | Review page | Live game |
| --- | --- | --- |
| Exposure, contrast, pivot, lift, shadow tint, vignette | Applied to the atlas colour in its shader | Same numbers and formula, applied to the whole frame in a full-screen pass. The scene renders to a linear HalfFloat target (4x MSAA); the pass applies the game's own AgX at 1.45 first, so the Base-looking frame stands where the atlas stood, then the grade, then sRGB. |
| Fog colour and density | Shader fog on the atlas | `scene.fog` colour `#0b0304`, density 0.034 (Base: `#16222e`, 0.055) |
| Background | `#060203` | `#060203` |
| Moon and sky fill 10 percent, street lamps out | Intensity scaling | Same. Street lamps are hidden rather than zeroed, so they do not count as live. |
| Breach key: colour, range, placement, ramp, kill 0.35 | Shader lamp, gain 1.2 (additive) | `PointLight` with the same colour, range, placement, ramp and kill. The gain is not a three.js intensity, so the intensity was calibrated (below): **8**, decay 2. |
| Firing lamps: 0.3 of the ray-cast depth, range 5.5 m | Shader banks | Pool lights 0 and 1 at the same rule. The intensity is the Base pool's full level, 1.5, not a new value. |
| Body emissive 0.12 to 0.28, halo 2.4 x 1.5 at 0.9 opacity, debris `#0a0406`, rim spot | three.js objects | Same values |

Key placement came out identical to the review page: 13.19 m from the stop camera against a 14.03 m facade in landscape, and 11.29 m against 12.01 m in portrait.

**Live lights (B3.4, six lamps plus the muzzle).** These are counted with `liveLights()` (visible down the parent chain, intensity above 0) in the captured frames.

| State | Live lights |
| --- | --- |
| Boss `boss-grid` | 2 firing `PointLight` (1.5, 5.5 m), `boss_key` (8, 4.6 m), `boss_rim` `SpotLight` (10, 3.6 m), `DirectionalLight` 0.34, `HemisphereLight` 0.11. That is **6 in total, 4 of them lamps**. The live greybox has no muzzle light; the shot is a line. |
| Base `aim` (unchanged) | 2 street `PointLight` 0.65, 4 pool `PointLight` (1.5 / 1.331 / 1.163 / 0.994), `DirectionalLight` 3.4, `HemisphereLight` 1.1 |

The unit test checks the six-light total on every Boss beat of all four hunts, in both aspects, with reduced motion on and off.

## How to run it

```sh
# studio root; the CC0 packs stay outside the repository
.venv/Scripts/python games/hollow-watch/mock/serve.py --port 8787
HOLLOW_WATCH_CC0_DIR=C:/Users/Garza/AppData/Local/hermes/cache/scratch/hw-cc0 \
  npm --prefix games/hollow-watch/frontend/greybox --workspaces=false run dev -- --port 5199
# second terminal
OUT=C:/Users/Garza/AppData/Local/hermes/cache/scratch/hw-boss-live
cd games/hollow-watch/frontend/greybox && node qa/boss-live-capture.mjs http://127.0.0.1:5199/ "$OUT" final
cd ../.. && python tools/opening-contrast.py layout/hollow-watch-layout.json 16x9 "$OUT/final-boss-landscape.png"
python tools/opening-contrast.py layout/hollow-watch-layout.json 9x16 "$OUT/final-boss-portrait.png"
```

For the preview-public run, start the dev server with `--mode preview-public`, without the CC0 directory and without the wallet. Then run the same script with output to `$OUT/preview`. The `pre` frames were captured with the same script and server before `scene.mjs` and `main.mjs` were edited. The `ppre` preview frames were captured with the original two files swapped back in, and the edited files were restored afterwards (hashes checked). The contact sheet is `$OUT/hollow-watch-p3-boss-live-grade.jpg` (1684 x 720): pre and post, Boss and Base, both aspects, with the HUD.

## Measured results

All captures: Edge headless, SwiftShader WebGL 2, reduced motion, recorded `boss_tier_1` `boss-grid` (tier 1) and `big_win` `aim`. There were no page errors in any capture. Two `before` runs of the unmodified game were pixel-identical on all six frames, so the harness is deterministic.

### Base regression

0 changed pixels in every comparison:

- Live dev, CC0, canvas only: pre against final, Base and Base-after-a-Boss-round, at 1280x720 and 360x640. The `-player` frames (with the HUD) match too.
- Preview-public mode, flat greys: `ppre` against `ppost`, the same four comparisons plus the `-player` frames.
- Harbor review page (`qa/boss-grade-capture.mjs`): against the previous round's `hw-boss-lamp/lamp-*` frames, **Base and Boss**, both aspects. Before the `{ bossGrade: false }` opt-out, the review page's Boss frames changed by 519,764 pixels (landscape) and 104,669 pixels (portrait) because the live rig was added on top of the harbor look. That was caught here and fixed, so the review page reproduces the validated Boss frames again.

### Value structure

These are `tools/concept-gate.py` `stats`, with p99 and red-dominant share added (R > 64, R > 2G and R > 2B), on canvas-only frames.

| Image | Mean | Below 0.15 | p10 / p50 / p90 | p99 | Red-dominant |
| --- | ---: | ---: | --- | ---: | ---: |
| Concept `street_mood_brick` | 0.1192 | 71.9% | 0.000 / 0.078 / 0.298 | 0.647 | 0.0% |
| Live Boss 16:9, before | 0.1595 | 50.4% | 0.020 / 0.149 / 0.310 | 0.475 | 0.0% |
| Live Boss 16:9, after | 0.0395 | 92.2% | 0.012 / 0.020 / 0.098 | 0.416 | 9.3% |
| Live Boss 9:16, before | 0.1473 | 59.4% | 0.039 / 0.125 / 0.267 | 0.455 | 0.0% |
| Live Boss 9:16, after | 0.0579 | 87.7% | 0.012 / 0.020 / 0.180 | 0.561 | 16.7% |
| Live Base 16:9, before = after | 0.1589 | 51.0% | 0.020 / 0.145 / 0.310 | 0.482 | 0.0% |
| Live Base 9:16, before = after | 0.1557 | 56.1% | 0.043 / 0.125 / 0.275 | 0.494 | 0.1% |
| Preview Boss 16:9, before / after | 0.1718 / 0.0382 | 51.5% / 92.8% | | 0.376 / 0.435 | 0.0% / 8.2% |
| Preview Boss 9:16, before / after | 0.1484 / 0.0600 | 60.4% / 87.0% | | 0.365 / 0.592 | 0.0% / 18.6% |

For comparison, the review page's validated Boss frames measured mean 0.0537, 90.3 percent below 0.15, p99 0.329 and 9.1 percent red-dominant in landscape. In portrait they measured 0.0805, 82.1 percent, p99 0.533 and 22.8 percent. The live grade lands in the same place: the street is crushed and the breach is the only strong source.

### Opening contrast

`tools/opening-contrast.py`, layout v1 quads, canvas only.

| Frame | Openings at 1.5x or more | Worst |
| --- | ---: | ---: |
| Live Boss 16:9, before / after | 1/15 / 3/15 | 0.41x / 0.34x |
| Live Boss 9:16, before / after | 1/15 / 1/15 | 0.40x / 0.14x |
| Live Base 16:9, before = after | 3/15 | 0.38x |
| Live Base 9:16, before = after | 3/15 | 0.39x |
| Preview Boss 16:9, before / after | 1/15 / 5/15 | 0.41x / 0.38x |
| Preview Boss 9:16, before / after | 2/15 / 2/15 | 0.44x / 0.49x |

The preview-mode `before` reproduces the review page's own "Boss before (proxy)" row (16:9 1/15 worst 0.41x, 9:16 2/15 worst 0.44x, same per-cell values). That page and the flat-grey live game draw the same frame, which cross-checks the harness.

Firing zone in the live game (reels 1 and 2, the only cells that play in Boss Hunt):

| Cell | 16:9 before | 16:9 after | 9:16 before | 9:16 after |
| --- | ---: | ---: | ---: | ---: |
| c0_r0 | 0.46x | 0.64x | 0.54x | 0.45x |
| c0_r1 | 0.46x | 3.10x | 0.59x | 1.15x |
| c0_r2 | 0.43x | 0.41x | 0.42x | 0.14x |
| c1_r0 | 0.41x | 0.34x | 0.40x | 0.62x |
| c1_r1 | 0.83x | 5.35x | 0.74x | 3.54x |
| c1_r2 | 0.90x | 0.39x | 0.82x | 0.86x |
| At 1.5x or more | 0/6 | 2/6 | 0/6 | 1/6 |

The middle row of each firing column now reads strongly. Rows 0 and 2 do not, and several of them are darker against their wall than in the ungraded game, because the grade crushes whatever the one middle lamp does not reach. The worst portrait opening (c0_r2, 0.42x to 0.14x) is in this group. The opening-contrast gate was failing on Boss Hunt before this change (1/15 in both aspects) and still fails; no previously passing check now fails, but this per-cell loss is real and is listed under open risks. A ray cast through the tool's 7 x 7 inset grid in the live scene shows the two causes:

- c0 rows 0 and 2 hit the greybox room shell (37 to 48 of 49 samples). The room is visible, so the darkness is the one-lamp-per-column limit (cause 3 in the previous checkpoint), now visible on reel 1 as well.
- c1 hits `mass_brick` (the `building-mass.mjs` backdrop) on 37 / 45 / 49 of 49 samples in landscape and 37 / 45 / 35 in portrait. The middle ray hits it 0.70 m (landscape) and 0.77 m (portrait) behind the opening, against 1.98 m and 1.95 m for c0's room. In the live game the backdrop also fills reel 2 in **portrait**; on the review page that was a landscape-only problem. As instructed, this defect was left alone.

### Calibration

These are Boss-only captures, and each run's rendered intensities were read back from `diag.lights()` before the run was used.

| Key intensity (firing 1.5) | Red-dominant 16:9 / 9:16 | p99 16:9 / 9:16 |
| ---: | --- | --- |
| 8 (kept) | 9.3% / 16.7% | 0.416 / 0.561 |
| 12 | 9.6% / 19.0% | 0.420 / 0.580 |
| 16 | 10.0% / 20.6% | 0.427 / 0.600 |

The rule was the landscape red-dominant share closest to the review page's validated 9.1 percent, which picked 8. It also keeps portrait furthest from the review page's 22.8 percent red spill. The firing lamp at 3 (key 12) instead of 1.5 raised c0_r1 (16:9 3.02x to 5.05x) and left rows 0 and 2 where they were (0.63x / 0.40x to 0.55x / 0.37x), so the Base pool level was kept.

### Renderer counts

| Frame | Draw calls | Triangles |
| --- | ---: | ---: |
| Live Boss 16:9, before | 85 | 11634 |
| Live Boss 16:9, after | 86 scene + 1 grade pass | 11636 + 2 |
| Live Boss 9:16, before / after | 85 / 86 + 1 | 11682 / 11684 + 2 |
| Live Base 16:9 / 9:16, before = after | 108 | 16216 / 16264 |

Boss Hunt adds one HalfFloat 4x MSAA render target at drawing-buffer size, plus one full-screen pass. The extra scene draw call is the halo sprite.

### Regression checks

Run after the final edit:

- Greybox unit tests: 73 passed, 0 failed (63 existing and 10 new).
- `tools/check-layout.mjs`: 15/15 anchors at 1280x720, 608x1081 and 360x640, minimum opening 76.70, 67.38 and 45.09 CSS px, no hero or HUD overlap. These are the same figures as before the change.
- `mock` and `tests` pytest suites pass.
- `vite build` (default) and `vite build --mode preview-public` both build, into a scratch directory; the repository's `dist/` was not touched. The grade constants are present in both bundles.

The final capture of the final file state matches the tuned `post` capture with 0 changed pixels on all six frames.

## Assumptions

- The grade runs after AgX in display space, because that is the space the validated numbers were tuned in (atlas colour, then sRGB). B8.2 puts the state LUT before tone mapping. When the fix-04 LUT pipeline lands, these numbers should be baked into a LUT and moved there.
- The grade covers the whole frame (hero, breach, props). On the review page it covered only the bake, and the greybox overlays were crushed by their lights instead. In the live game everything is real geometry, so a frame grade is the closer match to a state grade.
- The grade switches on at `boss-breach` and off at the `tier` beat, the same boundaries `state.boss` already had. Only the key ramps (550 ms).
- One snapped frame per aspect is the comparison unit, as in the earlier rounds. The breach ramp and the kill state are covered by unit tests, not captures.

## Open risks

These are carried over and not re-argued here.

- **Column 1 (reel 2) occlusion:** the `building-mass.mjs` backdrop fills the c1 openings, in both aspects in the live game. It was out of scope this round and was left alone.
- **Hot accents are still weaker than the concept:** p99 0.416 (16:9) against the concept's 0.647, though above the review page's 0.329.

Found or sharpened this round:

- **Firing rows 0 and 2:** one lamp per column lights only the middle room. Under the grade, 4 of the 6 firing openings fall below their wall in both landscape and portrait, some darker than ungraded (portrait c0_r2 0.42x to 0.14x). Fixing it needs a light per room or occlusion-aware lighting, which the six-light ceiling constrains. Boss Hunt is now at six live lights in total.
- **Portrait red spill:** the key range is not scaled per aspect, and portrait is 16.7 percent red-dominant against 9.3 percent in landscape.
- **Fog is thinner in Boss Hunt than in Base:** the validated Boss density (0.034) is below the live Base density (0.055). On the review page Boss was denser than its base. The colour is near black, so distance still goes dark, but this is a literal port of the value, not its intent.
- **No frame grade on WebGPU:** on `?renderer=webgpu` and `fallback` the Boss lights apply but the frame grade does not (GLSL pass). The default WebGL path has it.
- **First-breach shader compiles:** the first breach in a session adds a spot light and changes the point-light count, so new program variants compile. This was not measured on hardware.
- **Breach proxy:** the proxy body still floats about 8 m in front of the facade; the breach kit and boss model (B7) must replace it.
- **QA quirk:** Vite reloads the first page served after any source edit about a second after load. The capture script waits 4 s and is retried once.
- **Concurrent edits:** during this session, another process modified `frontend/greybox/plate.mjs` and `plate-test.html`. Those files were not touched here and `main.mjs` does not import them, but the source tree was not quiescent.
- **SwiftShader only:** every number is SwiftShader in Edge headless. Nothing here is a GPU or device result.

## Follow-up: reel 2 occlusion

**Result: the occlusion is fixed, but the c1 openings do not pass 1.5x. They get worse.** In Boss Hunt the column 1 openings now show their rooms instead of the `building-mass.mjs` warehouse backdrop. Base frames are unchanged: 0 changed pixels. The 5.35x (16:9) and 3.54x (9:16) that c1_r1 scored before were not a lit room. They were the firing lamp, hung 0.21 m behind the opening, lighting the backdrop's brick face 0.70 m behind it. With the real room visible, c1_r1 measures 0.85x (16:9) and 0.63x (9:16), and no c1 cell reaches 1.5x in either aspect. Nothing was committed, the public demo was not touched, and no other title was touched.

### What changed

The change is conditional on the same `state.boss` read as the rest of the grade (`graded = bossGrade && Boolean(boss)` in `pose()`).

| File | Change |
| --- | --- |
| `building-mass.mjs` | The warehouse block stays merged into `mass_brick`, so it is the same draw call and the same Base geometry. Its 36 vertices are one contiguous run in the merged buffer, and the module now returns `backdrop.setPush(m)`. That call moves the run `m` metres further from the camera. `setPush(0)` writes the saved Base floats back, bit for bit. The masts are not moved. |
| `boss-grade.mjs` | `BOSS_BACKDROP = { push: 1.5 }`. This puts the block's front face 2.2 m behind the front facade, behind the 0.3 m reveal plus the 1.5 m room box (1.8 m). |
| `scene.mjs` | `pose()` calls `setPush(graded ? 1.5 : 0)`. The firing-lamp ray cast now runs with the backdrop where Boss Hunt puts it, so the c1 lamp follows the existing 0.3-of-depth rule into its room. Depth went from 0.70 to 1.79 m (16:9) and from 0.77 to 1.80 m (9:16), and the lamp from 0.21 to 0.54 m. The culling sphere is computed at rest first. `bossGrade: false` (the review page) never moves the block. `buildWorld` also returns `backdrop`. |
| `boss-grade.test.mjs` | 4 new tests (2 per aspect). In Boss Hunt, the first static surface behind c1_r0..r2 is not `mass_brick` and is more than 1.5 m deep, and in Base it still is `mass_brick` (negative control). After a full `boss_tier_1` hunt the backdrop's position array equals a fresh build's, and with `bossGrade: false` it never moves. With `push: 0` all 4 fail (checked, then restored byte-identical). |

### Ray cast (7 x 7 grid in the tool's 22% / 18% inset, stop camera, visible meshes)

| Cell | Boss before | Boss after | Base (unchanged) |
| --- | --- | --- | --- |
| c1_r0 16:9 | `mass_brick` 35, symbol 14 | room shell 35, symbol 14 | `mass_brick` 37, symbol 12 |
| c1_r1 16:9 | `mass_brick` 45, symbol 4 | room shell 45, symbol 4 | `mass_brick` 43, symbol 6 |
| c1_r2 16:9 | `mass_brick` 49 | room shell 49 | `mass_brick` 48, symbol 1 |
| c1_r0 9:16 | `mass_brick` 35, symbol 14 | room shell 35, symbol 14 | `mass_brick` 35, symbol 14 |
| c1_r1 9:16 | `mass_brick` 44, symbol 5 | room shell 44, symbol 5 | `mass_brick` 42, symbol 7 |
| c1_r2 9:16 | `mass_brick` 42, ground 7 | room shell 42, ground 7 | `mass_brick` 40, ground 7, symbol 2 |

c0 hits are identical before and after. The middle-sample distance for c1 went from 14.80 to 15.89 m (16:9) and from 12.84 to 13.86 m (9:16).

### Base regression

`qa/boss-live-capture.mjs` uses the same server setup as above (CC0 dev, P1 wallet). The `pre` frames were captured on this round's starting files before any edit. The `post` frames were captured on the final files. The `pre` Boss contrast reproduces this checkpoint's "after" column exactly, which cross-checks the harness.

- Base `aim` and Base after a Boss round, 1280x720 and 360x640, canvas-only and `-player`: **0 changed pixels in all 8 comparisons** (max delta 0).
- Boss `boss-grid`: 35,061 pixels changed (16:9) and 26,307 (9:16), canvas only. The changes are confined to the facade region (bbox `(364,125)-(907,531)` and `(11,92)-(346,423)`).
- There were no page errors in any capture. Draw calls and triangles are unchanged: Boss 86 / 11636 (16:9) and 86 / 11684 (9:16), Base 108 / 16216 and 108 / 16264.

### Firing zone (`tools/opening-contrast.py`, layout v1 quads, canvas only)

| Cell | 16:9 before | 16:9 after | 9:16 before | 9:16 after |
| --- | ---: | ---: | ---: | ---: |
| c0_r0 | 0.64x | 0.65x | 0.45x | 0.53x |
| c0_r1 | 3.10x | 3.17x | 1.15x | 1.88x |
| c0_r2 | 0.41x | 0.41x | 0.14x | 0.21x |
| c1_r0 | 0.34x | 0.22x | 0.62x | 0.15x |
| c1_r1 | 5.35x | 0.85x | 3.54x | 0.63x |
| c1_r2 | 0.39x | 0.23x | 0.86x | 0.20x |
| At 1.5x or more | 2/6 | 1/6 | 1/6 | 1/6 |

"Before" is this checkpoint's "after", re-measured on this round's `pre` capture.

Whole frame, Boss: 16:9 went from 3/15 (worst 0.34x) to 2/15 (worst 0.22x), and 9:16 from 1/15 (worst 0.14x) to 1/15 (worst 0.15x). Base is unchanged at 3/15 (worst 0.38x) and 3/15 (worst 0.39x).

c0 moved mostly through its wall ring. The c0 opening values moved by at most 0.004 (portrait c0_r1 from 0.1344 to 0.1386), while portrait c0_r1's ring went from 0.1166 to 0.0739, so c0_r1 now passes in portrait. c3 is not in the firing zone, but its ratios also dropped (16:9 c3_r1 from 1.07x to 0.78x). This is probably because c3's rooms are backed by the same warehouse. That cause is an inference: c3 was not ray cast.

Value stats for Boss after (`imgtool.py stats`): 16:9 mean 0.0375, 92.8 percent below 0.15, p99 0.361 (was 0.416), red-dominant 8.7 percent (was 9.3). 9:16 mean 0.0511, 89.6 percent, p99 0.498 (was 0.561), red-dominant 14.7 percent (was 16.7).

### Why c1 still fails

A diagnostic Boss-only capture pushed the backdrop but left the c1 lamp at its old 0.21 / 0.23 m. It scored c1_r1 1.09x (16:9) and 0.86x (9:16), with rows 0 and 2 at 0.22x / 0.24x and 0.14x / 0.20x. So lamp placement is not the limit either. A c1 room lit by one 1.5-intensity lamp reads about as bright as c0's (opening 0.087 to 0.106 against c0_r1's 0.096). But the c1 wall ring sits next to the c2 breach and takes the red key: 0.097 to 0.102, against c0's 0.030. Rows 0 and 2 have no lamp of their own, which is the existing one-lamp-per-column limit. Getting c1 past 1.5x would take a brighter or second c1 room light, or keeping the breach key off the c1 surround. Both are lighting changes that touch the six-light ceiling, and they were not attempted here.

### Checks run on the final files

- Greybox unit tests: **77 passed, 0 failed** (73 existing and 4 new).
- `tools/check-layout.mjs`: 15/15 anchors at 1280x720, 608x1081 and 360x640, minimum opening 76.70, 67.38 and 45.09 CSS px, no hero or HUD overlap. These are the same as before.
- The diagnostic edit to `scene.mjs` was reverted and checked with `cmp` against the saved final copies. The `post` capture is of the final files.
- `git log -3` is unchanged (`62ad0db` at HEAD). `loop/`, `plate.mjs` and `plate-test.html` were not touched.

Evidence is in `C:/Users/Garza/AppData/Local/hermes/cache/scratch/hw-boss-occl/`: `pre-*` and `post-*` frames and reports, `diag/oldlamp-*`, `probe-pre.json` and `probe-post.json` (ray cast), `raycast-probe.mjs`, `orig/` (this round's starting files, to revert) and `final/`.

### Decision needed

The change is left in place because it is correct geometry: Boss Hunt now shows reel 2's rooms, not a wall. It also makes the gate numbers worse on c1, and on c3, where the change was not aimed. Reverting means copying the four files back from `orig/` (`scene.mjs`, `building-mass.mjs`, `boss-grade.mjs`, `boss-grade.test.mjs`). The open risk "Column 1 (reel 2) occlusion" is closed as an occlusion defect. It is replaced by: **c1 rooms read darker than their breach-lit wall in Boss Hunt (best c1 cell 0.85x / 0.63x).**

## 2026-11-29 — Boss Hunt targets a framed picture

**Current best-guess interpretation of the owner’s clarification:** the player shoots a flat picture in a frame on the wall. The picture glows red when hit; a creature does not emerge from it. This replaces the live proxy interpretation above. The wood frame, oval mat and watchman profile are provisional artwork, not an approved likeness or a decision about which character belongs in each tier.

The shot now lands on a fixed 0.72 × 0.96 m print, 0.04 m proud of a Boss-only brick infill at c2_r1. Its short edge follows the hanging-board scale in `facade-detail.mjs`: the 1.43 m landscape window gives a board drop of `1.43 × .55 − .08 ≈ .71 m`, rounded to .72 m for a 3:4 print. A damaging `boss-impact` brightens the ink; a miss does not. Reduced motion uses a steady tint for the hit beat. The picture stays mounted through the kill. The old dome and falling chunks remain only in the opt-out historical review fixture.

| Recorded `boss-grid` | 1280 × 720: before → after | 360 × 640: before → after |
| --- | --- | --- |
| Target width × height (m) | 1.08 × 2.21 → 0.72 × 0.96 | 0.71 × 1.54 → 0.72 × 0.96 |
| Target distance from camera (m) | 6.01 → 13.99 | 6.00 → 11.97 |
| Actual halo width × height (m) | 2.58 × 3.32 → 0.56 × 0.78 | 1.70 × 2.31 → 0.56 × 0.78 |
| Red key range (m) | 4.60 → 1.25 | 4.60 → 0.50 |
| Red-dominant pixels (%) | 8.667 → **0.406** | 14.677 → **0.338** |
| Mean brightness (0–1) | 0.0375 → 0.0249 | 0.0511 → 0.0348 |

The old `2.4 × 1.5` halo values were **multipliers** on the moving core, not its world dimensions. The replacement halo is in metres and stays inside the frame. The key is 0.38 m in front of the wall at intensity 0.65 (was 8). Shortening its reach alone did not remove the portrait bias: with the provisional target and the key turned **off**, the amber firing rooms and remaining picture/scene still measured 0.298% red in landscape versus 1.143% in portrait. The two firing lamps therefore keep their Base amber in landscape and use warm straw `#fffadf` in portrait Boss Hunt only. Their range, position and intensity are unchanged. Base restores the original lamp colour.

**Verification.** Same local CC0 game, wallet, recorded fixtures and `qa/boss-live-capture.mjs` as the occlusion follow-up. Fresh `pre`/`post` captures, Edge/SwiftShader, reduced motion; both successful runs had no page errors. Brightness uses `tools/concept-gate.py`’s `stats()`; red is `R > 64 && R > 2G && R > 2B` on canvas-only RGB. **All eight Base comparisons had 0 changed pixels**, including after a full Boss round, at both sizes, with and without HUD. The greybox suite passed **79/79** (77 prior tests plus one portrait-target test per aspect); mock/title pytest passed **10/10**. The layout checker retained 15/15 anchors on all three viewports. `opening-contrast.py` still fails the independent room-readability gate: 2/15 → 2/15 in landscape (worst 0.22× → 0.40×), 1/15 → 2/15 in portrait (0.15× → 0.20×). These are not hardware results or P3 signoff.

Evidence: `C:/Users/Garza/AppData/Local/hermes/cache/scratch/hw-boss-frame/` (`pre-*`, `post-*`, `measure.py`, `*-contrast-*.txt`, `tests.txt`). Live changes: `boss-portrait.mjs`, `boss-grade.mjs`, `scene.mjs`, `boss-grade.test.mjs`. No commit or public-demo update; no edits to another title, `loop/`, `plate.mjs` or `plate-test.html`.
