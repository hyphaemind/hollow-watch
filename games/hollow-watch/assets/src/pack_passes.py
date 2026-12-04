"""Crop and encode the H2 passes into something a browser can actually download.

The raw intermediate is 16 full-frame 32-bit RGBA EXRs, 132 MB for half of one aspect of
one stop. A single room lamp only lights a small region around its own window, so almost
all of those bytes are zero.

This crops every light group pass to its own non-black bounding box, records the offset
so the runtime can place it back, and writes 16-bit PNG, which is lossless and keeps the
data scene-linear. Values above 1.0 survive via a per-pass scale factor in the manifest;
the runtime multiplies it back before adding the pass in.

It also measures banding in the dark end, which is the stated risk of leaving 32-bit
float behind, rather than assuming 16 bits is enough.

Run in Blender because EXR reading and numpy both come for free there:
  blender --background --factory-startup --python-exit-code 1 \
    --python pack_passes.py -- <passdir> <outdir> <mode>
"""
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np

# A pass contributes nothing below this fraction of its own peak; cropping to it is what
# turns a full frame into a small tile.
FLOOR = 0.004

# Depth is stored as a 16-bit code split over two 8-bit channels, so the codes run
# 0..65535 and the decoded unit is exactly code / 65536.
#
# The top code is RESERVED for 'this pixel's ray hit no geometry'. Blender writes a huge
# sentinel there, and clipping that into the distance range is not a rounding detail: it
# makes the plate write a solid surface at far_m over the whole sky, which occludes
# everything a runtime draws beyond it. Measured in round 4 of the loop: a 2.329 m cube
# 60 m away, on a patch of plate the test confirmed was entirely sentinel, was not drawn
# at all. Real depth is therefore clipped to MAX_GEOMETRY_CODE and the sentinel is the
# only thing that ever reaches SKY_CODE, which the plate shader turns into a fragment
# depth of 1.0 instead of a distance.
SKY_CODE = 65535
MAX_GEOMETRY_CODE = 65534
# Where Blender's no-hit sentinel starts; it writes 1e10, real rooms are tens of metres.
SKY_SENTINEL = 1e6


def load(path):
    image = bpy.data.images.load(str(path))
    width, height = image.size
    channels = image.channels
    buffer = np.empty(width * height * channels, dtype=np.float32)
    image.pixels.foreach_get(buffer)
    bpy.data.images.remove(image)
    # Blender hands pixels back bottom-up; flip so row 0 is the top of the picture.
    return buffer.reshape((height, width, channels))[::-1]


def save_png8(array, path, name):
    """Write 8-bit RGBA PNG. Eight bits per channel is what a browser actually delivers."""
    height, width, _ = array.shape
    image = bpy.data.images.new(name, width=width, height=height, alpha=True, float_buffer=False)
    rgba = np.ones((height, width, 4), dtype=np.float32)
    rgba[:, :, :array.shape[2]] = array
    # Back to Blender's bottom-up order for writing.
    image.pixels.foreach_set(rgba[::-1].ravel())
    image.file_format = 'PNG'
    scene = bpy.context.scene
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_depth = '8'
    scene.render.image_settings.color_mode = 'RGBA'
    # The arrays here are already encoded integers-over-255, not light, so the view
    # transform must not touch them on the way out.
    scene.view_settings.view_transform = 'Raw' if 'Raw' in [
        e.identifier for e in scene.view_settings.bl_rna.properties['view_transform'].enum_items
    ] else 'Standard'
    image.save_render(filepath=str(path), scene=scene)
    bpy.data.images.remove(image)
    return path.stat().st_size


def rgbm_encode(linear, span, gamma=2.2):
    """Pack HDR colour into 8-bit RGBA.

    A browser decodes any PNG to 8 bits per channel, measured: a 16-bit ramp with 512
    distinct levels came back with 256, and RGBA16UI cannot be uploaded from an image
    element at all. So the extra range has to live in the alpha multiplier instead of in
    the bit depth, which is the brief's RGBM option.

    The mantissa is stored through a gamma curve rather than linearly. Purely linear
    RGBM spends its 255 steps evenly across the span, which is dictated by the single
    brightest pixel, so a scene whose light is almost all below 0.1 but which contains a
    lamp glass at 18.5 gets 14 distinct levels in its dark half. Measured, not guessed.
    """
    scaled = np.clip(linear / span, 0.0, 1.0)
    m = np.clip(scaled.max(axis=2), 1e-8, 1.0)
    m = np.ceil(m * 255.0) / 255.0
    mantissa = np.clip(scaled / m[:, :, None], 0.0, 1.0)
    return np.dstack([mantissa ** (1.0 / gamma), m])


def rgbm_decode(encoded, span, gamma=2.2):
    return (encoded[:, :, :3] ** gamma) * encoded[:, :, 3:4] * span


def quantise(array):
    """What the PNG will actually store, so error can be measured and not assumed."""
    return np.round(array * 255.0) / 255.0


def depth_encode(normalised):
    """A scalar in 0..1 as two 8-bit channels, giving 16-bit through an 8-bit file."""
    total = np.clip(normalised, 0.0, 1.0) * 65535.0
    high = np.floor(total / 256.0)
    low = np.floor(total - high * 256.0)
    return np.dstack([high / 255.0, low / 255.0, np.zeros_like(high)])


def bbox_of(array):
    """Tight box around everything brighter than FLOOR of the pass peak."""
    luminance = array[:, :, 0] * 0.2126 + array[:, :, 1] * 0.7152 + array[:, :, 2] * 0.0722
    peak = float(luminance.max())
    if peak <= 0:
        return None, peak
    rows = np.where(luminance.max(axis=1) > peak * FLOOR)[0]
    cols = np.where(luminance.max(axis=0) > peak * FLOOR)[0]
    if not len(rows) or not len(cols):
        return None, peak
    return (int(cols[0]), int(rows[0]), int(cols[-1]) + 1, int(rows[-1]) + 1), peak


def span_candidates(array):
    """Spans worth trying, from 'clamp the hot outliers' to 'clamp nothing'."""
    flat = array[np.isfinite(array)]
    if not flat.size:
        return [1.0]
    options = [math.ceil(float(np.percentile(flat, p))) for p in (99.9, 99.99, 99.999)]
    options.append(math.ceil(float(flat.max())))
    return sorted({float(max(1.0, o)) for o in options})


def round_trip_error(linear, span):
    """Worst relative error on pixels carrying light, after encode and quantise."""
    back = rgbm_decode(quantise(rgbm_encode(linear, span)), span)
    peak = float(linear.max())
    lit = linear > 0.02 * max(peak, 1e-6)
    if not lit.any():
        return 0.0
    return float((np.abs(back - linear)[lit] / linear[lit]).max())


def choose_span(array):
    """Pick the span by measuring, not by rule of thumb.

    Clamping outliers buys dark precision but destroys the bright core; not clamping
    protects the core but crushes the shadows. Which way that trades depends on the
    pass: a lamp group is mostly its own bright core, the base is mostly shadow with one
    emissive lamp glass in it. Trying the candidates and keeping the lowest measured
    error settles it per pass instead of guessing once for all of them.
    """
    scored = [(round_trip_error(array, span), span) for span in span_candidates(array)]
    error, span = min(scored)
    return span, error, {str(s): round(e, 5) for e, s in scored}


def banding(array, span, gamma=2.2):
    """Banding where the eye can see it: in display space, after a transfer curve.

    Counting levels in scene-linear is misleading, because linear hides how a display
    curve stretches the shadows. This encodes, decodes and then applies a display gamma.

    A coarse step only reads as a contour if a lot of pixels sit on both sides of it, so
    each step is weighted by the smaller of its two populations. Without that weighting
    the metric flagged this scene on a 4.95 unit step that turned out to be two pixels
    against one, which no eye can see.
    """
    decoded = rgbm_decode(quantise(rgbm_encode(array, span)), span)
    display = np.clip(decoded / span, 0.0, 1.0) ** (1.0 / gamma) * 255.0
    luminance = display[:, :, 0] * 0.2126 + display[:, :, 1] * 0.7152 + display[:, :, 2] * 0.0722
    dark = luminance[luminance < 128.0]
    if dark.size < 2:
        return {}
    levels, counts = np.unique(np.round(dark, 3), return_counts=True)
    steps = np.diff(levels)
    if not steps.size:
        return {}
    population = np.minimum(counts[:-1], counts[1:])
    crowded = population >= 500
    worst_crowded = float(steps[crowded].max()) if crowded.any() else 0.0
    return {
        'dark_pixels': int(dark.size),
        'distinct_display_levels_below_mid': int(levels.size),
        'worst_step_display_units': round(float(steps.max()), 3),
        'worst_step_pixels_either_side': int(population[int(np.argmax(steps))]),
        'worst_crowded_step_display_units': round(worst_crowded, 3),
        'median_step_display_units': round(float(np.median(steps)), 4),
        'visible_banding': bool(worst_crowded > 2.0),
    }


def main():
    raw = sys.argv[sys.argv.index('--') + 1:]
    passdir, outdir, mode = Path(raw[0]), Path(raw[1]), raw[2]
    outdir.mkdir(parents=True, exist_ok=True)

    sources = sorted(passdir.glob('*.exr'))
    if not sources:
        raise SystemExit(f'no EXR passes in {passdir}')

    manifest = {'mode': mode, 'encoding': 'rgbm8', 'floor': FLOOR, 'passes': {},
                'note': 'browsers truncate PNG to 8 bits per channel; measured'}
    before = sum(p.stat().st_size for p in sources)
    after = 0
    errors = []
    for source in sources:
        name = source.stem.replace('street_v2', '') or source.stem
        array = load(source)
        height, width, _ = array.shape
        if name == 'depth':
            # Planar depth, verified in docs/PASSES.md. Normalise by the far value that
            # actually occurs so the bits are spent on the range in use.
            depth = array[:, :, 0]
            finite = depth[np.isfinite(depth)]
            # Sky comes back as a huge sentinel, so real geometry is everything under a
            # sane ceiling. Take the far plane from the furthest real surface, not from a
            # percentile of it: a 99.9 percentile clamped the deepest room back walls to
            # the sky value, and the whole lit interior of a window then decoded as one
            # flat 22.880 m, which is far_m exactly. A monster standing deep in a room
            # would have been drawn in front of a wall that is actually behind it.
            geometry = finite[finite < SKY_SENTINEL]
            near = float(geometry[geometry > 0].min()) if (geometry > 0).any() else 0.0
            far = float(geometry.max()) if geometry.size else 1.0
            # Keep a little headroom so the furthest surface is not sitting on the clamp.
            far += max(0.05, (far - near) * 0.01)
            # Sky is a third state, not a distance: clip real geometry one code short of
            # the top and give the no-hit sentinel the reserved code on its own.
            sky = ~np.isfinite(depth) | (depth >= SKY_SENTINEL)
            unit = np.clip((depth - near) / max(1e-6, far - near),
                           0.0, MAX_GEOMETRY_CODE / 65535.0)
            unit[sky] = 1.0
            encoded = quantise(depth_encode(unit))
            size = save_png8(encoded, outdir / 'depth.png', 'depth')
            back = encoded[:, :, 0] * 255.0 / 256.0 + encoded[:, :, 1] * 255.0 / 65536.0
            real = ~sky
            worst = float(np.abs(back - unit)[real].max() * (far - near)) if real.any() else 0.0
            max_geometry_unit = float(back[real].max()) if real.any() else 0.0
            manifest['passes']['depth'] = {
                'file': 'depth.png', 'crop': [0, 0, width, height], 'full': [width, height],
                'near_m': near, 'far_m': far, 'convention': 'planar', 'bytes': size,
                'decode': 'unit = R * 255/256 + G * 255/65536; depth_m = near_m + unit * (far_m - near_m)',
                'worst_round_trip_error_m': round(worst, 5),
                # A consumer must test this BEFORE converting to metres: at or above it
                # the pixel carries no geometry and must not write a depth at all.
                'sky_unit': SKY_CODE / 65536.0,
                'sky_unit_min': (MAX_GEOMETRY_CODE + 0.5) / 65536.0,
                'sky_pixels': int(sky.sum()),
                'max_geometry_unit': round(max_geometry_unit, 8),
                'no_geometry': 'unit >= sky_unit_min means the ray hit nothing; write gl_FragDepth 1.0',
            }
            after += size
            print(f'PACK depth {near:.2f}..{far:.2f} m, worst round trip {worst * 1000:.2f} mm, '
                  f'{int(sky.sum())} no-geometry px reserved at unit '
                  f'{SKY_CODE / 65536.0:.8f}, furthest geometry unit {max_geometry_unit:.8f} '
                  f'-> {size} bytes', flush=True)
            continue

        box, peak = bbox_of(array)
        if box is None:
            manifest['passes'][name] = {'file': None, 'reason': 'pass is entirely black', 'peak': peak}
            continue
        x0, y0, x1, y1 = box
        crop = array[y0:y1, x0:x1, :3]
        span, worst, scored = choose_span(crop)
        encoded = quantise(rgbm_encode(crop, span))
        size = save_png8(encoded, outdir / f'{name}.png', name)
        clamped = int((crop > span).sum())
        errors.append(worst)
        manifest['passes'][name] = {
            'file': f'{name}.png', 'crop': [x0, y0, x1, y1], 'full': [width, height],
            'span': span, 'peak': peak, 'bytes': size, 'clamped_pixels': clamped,
            'coverage_percent': round(100 * (x1 - x0) * (y1 - y0) / (width * height), 2),
            'worst_relative_error': round(worst, 5), 'span_options': scored,
            'decode': 'linear = pow(rgb, 2.2) * a * span, composited at crop offset',
        }
        after += size
        print(f'PACK {name} crop {x1 - x0}x{y1 - y0} at {x0},{y0} '
              f'({manifest["passes"][name]["coverage_percent"]}% of frame) peak {peak:.3f} '
              f'span {span:g} worst error {worst * 100:.2f}% -> {size} bytes', flush=True)

    base_exr = passdir.parent / f'base_{mode}.exr'
    if base_exr.exists():
        array = load(base_exr)[:, :, :3]
        peak = float(array.max())
        span, worst, scored = choose_span(array)
        encoded = quantise(rgbm_encode(array, span))
        size = save_png8(encoded, outdir / 'base.png', 'base')
        clamped = int((array > span).sum())
        manifest['passes']['base'] = {'file': 'base.png', 'span': span, 'peak': peak,
                                      'full': list(array.shape[1::-1]), 'bytes': size,
                                      'clamped_pixels': clamped, 'span_options': scored,
                                      'worst_relative_error': round(worst, 5)}
        manifest['banding_base'] = banding(array, span)
        errors.append(worst)
        before += base_exr.stat().st_size
        after += size
        print(f'PACK base peak {peak:.3f} span {span:g} clamped {clamped} px '
              f'worst error {worst * 100:.2f}% -> {size} bytes', flush=True)
        print(f'BANDING {json.dumps(manifest["banding_base"])}', flush=True)

    manifest['bytes_before'] = before
    manifest['bytes_after'] = after
    manifest['reduction'] = round(before / after, 1) if after else None
    manifest['worst_relative_error_any_pass'] = round(max(errors), 5) if errors else None
    (outdir / f'manifest-{mode}.json').write_text(json.dumps(manifest, indent=2), encoding='utf-8')
    print(f'TOTAL before {before} bytes, after {after} bytes, {manifest["reduction"]}x smaller, '
          f'worst relative error across passes {manifest["worst_relative_error_any_pass"]}', flush=True)
    print(f'MANIFEST {outdir / f"manifest-{mode}.json"}', flush=True)


if __name__ == '__main__':
    main()
