"""Compute layout v5: native Megascans kit dimensions, nothing scaled, camera yawed.

What changed from v3, and why each change was forced rather than chosen:

* **Storeys are the kit's, not the brief's.** The ground floor module is 4.00 m tall and
  the first floor 3.50 m, measured off the imported meshes. v3 carried 1.4 / 4.3 / 7.3 m
  opening heights invented in fix-05 for primitive boxes. Those cannot survive contact
  with artist geometry, so they are gone.
* **Opening positions are measured, not assumed.** tools/measure_openings.py raycast the
  real pieces and found the door recess, the window reveal and the dormer cheek. Those
  numbers are imported here with their provenance, so a cell quad lands on the hole the
  modeller actually cut.
* **Row r0 is the dormer in the mansard, where a dormer belongs.** In v3 r0 sat at 7.3 m,
  which with native storeys is inside the cornice.
* **House widths are sums of real modules.** Each width is achievable in BOTH kits, so
  the storeys align without stretching anything. The recipe per house goes into the JSON.
* **The camera yaws 25 to 30 degrees** and the terrace slides along the cross street.

The terrace DISTANCE is solved too, and that is the point of this version. Five houses of
distinct native widths need 25.00 m of frontage, and at the fix-06 facade plane of
z -17.0 that frontage cannot satisfy the readability rules from any camera in the yaw
band. The arithmetic is printed rather than asserted, then the solver sweeps the facade
plane and reports the nearest distance at which every rule passes, alongside the briefed
distance and its exact failures. Geometry is never bent to make a rule pass.

  python make-layout-v5.py <out.json> [--terrace-z -23.5]
"""
import json
import math
import sys
from pathlib import Path

# ------------------------------------------------- street geometry carried from fix-06
ALLEY_HALF = 4.0
ALLEY_MOUTH_Z = -5.0
BRIEFED_TERRACE_Z = -17.0
SIDEWALK_W = 2.0
CARRIAGEWAY_W = 8.0

# ------------------------------------------------------- measured from the kit meshes
# tools/kit_sheet.py established the piece indices; tools/measure_openings.py raycast
# the pieces for the opening rectangles. Both outputs sit next to the assets.
GROUND_H = 4.00
FIRST_H = 3.50
CORNICE_H = 0.52
ROOF_BASE = GROUND_H + FIRST_H + CORNICE_H          # 8.02 m, where the mansard starts

DOOR = {'size_m': (2.36, 3.28), 'centre_z_local': 1.64}     # ground_double_doors
WINDOW = {'size_m': (1.28, 1.96), 'centre_z_local': 1.78}   # first_sash_window
DORMER = {'size_m': (1.76, 1.44), 'centre_z_local': 2.00}   # roof_mansard_dormer

ROWS = (
    ('r0', ROOF_BASE + DORMER['centre_z_local'], DORMER['size_m']),
    ('r1', GROUND_H + WINDOW['centre_z_local'], WINDOW['size_m']),
    ('r2', DOOR['centre_z_local'], DOOR['size_m']),
)

GROUND_MODULES = {0: 5.00, 1: 4.00, 2: 4.00, 3: 0.50, 4: 1.24, 5: 0.82}
FIRST_MODULES = {0: 2.00, 1: 2.00, 2: 0.56, 3: 0.87, 4: 0.50}

# Every house width the kit can build with whole modules on BOTH storeys. The common
# small module is the 0.50 m pilaster, so the achievable widths step by 0.50 m.
RECIPES = {
    4.00: {'ground': [1], 'first': [0, 1],
           'note': 'double doors, two brick bays'},
    4.50: {'ground': [1, 3], 'first': [0, 4, 1],
           'note': 'double doors plus pilaster, brick bays split by a pier'},
    5.00: {'ground': [0], 'first': [0, 4, 4, 1],
           'note': 'wide shopfront, brick bays split by two piers'},
    5.50: {'ground': [0, 3], 'first': [0, 4, 4, 4, 1],
           'note': 'wide shopfront plus pilaster'},
    6.00: {'ground': [0, 3, 3], 'first': [0, 1, 1],
           'note': 'wide shopfront plus two pilasters, three brick bays'},
}
# Default plan: five houses, five different widths. --widths overrides it so an
# alternative frontage can be TESTED rather than argued about.
DEFAULT_WIDTHS = (4.00, 4.50, 5.00, 5.50, 6.00)
HOUSES = ()
RIDGE_OFFSET = (0.0, 0.45, -0.3, 0.7, 0.25)


def set_plan(widths, require_distinct=True):
    """Install a frontage plan, refusing any width the kit cannot build."""
    global HOUSES
    unknown = [w for w in widths if w not in RECIPES]
    if unknown:
        raise SystemExit(f'widths the kit cannot build from whole modules: {unknown}; '
                         f'available {sorted(RECIPES)}')
    HOUSES = tuple({'width_m': w, **RECIPES[w]} for w in widths)
    return require_distinct

TARGETS = {
    '16x9': {'position_m': [0.0, 1.70, 0.0], 'aspect': 16 / 9, 'canvas': [1920, 1080],
             'box': (0.26, 0.13, 0.90, 0.72)},
    '9x16': {'position_m': [0.0, 2.20, 4.0], 'aspect': 9 / 16, 'canvas': [1080, 1920],
             'box': (0.04, 0.32, 0.96, 0.62)},
}

HERO_BOX = [0.0, 0.5, 0.24, 1.0]
HUD_BOX = [0.3, 0.9, 1.0, 1.0]
MIN_OPENING_FRACTION = 0.035     # B6.0 rule 6
MIN_SIZE_RATIO = 0.60            # farthest house at least 60% of the nearest
YAW_RANGE = (25.0, 30.0)


def verify_modules(require_distinct=True):
    """Refuse to emit a layout whose house widths the kit cannot actually build."""
    problems = []
    for index, house in enumerate(HOUSES):
        ground = sum(GROUND_MODULES[i] for i in house['ground'])
        first = sum(FIRST_MODULES[i] for i in house['first'])
        if abs(ground - house['width_m']) > 1e-6:
            problems.append(f'house {index}: ground modules sum to {ground:.2f} m, '
                            f'width says {house["width_m"]:.2f} m')
        if abs(first - house['width_m']) > 1e-6:
            problems.append(f'house {index}: first floor modules sum to {first:.2f} m, '
                            f'width says {house["width_m"]:.2f} m')
    widths = [h['width_m'] for h in HOUSES]
    if require_distinct and len(set(widths)) != len(widths):
        problems.append(f'house widths repeat: {widths}')
    return problems


def mouth_limit(terrace_z, eye_z):
    """How far along the terrace the alley mouth lets the camera see, in metres of x."""
    return ALLEY_HALF * abs(terrace_z - eye_z) / abs(ALLEY_MOUTH_Z - eye_z)


def size_ratio_limit(terrace_z, yaw_deg, width_m):
    """Apparent-size ratio the depth spread alone allows, terrace centred on x = 0.

    Closed form, so the sweep's verdict can be checked against arithmetic instead of
    being taken on faith. Depth from the camera to a point x on the facade plane is
    |z| cos(yaw) - x sin(yaw); across a terrace of the given width the near and far ends
    differ by width * sin(yaw), and apparent size falls as 1 / depth.
    """
    base = abs(terrace_z) * math.cos(math.radians(yaw_deg))
    spread = (width_m / 2) * math.sin(math.radians(yaw_deg))
    near, far = base - spread, base + spread
    return (near / far if far else 0.0), near, far


def distance_for_ratio(yaw_deg, width_m, ratio=MIN_SIZE_RATIO):
    """Facade distance at which a terrace of this width just holds the size ratio.

    From near / far = ratio with near = D cos y - s and far = D cos y + s,
    s = (width / 2) sin y, solving for D gives D = s (1 + ratio) / (cos y (1 - ratio)).
    """
    spread = (width_m / 2) * math.sin(math.radians(yaw_deg))
    return spread * (1 + ratio) / (math.cos(math.radians(yaw_deg)) * (1 - ratio))


def house_centres(offset_x, terrace_z):
    total = sum(h['width_m'] for h in HOUSES)
    x = offset_x - total / 2
    out = []
    for index, house in enumerate(HOUSES):
        out.append({
            'reel': index + 1, 'width_m': house['width_m'],
            'center_m': [round(x + house['width_m'] / 2, 4), 0.0, terrace_z],
            'yaw_deg': 0.0, 'ridge_offset_m': RIDGE_OFFSET[index],
            'ground_pieces': house['ground'], 'first_pieces': house['first'],
            'storey_heights_m': [GROUND_H, FIRST_H, CORNICE_H],
            'roof_base_m': ROOF_BASE, 'note': house['note'],
        })
        x += house['width_m']
    return out


def projector(position_m, vfov_deg, aspect, shift, pitch_deg=0.0, yaw_deg=0.0):
    """World metres to normalized screen. Line-for-line mirror of tools/camera-match.mjs.

    H1 verifies that tool against Blender to a fraction of a pixel, so keeping this
    identical is what makes a quad written here the quad Blender renders.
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
    xs, ys = [], []
    for house in houses:
        cx = house['center_m'][0]
        for _, height, (w, h) in ROWS:
            xs += [cx - w / 2, cx + w / 2]
            ys += [height - h / 2, height + h / 2]
    return min(xs), min(ys), max(xs), max(ys)


def screen_box(project, bounds, terrace_z):
    x0, y0, x1, y1 = bounds
    points = [project([x, y, terrace_z]) for x in (x0, x1) for y in (y0, y1)]
    return (min(p[0] for p in points), min(p[1] for p in points),
            max(p[0] for p in points), max(p[1] for p in points))


def build_cells(houses, project, terrace_z):
    cells = {}
    for index, house in enumerate(houses):
        cx = house['center_m'][0]
        for row, height, (w, h) in ROWS:
            corners = [(cx - w / 2, height + h / 2), (cx + w / 2, height + h / 2),
                       (cx + w / 2, height - h / 2), (cx - w / 2, height - h / 2)]
            projected = [project([x, y, terrace_z]) for x, y in corners]
            cells[f'c{index}_{row}'] = {
                'reel': house['reel'], 'row': int(row[1]),
                'world_center_m': [round(cx, 4), round(height, 4), terrace_z],
                'size_m': [w, h],
                'quad': [[round(p[0], 4), round(p[1], 4)] for p in projected],
                'depth_m': round(sum(p[2] for p in projected) / 4, 3),
            }
    return cells


def quad_box(quad):
    return [min(p[0] for p in quad), min(p[1] for p in quad),
            max(p[0] for p in quad), max(p[1] for p in quad)]


def overlaps(a, b):
    return not (a[2] <= b[0] or b[2] <= a[0] or a[3] <= b[1] or b[3] <= a[1])


def reelcheck(target, cells):
    """Can the alley walls hide an opening from this camera?

    v3 compared half angles, which only works for a camera looking straight down the
    alley. With a yaw the honest test is in world space: walk the sight line from the eye
    to the opening and see where it crosses the mouth plane.
    """
    eye = target['position_m']
    blocked, rows = [], []
    for cell_id, cell in cells.items():
        wx, _, wz = cell['world_center_m']
        if wz >= ALLEY_MOUTH_Z:
            continue
        t = (ALLEY_MOUTH_Z - eye[2]) / (wz - eye[2])
        cross_x = eye[0] + t * (wx - eye[0])
        clear = abs(cross_x) <= ALLEY_HALF
        rows.append((cell_id, round(cross_x, 3), clear))
        if not clear:
            blocked.append(cell_id)
    return rows, blocked


def size_falloff(cells):
    per_reel = {}
    for cell in cells.values():
        box = quad_box(cell['quad'])
        per_reel.setdefault(cell['reel'], []).append((box[2] - box[0], cell['depth_m']))
    widths = {reel: max(w for w, _ in rows) for reel, rows in per_reel.items()}
    depths = {reel: min(d for _, d in rows) for reel, rows in per_reel.items()}
    near = min(depths, key=lambda r: depths[r])
    far = max(depths, key=lambda r: depths[r])
    ratio = widths[far] / widths[near] if widths[near] else 0.0
    return {'near_reel': near, 'far_reel': far,
            'near_depth_m': depths[near], 'far_depth_m': depths[far],
            'near_width_screen': round(widths[near], 4),
            'far_width_screen': round(widths[far], 4),
            'ratio': round(ratio, 4), 'pass': ratio >= MIN_SIZE_RATIO}


def readability(mode, cells):
    failures = []
    smallest = ('none', 1.0)
    for cell_id, cell in cells.items():
        box = quad_box(cell['quad'])
        shortest = min(box[2] - box[0], box[3] - box[1])
        if shortest < smallest[1]:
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


def score(mode, target, yaw, offset_x, terrace_z):
    houses = house_centres(offset_x, terrace_z)
    bounds = grid_corners(houses)
    want = target['box']
    want_w, want_h = want[2] - want[0], want[3] - want[1]
    best = None
    vfov = 24.0
    while vfov <= 104.0:
        probe = projector(target['position_m'], vfov, target['aspect'], (0.0, 0.0),
                          yaw_deg=yaw)
        u0, v0, u1, v1 = screen_box(probe, bounds, terrace_z)
        sx = (want[0] + want[2]) / 2 - (u0 + u1) / 2
        sy = (want[1] + want[3]) / 2 - (v0 + v1) / 2
        error = ((u1 - u0) - want_w) ** 2 + ((v1 - v0) - want_h) ** 2
        if best is None or error < best[0]:
            best = (error, vfov, (round(sx, 6), round(sy, 6)))
        vfov += 0.1
    _, vfov, shift = best
    project = projector(target['position_m'], vfov, target['aspect'], shift, yaw_deg=yaw)
    cells = build_cells(houses, project, terrace_z)
    fails, smallest = readability(mode, cells)
    rows, blocked = reelcheck(target, cells)
    falloff = size_falloff(cells)
    return {
        'yaw_deg': round(yaw, 3), 'offset_x_m': round(offset_x, 3),
        'terrace_z_m': round(terrace_z, 3), 'vfov_deg': round(vfov, 3), 'shift': shift,
        'houses': houses, 'cells': cells, 'bounds': bounds, 'failures': fails,
        'smallest': smallest, 'reelcheck_rows': rows, 'blocked': blocked,
        'falloff': falloff, 'box_error': best[0], 'project': project,
        'penalty': len(fails) * 10 + len(blocked) * 10 + (0 if falloff['pass'] else 5),
    }


def solve(mode, target, terrace_z):
    candidates = []
    yaw = YAW_RANGE[0]
    while yaw <= YAW_RANGE[1] + 1e-9:
        reach = mouth_limit(terrace_z, target['position_m'][2])
        offset = -reach
        while offset <= reach + 1e-9:
            candidates.append(score(mode, target, yaw, offset, terrace_z))
            offset += 1.0
        yaw += 1.0
    candidates.sort(key=lambda c: (c['penalty'], c['box_error']))
    return candidates[0]


def passes(solved):
    return not (solved['failures'] or solved['blocked']
                or not solved['falloff']['pass'])


def report(mode, best):
    fall = best['falloff']
    print(f'--- {mode} at terrace z {best["terrace_z_m"]} m')
    print(f'  yaw {best["yaw_deg"]} deg, terrace offset x {best["offset_x_m"]} m, '
          f'vfov {best["vfov_deg"]} deg, shift {best["shift"]}')
    print(f'  smallest opening {best["smallest"][1]:.4f} ({best["smallest"][0]}) '
          f'against {MIN_OPENING_FRACTION} minimum')
    print(f'  size ratio far/near {fall["ratio"]} (reel {fall["near_reel"]} at '
          f'{fall["near_depth_m"]} m -> reel {fall["far_reel"]} at '
          f'{fall["far_depth_m"]} m) against {MIN_SIZE_RATIO} -> '
          f'{"PASS" if fall["pass"] else "FAIL"}')
    print(f'  REELCHECK {len(best["reelcheck_rows"])} cells, {len(best["blocked"])} '
          f'blocked by the alley mouth')
    for cell_id in best['blocked'][:4]:
        crossing = next(r for r in best['reelcheck_rows'] if r[0] == cell_id)
        print(f'    BLOCKED {cell_id} crosses the mouth at x {crossing[1]} m, '
              f'outside +/-{ALLEY_HALF}')
    for fail in best['failures'][:6]:
        print(f'  READABILITY FAIL {fail}')
    if not best['failures']:
        print('  readability: min size, hero box and HUD box all clear')
    return passes(best)


def main():
    out_path = Path(sys.argv[1])
    forced_z = None
    if '--terrace-z' in sys.argv:
        forced_z = float(sys.argv[sys.argv.index('--terrace-z') + 1])
    widths = DEFAULT_WIDTHS
    if '--widths' in sys.argv:
        widths = tuple(float(v) for v in
                       sys.argv[sys.argv.index('--widths') + 1].split(','))
    distinct = set_plan(widths, require_distinct='--allow-repeat-widths' not in sys.argv)

    problems = verify_modules(distinct)
    if problems:
        for problem in problems:
            print(f'MODULE FAIL {problem}')
        return 1
    width = sum(h['width_m'] for h in HOUSES)
    print(f'MODULES ok: widths {[h["width_m"] for h in HOUSES]} m, total {width:.2f} m, '
          f'every width buildable in both kits with no scaling')
    print(f'STOREYS ground {GROUND_H} + first {FIRST_H} + cornice {CORNICE_H} '
          f'-> roof base {ROOF_BASE} m (native)')
    for row, height, size in ROWS:
        print(f'ROW {row} centre {height:.2f} m, opening {size[0]:.2f} x {size[1]:.2f} m '
              f'(measured from the mesh)')

    print('LIMITS (closed form, terrace centred on the camera axis):')
    for yaw in (YAW_RANGE[0], YAW_RANGE[1]):
        ratio, near, far = size_ratio_limit(BRIEFED_TERRACE_Z, yaw, width)
        need = distance_for_ratio(yaw, width)
        print(f'  yaw {yaw:.0f} deg at z {BRIEFED_TERRACE_Z}: depth {near:.2f} to '
              f'{far:.2f} m, best possible size ratio {ratio:.3f} against '
              f'{MIN_SIZE_RATIO}; holding that ratio needs the facade at z '
              f'-{need:.1f} m')
    reach = mouth_limit(BRIEFED_TERRACE_Z, 0.0)
    print(f'  alley mouth (z {ALLEY_MOUTH_Z}, half width {ALLEY_HALF}) reaches x '
          f'+/-{reach:.2f} m at z {BRIEFED_TERRACE_Z}; a {width:.2f} m terrace needs '
          f'+/-{width / 2:.2f} m')

    print(f'=== as briefed (fix-06 facade plane z {BRIEFED_TERRACE_Z})')
    briefed = {mode: solve(mode, target, BRIEFED_TERRACE_Z)
               for mode, target in TARGETS.items()}
    briefed_ok = all(report(mode, briefed[mode]) for mode in TARGETS)

    chosen_z, chosen = None, {}
    if forced_z is not None:
        candidates_z = [forced_z]
    elif briefed_ok:
        candidates_z = [BRIEFED_TERRACE_Z]
    else:
        candidates_z = [-(17.0 + step) for step in range(1, 26)]
    for terrace_z in candidates_z:
        solved = {mode: solve(mode, target, terrace_z) for mode, target in TARGETS.items()}
        if forced_z is not None or all(passes(s) for s in solved.values()):
            chosen_z, chosen = terrace_z, solved
            break
    if chosen_z is None:
        print('SEARCH no facade distance from z -18 to -42 m satisfies every rule; '
              'keeping the briefed distance and reporting the failures')
        chosen_z, chosen = BRIEFED_TERRACE_Z, briefed
    elif chosen_z != BRIEFED_TERRACE_Z:
        print(f'=== solved (facade plane moved to z {chosen_z} m, the nearest distance '
              f'at which every rule passes)')
        for mode in TARGETS:
            report(mode, chosen[mode])

    layout = {
        '_about': 'Hollow Watch layout v5. Native Megascans kit dimensions, nothing '
                  'scaled. Ground floor 4.00 m, first floor 3.50 m, cornice 0.52 m, '
                  'mansard above; row r0 is the dormer in the roof. Opening sizes and '
                  'heights were measured from the imported meshes by '
                  'tools/measure_openings.py; house widths are sums of real kit '
                  'modules. Derived by tools/make-layout-v5.py: regenerate, never '
                  'hand-edit.',
        'version': 5,
        'tolerance': 0.015,
        'rules': [
            'Build geometry in meters exactly as given, then place the camera as given. '
            'Never rotate, scale or shear a kit piece to hit a quad.',
            'Storey heights and opening positions come from the kit, not the brief. '
            'No piece is scaled, uniformly or otherwise.',
            'Row r0 is the dormer window in the mansard roof, r1 the first floor brick '
            'window, r2 the ground floor double door.',
            'Each house is a different width, built from whole modules that sum to the '
            'same width on both storeys.',
            'The camera yaws along the cross street; pitch and roll stay 0 and framing '
            'is done with lens shift.',
        ],
        'kit': {
            'source': 'Quixel Megascans modular building kit, Fab Standard License',
            'ground_module_widths_m': GROUND_MODULES,
            'first_module_widths_m': FIRST_MODULES,
            'storey_heights_m': {'ground': GROUND_H, 'first': FIRST_H,
                                 'cornice': CORNICE_H, 'roof_base': ROOF_BASE},
            'measured_openings': {'door': DOOR, 'window': WINDOW, 'dormer': DORMER},
        },
        'geometry_m': {
            'alley_half_width': ALLEY_HALF, 'alley_mouth_z': ALLEY_MOUTH_Z,
            'terrace_facade_z': chosen_z,
            'terrace_facade_z_briefed': BRIEFED_TERRACE_Z,
            'sidewalk_w': SIDEWALK_W, 'carriageway_w': CARRIAGEWAY_W,
            'reel_widths_m': [h['width_m'] for h in HOUSES],
            'reel_total_width_m': round(width, 3),
        },
    }
    for mode, target in TARGETS.items():
        best = chosen[mode]
        project = best['project']
        layout[mode] = {
            'camera': {
                'position_m': target['position_m'], 'pitch_deg': 0, 'roll_deg': 0,
                'yaw_deg': best['yaw_deg'], 'vfov_deg': best['vfov_deg'],
                'aspect': round(target['aspect'], 4),
                'lens_shift_normalized': list(best['shift']),
                'lens_shift_note': 'Screen u = (ndcX + 1) / 2 + shiftX, '
                                   'v = (1 - ndcY) / 2 + shiftY. Yaw is applied before '
                                   'pitch, matching tools/camera-match.mjs.',
            },
            'street': {'type': 't_junction_yawed', 'terrace_facade_z_m': chosen_z,
                       'alley_half_width_m': ALLEY_HALF,
                       'alley_mouth_z_m': ALLEY_MOUTH_Z,
                       'terrace_offset_x_m': best['offset_x_m']},
            'horizon_y': round(project([0.0, target['position_m'][1], chosen_z])[1], 4),
            'houses': best['houses'], 'cells': best['cells'],
            'canvas': target['canvas'],
            'hero': {'bbox': HERO_BOX, 'muzzle_idle': [0.25, 0.64],
                     'world_m': 'hero root 0.9 m ahead of camera, 0.35 m left'},
            'ui': {'logo': [0.02, 0.02, 0.2, 0.08], 'feature_bar': [0.4, 0.02, 0.8, 0.08],
                   'win_banner': [0.3, 0.33, 0.8, 0.53], 'hud': HUD_BOX,
                   'safe': [0.05, 0.05, 0.95, 0.88]},
            'checks': {
                'readability_failures': best['failures'],
                'smallest_opening': [best['smallest'][0], round(best['smallest'][1], 4)],
                'reelcheck_blocked': best['blocked'],
                'size_falloff': best['falloff'],
            },
        }
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(layout, indent=1, default=str), encoding='utf-8')
    print(f'LAYOUT v5 written to {out_path} ({out_path.stat().st_size} bytes), '
          f'facade plane z {chosen_z} m')
    bad = [m for m, s in chosen.items() if not passes(s)]
    print(f'VERDICT {"FAIL in " + ", ".join(bad) if bad else "all checks pass"}')
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
