"""Give facade flatness a number, so "flat slabs" stops being an opinion.

`opening-contrast.py` already proves each opening is brighter than its wall. It says
nothing about the wall. A single untextured slab with fifteen lit rectangles punched
through it passes that check perfectly, which is exactly the thing that has been rejected
three times. This tool measures the masonry itself, per house, from the same plate the
player sees plus the packed depth pass.

Three numbers per house, all sampled on horizontal scanlines across the facade band:

1. `relief_rms_mm`  Depth residual after removing the facade's own plane.
   For a planar surface under a pinhole camera, 1/z is affine in image coordinates, so
   that is what this tool fits rather than a straight line through z. Both fits are
   printed, because the size of the difference is a measurement and not a rule of thumb:
   at this street's 20 m and 3.5 m house width it came out near 1 mm, so the convention
   matters far less here than it would on a close or wide facade. Measured, so the next
   session does not have to re-argue it.
   A flat slab leaves only encode noise (the depth pass round trips to 0.33 mm). Any
   plinth, string course, door surround, sill, pilaster or bay leaves tens of
   millimetres. Measured on the current street, one 13 cm party wall step 5 px wide in an
   otherwise constant 19.9998 m wall reads 36.9 mm, which is the scale of the bar below.

2. `relief_features`  Clustered depth discontinuities along the scanline, above
   `STEP_M`, counted once per cluster so a single edge is not counted per pixel.

3. `shadow_breaks`  Local extrema of the plate's luminance profile along the same
   scanline whose prominence reaches `PROMINENCE_LUMA`. A lamp falling off across a bare
   slab is monotonic and has no extrema at all; every relief element casts a dark line or
   catches a bright one, which is an extremum. Prominence, not gradient, so a soft
   gradient cannot be mistaken for detail.

4. `silhouette_steps`  Vertical jumps in the roofline, taken as the topmost non sky
   column of the depth pass across the house, counted in clusters of at least
   `ROOF_STEP_PX`. A gable slant rises about a pixel per few columns and scores zero; the
   current street scores zero on all five houses, and reel 3's roofline is a constant
   29 px across its whole width. Each chimney, dormer or eave break is a pair of jumps,
   up and then down, so the bar below is two breaks per house. Counting extrema instead
   was tried and rejected in the same session: a notch scored 1 or 2 for the identical
   feature depending on which way the roof slanted under it.

Openings and their jambs are excluded, because they are the other gate's job, and so is
anything far nearer than the house itself, so a foreground lamp post crossing a facade
cannot be sold as relief. Growing the opening quads alone is not enough and is not
enough on its own: on this street, grown quads leave only one or two rows of pure
masonry per house out of sixteen. So the room interior seen through a hole is removed by
depth instead, as anything sitting more than `BEHIND_M` behind the scanline's own wall
depth. Relief toward the camera, which is what sills, surrounds and pilasters are, is
kept.

Run:
  .venv/Scripts/python games/hollow-watch/tools/street-relief.py \
    games/hollow-watch/layout/hollow-watch-layout-v2.json 16x9 <plate.png> <packdir>

Exit code 1 if any house fails any criterion.
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

# A facade that is only a slab has to be able to fail. These are the thresholds that
# separate "one flat plane plus lit holes" from "architecture", with the reasoning in the
# module docstring. They are deliberately modest: clearing them is not premium, it is the
# floor below which the street cannot read as a street.
CRITERIA = {
    'relief_rms_mm': 40.0,      # 120 times the depth pass round trip error of 0.33 mm
    'relief_features': 3,       # at least three real steps in the wall per house
    'shadow_breaks': 5,         # median per scanline
    'silhouette_steps': 4,      # two roofline breaks per house, up and down each
}
STEP_M = 0.06                   # a 6 cm step is the smallest detail worth modelling
PROMINENCE_LUMA = 0.03          # 3 percent of full range, in display luminance
ROOF_STEP_PX = 4                # roofline jump worth seeing, in pixels
SCANLINES = 16
OPENING_GROW = 0.25             # expand each opening quad to swallow its jamb
FOREGROUND_M = 3.0              # nearer than this below the house median is an occluder
BEHIND_M = 0.6                  # further than this behind the wall is seen through a hole


def luminance(image):
    a = np.asarray(image.convert('RGB')).astype(np.float64) / 255.0
    return a[:, :, 0] * 0.2126 + a[:, :, 1] * 0.7152 + a[:, :, 2] * 0.0722


def load_depth(packdir, mode):
    """Decode the packed depth pass to metres, exactly as the manifest says to."""
    manifest = json.loads((packdir / f'manifest-{mode}.json').read_text(encoding='utf-8'))
    entry = manifest['passes']['depth']
    if entry.get('convention') != 'planar':
        raise SystemExit(f'depth convention is {entry.get("convention")!r}, this tool assumes planar')
    a = np.asarray(Image.open(packdir / entry['file']).convert('RGBA')).astype(np.float64) / 255.0
    unit = a[:, :, 0] * 255.0 / 256.0 + a[:, :, 1] * 255.0 / 65536.0
    near, far = entry['near_m'], entry['far_m']
    depth = near + unit * (far - near)
    # The pack clamps everything past the far plane, so the far plane is the sky.
    sky = unit >= 0.999
    return depth, sky, near, far


def smooth(values, window):
    """Box smooth with edge padding.

    Convolving with zero padding pulls both ends of the profile toward zero, which
    manufactures an extremum at each edge: a roofline that is a perfectly constant 29 px
    across a whole house read as one extremum instead of none. Pad with the edge value so
    the count reflects the street and not the filter.
    """
    if values.size < window:
        return values
    pad = window // 2
    padded = np.pad(values, pad, mode='edge')
    kernel = np.ones(window) / window
    return np.convolve(padded, kernel, mode='valid')


def extrema_count(profile, prominence):
    """Count local extrema whose prominence against both neighbours reaches the bar.

    Prominence rather than slope: a monotonic ramp, however steep, has no extrema, and a
    bare slab lit by one lamp is a monotonic ramp.
    """
    if profile.size < 5:
        return 0
    delta = np.diff(profile)
    sign = np.sign(delta)
    sign = sign[sign != 0]
    if sign.size < 2:
        return 0
    # Index of each turning point in the original profile.
    turns = []
    nz = np.nonzero(np.diff(profile))[0]
    if nz.size < 2:
        return 0
    signs = np.sign(np.diff(profile)[nz])
    for i in range(1, signs.size):
        if signs[i] != signs[i - 1]:
            turns.append(int(nz[i]))
    if not turns:
        return 0
    values = profile[turns]
    ends = np.concatenate(([profile[0]], values, [profile[-1]]))
    kept = 0
    for i, value in enumerate(values):
        left, right = ends[i], ends[i + 2]
        if min(abs(value - left), abs(value - right)) >= prominence:
            kept += 1
    return kept


def cluster_count(flags, gap=3):
    """Count groups of True separated by at least `gap` False samples."""
    idx = np.nonzero(flags)[0]
    if not idx.size:
        return 0
    return 1 + int((np.diff(idx) >= gap).sum())


def opening_mask(layout_mode, reel, width, height):
    """Pixel mask of this house's openings, grown to cover the jambs."""
    mask = np.zeros((height, width), dtype=bool)
    for cell in layout_mode['cells'].values():
        if cell['reel'] != reel:
            continue
        xs = [p[0] * width for p in cell['quad']]
        ys = [p[1] * height for p in cell['quad']]
        w, h = max(xs) - min(xs), max(ys) - min(ys)
        x0 = int(max(0, min(xs) - w * OPENING_GROW))
        x1 = int(min(width, max(xs) + w * OPENING_GROW))
        y0 = int(max(0, min(ys) - h * OPENING_GROW))
        y1 = int(min(height, max(ys) + h * OPENING_GROW))
        mask[y0:y1, x0:x1] = True
    return mask


def facade_band(outline, sky, x0, x1, height):
    """Rows that are wall, between the eaves and the near base corner.

    Taking the top from the plate's own coverage does not work on a terrace: the
    neighbouring gables fill every column well above the eaves, so a coverage test put
    the band's first scanline on the roof, at a constant 20.19 m. The eave line is in the
    layout, so read it from there and use the plate only to confirm the band really is
    solid wall. The outline is the five point gable the layout writes; anything else
    needs this rule rewritten rather than silently reinterpreted.
    """
    if len(outline) != 5:
        raise SystemExit(f'house outline has {len(outline)} points, not the 5 point gable '
                         'this band rule was measured against')
    ys = sorted(p[1] for p in outline)
    top, bottom = int(ys[2] * height), int(ys[-2] * height)
    if bottom - top < 16:
        return None
    coverage = float((~sky[top:bottom, x0:x1]).mean())
    pad = max(2, int((bottom - top) * 0.04))
    return top + pad, bottom - pad, coverage


def plane_fit_residual(xs, depth):
    """Depth deviation in metres from the facade plane, and from a straight line in z.

    Sign matters here, because the same number decides what is relief and what is a room
    seen through a hole, so the deviation is taken directly as `depth - plane_depth`
    rather than through the 1/z residual, where the sign flips. Positive is behind the
    plane.
    """
    inv = 1.0 / depth
    plane = 1.0 / np.polyval(np.polyfit(xs, inv, 1), xs)
    straight = depth - np.polyval(np.polyfit(xs, depth, 1), xs)
    return depth - plane, straight


def measure_house(house, layout_mode, depth, sky, luma, plate_size):
    width, height = depth.shape[1], depth.shape[0]
    pw, ph = plate_size
    outline = house['outline']
    xs_n = [p[0] for p in outline]
    x0, x1 = int(min(xs_n) * width), int(max(xs_n) * width)
    band = facade_band(outline, sky, x0, x1, height)
    if band is None:
        return None
    top, bottom, coverage = band
    openings = opening_mask(layout_mode, house['reel'], width, height)
    openings_plate = opening_mask(layout_mode, house['reel'], pw, ph)

    house_depth = depth[top:bottom, x0:x1]
    house_valid = ~sky[top:bottom, x0:x1] & ~openings[top:bottom, x0:x1]
    if not house_valid.any():
        return None
    median_depth = float(np.median(house_depth[house_valid]))

    rms_list, straight_list, feature_list, break_list = [], [], [], []
    excluded, dropped = 0, 0
    rows = np.linspace(top, bottom - 1, SCANLINES).astype(int)
    for row in rows:
        cols = np.arange(x0, x1)
        valid = ~sky[row, x0:x1] & ~openings[row, x0:x1]
        d = depth[row, x0:x1]
        if valid.sum() < 24:
            dropped += 1
            continue
        # Reject against the fitted facade plane, not against a single depth value. The
        # outer houses are yawed 20 degrees, so their wall legitimately spans more than a
        # metre of depth across its own width, and a median based cut threw away the far
        # half of the wall as if it were a room interior.
        residual_m = straight = None
        for _ in range(3):
            xv, dv = cols[valid].astype(np.float64), d[valid]
            residual_m, straight = plane_fit_residual(xv, dv)
            reject = (residual_m > BEHIND_M) | (residual_m < -FOREGROUND_M)
            if not reject.any():
                break
            excluded += int(reject.sum())
            drop_cols = cols[valid][reject]
            valid[drop_cols - x0] = False
            if valid.sum() < 24:
                break
        if valid.sum() < 24 or residual_m is None:
            dropped += 1
            continue
        xv, dv = cols[valid].astype(np.float64), d[valid]
        residual_m, straight = plane_fit_residual(xv, dv)
        rms_list.append(float(np.sqrt(np.mean(residual_m ** 2)) * 1000.0))
        straight_list.append(float(np.sqrt(np.mean(straight ** 2)) * 1000.0))
        steps = (np.abs(np.diff(dv)) > STEP_M) & (np.diff(xv) == 1)
        feature_list.append(cluster_count(steps))

        prow = int(round(row / height * ph))
        prow = min(max(prow, 0), ph - 1)
        px0, px1 = int(min(xs_n) * pw), int(max(xs_n) * pw)
        pvalid = ~openings_plate[prow, px0:px1]
        profile = luma[prow, px0:px1][pvalid]
        break_list.append(extrema_count(smooth(profile, 5), PROMINENCE_LUMA))

    if not rms_list:
        return None

    # Roofline: topmost non sky row per column, over the house's own columns.
    roof = []
    for col in range(x0, x1):
        column = np.nonzero(~sky[:, col])[0]
        roof.append(float(column[0]) if column.size else float(height))
    roof = np.asarray(roof)
    silhouette = cluster_count(np.abs(np.diff(roof)) >= ROOF_STEP_PX)

    return {
        'reel': house['reel'],
        'band_px': [top, bottom],
        'median_depth_m': round(median_depth, 3),
        'relief_rms_mm': round(float(np.median(rms_list)), 2),
        'plane_fit_in_z_rms_mm': round(float(np.median(straight_list)), 2),
        'relief_features': int(np.median(feature_list)),
        'shadow_breaks': int(np.median(break_list)),
        'silhouette_steps': int(silhouette),
        'silhouette_range_px': round(float(roof.max() - roof.min()), 1),
        'foreground_samples_excluded': excluded,
        'scanlines_used': len(rms_list),
        'scanlines_dropped': dropped,
        'band_wall_coverage': round(coverage, 4),
    }


def main():
    if len(sys.argv) < 5:
        raise SystemExit('usage: street-relief.py <layout.json> <mode> <plate.png> <packdir>')
    layout = json.loads(Path(sys.argv[1]).read_text(encoding='utf-8'))
    mode = sys.argv[2]
    plate = Image.open(sys.argv[3])
    packdir = Path(sys.argv[4])

    luma = luminance(plate)
    depth, sky, near, far = load_depth(packdir, mode)
    print(f'depth pass {depth.shape[1]}x{depth.shape[0]} planar {near:.2f}..{far:.2f} m, '
          f'plate {plate.size[0]}x{plate.size[1]}, sky {100 * sky.mean():.1f}% of frame')

    failures = []
    results = []
    for house in layout[mode]['houses']:
        row = measure_house(house, layout[mode], depth, sky, luma, plate.size)
        if row is None:
            failures.append(f'reel {house["reel"]}: no facade band could be sampled')
            print(f'  reel {house["reel"]} NO BAND')
            continue
        results.append(row)
        bad = [k for k, v in CRITERIA.items() if row[k] < v]
        if bad:
            failures.append(f'reel {row["reel"]}: ' + ', '.join(
                f'{k} {row[k]} below {CRITERIA[k]}' for k in bad))
        print(f'  reel {row["reel"]} depth {row["median_depth_m"]:.2f} m  '
              f'band {row["band_px"][0]}..{row["band_px"][1]} px coverage {row["band_wall_coverage"]}  '
              f'scanlines {row["scanlines_used"]} used {row["scanlines_dropped"]} dropped  '
              f'relief_rms {row["relief_rms_mm"]:.2f} mm (plane fit in z would read '
              f'{row["plane_fit_in_z_rms_mm"]:.2f} mm)  features {row["relief_features"]}  '
              f'shadow_breaks {row["shadow_breaks"]}  silhouette {row["silhouette_steps"]} '
              f'(range {row["silhouette_range_px"]} px)  '
              f'{"PASS" if not bad else "FAIL"}')

    if results:
        for key, bar in CRITERIA.items():
            values = [r[key] for r in results]
            print(f'{key}: worst {min(values)}, median {sorted(values)[len(values) // 2]}, bar {bar}')
    print(f'{mode}: {len(results) - len(failures)}/{len(layout[mode]["houses"])} houses read as '
          f'architecture on all {len(CRITERIA)} criteria')
    if failures:
        print('STREET-RELIEF FAIL')
        for line in failures:
            print(f'  {line}')
        raise SystemExit(1)
    print('STREET-RELIEF PASS')


if __name__ == '__main__':
    main()
