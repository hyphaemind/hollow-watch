# Render passes: the H2 pipeline

How one stop is rendered offline, and the facts about this Blender build that the
pipeline depends on. Everything stated as measured here was produced by a run in this
repository, not read from documentation.

## Why light groups

The runtime needs each of the 15 room lamps to be independently dimmable: idle at 30
percent, landed at 100 percent, flickering. Rendering a plate per lamp state is
combinatorial and absurd. Cycles light groups make it one render: the renderer writes a
separate image per group, and the runtime adds them with per-group gains.

```
base  +  sum(lamp_i * intensity_i)  +  street_lamps * flicker
```

All of that happens in linear space, before the single tone map.

## Verified API facts for Blender 5.2.5 LTS

These cost real debugging time, so they are written down.

**Cycles is selectable, but it is invisible to the obvious query.**
`bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items` lists only built-in
engines, so it reports `['BLENDER_EEVEE']` on a build where Cycles works perfectly.
External engines register dynamically. Never use that enum to decide whether Cycles
exists; just assign it:

```python
scene.render.engine = 'CYCLES'   # reads back as 'CYCLES'
scene.cycles.denoiser            # 'OPENIMAGEDENOISE' by default, use_denoising True
```

An early version of the pass script picked EEVEE because of this, and reported it as if
that were the only option.

**The scene compositor moved.** There is no `scene.node_tree` on 5.x. The compositor is
a node group that has to be created and assigned, and `use_nodes = True` does not create
it:

```python
tree = bpy.data.node_groups.new('hw_passes', 'CompositorNodeTree')
scene.compositing_node_group = tree
```

**The File Output node was renamed throughout.**

| 4.x | 5.2 |
| --- | --- |
| `node.base_path` | `node.directory` |
| `node.file_slots` | `node.file_output_items` |
| `file_slots.new(name)` | `file_output_items.new(socket_type, name)` |

`socket_type` comes from the generic node-socket enum, so it is `'RGBA'` for a colour
pass and `'FLOAT'` for depth. `'COLOR'` is not a valid value.

**The node writes multilayer by default.** `format.media_type` starts at
`MULTI_LAYER_IMAGE`, and in that state `file_format` offers only
`OPEN_EXR_MULTILAYER`. Set the media type first to get one file per slot:

```python
node.format.media_type = 'IMAGE'
node.format.file_format = 'OPEN_EXR'
```

**`file_name` defaults to `'{blend_name}'`**, which prefixes every slot file, producing
`street_v2depth.exr` rather than `depth.exr`. Set it to `''` to address files by pass.

**Light group passes appear as `Combined_<group>`** on the Render Layers node. Measured
socket list from a real run:

```
['Image', 'Alpha', 'Depth', 'Noisy Image',
 'Combined_lamp_c0_r0', ... 'Combined_lamp_c4_r2']
```

## The depth pass is planar

The brief requires this to be settled by test, because getting it wrong misplaces live
monsters exactly at the frame edges where the end houses are.

Measured with a plane perpendicular to the camera axis at 10.0 m, 60 degree vertical
field, 320 x 320:

| sample | value |
| --- | ---: |
| depth at centre | 10.0 |
| depth at corner | 10.0 |
| corner / centre | 1.0 |

So Blender's `Depth` socket is **planar**: distance along the camera axis, not distance
to the camera. A radial pass would read about 12.9 at that corner, since the corner sits
roughly 39 degrees off axis.

A first attempt measured depth at the projected centres of real openings instead, and the
numbers were useless: an opening is a hole, so the ray passes through it and lands on the
room's back wall 2.9 m further on. `c2_r2` read 22.88 where the facade is at 20.0, which
is exactly the carved room's back wall. Controlled geometry, not scene geometry, is what
answers a question like this.

## What one stop currently produces

16:9, rendered at 50 percent of 1920 x 1080, Cycles, 64 samples, OpenImageDenoise:

| Pass | Count | Format |
| --- | ---: | --- |
| `lamp_c{c}_r{r}` light groups | 15 | 32-bit RGBA EXR |
| `depth` | 1 | 32-bit float EXR, planar |
| `base`, every room lamp at zero energy | 1 | 32-bit EXR |

Measured sizes, 50 percent of 1920 x 1080, before and after packing:

| Stage | Bytes |
| --- | ---: |
| 16 slot EXRs plus base, raw 32-bit | 138,010,576 |
| packed to cropped 16-bit linear PNG | 625,790 |
| reduction | 220.5x |

Where the saving actually comes from is worth being precise about, because the brief
assumed cropping would do the work. It does not: measured crop coverage is 66 to 74
percent of the frame for every lamp. A room lamp spills onto the cobbles and the houses
opposite through global illumination, which fix-03 explicitly wants, so its pass is
nearly frame-wide and legitimately so. The 220x comes almost entirely from leaving
32-bit float RGBA behind for 16-bit PNG with a per-pass linear scale.

Banding was checked rather than assumed. In the base pass, the darkest 5 percent of the
image holds 2,571 distinct quantisation levels with 3,276 steps available below that
threshold. Eight bits would give roughly a dozen. Sixteen bits is not close to the limit.

## Light balance

Lamp peaks, after carving a room behind the dormers:

| Pass group | Peak |
| --- | ---: |
| `lamp_c*_r0`, dormers | 1.26 to 1.30 |
| `lamp_c*_r1`, first floor | 0.81 to 0.91 |
| `lamp_c*_r2`, doors | 1.08 to 1.23 |
| `base`, moon only | 0.07 |

Before the fix the dormer groups peaked at 10.8 against 2.9 for the others, and the
plate's brightest opening sat at 0.9996, clipped to white. The cause was that the room
cavities were carved out of the house body, which stops at the eave, so the dormer lamps
had no room at all and sat directly against the roof. Each dormer now has its own block
to be carved out of. The brightest opening measures 0.8391, and every opening still reads
at least 4.05 times brighter than its surrounding wall.

## Not yet built

- Opening masks, `damaged`, and the `street_lamps` group. There are no street lamp
  objects in the scene yet, so that group is created only when they exist; the current
  run reports `0 street` lamps, honestly.
- `shadow_proxy` GLB for live contact shadows.
- Runtime compositing, depth write into the depth buffer, and the grey-cube occlusion
  test.
- Lighting calibration against a grey sphere and colour chart rendered in both renderers.
- The transition videos between stops.

## Reproducing

```sh
BLEND=.../street_v2.blend
"$BLENDER" --background --factory-startup --python-exit-code 1 "$BLEND" \
  --python games/hollow-watch/assets/src/render_passes.py -- \
  games/hollow-watch/layout/hollow-watch-layout-v2.json "$OUT" 16x9 50 64

# the API and depth-convention probe, standalone
"$BLENDER" --background --factory-startup --python-exit-code 1 \
  --python games/hollow-watch/assets/src/probe_passes.py -- "$OUT_PROBE"
```
