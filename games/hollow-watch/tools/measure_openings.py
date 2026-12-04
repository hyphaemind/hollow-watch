"""Measure where the openings actually are in the Megascans kit pieces.

Layout v3 carried opening heights invented in fix-05 for primitive boxes. The kit is
artist-made: its doors and windows sit where the modeller put them, and a cell quad
derived from a guess would miss the real hole no matter how well the camera solves. So
this measures rather than assumes.

Method: a door or window in these pieces is a RECESS behind the facade plane (reveal,
jamb, then glass or leaf). Casting rays at the facade from outside and recording the
depth of the first hit therefore maps the openings: flush stone returns the facade
plane, an opening returns something deeper, and a true hole returns no hit at all.
Clustering those columns and rows gives the opening rectangle in the piece's own
coordinates, which is what the layout needs.

  blender --background --factory-startup --python-exit-code 1 \
    --python measure_openings.py -- <megascans_dir> <out.json>
"""
import glob
import json
import sys
from pathlib import Path

import bpy
from mathutils import Vector

# Pieces worth measuring, by kit and by the index the contact sheet established.
TARGETS = (
    ('modular_building_ground_floor_kit', 0, 'ground_shopfront'),
    ('modular_building_ground_floor_kit', 1, 'ground_double_doors'),
    ('modular_building_ground_floor_kit', 2, 'ground_shop_window'),
    ('modular_building_1st_floor_kit', 0, 'first_sash_window'),
    ('modular_building_1st_floor_kit', 1, 'first_tall_window'),
    ('modular_building_roof_kit', 0, 'roof_mansard_dormer'),
)

STEP = 0.04          # sampling pitch in metres: fine enough for a 0.1 m reveal
RECESS_M = 0.06      # deeper than this behind the face counts as an opening


def pieces_of(kit_dir):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    paths = glob.glob(str(Path(kit_dir) / '*.gltf'))
    if not paths:
        return []
    bpy.ops.import_scene.gltf(filepath=paths[0])
    return sorted((o for o in bpy.context.scene.objects if o.type == 'MESH'),
                  key=lambda o: o.name)


def world_bounds(obj):
    corners = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
    return (Vector((min(c.x for c in corners), min(c.y for c in corners),
                    min(c.z for c in corners))),
            Vector((max(c.x for c in corners), max(c.y for c in corners),
                    max(c.z for c in corners))))


def depth_map(obj):
    """First-hit depth behind the facade, sampled on a grid. None where nothing is hit."""
    low, high = world_bounds(obj)
    xs, zs = [], []
    x = low.x + STEP / 2
    while x < high.x:
        xs.append(x)
        x += STEP
    z = low.z + STEP / 2
    while z < high.z:
        zs.append(z)
        z += STEP
    origin_y = low.y - 0.5
    rows = []
    for z_value in zs:
        row = []
        for x_value in xs:
            hit, location, _, _ = obj.ray_cast(
                obj.matrix_world.inverted() @ Vector((x_value, origin_y, z_value)),
                obj.matrix_world.inverted().to_3x3() @ Vector((0.0, 1.0, 0.0)))
            row.append((obj.matrix_world @ location).y - low.y if hit else None)
            del location
        rows.append(row)
    return xs, zs, rows, low, high


def classify(xs, zs, rows, mode='wall'):
    """Mark cells that are an opening.

    The facade plane is the DOMINANT depth, not the minimum. These pieces are rusticated:
    pilasters, quoins and sills project well forward of the wall, so taking the nearest
    hit as the face puts the real wall behind the threshold and reports the whole piece
    as one giant opening. Picking the most populated depth bin finds the wall itself.

    On the mansard there is no single facade plane at all, because the slope recedes
    continuously. There the frontmost cluster is the dormer cheek, so `mode='front'`
    returns that band instead and the caller measures the dormer rather than the roof.
    """
    solid = [d for row in rows for d in row if d is not None]
    if not solid:
        return [[True] * len(rows[0]) for _ in rows], 0.0
    if mode == 'front':
        # The mansard recedes as it rises, so there is no single plane to compare with.
        # Compare each row against the median depth of its OWN height: the slope cancels
        # out and whatever stands proud of it at that height is the dormer.
        grid = []
        for row in rows:
            hits = sorted(d for d in row if d is not None)
            if not hits:
                grid.append([False] * len(row))
                continue
            median = hits[len(hits) // 2]
            grid.append([(d is not None) and (median - d > 0.25) for d in row])
        return grid, round(min(solid), 4)
    bins = {}
    for depth in solid:
        bins[round(depth / 0.02)] = bins.get(round(depth / 0.02), 0) + 1
    face = max(bins, key=lambda k: bins[k]) * 0.02
    grid = [[(d is None) or (d - face > 0.10) for d in row] for row in rows]
    return grid, round(face, 4)


def rectangles(xs, zs, grid):
    """Connected components of open cells, returned as world rectangles."""
    height, width = len(grid), len(grid[0])
    seen = [[False] * width for _ in range(height)]
    out = []
    for row_index in range(height):
        for col_index in range(width):
            if not grid[row_index][col_index] or seen[row_index][col_index]:
                continue
            stack = [(row_index, col_index)]
            seen[row_index][col_index] = True
            cells = []
            while stack:
                r, c = stack.pop()
                cells.append((r, c))
                for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    nr, nc = r + dr, c + dc
                    if 0 <= nr < height and 0 <= nc < width \
                            and grid[nr][nc] and not seen[nr][nc]:
                        seen[nr][nc] = True
                        stack.append((nr, nc))
            if len(cells) < 12:          # speckle from a moulding, not an opening
                continue
            cols = [c for _, c in cells]
            rws = [r for r, _ in cells]
            out.append({
                'x_min': round(xs[min(cols)] - STEP / 2, 3),
                'x_max': round(xs[max(cols)] + STEP / 2, 3),
                'z_min': round(zs[min(rws)] - STEP / 2, 3),
                'z_max': round(zs[max(rws)] + STEP / 2, 3),
                'cells': len(cells),
            })
    for rect in out:
        rect['w_m'] = round(rect['x_max'] - rect['x_min'], 3)
        rect['h_m'] = round(rect['z_max'] - rect['z_min'], 3)
        rect['centre_x_m'] = round((rect['x_min'] + rect['x_max']) / 2, 3)
        rect['centre_z_m'] = round((rect['z_min'] + rect['z_max']) / 2, 3)
    out.sort(key=lambda r: -r['cells'])
    return out


def ascii_map(grid, cols=56):
    """A coarse picture, so a wrong reading is visible instead of merely plausible."""
    height, width = len(grid), len(grid[0])
    step = max(1, width // cols)
    lines = []
    for row_index in range(height - 1, -1, -max(1, height // 22)):
        lines.append(''.join('.' if grid[row_index][c] else '#'
                             for c in range(0, width, step)))
    return lines


def main():
    args = sys.argv[sys.argv.index('--') + 1:]
    megascans, out_path = Path(args[0]), Path(args[1])
    report = {}
    cache = {}
    for kit, index, label in TARGETS:
        if kit not in cache:
            cache[kit] = pieces_of(megascans / kit)
        pieces = cache[kit]
        if index >= len(pieces):
            print(f'MISS {label}: kit has {len(pieces)} pieces', flush=True)
            continue
        obj = pieces[index]
        xs, zs, rows, low, high = depth_map(obj)
        grid, face = classify(xs, zs, rows,
                              mode='front' if 'mansard' in label else 'wall')
        rects = rectangles(xs, zs, grid)
        report[label] = {
            'kit': kit, 'piece_index': index, 'object': obj.name,
            'size_m': [round(high.x - low.x, 3), round(high.y - low.y, 3),
                       round(high.z - low.z, 3)],
            'facade_depth_m': round(face, 4),
            'openings': rects[:4],
        }
        print(f'=== {label}  ({obj.name})', flush=True)
        print(f'    piece {report[label]["size_m"]} m, sampled '
              f'{len(xs)}x{len(zs)} at {STEP} m', flush=True)
        for rect in rects[:3]:
            print(f'    OPENING {rect["w_m"]:.2f} w x {rect["h_m"]:.2f} h  '
                  f'centre x {rect["centre_x_m"]:+.2f} z {rect["centre_z_m"]:.2f}  '
                  f'({rect["cells"]} cells)', flush=True)
        if not rects:
            print('    OPENING none found', flush=True)
        for line in ascii_map(grid):
            print(f'    |{line}', flush=True)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(report, indent=1), encoding='utf-8')
    print(f'MEASURED {out_path} ({out_path.stat().st_size} bytes), '
          f'{len(report)} pieces', flush=True)


if __name__ == '__main__':
    main()
