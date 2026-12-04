# Camera match: Blender to Three.js

Gate H1 of fix-04. Layout v2 locks the camera in metres and degrees; this document
records how the single definition is expressed in each renderer. The result below
compares Blender pixels with the analytic projection. For an independent comparison
of actual Blender and Three.js pixels, run the [browser regression check](CAMERA_MATCH_BROWSER.md).

The conversion was derived by
probe render: a marker was placed on the camera axis, rendered with no shift and again
with a known shift, and the measured pixel displacement gave the unit and the sign.
`assets/src/camera_match.py` performs that probe on every run, so the numbers below are
re-derived rather than hard-coded, and a different Blender build cannot silently break
the match.

## Result

| Aspect | Canvas | Markers found | Worst delta | Limit |
| --- | --- | ---: | ---: | ---: |
| 16:9 | 1920 x 1080 | 15 of 15 | 0.059 px | 1 px |
| 9:16 | 1080 x 1920 | 15 of 15 | 0.062 px | 1 px |

Measured on Blender 5.2.5 LTS, engine `BLENDER_EEVEE`. Every one of the 30 anchors
matched its own blob; no blob was shared and none was left unmatched.

## The authority

`layout/hollow-watch-layout-v2.json` gives, per aspect:

| Field | 16:9 | 9:16 |
| --- | --- | --- |
| `position_m` | `[0, 1.7, 0]` | `[0, 2.5, 9]` |
| `pitch_deg` / `yaw_deg` | 0 / 0 | 0 / 0 |
| `vfov_deg` | 40 | 55 |
| `aspect` | 1.7778 | 0.5625 |
| `lens_shift_normalized` | `[0.07, 0.10]` | `[0, 0.03]` |

Layout v2's own rule governs the direction of fit: build the geometry in metres exactly
as given, place the camera as given, and treat the normalized quads as the result to
verify. Geometry is never bent to hit a quad.

## Coordinate frame

Three.js is Y-up and its camera looks along world -Z. Blender is Z-up and its camera
looks along its own local -Z. The map is:

```
blender = (x, -z, y)   from   three = (x, y, z)
```

It is the right map because it sends the Three.js view direction `(0, 0, -1)` to Blender
`+Y` and the Three.js up `(0, 1, 0)` to Blender `+Z`, which is exactly where a Blender
camera points after a +90 degree rotation about X. So:

```
camera.location       = (x, -z, y) of position_m
camera.rotation_euler = (radians(90 + pitch_deg), 0, radians(yaw_deg))
```

## Field of view

Three.js `PerspectiveCamera.fov` is the **vertical** field of view. Blender has no field
of view, only a focal length against a sensor size, and which sensor dimension is fitted
depends on `sensor_fit`. Setting it explicitly removes the ambiguity:

```
camera.data.sensor_fit    = 'VERTICAL'
camera.data.sensor_height = 24.0          # any value works; it cancels out
camera.data.lens          = (sensor_height / 2) / tan(radians(vfov_deg) / 2)
```

Confirmed by the renders: 40 degrees gives `lens = 32.9697 mm`, and 55 degrees gives
`lens = 23.0518 mm`, both on a 24 mm vertical sensor.

`sensor_fit = 'AUTO'` must not be used here. AUTO fits the larger render dimension, so
it would fit horizontally at 16:9 and vertically at 9:16, and the same `lens` would mean
two different vertical fields of view between the two aspects.

## Lens shift, the part that actually differs

This is where the two renderers disagree, and where the probe earned its place.

**Measured**, with `sensor_fit = 'VERTICAL'`:

| Probe | 16:9 (1920 x 1080) | 9:16 (1080 x 1920) |
| --- | ---: | ---: |
| pixels per unit of `shift_x` | -1080.0046 | -1920.0052 |
| pixels per unit of `shift_y` | +1080.0104 | +1919.9950 |

Two facts fall out of those numbers, and both contradict the obvious guess:

1. **One unit of shift equals the render HEIGHT in pixels, on both axes** — not the
   larger dimension. At 16:9 the larger dimension is 1920, yet a unit of `shift_x` moved
   the image by 1080 px. With a vertical sensor fit, both shifts are scaled by the fitted
   dimension.
2. **`shift_x` runs negative** against screen x: a positive `shift_x` moves the rendered
   image to the **left**. `shift_y` runs positive against screen y measured from the top,
   so a positive `shift_y` moves the image **down**.

Which reduces to two closed forms, valid for `sensor_fit = 'VERTICAL'`:

```
camera.data.shift_x = -lens_shift_normalized[0] * aspect
camera.data.shift_y = +lens_shift_normalized[1]
```

Checked against the layout: 16:9 gives `shift_x = -0.07 * 1.7778 = -0.124444` and
`shift_y = 0.099999`; 9:16 gives `shift_x = 0` and `shift_y = 0.030000`. Those are the
values in the passing report.

### The runtime side

`lens_shift_normalized` is a translation of the finished image in normalized screen
units, origin top-left. Translating the image is what keeps verticals vertical, which is
the whole reason the layout specifies a shift instead of a pitch. In normalized screen
terms both components are simply added, both positive:

```
screen_x = (ndc_x + 1) / 2 + shift_x_normalized
screen_y = (1 - ndc_y) / 2 + shift_y_normalized
```

As a projection matrix operation, a normalized screen offset of `d` is `2d` in NDC, and
NDC y points up while screen y points down:

```
projectionMatrix.premultiply(new Matrix4().makeTranslation(2 * sx, -2 * sy, 0))
```

The sign pair was not assumed either. `tools/camera-match.mjs` projects all four sign
combinations and reports how many of the 15 anchors land inside their own quad:

| 16:9 | anchors inside quad | worst centre offset |
| --- | ---: | ---: |
| x +, y + | **15 of 15** | 0.0010 |
| x +, y - | 0 of 15 | 0.2003 |
| x -, y + | 0 of 15 | 0.1404 |
| x -, y - | 0 of 15 | 0.2446 |

Only one convention survives, so 16:9 settles it. At 9:16 `shift_x` is 0, so the x sign
is unobservable there and both x conventions score 15 of 15; the value is taken from the
aspect that can actually measure it.

## Reproducing

```sh
# runtime projection and the sign solve
node games/hollow-watch/tools/camera-match.mjs

# Blender cameras, marker renders and the probe
"$BLENDER" --background --factory-startup --python-exit-code 1 \
  --python games/hollow-watch/assets/src/camera_match.py -- \
  games/hollow-watch/layout/hollow-watch-layout-v2.json "$OUT"

# the gate itself; exits non-zero on any anchor over 1 px
node games/hollow-watch/tools/camera-match-compare.mjs "$OUT/camera-match-blender.json"
```

The comparison matches every measured blob to its nearest expected anchor and reports the
pairing in both directions, so a merged or missing marker fails instead of hiding inside
a good average. An earlier run with a stray negation on `shift_y` failed exactly that
way: horizontal error stayed at 0.03 px while every anchor was 216 px out vertically at
16:9 and 115 px out at 9:16, which are `0.2 x 1080` and `0.06 x 1920`. The symmetry of
those two numbers is what identified the error as a doubled shift rather than a focal or
sensor problem.

## Not covered by H1

- One stop only. Layout v2 defines a single camera per aspect; `cam_stop_N` for further
  stops does not exist yet, so there is nothing to match for them.
- Marker positions only. H1 proves the cameras agree on where a point lands. It says
  nothing about lighting, materials, exposure or the depth pass, which are H2.
- Blender 5.2.5 with EEVEE. The probe re-derives the conversion per run, but the numbers
  quoted above were measured on that build and no other.
