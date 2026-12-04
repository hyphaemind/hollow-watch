# P3 Boss Hunt grade: checkpoint (2026-11-28)

Closes, on the harbor-look review path only, two gaps that `P3_REPORT.md` lists as open: "Boss Hunt still falls back to the greybox proxy" and "contrast is too low". This is a local look-development checkpoint, not P3 signoff; the side by side judgement stays with the owner. No commit, no public preview change, no other title touched.

## Context that limits this result

- `main.mjs` no longer mounts `harbor-look.mjs` (its comment: look development suspended, the baked atlas failed P3), and `scene.mjs` no longer calls a look's `decorate`. The game a player runs is unchanged by this checkpoint. The grade is exercised by a local review page that builds the same world the game builds.
- `hollow-watch-fix-04-hybrid-prerender.md` moves state grades to LUTs over the composited plate. What transfers from this round is the grade values and the key light placement, not the harbor shader itself.
- `loop/loop-state.json` names `street-is-a-street` / `tools/street-relief.py` as `next_action`. This round did not advance that action and did not edit the state file.
- Reference: the owner's image (fixed-camera horror style) reached this session only as a written description from the delegating session; the image itself was not viewed here. Only the lighting technique was used: crushed near-black ambient, the threat as a self-lit red source that throws red onto the stone framing it, a single warm rim on the player, and a heavy vignette carrying depth. No character, composition or content was taken from it.

## What changed

| File | Change |
| --- | --- |
| `frontend/greybox/harbor-look.mjs` | Boss Hunt keeps the baked atlas visible and switches to a `BOSS_GRADE` uniform set (exposure 0.78, contrast 1.7, pivot 0.10, lift 0, red-black shadow tint and fog, fog density 0.034, vignette 0.62) instead of hiding the art behind the greybox proxy. A fourth light uniform, `BOSS_KEY`, is the breach: red `#ff2e12`, gain 1.2, range 4.6 m, placed in the c2 breach just proud of the facade so the creature is backlit and the stone around the hole takes the red. The breach body gets an emissive red and an additive halo sprite; breach chunks go near black so they read as silhouettes. Moon and sky fill drop to 10 percent and the street lamps to 0 (B6.4: lamps blow out), by intensity, so the light count does not change. One warm `SpotLight` rims the hero. The firing-zone rooms (reels 1 and 2) reuse the two room banks. The base grade is restored on exit. The projected-plate path keeps the old proxy fallback. |
| `frontend/greybox/scene.mjs` | `buildWorld` also returns `street`, `walls`, `floor`, `hero` and `breach` (`{ group, core }`) so a look can decorate the world from outside. No rendering change. |
| `frontend/greybox/boss-grade-review.html` | New, local only (not a Vite build input). Builds the world, decorates it with the harbor look, poses one snapped step from a recorded book through `buildTimeline`, renders with the `main.mjs` output stack (AgX, exposure 1.45, sRGB). |
| `frontend/greybox/qa/boss-grade-capture.mjs` | New. Edge headless, SwiftShader. Captures `boss_tier_1` at `boss-grid` and `big_win` at `aim`, 1280x720 and 360x640, and writes a JSON report. |

Live lights in Boss Hunt: two banks, the breach key, the muzzle (only while firing) and the rim spot, five at most, under B3.4's six.

## How to run it

```sh
ART=C:/Users/Garza/AppData/Local/hermes/cache/scratch/hw-blender/atlas   # existing P3 export, outside the repo
OUT=C:/Users/Garza/AppData/Local/hermes/cache/scratch/hw-boss-grade
HOLLOW_WATCH_HARBOR_DIR="$ART" npm --prefix games/hollow-watch/frontend/greybox \
  --workspaces=false run dev -- --port 5199
# second terminal
cd games/hollow-watch/frontend/greybox
node qa/boss-grade-capture.mjs http://127.0.0.1:5199/ "$OUT" final
cd ../..
python tools/opening-contrast.py layout/hollow-watch-layout.json 16x9 "$OUT/final-boss-landscape.png"
python tools/opening-contrast.py layout/hollow-watch-layout.json 9x16 "$OUT/final-boss-portrait.png"
```

No Blender run was needed. The grade sits on the existing atlas, so no re-bake happened (Blender 5.2.5 is present under `hw-blender/` if a baked Boss variant is wanted later). The `before` frames were captured with the same page and script before `harbor-look.mjs` was edited. Side by side sheet: `$OUT/hollow-watch-p3-boss-grade.jpg` (2576 x 1460).

## Measured results

Edge headless, SwiftShader WebGL 2, reduced motion, recorded `boss_tier_1` step `boss-grid` (tier 1). No page errors in any capture.

**Renderer counts** (`renderer.info`, one frame):

| Frame | Draw calls | Triangles |
| --- | ---: | ---: |
| Boss 1280x720, before (proxy) | 85 | 11634 |
| Boss 1280x720, after (graded atlas) | 50 | 100347 |
| Boss 360x640, before | 85 | 11682 |
| Boss 360x640, after | 50 | 114995 |
| Base 1280x720, before and after | 72 | 104927 |

**Base regression:** `big_win` at `aim`, before vs after, 0 changed pixels at both 1280x720 and 360x640. The base grade is unchanged.

**Value structure** (`tools/concept-gate.py` `stats`; red-dominant = R > 64 and R > 2G and R > 2B):

| Image | Mean | Below 0.15 | p10 / p50 / p90 | p99 | Red-dominant |
| --- | ---: | ---: | --- | ---: | ---: |
| Concept `street_mood_brick` | 0.1192 | 71.9% | 0.000 / 0.078 / 0.298 | 0.647 | 0.0% |
| Boss 16:9 before | 0.1629 | 54.3% | 0.031 / 0.102 / 0.369 | 0.376 | 0.0% |
| Boss 16:9 after | 0.0537 | 90.3% | 0.000 / 0.020 / 0.145 | 0.329 | 9.1% |
| Boss 9:16 before | 0.1429 | 61.7% | 0.039 / 0.125 / 0.267 | 0.365 | 0.0% |
| Boss 9:16 after | 0.0805 | 82.1% | 0.008 / 0.020 / 0.310 | 0.533 | 22.8% |

The mid-tone gap is closed and overshot: after, more of the frame sits below 0.15 than in the concept. The hot accents are not: landscape p99 fell from 0.376 to 0.329 against the concept's 0.647. Part of that is the metric (luminance weights red at 0.2126, so a saturated red source reads dim), and part is real: the breach body stays below the brightness that would push AgX into pink.

**Opening contrast** (`tools/opening-contrast.py`, layout v1 quads):

| Frame | Openings at 1.5x or more | Worst |
| --- | ---: | ---: |
| Boss 16:9 before | 1/15 | 0.41x |
| Boss 16:9 after | 3/15 | 0.23x |
| Boss 9:16 before | 2/15 | 0.44x |
| Boss 9:16 after | 2/15 | 0.34x |
| Base 16:9 after (unchanged harbor) | 2/15 | 0.33x |
| Base 9:16 after (unchanged harbor) | 0/15 | 0.39x |

Firing zone only (reels 1 and 2 are the only cells that play in Boss Hunt):

| Cell | 16:9 before | 16:9 after | 9:16 before | 9:16 after |
| --- | ---: | ---: | ---: | ---: |
| c0_r0 | 0.44x | 0.52x | 0.44x | 1.00x |
| c0_r1 | 0.67x | 2.20x | 0.85x | 1.08x |
| c0_r2 | 0.52x | 0.67x | 0.54x | 0.97x |
| c1_r0 | 0.53x | 0.24x | 0.46x | 1.08x |
| c1_r1 | 1.02x | 0.40x | 0.67x | 1.57x |
| c1_r2 | 0.75x | 0.23x | 0.57x | 1.25x |

The firing zone does not pass the 1.5x bar in either version. Portrait improved in every firing cell; landscape improved in column 0 and got worse in column 1. A probe with the key range cut from 4.6 m to 3.0 m moved c1 only from 0.24x/0.40x/0.23x to 0.26x/0.43x/0.26x, so the red spill is not the cause. The likely cause (not yet probed) is the column 1 room lamp, which on screen lights the frame and surround more than the room interior. That probe was reverted. The base harbor look fails this gate the same way (table above), so the cause predates this change.

**Breach geometry** (distance from the stop camera): the proxy body stands at 6.01 m and the c2 facade at 14.03 m in landscape (6.00 m and 12.01 m in portrait). The proxy floats about 8 m in front of the wall it is meant to break through. The key light was placed at the facade (13.19 m and 11.29 m) so the red comes from the breach and not from the middle of the street.

Regression checks: greybox unit tests 63 passed, 0 failed. `tools/check-layout.mjs`: 15/15 anchors at 1280x720, 608x1081 and 360x640, minimum opening 76.70, 67.38 and 45.09 CSS px, no hero or HUD overlap.

## Assumptions

- Lamps blow out on the breach and only the firing-zone rooms reignite on `boss-grid`; B6.4 does not say whether they relight, but legibility of reels 1 and 2 requires it.
- The breach key belongs at the facade hole, not at the proxy body, because the brief has the boss breaking through the front facade (B6.0 rule 3) and the proxy depth is a blockout value.
- One snapped frame per aspect is the comparison unit, as in the P3 browser matrix. The breach ramp (550 ms, from the breach push) and the kill state (key at 35 percent) are coded but were not captured.
- Grade values were tuned in three passes on these frames by eye against the written reference technique, then measured. They are not fitted to the concept histogram.

## Follow-up round: firing-zone lamp depth

One change, in `harbor-look.mjs` only: in Boss Hunt the two room banks (reels 1 and 2) no longer use the base placement. At decorate time a ray from the stop camera through the middle opening of each column finds the bake's room back wall, and the lamp hangs at 0.3 of that depth behind the opening, range 5.5 m (base: 4.0 m). Base placement and range are untouched. Captures in `C:/Users/Garza/AppData/Local/hermes/cache/scratch/hw-boss-lamp/` (`pre-*` = the checkpoint code, `lamp-*` = this change).

**Hypothesis check.** Ray casts against the exported GLBs: the bake's room back wall (a 0.08 m slab facing the camera) is 0.97 to 1.11 m behind the facade on the middle ray in landscape and 0.56 to 0.64 m in portrait. The old lamp sat 1.30 m (c0) and 1.69 m (c1) behind the facade in landscape, 1.14 m and 1.45 m in portrait: behind the back wall in every case, so it lit the wall's rear face (normal against the lamp: -0.34 on c1_r0, -0.99 on c1_r1, -0.23 on c1_r2, landscape) plus the jambs and frames. The hypothesis was right about the lamp, but it was only one of three causes:

1. Lamp outside the room: fixed by this change.
2. Landscape reel 2 (c1) is not showing the bake's room at all. A scene ray cast on the inset sample grid that `opening-contrast.py` uses hits `mass_brick` first on 34/49 (c1_r0), 42/49 (c1_r1) and 49/49 (c1_r2) samples. It is the far backdrop block in `building-mass.mjs` (`backZ = frontFar.z - 2.2`, depth 3), whose front face is 0.7 m behind the front facade, inside the 0.97 m bake room, and greybox-lit (crushed in Boss Hunt). Portrait rooms are 0.56 to 0.64 m deep, so the backdrop stays behind them there. No lamp setting can light that face.
3. One lamp per column, at the middle row. With no occlusion in the shader, the top and bottom rooms are farther from the lamp than the wall band between them, so rows 0 and 2 trail row 1 at every setting tried.

**Sweep** (depth fraction 0.3/0.5/0.8 by range 3.0/4.0/5.5 m, both banks, nine runs): 0.3 by 5.5 m was the only setting that took all three reel 1 (c0) cells past 1.5x in both aspects; no setting passed c1_r0 or c1_r2 in either aspect, or any c1 cell in landscape.

| Cell | 16:9 before | 16:9 after | 9:16 before | 9:16 after |
| --- | ---: | ---: | ---: | ---: |
| c0_r0 | 0.52x | 2.14x | 1.00x | 1.90x |
| c0_r1 | 2.20x | 4.27x | 1.08x | 1.74x |
| c0_r2 | 0.67x | 2.10x | 0.97x | 1.51x |
| c1_r0 | 0.24x | 0.20x | 1.08x | 1.16x |
| c1_r1 | 0.40x | 0.34x | 1.57x | 2.03x |
| c1_r2 | 0.23x | 0.15x | 1.25x | 1.39x |
| Firing cells at 1.5x or more | 1/6 | 3/6 | 1/6 | 4/6 |
| All openings (tool summary) | 3/15, worst 0.23x | 4/15, worst 0.15x | 2/15, worst 0.34x | 8/15, worst 0.30x |

`before` was recaptured with the checkpoint code in this round and matches the table above exactly. Base `big_win` at `aim`: 0 changed pixels at 1280x720 and 360x640 against `pre`. No page errors in any capture. Greybox unit tests: 63 passed, 0 failed.

Diagnostic only, reverted (`building-mass.mjs` is byte-identical to before): with the backdrop pushed to `frontFar.z - 3.0`, the landscape c1 ray samples hit the bake room (0.6 to 1.1 m) and landscape c1_r1 went from 0.34x to 2.19x with this lamp; c1_r0 and c1_r2 reached only 0.91x and 0.97x (cause 3). That probe changed 72,897 base pixels in landscape and 11,837 in portrait, so it is a composition change and was not kept.

## Open risks

- The harbor look is not reachable from the game (`main.mjs`), so nothing here is visible in a played round. Porting the grade to the fix-04 plate compositor as a LUT is separate work.
- Firing-zone legibility is **partially fixed, not passing**. Reel 1 (c0) passes 1.5x in all three rows in both aspects (worst 1.51x, portrait c0_r2, which is marginal). Reel 2 (c1) still fails: landscape 0.20x / 0.34x / 0.15x, worse than before (0.24x / 0.40x / 0.23x), because the longer range brightens the facade around c1 while the opening shows the greybox backdrop; portrait 1.16x / 2.03x / 1.39x. Two causes remain, both outside the lamp: (a) the `building-mass.mjs` backdrop face 0.7 m behind the front facade sits inside the landscape bake rooms and fills the c1 openings; (b) one lamp per column at row 1 cannot make rows 0 and 2 brighter than their surround. Fixing (a) changes base composition; fixing (b) needs a light per room or occlusion in the harbor shader, which the six-light ceiling (B3.4) constrains.
- The 5.5 m firing lamp spills warm light onto the left building's base, the street props below it and the c1 frames (visible in `lamp-boss-landscape.png`). It is not measured by any gate here.
- The base room lamps keep the old placement, which the same ray casts show is also behind the bake's back walls. Base fails the opening gate (2/15 landscape, 0/15 portrait); moving base lamps was out of scope for this round.
- Hot accents are weaker than the concept (p99 0.329 against 0.647 in landscape). A hotter core will need a value that AgX does not desaturate, or a tone-map exemption for the emitter.
- The key range is not scaled per aspect: portrait goes 22.8 percent red-dominant against 9.1 percent in landscape and the red reaches both side walls.
- The proxy body floats 8 m in front of the facade; the breach kit and the boss model (B7) must replace it before any composition is judged.
- The post-P3 greybox massing, facade detail and street props are still drawn over the harbor art in both versions; under the Boss grade they go dark, but they are not part of the bake.
- Every number is SwiftShader in Edge headless. Nothing here is a GPU or device result.
