"""Hollow Watch street, fix-05 step 1: layout v2 crescent plus a foreground alley.

The playfield is layout v2 and nothing else. Five terraced houses on the 20 m crescent,
one per reel, all fifteen openings cut in their fronts, camera 20.00 m away. That part is
built by street_v2's verified functions and this file does not re-derive it.

What is new is the foreground. The owner's fix-05 keeps the receding side walls from the
alley experiment, but demotes them: they are the street the camera stands in, they frame
the shot, and they carry NO reel openings, only dark windows, a few closed shutters and
one lamp each side.

Geometry that had to be worked out rather than guessed, for a 7 m street at vfov 40:
  half horizontal field of view = atan(tan(20) * 1.7778) = 32.95 deg, tan = 0.6485
  a wall 3.5 m off axis enters frame at y = 3.5 / 0.6485 = 5.40 m
  the sight line to reel 1 at (-6.84, 18.79) crosses x = -3.5 at y = 9.61 m
So the walls must stop before 9.61 m or they would hide the outer reels, and they only
become visible past 5.40 m. They run from behind the camera to ALLEY_END = 9.0 m, which
frames the shot without eating a single opening. Verified by the reel-visibility check at
the end of this file rather than by eye.

  blender --background --factory-startup --python-exit-code 1 \
    --python street_v3.py -- <layout.json> <outdir> [cc0_root]
"""
import json
import math
import sys
from pathlib import Path

import bpy
import bmesh
import mathutils
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import street_v2 as sv  # noqa: E402

# The street the camera stands in. Total width 7.0 m: a 4.6 m carriageway plus a 1.2 m
# sidewalk each side, which is the 6 to 8 m the brief asks for.
STREET_HALF = 3.5
SIDEWALK_W = 1.2
CURB_H = 0.15
ALLEY_START = -5.0
ALLEY_END = 9.0
FOREGROUND_H = 11.0
# Window grid on the foreground walls. These are dark: no lamp, no light group, no reel.
FG_WINDOW_ROWS = (2.4, 5.1, 7.8)
FG_WINDOW_W, FG_WINDOW_H = 0.95, 1.45


def wall_matrix(x, y, yaw_deg, local=(0, 0, 0)):
    """Place a foreground mass at (x, y) in Blender metres with a yaw about Z."""
    rotation = mathutils.Matrix.Rotation(math.radians(yaw_deg), 4, 'Z')
    base = mathutils.Matrix.Translation(Vector((x, y, 0.0))) @ rotation
    return base @ mathutils.Matrix.Translation(Vector(local))


def build_foreground_wall(side, materials):
    """One side of the street the camera stands in.

    A solid block with window recesses cut into the face that looks across the street,
    plus shutters on some of them. yaw +90 sends local +Y (into the mass) toward world
    -X, so the left wall's mass sits left of its face and the face looks back across the
    street; the right wall is the mirror.
    """
    yaw = 90.0 if side < 0 else -90.0
    x = side * STREET_HALF
    length = ALLEY_END - ALLEY_START
    centre_y = (ALLEY_START + ALLEY_END) / 2
    depth = 6.0
    tag = 'left' if side < 0 else 'right'
    made = []

    # Local axes after the yaw: local +X runs along +Y in world, local +Y goes into the
    # mass, local +Z is up. So the block is (length, depth, height) in local terms.
    mass = sv.box(f'geo_fgwall_{tag}', (length, depth, FOREGROUND_H),
                  wall_matrix(x, centre_y, yaw, (0.0, depth / 2, FOREGROUND_H / 2)),
                  materials['fg_wall'])
    made.append(mass)

    cutters, recesses = [], []
    # Window bays spaced down the wall, skipping the stretch nearest the camera which is
    # outside the frustum anyway (it enters frame only past 5.40 m).
    bays = [-length / 2 + 1.6 + i * 2.4 for i in range(int((length - 2.0) / 2.4) + 1)]
    for bay_index, local_x in enumerate(bays):
        for row_index, z in enumerate(FG_WINDOW_ROWS):
            name = f'{tag}_b{bay_index}_r{row_index}'
            cutters.append(sv.box(f'cut_fg_{name}', (FG_WINDOW_W, 1.2, FG_WINDOW_H),
                                  wall_matrix(x, centre_y, yaw, (local_x, 0.3, z)),
                                  materials['fg_wall']))
            # A dark recess behind the hole so it reads as a room nobody lit, not as a
            # window onto the night sky.
            recesses.append(sv.box(f'geo_fgroom_{name}',
                                   (FG_WINDOW_W + 0.3, 0.5, FG_WINDOW_H + 0.3),
                                   wall_matrix(x, centre_y, yaw, (local_x, 0.72, z)),
                                   materials['fg_dark']))
            # Closed shutters on roughly one window in three.
            if (bay_index + row_index) % 3 == 0:
                for leaf in (-1, 1):
                    made.append(sv.box(
                        f'geo_fgshutter_{name}_{leaf}',
                        (FG_WINDOW_W / 2 - 0.03, 0.06, FG_WINDOW_H),
                        wall_matrix(x, centre_y, yaw,
                                    (local_x + leaf * FG_WINDOW_W / 4, -0.06, z)),
                        materials['fg_timber']))
    if cutters:
        sv.cut(mass, cutters)
    made.extend(recesses)
    return made


def build_sidewalks(materials):
    """A raised sidewalk and curb each side of the carriageway, along the alley only.

    Past ALLEY_END the street opens onto the crescent, where street_v2's annulus of
    cobbles already covers the ground.
    """
    made = []
    inner = STREET_HALF - SIDEWALK_W
    length = ALLEY_END - ALLEY_START + 2.0
    centre_y = (ALLEY_START + ALLEY_END) / 2
    for side in (-1, 1):
        tag = 'left' if side < 0 else 'right'
        made.append(sv.box(f'geo_sidewalk_{tag}', (SIDEWALK_W, length, CURB_H),
                           mathutils.Matrix.Translation(Vector((
                               side * (inner + SIDEWALK_W / 2), centre_y, CURB_H / 2))),
                           materials['stone']))
        made.append(sv.box(f'geo_curb_{tag}', (0.16, length, CURB_H + 0.04),
                           mathutils.Matrix.Translation(Vector((
                               side * inner, centre_y, (CURB_H + 0.04) / 2))),
                           materials['stone']))
    return made


def build_wall_lamp(index, side, y, materials):
    """One bracket lantern per side. The emitter hangs clear of its solid housing.

    A point light at the centre of a solid lantern box is enclosed by geometry and emits
    nothing; that bug already cost a round when the free standing lamps peaked at
    0.004233. So the light hangs below the housing and the glass is emissive.
    """
    facing = -side
    x = side * (STREET_HALF - 0.05)
    made = []
    base = mathutils.Matrix.Translation(Vector((x, y, 3.2)))
    for name, size, offset in (
        ('bracket', (0.55, 0.09, 0.09), (facing * 0.28, 0.0, 0.0)),
        ('lantern', (0.32, 0.32, 0.44), (facing * 0.56, 0.0, -0.24)),
    ):
        made.append(sv.box(f'geo_walllamp{index}_{name}', size,
                           base @ mathutils.Matrix.Translation(Vector(offset)),
                           materials['metal']))
    glass = sv.emissive(f'mat_walllamp{index}_glass', (1.0, 0.70, 0.38), 5.0)
    made.append(sv.box(f'geo_walllamp{index}_glass', (0.22, 0.22, 0.30),
                       base @ mathutils.Matrix.Translation(
                           Vector((facing * 0.56, 0.0, -0.24))), glass))
    data = bpy.data.lights.new(f'walllamp{index}', type='POINT')
    data.energy = 600.0
    data.color = (1.0, 0.68, 0.36)
    data.shadow_soft_size = 0.16
    lamp = bpy.data.objects.new(f'walllamp{index}', data)
    lamp.location = Vector((x + facing * 0.56, y, 2.6))
    bpy.context.scene.collection.objects.link(lamp)
    return made


def check_reels_visible(spec):
    """Prove no foreground wall stands between the camera and any reel opening.

    The whole point of fix-05 step 1 is that the playfield is the crescent. A foreground
    wall that clips even one opening would silently undo that, and it would look like a
    lighting problem rather than a placement one, which is the mistake this project has
    already made three times. So this is arithmetic, not eyeballing: for every cell, walk
    the sight line from the camera and report the y at which it would cross the wall
    plane, against the span the wall actually occupies.
    """
    blocked = []
    rows = []
    for cell_id, cell in sorted(spec['cells'].items()):
        wx, wy, wz = cell['world_center_m']
        # three (x, y, z) -> Blender (x, -z, y)
        bx, by = wx, -wz
        if by <= 0:
            continue
        for side in (-1, 1):
            plane_x = side * STREET_HALF
            if (bx < plane_x < 0) or (0 < plane_x < bx):
                cross_y = by * plane_x / bx
                occluded = ALLEY_START <= cross_y <= ALLEY_END
                rows.append((cell_id, side, round(cross_y, 2), occluded))
                if occluded:
                    blocked.append((cell_id, side, round(cross_y, 2)))
    print(f'REELCHECK walls span y {ALLEY_START} to {ALLEY_END} at x +-{STREET_HALF}', flush=True)
    for cell_id, side, cross_y, occluded in rows:
        print(f'  {cell_id} sight line crosses x {side * STREET_HALF:+.1f} at y '
              f'{cross_y:6.2f}  {"BLOCKED" if occluded else "clear (past wall end)"}',
              flush=True)
    print(f'REELCHECK {len(spec["cells"])} cells, {len(blocked)} blocked by foreground',
          flush=True)
    return blocked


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
        'stone': sv.textured('mat_stone', 'cobblestone', library,
                             tint=(0.50, 0.52, 0.54), normal_strength=0.8),
        # Foreground walls read darker than the playfield so the eye goes to the reels.
        'fg_wall': sv.textured('mat_fg_wall', 'brick', library, tint=(0.34, 0.33, 0.33),
                               normal_strength=1.2),
        'fg_timber': sv.textured('mat_fg_timber', 'clapboard', library,
                                 tint=(0.26, 0.24, 0.22)),
        'fg_dark': sv.grey('mat_fg_dark', 0.015),
    }

    # The playfield: layout v2, untouched.
    houses = {h['reel']: h for h in spec['houses']}
    for house in spec['houses']:
        sv.build_house(house, spec['cells'], materials)
        sv.build_rooms(house, spec['cells'], materials,
                       bpy.data.objects[f'geo_body_r{house["reel"]}'])

    street = spec['street']
    step = street['house_step_deg']
    radius = street['radius_m']
    for side in (-1, 1):
        for i in range(1, sv.FLANK_PER_SIDE + 1):
            yaw = side * (step * (2 + i))
            angle = math.radians(yaw)
            centre = [radius * math.sin(-angle), 0.0, -radius * math.cos(angle)]
            sv.build_house({'center_m': centre, 'yaw_deg': yaw, 'width_m': 3.49},
                           {}, materials, with_openings=False)

    sv.build_street(spec, materials)
    sv.build_street_lamps(spec, materials)

    # The foreground street.
    for side in (-1, 1):
        build_foreground_wall(side, materials)
    build_sidewalks(materials)
    build_wall_lamp(0, -1, 6.4, materials)
    build_wall_lamp(1, 1, 8.2, materials)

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

    corner_report = []
    missing = sv.verify_openings(spec['cells'], houses, corner_report)
    blocked = check_reels_visible(spec)

    triangles = 0
    for obj in scene.objects:
        if obj.type == 'MESH':
            obj.data.calc_loop_triangles()
            triangles += len(obj.data.loop_triangles)

    blend = outdir / 'street_v2.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(blend))

    camera_m = spec['camera']['position_m']
    for house in spec['houses']:
        hx, _, hz = house['center_m']
        distance = math.dist((hx, hz), (camera_m[0], camera_m[2]))
        print(f'HOUSE reel {house["reel"]} centre x {hx:+6.2f} z {hz:7.2f} '
              f'distance from camera {distance:6.2f} m', flush=True)
    print(f'CUTS missing {len(missing)}', flush=True)
    print(f'STREET triangles {triangles} '
          f'meshes {sum(1 for o in scene.objects if o.type == "MESH")} '
          f'lights {sum(1 for o in scene.objects if o.type == "LIGHT")}', flush=True)
    print(f'FOREGROUND street width {STREET_HALF * 2:.1f} m '
          f'(carriageway {(STREET_HALF - SIDEWALK_W) * 2:.1f} m + '
          f'{SIDEWALK_W} m sidewalk each side, curb {CURB_H} m), '
          f'walls y {ALLEY_START} to {ALLEY_END}', flush=True)
    print(f'BLEND {blend}', flush=True)
    if missing or blocked:
        raise SystemExit(f'step 1 failed: {len(missing)} uncut openings, '
                         f'{len(blocked)} reels blocked by foreground')


if __name__ == '__main__':
    main()
