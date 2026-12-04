# P3 Look development: report

Phase P3 of `docs/brief/01-MASTER-PROMPT.md` section 5, Track P: one block fully modeled, textured and baked, running inside the real game loop. Reported in the section 6 format. This is a checkpoint, not a signoff: the P3 gate is a side by side with the concept frames, and the judgement on that comparison is the owner's.

Scene detail, geometry QA and the Blender side live in `P3_BRICK_INN_CHECKPOINT.md`. This document covers what the browser actually runs and what was measured.

## What changed

| File | Change |
| --- | --- |
| `assets/src/export_harbor_review.py` | Rewritten. Merges the set while keeping every authored material, unwraps and packs a UV set, bakes material and lighting to one texture atlas, then reprojects into greybox space. Replaces the previous vertex-colour bake. |
| `frontend/greybox/harbor-look.mjs` | Samples the baked atlas instead of vertex colours; adds the live room lamps and muzzle flash as shader uniforms; loads one pose on demand instead of both up front. |
| `frontend/greybox/harbor-lamps.mjs` | New. Assigns the five reels to two lamp banks and owns the ignition and fade curves. |
| `frontend/greybox/harbor-lamps.test.mjs` | New. Four tests over the bank assignment, the lamp ceiling and the ramp. |
| `frontend/greybox/scene.mjs` | Passes the clock and the motion preference to the look, so a look can animate. |
| `frontend/greybox/main.mjs` | Waits for the framed pose before building the world, and rebuilds when the orientation changes to a pose that is not loaded yet. |

## How to run it

```sh
BLENDER=.../blender.exe; OUT=...; ART=.../atlas
node games/hollow-watch/frontend/greybox/export-look-layout.mjs "$OUT/layout.json"
"$BLENDER" --background "$OUT/brick-inn-study.blend" --threads 10 --python-exit-code 1 \
  --python games/hollow-watch/assets/src/export_harbor_review.py -- "$OUT/layout.json" "$ART" 2048 16
HOLLOW_WATCH_HARBOR_DIR="$ART" npm --prefix games/hollow-watch/frontend/greybox \
  --workspaces=false run dev -- --port 5198   # http://127.0.0.1:5198/?look=harbor
```

The last two arguments are the atlas edge in pixels and the Cycles sample count. The export is unattended and takes a few minutes per pose at 2048/16 on CPU.

## Export

| Stop camera | Triangles | Materials baked | Atlas | Atlas coverage | Samples | GLB |
| --- | ---: | ---: | --- | ---: | ---: | ---: |
| `cam_stop` | 89031 | 37 | 2048 x 2048 | 30.6% | 16 | 7.54 MiB |
| `cam_stop_portrait` | 103631 | 37 | 2048 x 2048 | 26.9% | 16 | 8.75 MiB |

Atlas coverage is the share of texels brighter than 2/255, measured on the written PNG. It matters because it is the real texel density: the first attempt packed only **6.7%** of the atlas with `smart_project` alone, and adding a concave `pack_islands` pass raised the same set to **31.4%** at 1024.

## Presentation: functional pass

Edge with software WebGL 2 (SwiftShader), paused clock, same recorded `big_win` round in every profile.

| Profile | Reduced motion | Visible openings | Draw calls | Triangles | Lit banks at stop | Paid rounds | Balance delta | Failed requests |
| --- | --- | ---: | ---: | ---: | --- | ---: | ---: | ---: |
| Harbor 1280x720 | reduce | 15 | 38 | 89783 | c4, c3 | 1 | 27.00 | 0 |
| Harbor 360x640 | reduce | 15 | 38 | 104383 | c4, c3 | 1 | 27.00 | 0 |
| Harbor 1280x720 motion | no-preference | 15 | 38 | 89783 | c4, c3 | 1 | 27.00 | 0 |
| Greybox 1280x720 | reduce | 15 | — | — | — | 1 | 27.00 | 0 |

Every profile paid `28.00x` and settled through the mock wallet. The motion profile sampled the lamp uniform 51 times across the round and captured reel 1's lamp at full gain, so the ignition is a measured ramp and not an end state.

`node games/hollow-watch/tools/check-layout.mjs`: 15/15 anchors at 1280x720, 608x1081 and 360x640, minimum opening 76.70, 67.38 and 45.09 CSS px, no hero or HUD overlap at stop or aim. Greybox unit tests: 28 passed, 0 failed.

## Presentation: performance

**These are software-rasteriser numbers and are a floor, not a device result.** Edge headless with `--use-angle=swiftshader`, no GPU. The brief puts the real device matrix at P4; nothing here may be read as a 60 fps or 30 fps claim.

| Profile | Browser | Renderer | Avg fps | 1% low fps | Median frame | Worst frame | Draw calls | Triangles | Texture memory | Load |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Desktop 1280x720 | Edge headless | SwiftShader WebGL 2 | 2.5 | 1.2 | 383.6 ms | 816.6 ms | 38 | 89683 | 21.8 MiB | 326 ms |
| Phone 360x640 | Edge headless, Pixel 7 profile | SwiftShader WebGL 2 | 5.5 | 2.6 | 183.3 ms | 383.4 ms | 38 | 104283 | 21.8 MiB | 274 ms |

Texture memory is computed from the bound textures, not read from the driver: one 2048 x 2048 RGBA8 atlas (16.00 MiB) plus the 256 x 384 procedural shutter (0.38 MiB), times 4/3 for mip chains, so 21.83 MiB. `load` is navigation to the frame where Spin becomes interactive, which now includes the glTF for the framed pose.

Loading one pose instead of both cut the download from 16.28 MiB to 7.54 MiB in landscape and 8.75 MiB in portrait. Confirmed from resource timing: the desktop run fetched only `landscape.glb`, the phone run only `portrait.glb`.

Against the B8 budget: 38 of 150 draw calls and 104k of 300k triangles, both comfortable. Frame time cannot be judged here.

## P3 gate: concept comparison

Sheet: `hollow-watch-p3-concept-gate.jpg` (concept brick mood, concept timber mood, Cycles reference, in-game frame).

What the comparison shows: the browser frame now tracks the Cycles reference closely, so the export pipeline is no longer the limiting factor. The remaining distance to the concept mood is in the Blender scene itself, not in the runtime:

1. No volumetric depth. The concepts read as fog with distance falloff; the set has a fog volume in the reference render only, and surface baking cannot carry it.
2. Contrast is too low. The concepts are mostly near black with a few very hot accents. The set lights almost every surface to a readable mid tone, which is safe for the openings and wrong for the mood.
3. Cobbles are matte. The concepts have wet, reflective ground with specular streaks; the bake has colour variation but no wetness.
4. The concepts recede down a deep alley. The set is a three wall box because the layout owns the framing and all 15 openings must stay legible. This gap is deliberate and should not be closed.
5. Symbols are still greybox cubes and flatten the composition.

## Assumptions made

- One atlas per stop camera is acceptable for a look review. Production needs a reusable per block lightmap on a second UV set, as B3.4 specifies, not a per camera bake.
- Baking through the scene's view transform is correct for an unlit runtime, because the runtime does no tone mapping on this material.
- The two lamp banks approximate the brief's "fade older lamps out when more land" rule with a hard ceiling of two, under the allowance of six.
- `reducedMotion: reduce` disables the lamp ramp deliberately; a user who asked for less motion gets the lamp on without the ignition.

## Open risks

- No GPU measurement exists. Every fps number above is software. The device matrix is P4 work and nothing is proven about frame time, memory growth over 500 spins or thermal behaviour.
- The atlas packs only about 30% of its texels. Raising the atlas to 4096 or splitting it per material family would buy real sharpness; neither has been tried.
- Night Watch and Boss Hunt grades are not in the bake and not in the shader. Boss Hunt still falls back to the greybox proxy.
- The look is a per camera bake, so a third camera or a free camera would need a third export. This does not scale to P5.
- Symbols, shutter leaves and the Investigator are greybox stand ins. The P4 quality bar symbol will change how the composition reads.
- The export, the atlases and the GLBs live outside the repository and are served from `HOLLOW_WATCH_HARBOR_DIR`. The public preview build is unchanged and does not contain this art.
