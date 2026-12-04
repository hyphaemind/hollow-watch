"""Compute layout v3 from the fix-06 T-junction geometry.

The arc is gone. The camera stands in an alley that opens onto a cross street, with a
straight terrace on the far side; five of its houses are the reels. That is a real urban
form, and unlike the arc it gives corners and genuine depth.

This derives the JSON rather than hand-authoring it, so the cells cannot disagree with
the metres. The projector below is a line-for-line mirror of tools/camera-match.mjs,
which is the convention gate H1 verifies to 0.062 px, so a cell quad written here is the
same quad Blender's camera will land on.

The brief fixes the geometry AND asks for a screen box for the grid. Those two can
conflict, and when they do the instruction is explicit: report the rule that fails rather
than bend the geometry. So the vertical field of view and the lens shift are SOLVED to
fit the requested box as closely as the fixed metres allow, and the residual against the
brief's stated field of view is reported instead of being quietly absorbed.

  python make-layout-v3.py <out.json>
"""
import json
import math
import sys
from pathlib import Path

# ---------------------------------------------------------------- fix-06 geometry (m)
ALLEY_HALF = 4.0          # walls at x -4.0 and +4.0
ALLEY_MOUTH_Z = -5.0      # the alley opens here
TERRACE_Z = -17.0         # facade plane of the far terrace
SIDEWALK_W = 2.0
CARRIAGEWAY_W = 8.0

# Five reel houses, no two the same width, total close to the 17.5 m the brief names.
REEL_WIDTHS = (3.3, 3.8, 3.2, 3.6, 3.5)
# Ridge height varies between neighbours while the reel rows stay on their own storey.
REEL_RIDGE_OFFSET = (0.0, 0.55, -0.35, 0.8, 0.3)

# Openings: sizes and storey heights carry over from fix-05 unchanged.
ROWS = (
    ('r0', 7.3, (1.3, 1.4)),   # dormer
    ('r1', 4.3, (1.5, 1.8)),   # first floor window
    ('r2', 1.4, (1.5, 2.5)),   # street door
)

# What the brief asks the grid to occupy on screen, and the field of view it suggests.
TARGETS = {
    '16x9': {
        'position_m': [0.0, 1.70, 0.0], 'aspect': 16 / 9, 'canvas': [1920, 1080],
        'box': (0.26, 0.13, 0.90, 0.72), 'vfov_hint': 50.0,
    },
    '9x16': {
        'position_m': [0.0, 2.20, 4.0], 'aspect': 9 / 16, 'canvas': [1080, 1920],
        # "the grid uses the full width, at about y 0.32 to 0.62"
        'box': (0.04, 0.32, 0.96, 0.62), 'vfov_hint': 75.0,
    },
}


def house_centres():
    """Terrace laid out left to right, centred on the camera axis."""
    total = sum(REEL_WIDTHS)
    x = -total / 2
    out = []
    for index, width in enumerate(REEL_WIDTHS):
        out.append({'reel': index + 1, 'width_m': width,
                    'center_m': [round(x + width / 2, 4), 0.0, TERRACE_Z],
                    'yaw_deg': 0.0,
                    'ridge_offset_m': REEL_RIDGE_OFFSET[index]})
        x += width
    return out


def projector(position_m, vfov_deg, aspect, shift, pitch_deg=0.0, yaw_deg=0.0):
    """World metres to normalized screen, origin top-left.

    Mirrors tools/camera-match.mjs `projector` with the sign convention that scored
    15 of 15 there (signX +1, signY +1). Keeping them identical is the whole point: the
    quads this writes are checked by that tool, so a divergence here would show up as a
    gate failure rather than as a silent offset.
    """
    sx, sy = shift
    half_v = math.tan(math.radians(vfov_deg) / 2)
    cos_p, sin_p = math.cos(math.radians(pitch_deg)), math.sin(math.radians(pitch_deg))
    cos_y, sin_y = math.cos(math.radians(yaw_deg)), math.sin(math.radians(yaw_deg))

    def project(point):
        dx, dy, dz = (point[i] - position_m[i] for i in range(3))
        x1 = cos_y * dx - sin_y * dz
        z1 = sin_y * dx + cos_y * dz
        y2 = cos_p * dy + sin_p * z1
        z2 = -sin_p * dy + cos_p * z1
        depth = -z2
        ndc_x = x1 / (depth * half_v * aspect)
        ndc_y = y2 / (depth * half_v)
        return [(ndc_x + 1) / 2 + sx, (1 - ndc_y) / 2 + sy, depth]
    return project


def grid_corners(houses):
    """The eight world corners that bound every opening: the box the brief frames."""
    xs, ys = [], []
    for house in houses:
        cx = house['center_m'][0]
        for _, height, (w, h) in ROWS:
            xs += [cx - w / 2, cx + w / 2]
            ys += [height - h / 2, height + h / 2]
    return min(xs), min(ys), max(xs), max(ys)


def screen_box(project, bounds):
    x0, y0, x1, y1 = bounds
    points = [project([x, y, TERRACE_Z]) for x in (x0, x1) for y in (y0, y1)]
    us = [p[0] for p in points]
    vs = [p[1] for p in points]
    return min(us), min(vs), max(us), max(vs)


def solve(target, houses):
    """Find the field of view and lens shift that best fit the requested screen box.

    The metres are fixed, so only three numbers are free. A coarse sweep over the field
    of view with the shift solved in closed form for each candidate is enough; there is
    one minimum and no need for a dependency.
    """
    bounds = grid_corners(houses)
    want = target['box']
    want_w, want_h = want[2] - want[0], want[3] - want[1]
    best = None
    vfov = 20.0
    while vfov <= 110.0:
        probe = projector(target['position_m'], vfov, target['aspect'], (0.0, 0.0))
        u0, v0, u1, v1 = screen_box(probe, bounds)
        # Shift translates the image, so centring is exact once the size is chosen.
        sx = (want[0] + want[2]) / 2 - (u0 + u1) / 2
        sy = (want[1] + want[3]) / 2 - (v0 + v1) / 2
        error = ((u1 - u0) - want_w) ** 2 + ((v1 - v0) - want_h) ** 2
        if best is None or error < best['error']:
            best = {'vfov_deg': round(vfov, 4), 'shift': (round(sx, 6), round(sy, 6)),
                    'error': error, 'got_w': u1 - u0, 'got_h': v1 - v0}
        vfov += 0.01
    return best, bounds


def build_cells(houses, project):
    cells = {}
    for index, house in enumerate(houses):
        cx = house['center_m'][0]
        for row, height, (w, h) in ROWS:
            cell_id = f'c{index}_{row}'
            corners = [(cx - w / 2, height + h / 2), (cx + w / 2, height + h / 2),
                       (cx + w / 2, height - h / 2), (cx - w / 2, height - h / 2)]
            quad = [[round(project([x, y, TERRACE_Z])[0], 4),
                     round(project([x, y, TERRACE_Z])[1], 4)] for x, y in corners]
            cells[cell_id] = {
                'reel': house['reel'], 'row': int(row[1]),
                'world_center_m': [round(cx, 4), height, TERRACE_Z],
                'size_m': [w, h], 'quad': quad,
            }
    return cells


HERO_BOX = [0.0, 0.5, 0.24, 1.0]
HUD_BOX = [0.3, 0.9, 1.0, 1.0]
MIN_OPENING_FRACTION = 0.035   # B6.0 rule 6: an opening must stay readable on a phone


def overlaps(box_a, box_b):
    return not (box_a[2] <= box_b[0] or box_b[2] <= box_a[0]
                or box_a[3] <= box_b[1] or box_b[3] <= box_a[1])


def quad_box(quad):
    return [min(p[0] for p in quad), min(p[1] for p in quad),
            max(p[0] for p in quad), max(p[1] for p in quad)]


def readability(mode, cells):
    """Check the three rules the brief names, and report failures rather than hide them."""
    failures = []
    smallest = None
    for cell_id, cell in cells.items():
        box = quad_box(cell['quad'])
        width, height = box[2] - box[0], box[3] - box[1]
        shortest = min(width, height)
        if smallest is None or shortest < smallest[1]:
            smallest = (cell_id, shortest)
        if shortest < MIN_OPENING_FRACTION:
            failures.append(f'{cell_id} shortest side {shortest:.4f} below '
                            f'{MIN_OPENING_FRACTION}')
        if mode == '16x9':
            if overlaps(box, HERO_BOX):
                failures.append(f'{cell_id} overlaps hero box')
            if overlaps(box, HUD_BOX):
                failures.append(f'{cell_id} overlaps HUD box')
    return failures, smallest


def mouth_check(mode, target, houses, cells):
    """Can the alley walls hide the outer reels from this camera?

    The 9:16 camera sits inside the alley at z +4.0, so this is the real risk there. The
    sight line to an opening must leave the mouth inside the half angle the walls allow.
    """
    eye = target['position_m']
    run = ALLEY_MOUTH_Z - eye[2]
    half_angle = math.degrees(math.atan2(ALLEY_HALF, abs(run)))
    rows = []
    blocked = []
    for cell_id in (f'c0_{ROWS[0][0]}', f'c0_{ROWS[2][0]}',
                    f'c4_{ROWS[0][0]}', f'c4_{ROWS[2][0]}'):
        cell = cells[cell_id]
        wx, _, wz = cell['world_center_m']
        angle = math.degrees(math.atan2(abs(wx), abs(wz - eye[2])))
        rows.append((cell_id, round(angle, 2), angle < half_angle))
        if angle >= half_angle:
            blocked.append(cell_id)
    return round(half_angle, 2), rows, blocked


def main():
    out_path = Path(sys.argv[1])
    houses = house_centres()
    layout = {
        '_about': 'Hollow Watch layout v3. Alley opening onto a cross street with a '
                  'straight terrace on the far side (fix-06). Derived by '
                  'tools/make-layout-v3.py from the metres in that brief; do not '
                  'hand-edit the cells, regenerate them.',
        'version': 3,
        'tolerance': 0.015,
        'rules': [
            'Build geometry in meters exactly as given, then place the camera as given. '
            'Never rotate, scale or shear walls to hit a quad. If a quad misses, fix the '
            'camera or report it.',
            'One house per reel, on a STRAIGHT terrace at z -17.0. Rows: r0 dormer, '
            'r1 first floor window, r2 street door.',
            'The camera stands in an alley 8.0 m wide that opens onto the cross street '
            'at z -5.0. The alley buildings turn the corner at the mouth.',
            'No two neighbouring reel houses share a material or trim, and nothing is '
            'mirrored or copy pasted.',
        ],
        'geometry_m': {
            'alley_half_width': ALLEY_HALF, 'alley_mouth_z': ALLEY_MOUTH_Z,
            'terrace_facade_z': TERRACE_Z, 'sidewalk_w': SIDEWALK_W,
            'carriageway_w': CARRIAGEWAY_W,
            'cross_street_span_z': [ALLEY_MOUTH_Z, TERRACE_Z],
            'reel_widths_m': list(REEL_WIDTHS),
            'reel_total_width_m': round(sum(REEL_WIDTHS), 3),
        },
    }

    report = {}
    for mode, target in TARGETS.items():
        best, bounds = solve(target, houses)
        project = projector(target['position_m'], best['vfov_deg'], target['aspect'],
                            best['shift'])
        cells = build_cells(houses, project)
        got = screen_box(project, bounds)
        fails, smallest = readability(mode, cells)
        half_angle, mouth_rows, blocked = mouth_check(mode, target, houses, cells)
        layout[mode] = {
            'camera': {
                'position_m': target['position_m'], 'pitch_deg': 0, 'yaw_deg': 0,
                'vfov_deg': best['vfov_deg'], 'aspect': round(target['aspect'], 4),
                'lens_shift_normalized': list(best['shift']),
                'lens_shift_note': 'shift the image, not the camera: keeps verticals '
                                   'vertical. Screen u = (ndcX + 1) / 2 + shiftX, '
                                   'v = (1 - ndcY) / 2 + shiftY.',
            },
            'street': {
                'type': 't_junction', 'terrace_facade_z_m': TERRACE_Z,
                'alley_half_width_m': ALLEY_HALF, 'alley_mouth_z_m': ALLEY_MOUTH_Z,
            },
            'horizon_y': round(project([0.0, target['position_m'][1], TERRACE_Z])[1], 4),
            'houses': houses,
            'cells': cells,
            'canvas': target['canvas'],
            'hero': {'bbox': HERO_BOX, 'muzzle_idle': [0.25, 0.64],
                     'world_m': 'hero root 0.9 m ahead of camera, 0.35 m left'},
            'ui': {'logo': [0.02, 0.02, 0.2, 0.08], 'feature_bar': [0.4, 0.02, 0.8, 0.08],
                   'win_banner': [0.3, 0.33, 0.8, 0.53], 'hud': HUD_BOX,
                   'safe': [0.05, 0.05, 0.95, 0.88]},
            'fill': {'note': 'cross street runs off left and right into fog for at '
                             'least 60 m each way'},
        }
        report[mode] = {
            'solved_vfov_deg': best['vfov_deg'], 'brief_vfov_hint': target['vfov_hint'],
            'vfov_residual_deg': round(best['vfov_deg'] - target['vfov_hint'], 3),
            'shift': best['shift'],
            'grid_box_wanted': target['box'],
            'grid_box_got': tuple(round(v, 4) for v in got),
            'readability_failures': fails, 'smallest_opening': smallest,
            'alley_mouth_half_angle_deg': half_angle, 'mouth_rows': mouth_rows,
            'blocked_by_alley': blocked,
        }

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(layout, indent=1), encoding='utf-8')

    print(f'LAYOUT v3 written to {out_path} ({out_path.stat().st_size} bytes)')
    print(f'HOUSES widths {list(REEL_WIDTHS)} total {sum(REEL_WIDTHS):.2f} m, '
          f'centres {[h["center_m"][0] for h in houses]}')
    for mode, row in report.items():
        print(f'--- {mode}')
        print(f'  solved vfov {row["solved_vfov_deg"]} deg against the brief hint '
              f'{row["brief_vfov_hint"]} (residual {row["vfov_residual_deg"]:+.3f})')
        print(f'  lens shift {row["shift"]}')
        print(f'  grid box wanted {row["grid_box_wanted"]}')
        print(f'  grid box got    {row["grid_box_got"]}')
        print(f'  smallest opening shortest side {row["smallest_opening"][1]:.4f} '
              f'({row["smallest_opening"][0]}) against {MIN_OPENING_FRACTION} minimum')
        print(f'  alley mouth half angle {row["alley_mouth_half_angle_deg"]} deg')
        for cell_id, angle, clear in row['mouth_rows']:
            print(f'    {cell_id} at {angle} deg  '
                  f'{"clear of the walls" if clear else "HIDDEN BY ALLEY"}')
        if row['readability_failures']:
            for fail in row['readability_failures']:
                print(f'  READABILITY FAIL {fail}')
        else:
            print('  readability: min size, hero box and HUD box all clear')
    bad = [m for m, r in report.items()
           if r['readability_failures'] or r['blocked_by_alley']]
    print(f'VERDICT {"FAIL in " + ", ".join(bad) if bad else "all checks pass"}')
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
