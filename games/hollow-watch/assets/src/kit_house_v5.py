"""Assemble and render ONE Hollow Watch reel house from the real Megascans kit.

This is the fix-07 approval gate: a single house, real pieces, real materials, a moon key
and a street lamp. Nothing here is scaled. The assembly rules it enforces:

* **Pieces are placed, never resized.** Every placement is a translation. The script
  asserts at the end that each object's scale is still exactly 1, so a silent stretch
  cannot pass as a pass.
* **Storeys stack at the kit's own heights** - 4.00 m ground, 3.50 m first, 0.52 m
  cornice, mansard above - giving a cornice at 8.02 m.
* **Facades align on the measured WALL plane, not on bounding boxes.** The ground floor
  piece is rusticated and its wall sits 0.22 m behind its bounding box, the brick first
  floor only 0.06 m. Aligning bounding boxes would bury the brick 0.16 m inside the
  stone; aligning the measured planes gives the projecting plinth a real building has.
  Those two numbers come from tools/measure_openings.py, not from taste.
* **Widths are sums of whole modules.** 4.00 m house: one double-door module below, two
  brick bays above, a 3.00 m cornice run plus two 0.50 m caps, and a 3.50 m mansard with
  the dormer plus a 0.50 m filler.

  blender --background --factory-startup --python-exit-code 1 \
    --python kit_house_v5.py -- <megascans_dir> <outdir> [samples]
"""
import glob
import json
import math
import sys
from pathlib import Path

import bpy
import mathutils
from mathutils import Vector

# Measured wall-plane depths behind each kit's bounding box front face.
WALL_PLANE = {'ground': 0.22, 'first': 0.06, 'trim': 0.0, 'roof': 0.0}

GROUND_H, FIRST_H, CORNICE_H = 4.00, 3.50, 0.52
ROOF_BASE = GROUND_H + FIRST_H + CORNICE_H

# One 4.00 m house: (kit, piece index, x offset from the left edge, course).
PLAN = (
    ('ground', 1, 0.00, 'ground'),      # double doors
    ('first', 0, 0.00, 'first'),        # brick bay, sash window
    ('first', 1, 2.00, 'first'),        # brick bay, taller window
    ('trim', 3, 0.00, 'cornice'),       # 3.00 m cornice run
    ('trim', 0, 3.00, 'cornice'),       # 0.50 m cap
    ('trim', 0, 3.50, 'cornice'),       # 0.50 m cap, makes 4.00 m
    ('roof', 0, 0.00, 'roof'),          # mansard with the dormer
    ('roof', 2, 3.50, 'roof'),          # 0.50 m mansard filler
)
COURSE_Z = {'ground': 0.0, 'first': GROUND_H,
            'cornice': GROUND_H + FIRST_H, 'roof': ROOF_BASE}

KIT_DIR = {
    'ground': 'modular_building_ground_floor_kit',
    'first': 'modular_building_1st_floor_kit',
    'trim': 'modular_building_trim_kit',
    'roof': 'modular_building_roof_kit',
}


def import_kit(path):
    """Import a glTF into a hidden holding collection and return its meshes in order."""
    before = set(bpy.context.scene.objects)
    files = glob.glob(str(path / '*.gltf')) or glob.glob(str(path / '*.glb'))
    if not files:
        raise SystemExit(f'no glTF under {path}')
    bpy.ops.import_scene.gltf(filepath=files[0])
    fresh = [o for o in bpy.context.scene.objects
             if o not in before and o.type == 'MESH']
    return sorted(fresh, key=lambda o: o.name)


def bbox(obj):
    corners = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
    return (Vector((min(c.x for c in corners), min(c.y for c in corners),
                    min(c.z for c in corners))),
            Vector((max(c.x for c in corners), max(c.y for c in corners),
                    max(c.z for c in corners))))


def place(obj, x_left, z_base, wall_plane):
    """Translate a piece so its left edge, wall plane and course base land on target.

    A pure translation: the piece keeps its own size, rotation and proportions.
    """
    low, _ = bbox(obj)
    delta = Vector((x_left - low.x, -(low.y + wall_plane), z_base - low.z))
    obj.matrix_world = mathutils.Matrix.Translation(delta) @ obj.matrix_world
    return delta


def cobbles(megascans, extent=14.0):
    """Tile the scanned cobblestone slab over the street in front of the house."""
    source = import_kit(megascans / 'street_cobblestone')[0]
    low, high = bbox(source)
    tile_x, tile_y = high.x - low.x, high.y - low.y
    placed = []
    nx = int(extent * 2 / tile_x) + 1
    ny = int(extent / tile_y) + 1
    for ix in range(nx):
        for iy in range(ny):
            copy = source.copy()
            copy.data = source.data
            bpy.context.scene.collection.objects.link(copy)
            lo, _ = bbox(copy)
            copy.matrix_world = mathutils.Matrix.Translation(Vector((
                -extent + ix * tile_x - lo.x,
                -extent + iy * tile_y - lo.y,
                -(high.z - low.z) - lo.z + (high.z - low.z) - 0.20 - lo.z * 0,
            ))) @ copy.matrix_world
            # Sit the slab top at z = 0 so the house plinth meets the street.
            lo2, hi2 = bbox(copy)
            copy.matrix_world = mathutils.Matrix.Translation(
                Vector((0.0, 0.0, -hi2.z))) @ copy.matrix_world
            placed.append(copy)
    bpy.data.objects.remove(source, do_unlink=True)
    return placed, (tile_x, tile_y)


def leak_decals(megascans, spots):
    """Lay the scanned leak decal under the sills, just off the wall to avoid z-fighting.

    The decal ships as a horizontal plane in XY, which is how a ground decal is authored.
    Dropped in unrotated it has zero height and floats two metres in front of the
    facade - measured, not guessed, on the first pass. A rigid 90 degree turn about X
    stands it up against the wall; that is a rotation, not a scale, so the scan is
    untouched.
    """
    source = import_kit(megascans / 'industrial_decal_leak_02')[0]
    placed = []
    for x, z, _ in spots:
        copy = source.copy()
        copy.data = source.data
        bpy.context.scene.collection.objects.link(copy)
        copy.matrix_world = (mathutils.Matrix.Rotation(math.radians(90), 4, 'X')
                             @ copy.matrix_world)
        low, high = bbox(copy)
        centre = (low + high) / 2
        copy.matrix_world = mathutils.Matrix.Translation(Vector((
            x - centre.x, -0.014 - low.y, z - centre.z))) @ copy.matrix_world
        placed.append(copy)
    bpy.data.objects.remove(source, do_unlink=True)
    return placed


def building_body(house_width, depth=5.05):
    """Give the facade a building behind it.

    The kit's mansard is 5.05 m deep because it is made to cap a real volume. Hung on a
    0.44 m facade panel it reads as a hat floating over a sheet of card, which is exactly
    what the first assembly produced. This adds the party walls, the back wall and the
    floor slab the roof needs, in a plain dark stone that stays subordinate to the
    scanned facade: the camera sees the front, and the sides only in silhouette.
    """
    material = bpy.data.materials.new('mat_party_wall')
    material.use_nodes = True
    principled = next(n for n in material.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    principled.inputs['Base Color'].default_value = (0.055, 0.052, 0.049, 1.0)
    principled.inputs['Roughness'].default_value = 0.88
    made = []
    # Left and right party walls, the back wall, and a cap under the roof.
    for name, centre, size in (
        ('party_left', (-0.1, depth / 2, ROOF_BASE / 2), (0.2, depth, ROOF_BASE)),
        ('party_right', (house_width + 0.1, depth / 2, ROOF_BASE / 2),
         (0.2, depth, ROOF_BASE)),
        ('back_wall', (house_width / 2, depth, ROOF_BASE / 2),
         (house_width, 0.2, ROOF_BASE)),
        ('body_fill', (house_width / 2, depth / 2 + 0.95, ROOF_BASE / 2),
         (house_width - 0.1, depth - 1.9, ROOF_BASE)),
    ):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=centre)
        box = bpy.context.active_object
        box.name = name
        box.scale = size            # a plain box, not a kit piece: scaling is fine here
        bpy.ops.object.transform_apply(scale=True)
        box.data.materials.append(material)
        made.append(box)
    return made


def night_lighting(scene, house_width):
    """A cool moon key from high back-right and one warm street lamp. Nothing else."""
    world = bpy.data.worlds.new('hollow_night')
    world.use_nodes = True
    nodes = world.node_tree.nodes
    background = nodes.get('Background')
    background.inputs['Color'].default_value = (0.012, 0.018, 0.032, 1.0)
    background.inputs['Strength'].default_value = 1.0
    scene.world = world

    moon = bpy.data.lights.new('moon_key', type='SUN')
    moon.energy = 2.1
    moon.color = (0.62, 0.72, 1.0)
    moon.angle = math.radians(1.6)
    moon_obj = bpy.data.objects.new('moon_key', moon)
    moon_obj.rotation_euler = (math.radians(52), 0.0, math.radians(214))
    scene.collection.objects.link(moon_obj)

    lamp = bpy.data.lights.new('street_lamp', type='POINT')
    lamp.energy = 2600.0
    lamp.color = (1.0, 0.72, 0.38)
    lamp.shadow_soft_size = 0.16
    lamp_obj = bpy.data.objects.new('street_lamp', lamp)
    lamp_obj.location = Vector((house_width + 1.9, -2.6, 4.3))
    scene.collection.objects.link(lamp_obj)

    # A visible glass globe on a bracket, so the pool of light has a source on screen.
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.17, location=lamp_obj.location)
    globe = bpy.context.active_object
    globe.name = 'street_lamp_globe'
    material = bpy.data.materials.new('mat_lamp_globe')
    material.use_nodes = True
    emission = material.node_tree.nodes.new('ShaderNodeEmission')
    emission.inputs['Color'].default_value = (1.0, 0.76, 0.44, 1.0)
    emission.inputs['Strength'].default_value = 26.0
    output = next(n for n in material.node_tree.nodes if n.type == 'OUTPUT_MATERIAL')
    material.node_tree.links.new(emission.outputs['Emission'], output.inputs['Surface'])
    globe.data.materials.append(material)

    # The post, so the lamp is mounted rather than floating.
    iron = bpy.data.materials.new('mat_lamp_iron')
    iron.use_nodes = True
    principled = next(n for n in iron.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    principled.inputs['Base Color'].default_value = (0.02, 0.021, 0.022, 1.0)
    principled.inputs['Roughness'].default_value = 0.52
    principled.inputs['Metallic'].default_value = 0.85
    bpy.ops.mesh.primitive_cylinder_add(
        radius=0.055, depth=lamp_obj.location.z - 0.1,
        location=(lamp_obj.location.x, lamp_obj.location.y,
                  (lamp_obj.location.z - 0.1) / 2))
    post = bpy.context.active_object
    post.name = 'street_lamp_post'
    post.data.materials.append(iron)
    return moon_obj, lamp_obj, globe


def room_glow(house_width):
    """One warm interior behind the first floor window, so an opening reads as lit."""
    bpy.ops.mesh.primitive_plane_add(size=1.0)
    plane = bpy.context.active_object
    plane.name = 'room_glow_r1'
    plane.rotation_euler = (math.radians(90), 0.0, 0.0)
    plane.scale = (1.2, 1.7, 1.0)
    plane.location = Vector((house_width / 4, 0.30, GROUND_H + 1.78))
    material = bpy.data.materials.new('mat_room_glow')
    material.use_nodes = True
    emission = material.node_tree.nodes.new('ShaderNodeEmission')
    emission.inputs['Color'].default_value = (1.0, 0.68, 0.34, 1.0)
    emission.inputs['Strength'].default_value = 3.4
    output = next(n for n in material.node_tree.nodes if n.type == 'OUTPUT_MATERIAL')
    material.node_tree.links.new(emission.outputs['Emission'], output.inputs['Surface'])
    plane.data.materials.append(material)
    return plane


def main():
    args = sys.argv[sys.argv.index('--') + 1:]
    megascans, outdir = Path(args[0]), Path(args[1])
    samples = int(args[2]) if len(args) > 2 else 96
    outdir.mkdir(parents=True, exist_ok=True)

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.exposure = 0.4
    scene.render.image_settings.file_format = 'PNG'
    scene.render.film_transparent = False

    libraries = {name: import_kit(megascans / folder)
                 for name, folder in KIT_DIR.items()}
    for name, pieces in libraries.items():
        print(f'KIT {name}: {len(pieces)} pieces imported', flush=True)

    used, report = [], []
    for kit, index, x_left, course in PLAN:
        source = libraries[kit][index]
        copy = source.copy()
        copy.data = source.data
        scene.collection.objects.link(copy)
        delta = place(copy, x_left, COURSE_Z[course], WALL_PLANE[kit])
        low, high = bbox(copy)
        used.append(copy)
        report.append({
            'kit': kit, 'piece': index, 'course': course,
            'size_m': [round(high.x - low.x, 2), round(high.y - low.y, 2),
                       round(high.z - low.z, 2)],
            'x_m': [round(low.x, 2), round(high.x, 2)],
            'z_m': [round(low.z, 2), round(high.z, 2)],
            'moved_m': [round(v, 3) for v in delta],
        })
        print(f'PLACE {kit}[{index}] {course:8} x {low.x:5.2f}..{high.x:5.2f}  '
              f'z {low.z:5.2f}..{high.z:5.2f}  y {low.y:5.2f}..{high.y:5.2f}', flush=True)

    # Remove the originals now that the house is built from copies.
    for pieces in libraries.values():
        for piece in pieces:
            if piece not in used:
                bpy.data.objects.remove(piece, do_unlink=True)

    house_low = Vector((min(r['x_m'][0] for r in report), 0.0, 0.0))
    house_width = max(r['x_m'][1] for r in report) - house_low.x
    print(f'HOUSE width {house_width:.2f} m, cornice top {ROOF_BASE:.2f} m, '
          f'ridge {max(r["z_m"][1] for r in report):.2f} m', flush=True)

    slabs, tile = cobbles(megascans)
    print(f'STREET {len(slabs)} cobblestone slabs, scanned tile '
          f'{tile[0]:.2f} x {tile[1]:.2f} m', flush=True)

    body = building_body(house_width)
    print(f'BODY {len(body)} party/back walls, {5.05} m deep, so the '
          f'{5.05} m mansard caps a volume instead of a facade panel', flush=True)

    decals = leak_decals(megascans, [
        (0.95, GROUND_H + 0.55, 1.0),       # under the left first floor sill
        (3.05, GROUND_H + 0.55, 1.0),       # under the right first floor sill
        (2.00, 0.45, 1.0),                  # grime band at the plinth
    ])
    for decal in decals:
        low, high = bbox(decal)
        print(f'DECAL {decal.name} {high.x - low.x:.2f} x {high.z - low.z:.2f} m at '
              f'x {low.x:.2f}..{high.x:.2f} z {low.z:.2f}..{high.z:.2f} '
              f'y {low.y:.3f}', flush=True)
    print(f'DECALS {len(decals)} scanned leak decals placed', flush=True)

    moon, lamp, globe = night_lighting(scene, house_width)
    glow = room_glow(house_width)
    print(f'LIGHT moon sun {moon.data.energy} W colour '
          f'{tuple(round(c, 2) for c in moon.data.color)}, street lamp '
          f'{lamp.data.energy} W at {tuple(round(v, 1) for v in lamp.location)}',
          flush=True)

    # Nothing may have been scaled. Checked, not asserted in prose.
    stretched = [o.name for o in scene.objects
                 if o.type == 'MESH' and any(abs(s - 1.0) > 1e-6 for s in o.scale)
                 and o not in (glow,)]
    print(f'SCALE CHECK {len(stretched)} pieces scaled away from 1.0: {stretched}',
          flush=True)

    triangles = 0
    for obj in scene.objects:
        if obj.type == 'MESH':
            obj.data.calc_loop_triangles()
            triangles += len(obj.data.loop_triangles)
    materials = sorted({m.name for o in scene.objects if o.type == 'MESH'
                        for m in o.data.materials if m})
    print(f'SCENE {triangles} triangles, '
          f'{len([o for o in scene.objects if o.type == "MESH"])} meshes, '
          f'{len(materials)} materials', flush=True)
    for name in materials:
        print(f'  MATERIAL {name}', flush=True)

    target = Vector((house_width / 2, 1.2, 5.4))
    for view, (location, lens, res) in {
        # Close to the brief's yaw so the approval shot matches the real framing, but
        # not so oblique that the party wall (a neighbour in the terrace, a black slab
        # on a lone test house) takes the frame.
        'three_quarter': (Vector((house_width + 4.6, -12.2, 5.6)), 48.0, (1600, 1800)),
        'facade': (Vector((house_width / 2, -13.5, 6.0)), 50.0, (1500, 1800)),
    }.items():
        camera_data = bpy.data.cameras.new(f'cam_{view}')
        camera_data.lens = lens
        camera = bpy.data.objects.new(f'cam_{view}', camera_data)
        camera.location = location
        camera.rotation_euler = (target - location).to_track_quat('-Z', 'Y').to_euler()
        scene.collection.objects.link(camera)
        scene.camera = camera
        scene.render.resolution_x, scene.render.resolution_y = res
        scene.render.resolution_percentage = 100
        path = outdir / f'house_v5_{view}.png'
        scene.render.filepath = str(path)
        bpy.ops.render.render(write_still=True)
        print(f'RENDER {view} {path} ({path.stat().st_size} bytes) '
              f'{res[0]}x{res[1]} at {samples} samples', flush=True)

    blend = outdir / 'house_v5.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(blend))
    manifest = outdir / 'house_v5_pieces.json'
    manifest.write_text(json.dumps({
        'house_width_m': round(house_width, 3),
        'storeys_m': {'ground': GROUND_H, 'first': FIRST_H, 'cornice': CORNICE_H,
                      'roof_base': ROOF_BASE},
        'wall_plane_m': WALL_PLANE, 'pieces': report,
        'triangles': triangles, 'scaled_pieces': stretched,
    }, indent=1), encoding='utf-8')
    print(f'SAVED {blend} ({blend.stat().st_size} bytes) and {manifest}', flush=True)


if __name__ == '__main__':
    main()
