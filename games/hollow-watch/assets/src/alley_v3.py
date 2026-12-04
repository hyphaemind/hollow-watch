"""Build the harbour street as the alley the brief describes, not as a crescent.

Why this exists. The master prompt, line 49, says "reel 1 = building on the left, reels
2 to 4 = building straight ahead, reel 5 = building on the right", and line 437 says the
left wall "recedes to the vanishing point" with the right wall its mirror. That is an
alley: two side walls running away from the camera and a facade closing the end.

What layout v2 actually places is something else. Measured: all five houses sit at
exactly 20.00 m from the camera with a depth spread of 1 cm, spanning 13.68 m of width.
That is a shallow curved wall seen flat on from 20 m, with nothing in the foreground and
nothing receding. It has been rejected as "flat panels with holes" three times, and the
reason is that geometrically it IS flat panels with holes. No texture or light fixes a
placement problem.

So this script keeps every verified part of street_v2 (the gable fronted houses that
pass street-is-a-street, the CC0 PBR materials, the carved rooms, the night world, the
open-sheet normal rule) and changes only where the masses stand:

  left wall   x = -HALF_W, yaw +90, segments along +Y, reel 1 openings mid wall
  front       y = FRONT_Y, yaw 0, three houses, reels 2 3 4
  right wall  x = +HALF_W, yaw -90, mirror of the left, reel 5

The camera is untouched, so this is a placement proposal that can be judged against the
same framing as every previous plate.

  blender --background --factory-startup --python-exit-code 1 \
    --python alley_v3.py -- <layout.json> <outdir> [cc0_root]
"""
import json
import math
import sys
from pathlib import Path

import bpy
import mathutils
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import street_v2 as sv  # noqa: E402  (needs the path above)

# Alley geometry. 8 m between facades is a real 1920s harbour lane, and it is what makes
# the side walls cross the frame edge: at half the horizontal field of view (33.0 deg for
# vfov 40 at 16:9) a wall 4 m off axis enters frame at y = 4 / tan(33) = 6.16 m, so the
# near segments below that distance are what fill the left and right edges.
HALF_W = 4.0
FRONT_Y = 20.0
# Wall segments measured from the camera. The two nearest carry no openings; they exist
# to take the wall out through the frame edge so the shot is enclosed.
LEFT_SEGMENTS = (2.0, 5.5, 9.0, 12.5, 16.0)
OPENING_SEGMENT = 12.5


def three(x_m, y_m, z_m):
    """A point in the layout's three.js convention, which sv.to_blender consumes."""
    return [x_m, y_m, z_m]


def cells_for(layout_cells, reel):
    """Reuse layout v2's opening sizes and heights; only the placement changes here."""
    out = {}
    for cell_id, cell in layout_cells.items():
        if cell['reel'] != reel:
            continue
        out[cell_id] = cell
    return out


def build_ground(materials, half_w, far_y):
    """A rectangle of cobbles down the lane, wide enough to pass behind both walls.

    street_v2 uses an annulus because its houses stand on an arc. An alley is straight,
    and an annulus under it would curve away from the walls and leave a wedge of sky
    along each kerb.
    """
    mesh = bpy.data.meshes.new('geo_street')
    import bmesh
    bm = bmesh.new()
    x0, x1 = -(half_w + 10.0), half_w + 10.0
    y0, y1 = -6.0, far_y + 8.0
    corners = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    verts = [bm.verts.new((x, y, 0.0)) for x, y in corners]
    bm.faces.new(verts)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new('geo_street', mesh)
    obj.data.materials.append(materials['cobble'])
    bpy.context.scene.collection.objects.link(obj)
    print(f'GROUND geo_street rect x {x0}..{x1} y {y0}..{y1}', flush=True)
    return obj


def build_wall_lamp(index, position, materials, facing):
    """A bracket lantern on a side wall, light hung clear of its housing.

    The housing is solid, so a light at its centre is sealed inside geometry and emits
    nothing: that bug cost a whole round when the free standing lamps peaked at 0.004233.
    The emitter hangs below the box and the glass is emissive.
    """
    made = []
    base = mathutils.Matrix.Translation(Vector(position))
    for name, size, offset in (
        ('bracket', (0.5, 0.1, 0.1), (facing * 0.25, 0.0, 0.0)),
        ('lantern', (0.34, 0.34, 0.46), (facing * 0.52, 0.0, -0.22)),
    ):
        made.append(sv.box(f'geo_walllamp{index}_{name}', size,
                           base @ mathutils.Matrix.Translation(Vector(offset)),
                           materials['metal']))
    glass = sv.emissive(f'mat_walllamp{index}_glass', (1.0, 0.70, 0.38), 6.0)
    made.append(sv.box(f'geo_walllamp{index}_glass', (0.24, 0.24, 0.32),
                       base @ mathutils.Matrix.Translation(
                           Vector((facing * 0.52, 0.0, -0.22))),
                       glass))
    data = bpy.data.lights.new(f'walllamp{index}', type='POINT')
    data.energy = 900.0
    data.color = (1.0, 0.68, 0.36)
    data.shadow_soft_size = 0.18
    lamp = bpy.data.objects.new(f'walllamp{index}', data)
    lamp.location = Vector(position) + Vector((facing * 0.52, 0.0, -0.62))
    bpy.context.scene.collection.objects.link(lamp)
    return made, lamp


def main():
    args = sys.argv[sys.argv.index('--') + 1:]
    layout_path, outdir = Path(args[0]), Path(args[1])
    cc0 = args[2] if len(args) > 2 else \
        'C:/Users/Garza/AppData/Local/hermes/cache/scratch/hw-cc0'
    outdir.mkdir(parents=True, exist_ok=True)
    layout = json.loads(layout_path.read_text(encoding='utf-8'))
    spec = layout['16x9']

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    library = sv.load_library(cc0)
    materials = {
        'wall': sv.textured('mat_wall', 'brick', library, normal_strength=1.4),
        'body': sv.textured('mat_body', 'plaster', library, tint=(0.52, 0.55, 0.54)),
        'roof': sv.textured('mat_roof', 'slate', library, tint=(0.46, 0.49, 0.54),
                            normal_strength=1.2),
        'metal': sv.textured('mat_metal', 'rusted_metal', library,
                             tint=(0.38, 0.38, 0.40)),
        'room': sv.textured('mat_room', 'plaster', library, tint=(0.78, 0.66, 0.52),
                            roughness_boost=0.1),
        'cobble': sv.textured('mat_cobble', 'cobblestone', library,
                              tint=(0.62, 0.65, 0.68), normal_strength=1.6),
    }

    placed = []

    # Front facade: reels 2, 3, 4, side by side, closing the end of the lane.
    for reel, offset in ((2, -3.49), (3, 0.0), (4, 3.49)):
        house = {'reel': reel, 'width_m': 3.49, 'yaw_deg': 0.0,
                 'center_m': three(offset, 0.0, -FRONT_Y)}
        sv.build_house(house, cells_for(spec['cells'], reel), materials)
        sv.build_rooms(house, cells_for(spec['cells'], reel), materials,
                       bpy.data.objects[f'geo_body_r{reel}'])
        placed.append((f'reel {reel} front', offset, FRONT_Y))

    # Side walls. yaw +90 turns local +Y (into the building) toward world -X, so the mass
    # sits left of its facade and the facade looks back across the lane. Mirror for the
    # right. Only the segment at OPENING_SEGMENT carries a reel.
    for side, yaw, reel in ((-1, 90.0, 1), (1, -90.0, 5)):
        for seg_y in LEFT_SEGMENTS:
            is_playfield = abs(seg_y - OPENING_SEGMENT) < 1e-6
            house = {'reel': reel if is_playfield else None, 'width_m': 3.49,
                     'yaw_deg': yaw,
                     'center_m': three(side * HALF_W, 0.0, -seg_y)}
            sv.build_house(house, cells_for(spec['cells'], reel) if is_playfield else {},
                           materials, with_openings=is_playfield)
            if is_playfield:
                tag = f'r{reel}'
                sv.build_rooms(house, cells_for(spec['cells'], reel), materials,
                               bpy.data.objects[f'geo_body_{tag}'])
                placed.append((f'reel {reel} side', side * HALF_W, seg_y))

    build_ground(materials, HALF_W, FRONT_Y)

    # Two bracket lanterns, one per wall, staggered down the lane so the warm pools do
    # not sit opposite each other and flatten the perspective.
    lamp_parts = []
    for index, (side, seg_y) in enumerate(((-1, 8.0), (1, 14.5))):
        made, _ = build_wall_lamp(index, (side * (HALF_W - 0.1), seg_y, 3.1),
                                  materials, facing=-side)
        lamp_parts.extend(made)

    sun_data = bpy.data.lights.new('moon', type='SUN')
    sun_data.energy = 0.55
    sun_data.color = (0.62, 0.74, 1.0)
    sun_data.angle = math.radians(2.5)
    sun = bpy.data.objects.new('moon', sun_data)
    sun.rotation_euler = (math.radians(50), 0.0, math.radians(35))
    scene.collection.objects.link(sun)

    sv.build_night_world(scene)
    sv.recalculate_normals()

    for mode in ('16x9', '9x16'):
        sv.make_camera(layout[mode]['camera'], f'cam_stop_{mode}', layout[mode]['canvas'])

    triangles = 0
    for obj in scene.objects:
        if obj.type == 'MESH':
            obj.data.calc_loop_triangles()
            triangles += len(obj.data.loop_triangles)

    blend = outdir / 'alley_v3.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(blend))
    for label, x, y in placed:
        print(f'PLACED {label}: x {x:+6.2f} y {y:6.2f} '
              f'distance from camera {math.hypot(x, y):6.2f} m', flush=True)
    print(f'ALLEY triangles {triangles} '
          f'meshes {sum(1 for o in scene.objects if o.type == "MESH")} '
          f'lights {sum(1 for o in scene.objects if o.type == "LIGHT")} '
          f'half_width {HALF_W} front_y {FRONT_Y}', flush=True)
    print(f'BLEND {blend}', flush=True)


if __name__ == '__main__':
    main()
