# Hollow Watch — Brick Inn environment checkpoint

**Status:** offline art checkpoint, not P3 signoff, runtime integration, or a release asset. The game and recorded books are unchanged.

## B1–B3: look and construction

- `assets/src/brick_inn.py` builds modeled masonry courses, side-wall returns, slate roofing, cobbles, independent shutter and door leaves with hinges, and a recessed room behind each opening. Oil lamps light the façades and reflect off the street; the render uses a teal atmospheric fill. Materials are authored procedural Blender shaders. The street concept was used only for visual comparison, never embedded in the scene or used to place an opening.
- `frontend/greybox/export-look-layout.mjs` exports the calibrated aperture corners, winding, and camera transforms. The Blender script generates separate landscape and portrait scenes. This is **not** proof that a single rigid mesh fits both camera templates.
- The proportions pass scales the offline art coordinates around each stop-camera eye instead of stretching the portrait facade. The three inn entrances share a level apron, two risers, and a flat landing. The road grade starts outside the stoops. The side bays have level stone service platforms with no stairs projecting into the street. Roof masses, corner buildings, courses and props distinguish the inn from the adjoining warehouse facades.
- The Working Harbor pass gives the side volumes distinct uses: an outfitter under a worn awning and a net loft with separately painted doors and ironwork. The inn has segmental stone lintels and recessed curtain folds. Streaked materials run across courses, and the shallower cobbles meet a raised mortar bed. Puddles, a foreground brazier and the second row of buildings are actual scene geometry, not added to the final image.
- `assets/src/check_brick_inn.py` reopens the scene, checks the façade shell, jambs, hinge hardware and leaves with `blender-asset-qa`, and samples the exported shell atlas. Both views passed the scoped mesh check. Jambs and hardware use object-space shading and still need export UVs.

| Stopped camera | Unobstructed openings | Base-mesh triangles | Maximum normalized projection error |
| --- | ---: | ---: | ---: |
| `cam_stop` | 15 | 86148 | 2.406120300224579e-07 |
| `cam_stop_portrait` | 15 | 100638 | 2.1033096314626576e-07 |

Projection checks all opening corners. Blender ray casts sample the center and two interior points per opening and reject geometry placed between the camera and those points. Vertical rays through each front apron, tread, and landing independently checked both risers in all three entries, in each orientation. Triangle counts cover raw Blender mesh objects only; procedural curves and modifiers are not included, and these are not Three.js frame diagnostics.

| Front entrance measurement | Both stop-camera scenes |
| --- | ---: |
| Aperture height | 1.9 m |
| Number of risers per entry | 2 |
| Measured rise per riser | 0.15 m |
| Nominal tread | 0.32 m |
| Nominal landing depth | 0.58 m |

## B8: offline light and tone

AgX is the working view for this checkpoint, carried over from the browser study. The exterior shell lightmap is a **2048 × 2048** Cycles diffuse-light EXR on the second UV set, with room cue lights and emissive room bulbs disabled during the bake. Raised masonry and the fog volume are excluded for that shell-target bake. The EXR is packed in the `.blend` and is also emitted separately. Reopening verified illumination in all three allocated atlas regions. The render uses Cycles live lighting to review material and art direction; it is not a preview of the atlas running in Three.js.

The offline pass substitutes weaker roof rim lighting, patchy sea fog, stronger room highlights and a restrained compositor glow for the even lighting of the earlier block. Rain and sparks are a frozen composition study; they do not validate VFX animation, motion occlusion or runtime levels of detail.

## Running the art in the browser

`assets/src/export_harbor_review.py` reopens the saved scenes and writes, per stop camera, a Cycles reference render and a single merged `geo_harbor_review` mesh whose vertices are mapped back into the greybox world space. `frontend/greybox/harbor-look.mjs` loads it under `?look=harbor` and replaces the proxy walls, floor and reveals.

Lighting and surface detail are baked **into one texture atlas**, not into vertex colours. The merge keeps every authored material (37 of them), the mesh is smart-projected and then repacked with the concave packer, and Cycles bakes a COMBINED pass straight to the atlas; `save_render` writes it through the scene's view transform so the texture carries the same AgX grade as the reference. The browser samples that atlas unlit.

The earlier vertex-colour bake is why the first browser pass looked flat: the merge kept only `mat.diffuse_color`, one flat swatch per material, and the lighting resolution was the vertex count — roughly a 300x300 lightmap for a whole street. Measured on the first atlas attempt, two separate faults cost most of the quality: `smart_project` alone filled only **6.7%** of the atlas, and the packer pass raised that to **31.4%**. Baking after the eye-relative rescale also moved the geometry away from the authored lamps, so the reproject now happens after the bake.

The bake holds every room lamp at its **off** state, so lighting a landing is purely real time. `harbor-lamps.mjs` assigns the five columns to **two banks** (0/2/4 and 1/3); each bank lights the newest reel that has finished opening and fades the previous one out before it is reassigned, so at most two room lamps plus the muzzle flash are ever live — inside the brief's ceiling of six. The three lights are uniforms on the look's shader, evaluated per fragment because the mesh is no longer subdivided, and added on top of the atlas with a clipped quadratic falloff.

This is a **look review**, not the P3 runtime asset. One atlas per orientation is still a fixed night state with no PBR split, no second UV set for a reusable lightmap, no LODs and no Boss Hunt art; Boss Hunt still falls back to the greybox proxy. The exports stay outside the repository and are served from `HOLLOW_WATCH_HARBOR_DIR` by the dev server, so the public preview build is unchanged.

| Stop camera | Triangles | Materials baked | Atlas | Atlas coverage | Samples |
| --- | ---: | ---: | --- | ---: | ---: |
| `cam_stop` | 89031 | 37 | 2048 x 2048 | 30.6% | 16 |
| `cam_stop_portrait` | 103631 | 37 | 2048 x 2048 | 26.9% | 16 |

Dropping the subdivision the vertex bake needed also halved the mesh: the landscape scene fell from 178235 to 89031 triangles while gaining detail.

Browser review, Edge with software WebGL 2 at a paused clock, same recorded `big_win` round in every profile:

| Profile | Reduced motion | Visible openings | Draw calls | Triangles | Lit banks at stop | Paid rounds | Balance delta | Failed requests |
| --- | --- | ---: | ---: | ---: | --- | ---: | ---: | ---: |
| Harbor 1280x720 | reduce | 15 | 38 | 178987 | c4, c3 | 1 | 27.00 | 0 |
| Harbor 360x640 | reduce | 15 | 38 | 144308 | c4, c3 | 1 | 27.00 | 0 |
| Harbor 1280x720 motion | no-preference | 15 | 38 | 178987 | c4, c3 | 1 | 27.00 | 0 |
| Greybox 1280x720 | reduce | 15 | — | — | — | 1 | 27.00 | 0 |

Every profile reported `28.00x`, settled through the mock wallet, and captured a mid-advance frame. The motion profile additionally sampled the lamp uniform 50 times across the round and captured reel 1's lamp at gain `0.926`, so the ignition is a measured ramp rather than an end state; the reduced-motion profiles light the lamp with no ramp by design. These counts come from `renderer.info` under a software rasteriser; they are not a frame-rate or device result. The projected-plate path is too slow to screenshot there, so the matrix keeps the greybox as its control.

## Reproduce

From the studio root, with Blender 5.2.5 LTS and the greybox dependencies available. Set `BLENDER`, `OUT`, and `BLENDER_QA_SCRIPTS` to absolute paths; use an output directory outside the source tree.

```sh
mkdir -p "$OUT"
node games/hollow-watch/frontend/greybox/export-look-layout.mjs "$OUT/layout.json"
"$BLENDER" --background --python-exit-code 1 \
  --python games/hollow-watch/assets/src/brick_inn.py -- "$OUT/layout.json" "$OUT" --bake --entry-detail
"$BLENDER" --background "$OUT/brick-inn-study.blend" --python-exit-code 1 \
  --python games/hollow-watch/assets/src/check_brick_inn.py -- "$BLENDER_QA_SCRIPTS"
```

Outputs: `brick-inn-study.blend`, the two stop-camera renders and `brick-inn-entry-detail.png` (an offline review angle), `brick-inn-shell-lightmap.exr`, `scene-report.json`, and `geometry-qa.json`.

Then, for the browser review:

```sh
"$BLENDER" --background "$OUT/brick-inn-study.blend" --python-exit-code 1 \
  --python games/hollow-watch/assets/src/export_harbor_review.py -- "$OUT/layout.json" "$ART"
# convert $ART/{landscape,portrait}.png to .webp beside the .glb files
HOLLOW_WATCH_HARBOR_DIR="$ART" npm --prefix games/hollow-watch/frontend/greybox \
  --workspaces=false run dev -- --port 5198   # open http://127.0.0.1:5198/?look=harbor
```

## Assumptions and open risks

- Two camera-calibrated art scenes remain the working source; placement during camera travel and runtime opening animation have not been verified with this asset.
- Before P3 signoff: bake/export PBR and full-block lighting, confirm playable GLB loading with opening and lamp rigs, finish the state LUT/post stack and inspect the stopped block and transitions in the recorded-round player. No GLB, fps claim, device result, or publication is included here.
- The supporting buildings still need denser exterior material wear and better integration with the background. The empty rooms are set dressing, not the final symbol view. Keep the apertures fixed; spend the next texture pass on weathering, worn treads and side-wall continuity rather than adding detail in the symbol area.
- Vertex-baked light is still a fixed night state. The room lamps and the muzzle flash are now real-time additions on top of it, but the Night Watch and Boss grades are not, and flat areas rely on subdivision rather than texel density. P3 still needs real materials plus the lightmap atlas on the second UV set.
- The lamp banks are driven from the book's landing times only; they have not been reviewed against Night Watch, Boss Hunt or an anticipation beat, and the lamp falloff uses smoothed normals, so grazing surfaces take slightly more light than a shaded bake would give them.
- The symbols, shutter leaves and the Investigator remain greybox stand-ins, and the side-wall openings read weakly against their boarded facades.
