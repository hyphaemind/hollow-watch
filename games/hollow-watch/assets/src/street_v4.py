"""Hollow Watch, fix-06: the alley opening onto a cross street with a straight terrace.

The arc is gone. Five houses on a circle centred on the camera is not a form real towns
have, and it read as a stage set from every angle. This builds the T junction instead:
the camera stands inside a narrow alley a few metres back from its mouth, the alley walls
turn the corner with quoins, a cross street runs off left and right into fog, and a
straight terrace closes the far side. Five of its houses are the reels.

Everything is in BLENDER metres here, deliberately. The layout speaks three.js
(-Z forward) and sv.to_blender maps (x, y, z) to (x, -z, y), so mixing the two is what
put the entire cobbled street behind the camera once already. In this file:

    blender x = three x      (right)
    blender y = three -z     (depth, POSITIVE away from the camera)
    blender z = three y      (up)

so the terrace facade at three z -17.0 is blender y +17.0, and the alley mouth is
blender y +5.0.

What this step does NOT do, because the owner fixed the order: real pitched roofs with
dormers and overhangs (step 2), framed openings with mullions and furnished rooms
(step 3), per-house wear and grime (step 4), and the night grade with fog and wet ground
(step 5). Row r0 is therefore still cut in the facade rather than standing in a dormer
box, and that is called out in the report rather than left to look like an oversight.

  blender --background --factory-startup --python-exit-code 1 \
    --python street_v4.py -- <layout-v3.json> <outdir> [cc0_root]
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

# ------------------------------------------------------------------ geometry, blender m
ALLEY_HALF = 4.0
ALLEY_MOUTH_Y = 5.0
ALLEY_BACK_Y = -9.0          # well behind both cameras so no set edge is ever in shot
ALLEY_STOREYS = 4
STOREY_H = 3.1
SIDEWALK_W = 2.0
CARRIAGEWAY_W = 8.0
TERRACE_Y = 17.0
CURB_H = 0.14
CURB_RADIUS = 1.5
HOUSE_DEPTH = 9.0
WALL_T = 0.42
# Second layer of rooftops, then the landmark, both in fog.
BACKDROP_Y = (42.0, 56.0)
LANDMARK_Y = 82.0
LAMP_SPACING = 16.5
LAMP_REACH = 63.0


def at(x, y, z):
    return mathutils.Matrix.Translation(Vector((x, y, z)))


def plane(name, x0, x1, y0, y1, z, material):
    """A single quad, wound counter-clockwise seen from above so its normal points up."""
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    verts = [bm.verts.new(v) for v in
             ((x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z))]
    bm.faces.new(verts)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.data.materials.append(material)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def gabled(name, x, y, width, depth, eave, ridge, material, lean_deg=0.0):
    """A house mass with a real pitched roof, as a single extruded section.

    The section is drawn in the (x, z) plane and extruded through the depth, so the ridge
    runs front to back and both slopes are genuine surfaces rather than a box with a
    tilted lid. A small lean is allowed because a terrace that is perfectly plumb across
    seventeen metres reads as extruded, not built.
    """
    half = width / 2
    profile = [(-half, 0.0), (half, 0.0), (half, eave), (0.0, ridge), (-half, eave)]
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    front = [bm.verts.new((px, 0.0, pz)) for px, pz in profile]
    back = [bm.verts.new((px, depth, pz)) for px, pz in profile]
    bm.faces.new(front)
    bm.faces.new(list(reversed(back)))
    for i in range(len(profile)):
        j = (i + 1) % len(profile)
        bm.faces.new((front[i], back[i], back[j], front[j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    lean = mathutils.Matrix.Rotation(math.radians(lean_deg), 4, 'Y')
    obj.matrix_world = at(x, y, 0.0) @ lean
    obj.data.materials.append(material)
    bpy.context.scene.collection.objects.link(obj)
    return obj


# ----------------------------------------------------------------------- the alley
def build_alley(materials):
    """Two multi-storey blocks forming the alley, turning the corner at the mouth.

    The corner return is what makes the junction read: the alley facade does not simply
    stop, it carries on left and right along the near side of the cross street, and the
    corner itself gets quoins so the turn is legible even in fog.
    """
    made = []
    height = ALLEY_STOREYS * STOREY_H
    depth = 7.0
    length = ALLEY_MOUTH_Y - ALLEY_BACK_Y
    for side in (-1, 1):
        tag = 'left' if side < 0 else 'right'
        # Alley flank: inner face on x = side * ALLEY_HALF, mass outboard of it.
        made.append(sv.box(
            f'geo_alley_{tag}', (depth, length, height),
            at(side * (ALLEY_HALF + depth / 2), (ALLEY_BACK_Y + ALLEY_MOUTH_Y) / 2,
               height / 2), materials['alley']))
        # Corner return along the near side of the cross street, running out to the fog.
        return_len = 34.0
        made.append(sv.box(
            f'geo_corner_return_{tag}', (return_len, depth, height - 0.6),
            at(side * (ALLEY_HALF + depth + return_len / 2),
               ALLEY_MOUTH_Y - depth / 2, (height - 0.6) / 2), materials['alley']))
        # Quoins: alternating blocks up the corner arris.
        for course in range(int(height / 0.75)):
            long_course = course % 2 == 0
            w = 0.95 if long_course else 0.55
            made.append(sv.box(
                f'geo_quoin_{tag}_{course}', (w, 0.55, 0.7),
                at(side * (ALLEY_HALF + w / 2 - 0.02), ALLEY_MOUTH_Y - 0.28,
                   0.37 + course * 0.75), materials['quoin']))
        # Dark windows on the alley flanks. No lamp, no light group, no reel: these are
        # the unlit buildings the camera stands between.
        for storey in range(1, ALLEY_STOREYS):
            for bay in range(6):
                wy = ALLEY_BACK_Y + 2.4 + bay * 2.6
                if wy > ALLEY_MOUTH_Y - 1.2:
                    continue
                z = storey * STOREY_H + 0.6
                made.append(sv.box(
                    f'geo_alleywin_{tag}_{storey}_{bay}', (0.22, 0.95, 1.4),
                    at(side * (ALLEY_HALF - 0.06), wy, z), materials['dark']))
                if (storey + bay) % 3 == 0:
                    for leaf in (-1, 1):
                        made.append(sv.box(
                            f'geo_alleyshut_{tag}_{storey}_{bay}_{leaf}',
                            (0.07, 0.46, 1.4),
                            at(side * (ALLEY_HALF - 0.16), wy + leaf * 0.24, z),
                            materials['timber']))
    return made


# ------------------------------------------------------------------ the cross street
def build_cross_street(materials):
    """Sidewalks, a cambered carriageway with gutters, and curbs that turn the corner."""
    made = []
    near_walk = (ALLEY_MOUTH_Y, ALLEY_MOUTH_Y + SIDEWALK_W)
    far_walk = (TERRACE_Y - SIDEWALK_W, TERRACE_Y)
    road = (near_walk[1], far_walk[0])
    made.append(plane('geo_road', -LAMP_REACH - 12, LAMP_REACH + 12,
                      road[0], road[1], 0.0, materials['cobble']))
    # Camber: a shallow crown down the middle of the carriageway, so the gutters read as
    # the low line where water and lamp reflections collect.
    crown_y = (road[0] + road[1]) / 2
    made.append(sv.box('geo_camber', (2 * (LAMP_REACH + 12), road[1] - road[0], 0.1),
                       at(0.0, crown_y, 0.05), materials['cobble']))
    for name, span in (('near', near_walk), ('far', far_walk)):
        made.append(sv.box(f'geo_sidewalk_{name}',
                           (2 * (LAMP_REACH + 12), span[1] - span[0], CURB_H),
                           at(0.0, (span[0] + span[1]) / 2, CURB_H / 2),
                           materials['stone']))
        edge = span[1] if name == 'near' else span[0]
        # Curb along the carriageway, broken at the alley mouth where it turns in.
        for side in (-1, 1):
            start = ALLEY_HALF + CURB_RADIUS if name == 'near' else 0.0
            length = LAMP_REACH + 12 - start
            made.append(sv.box(f'geo_curb_{name}_{"l" if side < 0 else "r"}',
                               (length, 0.18, CURB_H + 0.05),
                               at(side * (start + length / 2), edge,
                                  (CURB_H + 0.05) / 2), materials['stone']))
    # The 1.5 m radius return at each side of the alley mouth, as a short arc of blocks.
    for side in (-1, 1):
        for step in range(6):
            angle = math.radians(90.0 * step / 5)
            cx = side * (ALLEY_HALF + CURB_RADIUS - CURB_RADIUS * math.cos(angle))
            cy = near_walk[1] - CURB_RADIUS * math.sin(angle)
            made.append(sv.box(f'geo_curbarc_{"l" if side < 0 else "r"}_{step}',
                               (0.34, 0.34, CURB_H + 0.05),
                               at(cx, cy, (CURB_H + 0.05) / 2), materials['stone']))
    # Gutter strips either side of the crown.
    for side in (-1, 1):
        made.append(sv.box(f'geo_gutter_{"near" if side < 0 else "far"}',
                           (2 * (LAMP_REACH + 12), 0.5, 0.03),
                           at(0.0, crown_y + side * (road[1] - road[0]) / 2 * 0.82,
                              0.015), materials['stone']))
    return made


# ---------------------------------------------------------------------- the terrace
HOUSE_LOOKS = (
    ('brick', (1.0, 0.95, 0.9), 0.0),
    ('clapboard', (0.56, 0.60, 0.58), 0.6),
    ('plaster', (0.86, 0.80, 0.68), -0.4),
    ('brick', (0.62, 0.52, 0.48), 0.35),
    ('clapboard', (0.40, 0.42, 0.46), -0.25),
)


def build_terrace(layout_spec, materials, library):
    """The straight terrace: five reel houses plus unlit neighbours running both ways."""
    made = []
    houses = layout_spec['houses']
    cells = layout_spec['cells']
    rooms = []
    for index, house in enumerate(houses):
        width = house['width_m']
        cx = house['center_m'][0]
        role, tint, offset = HOUSE_LOOKS[index]
        eave = 8.6 + offset
        ridge = eave + 2.9 + offset * 0.4
        wall = sv.textured(f'mat_house{index}_wall', role, library, tint=tint,
                           normal_strength=1.3)
        facade = gabled(f'geo_facade_r{house["reel"]}', cx, TERRACE_Y, width, WALL_T,
                        eave, ridge, wall, lean_deg=(index - 2) * 0.35)
        body = gabled(f'geo_body_r{house["reel"]}', cx, TERRACE_Y + WALL_T,
                      width - 0.04, HOUSE_DEPTH, eave, ridge, materials['body'])
        made += [facade, body]

        cutters, room_cuts = [], []
        for cell_id, cell in cells.items():
            if cell['reel'] != house['reel']:
                continue
            w, h = cell['size_m']
            z = cell['world_center_m'][1]
            cutters.append(sv.box(f'cut_{cell_id}', (w, WALL_T * 4, h),
                                  at(cx, TERRACE_Y + WALL_T / 2, z), wall))
            room_cuts.append(sv.box(f'cut_room_{cell_id}', (w + 0.7, 2.6, h + 0.6),
                                    at(cx, TERRACE_Y + WALL_T + 1.3 - 0.02, z),
                                    materials['room']))
            lamp_data = bpy.data.lights.new(f'lamp_{cell_id}', type='POINT')
            # Step 3 lowers these further and gives the room a back wall and furniture;
            # for now they only have to prove the opening is lit from inside.
            lamp_data.energy = 90.0
            lamp_data.color = (1.0, 0.72, 0.42)
            lamp_data.shadow_soft_size = 0.2
            lamp = bpy.data.objects.new(f'lamp_{cell_id}', lamp_data)
            lamp.location = Vector((cx, TERRACE_Y + WALL_T + 1.5, z + 0.25))
            bpy.context.scene.collection.objects.link(lamp)
            rooms.append(lamp)
        sv.cut(facade, cutters)
        sv.cut(body, room_cuts)

        # Party walls standing proud of the facade, with a chimney on each.
        for side in (-1, 1):
            made.append(sv.box(f'geo_party_r{house["reel"]}_{side}',
                               (0.34, HOUSE_DEPTH + WALL_T, ridge + 0.25),
                               at(cx + side * width / 2, TERRACE_Y + HOUSE_DEPTH / 2,
                                  (ridge + 0.25) / 2), materials['party']))
        made.append(sv.box(f'geo_chimney_r{house["reel"]}', (0.7, 0.9, 2.1),
                           at(cx + width / 2, TERRACE_Y + 2.2, ridge + 1.0),
                           materials['party']))

    # Unlit neighbours continuing the terrace both ways along the cross street.
    edge = max(h['center_m'][0] + h['width_m'] / 2 for h in houses)
    for side in (-1, 1):
        x = side * edge
        for i in range(7):
            width = 3.1 + ((i * 7 + (0 if side < 0 else 3)) % 5) * 0.22
            x += side * width
            role, tint, offset = HOUSE_LOOKS[(i + (0 if side < 0 else 2)) % 5]
            eave = 8.4 + ((i * 3) % 5) * 0.16
            mat = sv.textured(f'mat_fill_{"l" if side < 0 else "r"}{i}', role, library,
                              tint=tuple(c * 0.55 for c in tint))
            made.append(gabled(f'geo_fill_{"l" if side < 0 else "r"}{i}',
                               x - side * width / 2, TERRACE_Y, width, HOUSE_DEPTH,
                               eave, eave + 2.7 + ((i * 2) % 4) * 0.2, mat,
                               lean_deg=((i % 3) - 1) * 0.4))
            # One dim window in roughly half of them, so the row is not uniformly dead.
            if i % 2 == 0:
                made.append(sv.box(
                    f'geo_fillwin_{"l" if side < 0 else "r"}{i}', (1.1, 0.2, 1.3),
                    at(x - side * width / 2, TERRACE_Y - 0.08, 4.3),
                    materials['dim' if i % 4 == 0 else 'dark']))
    return made, rooms


# ------------------------------------------------------------- backdrop and landmark
def build_backdrop(materials, library):
    """A second layer of rooftops, then one landmark silhouette, both far back in fog."""
    made = []
    mat = sv.textured('mat_backdrop', 'plaster', library, tint=(0.30, 0.32, 0.36))
    x = -74.0
    row = 0
    while x < 74.0:
        width = 5.0 + ((row * 13) % 7) * 0.9
        y = BACKDROP_Y[0] + ((row * 5) % 4) * 3.5
        eave = 9.0 + ((row * 11) % 6) * 0.7
        made.append(gabled(f'geo_backdrop_{row}', x + width / 2, y, width, 9.0,
                           eave, eave + 3.1, mat))
        made.append(sv.box(f'geo_backchim_{row}', (0.7, 0.8, 1.9),
                           at(x + width * 0.78, y + 2.0, eave + 3.1 + 0.9), mat))
        x += width + 0.6 + ((row * 7) % 3) * 0.5
        row += 1
    # The landmark: a church tower, tall enough to sit above the whole roofline.
    tower = sv.textured('mat_landmark', 'plaster', library, tint=(0.26, 0.28, 0.33))
    made.append(sv.box('geo_landmark_shaft', (6.4, 6.4, 26.0),
                       at(-26.0, LANDMARK_Y, 13.0), tower))
    made.append(sv.box('geo_landmark_belfry', (7.6, 7.6, 4.2),
                       at(-26.0, LANDMARK_Y, 27.6), tower))
    spire = gabled('geo_landmark_spire', -26.0, LANDMARK_Y - 3.8, 7.6, 7.6,
                   0.0, 11.0, tower)
    spire.location = Vector((-26.0, LANDMARK_Y - 3.8, 29.7))
    made += [spire]
    print(f'BACKDROP {row} rooftops across y {BACKDROP_Y[0]} to '
          f'{BACKDROP_Y[0] + 10.5}, landmark at y {LANDMARK_Y} '
          f'height {29.7 + 11.0:.1f} m', flush=True)
    return made


def build_street_lamps(materials):
    """Lamps down both sidewalks, which is what gives the fog something to measure."""
    made, lights = [], []
    near_y = ALLEY_MOUTH_Y + SIDEWALK_W - 0.6
    far_y = TERRACE_Y - SIDEWALK_W + 0.6
    index = 0
    for y in (near_y, far_y):
        x = -LAMP_REACH
        while x <= LAMP_REACH:
            # Skip the alley mouth, where there is no sidewalk to stand on.
            if y == near_y and abs(x) < ALLEY_HALF + CURB_RADIUS + 0.8:
                x += LAMP_SPACING
                continue
            made.append(sv.box(f'geo_lamp{index}_post', (0.15, 0.15, 3.9),
                               at(x, y, 1.95), materials['metal']))
            made.append(sv.box(f'geo_lamp{index}_lantern', (0.36, 0.36, 0.5),
                               at(x, y, 4.1), materials['metal']))
            glass = sv.emissive(f'mat_lamp{index}_glass', (1.0, 0.70, 0.38), 4.5)
            made.append(sv.box(f'geo_lamp{index}_glass', (0.26, 0.26, 0.36),
                               at(x, y, 4.1), glass))
            data = bpy.data.lights.new(f'streetlamp{index}', type='POINT')
            data.energy = 450.0
            data.color = (1.0, 0.68, 0.36)
            data.shadow_soft_size = 0.2
            lamp = bpy.data.objects.new(f'streetlamp{index}', data)
            # Below the housing: a point light inside a solid lantern emits nothing.
            lamp.location = Vector((x, y, 3.72))
            bpy.context.scene.collection.objects.link(lamp)
            lights.append(lamp)
            index += 1
            x += LAMP_SPACING
    print(f'LAMPS {index} along the cross street, spacing {LAMP_SPACING} m, '
          f'reach +-{LAMP_REACH} m', flush=True)
    return made, lights


def reelcheck(layout, materials_unused=None):
    """Can the alley walls hide any opening, from either camera?

    Arithmetic, not eyeballing. For each camera and each cell, the sight line is tested
    against the alley mouth: if it leaves the alley wider than the mouth allows at the
    mouth plane, a wall is in the way.
    """
    blocked = []
    for mode in ('16x9', '9x16'):
        spec = layout[mode]
        eye = spec['camera']['position_m']
        eye_y = -eye[2]
        run = ALLEY_MOUTH_Y - eye_y
        worst = 0.0
        for cell_id, cell in sorted(spec['cells'].items()):
            wx, _, wz = cell['world_center_m']
            target_y = -wz
            for corner in (-cell['size_m'][0] / 2, cell['size_m'][0] / 2):
                x = wx + corner
                at_mouth = x * run / (target_y - eye_y)
                worst = max(worst, abs(at_mouth))
                if abs(at_mouth) > ALLEY_HALF:
                    blocked.append((mode, cell_id, round(at_mouth, 3)))
        print(f'REELCHECK {mode}: widest sight line at the mouth {worst:.3f} m '
              f'against the {ALLEY_HALF} m half width -> '
              f'{"CLEAR" if worst <= ALLEY_HALF else "BLOCKED"}', flush=True)
    print(f'REELCHECK {len(blocked)} openings blocked by the alley', flush=True)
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
        'alley': sv.textured('mat_alley', 'brick', library, tint=(0.30, 0.29, 0.30),
                             normal_strength=1.2),
        'quoin': sv.textured('mat_quoin', 'cobblestone', library, tint=(0.46, 0.46, 0.48),
                             normal_strength=0.7),
        'body': sv.textured('mat_body', 'plaster', library, tint=(0.44, 0.46, 0.46)),
        'party': sv.textured('mat_party', 'brick', library, tint=(0.40, 0.36, 0.34)),
        'room': sv.textured('mat_room', 'plaster', library, tint=(0.78, 0.66, 0.52)),
        'cobble': sv.textured('mat_cobble', 'cobblestone', library,
                              tint=(0.58, 0.60, 0.63), normal_strength=1.6),
        'stone': sv.textured('mat_stone', 'cobblestone', library, tint=(0.48, 0.50, 0.52),
                             normal_strength=0.8),
        'metal': sv.textured('mat_metal', 'rusted_metal', library, tint=(0.34, 0.34, 0.36)),
        'timber': sv.textured('mat_timber', 'clapboard', library, tint=(0.24, 0.22, 0.20)),
        'dark': sv.grey('mat_dark', 0.012),
        'dim': sv.emissive('mat_dim', (1.0, 0.76, 0.5), 0.35),
    }

    # Ground first, continuous under everything including behind the portrait camera, so
    # no cam_stop can ever see the edge of the set.
    plane('geo_ground', -150.0, 150.0, ALLEY_BACK_Y - 6.0, LANDMARK_Y + 40.0, -0.01,
          materials['cobble'])

    build_alley(materials)
    build_cross_street(materials)
    build_terrace(spec, materials, library)
    build_backdrop(materials, library)
    build_street_lamps(materials)

    moon = bpy.data.lights.new('moon', type='SUN')
    moon.energy = 0.5
    moon.color = (0.60, 0.72, 1.0)
    moon.angle = math.radians(2.0)
    sun = bpy.data.objects.new('moon', moon)
    # Back right and high, as the brief asks, so facades keep a cool rim and the warm
    # light can only come from the lamps.
    sun.rotation_euler = (math.radians(58), 0.0, math.radians(-125))
    scene.collection.objects.link(sun)
    sv.build_night_world(scene)
    sv.recalculate_normals()

    for mode in ('16x9', '9x16'):
        sv.make_camera(layout[mode]['camera'], f'cam_stop_{mode}', layout[mode]['canvas'])

    # Top-down orthographic camera so the street plan can be checked directly.
    ortho_data = bpy.data.cameras.new('cam_plan')
    ortho_data.type = 'ORTHO'
    ortho_data.ortho_scale = 180.0
    ortho = bpy.data.objects.new('cam_plan', ortho_data)
    ortho.location = Vector((0.0, 36.0, 120.0))
    ortho.rotation_euler = (0.0, 0.0, 0.0)
    scene.collection.objects.link(ortho)

    blocked = reelcheck(layout)

    triangles = 0
    for obj in scene.objects:
        if obj.type == 'MESH':
            obj.data.calc_loop_triangles()
            triangles += len(obj.data.loop_triangles)

    blend = outdir / 'street_v2.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(blend))

    for house in spec['houses']:
        hx, _, hz = house['center_m']
        eye = spec['camera']['position_m']
        print(f'HOUSE reel {house["reel"]} x {hx:+6.2f} facade z {hz:6.1f} '
              f'width {house["width_m"]:.2f} '
              f'distance from camera {math.dist((hx, hz), (eye[0], eye[2])):6.2f} m',
              flush=True)
    print(f'JUNCTION alley half {ALLEY_HALF} m mouth y {ALLEY_MOUTH_Y} back y '
          f'{ALLEY_BACK_Y}, cross street {SIDEWALK_W} + {CARRIAGEWAY_W} + '
          f'{SIDEWALK_W} m from y {ALLEY_MOUTH_Y} to {TERRACE_Y}, curb radius '
          f'{CURB_RADIUS} m', flush=True)
    print(f'SCENE triangles {triangles} '
          f'meshes {sum(1 for o in scene.objects if o.type == "MESH")} '
          f'lights {sum(1 for o in scene.objects if o.type == "LIGHT")}', flush=True)
    print(f'PENDING row r0 is cut in the facade, not a dormer box: roofs are step 2',
          flush=True)
    print(f'BLEND {blend}', flush=True)
    if blocked:
        raise SystemExit(f'{len(blocked)} openings blocked by the alley')


if __name__ == '__main__':
    main()
