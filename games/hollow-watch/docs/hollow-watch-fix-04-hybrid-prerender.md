# Hollow Watch fix 04: hybrid pre-rendered street (decision: option B)

I chose the hybrid route. The street is rendered offline in Blender Cycles from the locked cameras, and the monsters, hero and effects are drawn live in Three.js on top of it. This replaces the real-time street approach in Part B where they conflict. Layout v2 (B6.0) stays the authority for positions.

Rules from section 0: plan first, never guess an API, measure, and stop at the gates below. Anything I mark "verify" must be proven with a test, not assumed.

## 1. Scene in Blender (single source)
- Build the full street in Blender in meters, from `layout/hollow-watch-layout.json` (houses, openings, camera). Use the modular kit, CC0 PBR materials and the wear list from fix-03.
- **Cameras:** one camera per `cam_stop` and per aspect ratio (`cam_stop_N_16x9`, `cam_stop_N_9x16`). Pitch 0, roll 0, framing by lens shift. Match the Three.js camera exactly.
  - **Verify:** place a marker empty at every cell anchor, render it in Blender and in Three.js, and show that every marker lands within 1 px at 1920x1080 and at 1080x1920. Blender's sensor fit, focal length and shift units differ from Three.js; work out the conversion and document it in `docs/CAMERA_MATCH.md`.
- Openings are rendered **empty**: no shutters, no door leaves and no monsters. The room interiors and lamps are included.

## 2. Render passes per stop and aspect
| Pass | Content | Format (verify size and quality) |
|---|---|---|
| `base` | Beauty with every room lamp **off** | Scene-linear. Store as 16-bit or RGBM; test for banding in the dark areas |
| `lamp_c{c}_r{r}` | One Cycles **light group** per room lamp (15 groups), lamp on at full strength | Same encoding; crop each to its non-black bounding box |
| `street_lamps` | Light group for the street lamps, for flicker | Same |
| `depth` | Camera depth | 32-bit float EXR at source, then a 16-bit format for the web. **Verify** whether the depth is planar or radial for the pinned Blender version with a test plane, and convert correctly |
| `mask_c{c}_r{r}` | Opening masks | One RGBA atlas or packed channels |
| `damaged` | The same view with all breach damage applied (H1, H2 and boss holes) | Same as `base` |
| `shadow_proxy` | Low-poly GLB of the street (walls, ground, sills, steps) | Not rendered; used live for shadows and lighting |

- Resolution: render at 2560x1440 and 1440x2560, and ship 1920 and 1280 variants. Load only the aspect ratio in use.
- Denoise with OpenImageDenoise. Use the same color management settings for every pass. Do **not** bake the tone mapping into the passes; tone mapping happens once, at runtime.

## 3. Runtime compositing in Three.js
1. **Plate quad:** a fullscreen quad draws `base + sum(lamp_i * intensity_i) + street_lamps * flicker` in linear space. Lamp states (idle 30 percent, landed 100 percent, flicker) are just these intensities: no extra renders.
2. **Depth:** the same quad writes the converted `depth` into the depth buffer (WebGL2: `gl_FragDepth` in a ShaderMaterial; WebGPU/TSL: the material depth node; **verify** both for the pinned r187), so live monsters inside rooms are hidden correctly by window frames and walls.
3. **Live 3D on top:** monsters, the hero, shutters, door leaves, breach chunks, the boss, rain, fog cards, muzzle flashes and tracers.
4. **Matching light:** recreate the moon and each room lamp in Three.js at the same positions. Calibrate the intensities with a gray sphere and a color chart rendered in both Blender and Three.js, side by side, until they match by eye and within a measured tolerance. Document the unit conversion.
5. **Contact shadows:** the `shadow_proxy` uses `ShadowMaterial` so live shadows multiply over the plate.
6. **Damage:** when a giant or the boss breaches, blend from `base` to `damaged` inside the breach mask region, timed with the live chunks.
7. **One tone map and grade** (AgX or the PQ2 choice) over the composited image, so the plate and the live objects share it. State grades (Night Watch, Boss) are LUTs at this stage.

## 4. The advance between stops
- Pre-rendered video per transition and aspect ratio, from `cam_stop_N` to `cam_stop_N+1`, 1.2 to 1.8 s.
- The hero stays live and plays `walk_advance` in place while the video moves the world.
- The last video frame must match the next plate exactly (same render settings). Cross-fade 80 to 120 ms to the plate.
- Codec: H.264 MP4 for compatibility, plus an optional AV1 variant. **Verify** the decode cost and the first-frame latency on the PQ7 phones. Fallback if video stalls: a 400 ms fog wipe straight to the next plate.

## 5. Budgets (measure, report in PERF.md)
- Total download per aspect ratio: {{MAX_BUILD_SIZE}}. Report plates, lamp passes, depth, videos and GLBs separately.
- First playable within 3 s on the mid-tier PQ7 phone: the first plate and base symbols load first, the rest streams.
- 60 fps target and 30 fps floor while compositing and drawing all live objects.

## 6. Gates
- **H1 Camera match:** marker test passes in both aspects. Stop.
- **H2 One stop end to end:** plate, lamp groups, depth occlusion with a grey cube in a room, the matched lighting test, and shadows. Screenshots plus a 10 s recording. Stop.
- **H3 Quality bar:** the W monster in its opening on the real plate, the full B6.2 timeline, then the first budget measurement on the phones. Stop.
- **H4:** all stops, transitions, damage, and the portrait set.
