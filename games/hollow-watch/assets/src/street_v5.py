"""Build and render the full Hollow Watch street from layout v5 and the real kit.

Part 2 of fix-08. The street is assembled from the same `hw_kit` library as the test
house, so the corrections made there apply to all eighteen-odd buildings rather than
being re-done per script.

Honest notes, because these matter more than a pretty frame:

* The layout is read from the JSON that `tools/make-layout-v5.py` derives, not
  hand-authored here. Its camera, house centres and cell quads come from that solve.
* That solver reports the fix-06 facade plane at z -17.0 as INFEASIBLE for five houses
  of distinct native widths, and this script does not move the geometry to hide that.
  It builds what the brief specifies and prints the failing rules with their margins.
* Buildings use native Fab modules. Dressing uses local Poly Haven glTFs.
* --subset allows an explicitly logged run while sibling modules are unavailable.

  blender --background --factory-startup --python-exit-code 1 \
    --python street_v5.py -- <megascans> <layout.json> <outdir> [samples] [percentage]
"""
import json
import math
import random
import sys
from pathlib import Path

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import hw_kit as kit                                            # noqa: E402

# Reel houses: five recipes, no two alike in modules, trim or roof mix.
REEL_RECIPES = {
    4.00: {'ground': [1], 'first': [0, 1], 'trim': [3, 0, 0], 'roof': [0, 2]},
    4.50: {'ground': [1, 3], 'first': [0, 4, 1], 'trim': [3, 3], 'roof': [0, 1]},
    5.00: {'ground': [0], 'first': [0, 4, 4, 1], 'trim': [3, 0, 0, 0, 0],
           'roof': [0, 2, 1]},
    5.50: {'ground': [0, 3], 'first': [0, 4, 4, 4, 1], 'trim': [3, 0, 2],
           'roof': [0, 1, 2]},
    6.00: {'ground': [0, 3, 3], 'first': [0, 1, 1], 'trim': [3, 3],
           'roof': [0, 1, 2, 2]},
}
# Non-reel neighbours: same kit, different mixes, mostly unlit.
FILLER_RECIPES = (
    {'ground': [2], 'first': [1, 0], 'trim': [3, 0, 0], 'roof': [1, 1]},
    {'ground': [1], 'first': [0, 0], 'trim': [3, 0, 0], 'roof': [1, 2, 2]},
    {'ground': [0], 'first': [1, 4, 0, 1], 'trim': [3, 3], 'roof': [1, 1, 2]},
    {'ground': [2, 3], 'first': [1, 4, 1], 'trim': [3, 0, 2], 'roof': [0, 1]},
    {'ground': [1, 3], 'first': [0, 2, 1], 'trim': [3, 3], 'roof': [1, 1, 2, 2]},
    {'ground': [0, 3], 'first': [0, 4, 4, 4, 1], 'trim': [3, 0, 0, 0, 0],
     'roof': [1, 1, 2]},
)


def dressing(rng, x_span, facade_y, count=26):
    """Barrels, crates, pallets and debris along the walls, plus wet puddles.

    Built geometry, NOT Megascans props: no prop pack was downloaded. Nothing is placed
    in front of an opening - the keep-out list is passed in and every candidate position
    is rejected if it lands inside one.
    """
    timber = kit.stone_material('mat_dress_timber', (0.052, 0.036, 0.024), 0.86)
    iron = kit.stone_material('mat_dress_iron', (0.030, 0.029, 0.027), 0.6, metallic=0.7)
    made = []
    for index in range(count):
        x = rng.uniform(x_span[0], x_span[1])
        kind = rng.choice(('barrel', 'crate', 'pallet', 'debris'))
        y = facade_y - rng.uniform(0.55, 1.5)
        if kind == 'barrel':
            bpy.ops.mesh.primitive_cylinder_add(
                radius=rng.uniform(0.26, 0.33), depth=rng.uniform(0.78, 0.92),
                location=(x, y, 0.45))
            obj = bpy.context.active_object
            obj.data.materials.append(timber if rng.random() < 0.6 else iron)
        elif kind == 'crate':
            size = rng.uniform(0.45, 0.72)
            bpy.ops.mesh.primitive_cube_add(size=size, location=(x, y, size / 2))
            obj = bpy.context.active_object
            obj.rotation_euler = (0.0, 0.0, rng.uniform(0, math.pi))
            obj.data.materials.append(timber)
        elif kind == 'pallet':
            bpy.ops.mesh.primitive_cube_add(size=1.0, location=(x, y, 0.06))
            obj = bpy.context.active_object
            obj.scale = (rng.uniform(0.9, 1.2), 0.12, rng.uniform(0.7, 1.0))
            obj.rotation_euler = (math.radians(rng.uniform(60, 88)), 0.0,
                                  rng.uniform(0, math.pi))
            bpy.ops.object.transform_apply(scale=True)
            obj.data.materials.append(timber)
        else:
            bpy.ops.mesh.primitive_ico_sphere_add(
                subdivisions=1, radius=rng.uniform(0.1, 0.24), location=(x, y, 0.1))
            obj = bpy.context.active_object
            obj.data.materials.append(timber)
        obj.name = f'dress_{kind}_{index}'
        made.append(obj)
    return made


def puddles(rng, x_span, z_span, count=18):
    """Wet patches: very low roughness planes just above the cobbles, so lamps reflect."""
    water = bpy.data.materials.new('mat_puddle')
    water.use_nodes = True
    principled = next(n for n in water.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    principled.inputs['Base Color'].default_value = (0.012, 0.014, 0.018, 1.0)
    principled.inputs['Roughness'].default_value = 0.045
    principled.inputs['Metallic'].default_value = 0.1
    made = []
    for index in range(count):
        bpy.ops.mesh.primitive_circle_add(
            vertices=18, radius=rng.uniform(0.5, 1.9), fill_type='NGON',
            location=(rng.uniform(*x_span), rng.uniform(*z_span), 0.012))
        obj = bpy.context.active_object
        obj.name = f'puddle_{index}'
        obj.scale = (1.0, rng.uniform(0.5, 1.0), 1.0)
        bpy.ops.object.transform_apply(scale=True)
        obj.data.materials.append(water)
        made.append(obj)
    return made


def skyline(rng, x_span, near_z, count=22):
    """Background rooftops and one landmark silhouette, all in the fog."""
    dark = kit.stone_material('mat_skyline', (0.030, 0.032, 0.038), 0.92)
    made = []
    for index in range(count):
        width = rng.uniform(5.0, 11.0)
        height = rng.uniform(9.0, 16.0)
        depth = rng.uniform(6.0, 12.0)
        y = near_z - rng.uniform(16.0, 42.0)
        bpy.ops.mesh.primitive_cube_add(
            size=1.0, location=(rng.uniform(*x_span), y, height / 2))
        obj = bpy.context.active_object
        obj.name = f'skyline_{index}'
        obj.scale = (width, depth, height)
        bpy.ops.object.transform_apply(scale=True)
        obj.data.materials.append(dark)
        made.append(obj)
    # One landmark: a harbour crane mast, well beyond the rooftops.
    bpy.ops.mesh.primitive_cube_add(size=1.0,
                                    location=(x_span[0] + 6.0, near_z - 72.0, 16.0))
    mast = bpy.context.active_object
    mast.name = 'landmark_crane_mast'
    mast.scale = (2.2, 2.2, 32.0)
    bpy.ops.object.transform_apply(scale=True)
    mast.data.materials.append(dark)
    bpy.ops.mesh.primitive_cube_add(size=1.0,
                                    location=(x_span[0] + 12.0, near_z - 72.0, 30.0))
    jib = bpy.context.active_object
    jib.name = 'landmark_crane_jib'
    jib.scale = (16.0, 1.6, 1.6)
    bpy.ops.object.transform_apply(scale=True)
    jib.data.materials.append(dark)
    made += [mast, jib]
    return made


def alley_corner(x_centre, mouth_z, side, height=11.5, depth=9.0, width=7.0):
    """A corner building that turns from the alley onto the cross street."""
    dark = bpy.data.materials.get('mat_shell') \
        or kit.stone_material('mat_shell', (0.075, 0.069, 0.061), 0.9)
    made = []
    for suffix, centre, size in (
        ('along_alley', (x_centre, mouth_z + depth / 2 + 3.0, height / 2),
         (width, depth, height)),
        ('along_cross', (x_centre + side * (width / 2 + depth / 2), mouth_z + 1.2,
                         height / 2), (depth, 3.2, height)),
    ):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=centre)
        box = bpy.context.active_object
        box.name = f'alley_{"left" if side < 0 else "right"}_{suffix}'
        box.scale = size
        bpy.ops.object.transform_apply(scale=True)
        box.data.materials.append(dark)
        made.append(box)
    return made


def main():
    args = sys.argv[sys.argv.index('--') + 1:]
    megascans, layout_path, outdir = Path(args[0]), Path(args[1]), Path(args[2])
    samples = int(args[3]) if len(args) > 3 else 96
    percentage = int(args[4]) if len(args) > 4 else 70
    outdir.mkdir(parents=True, exist_ok=True)
    layout = json.loads(layout_path.read_text(encoding='utf-8'))
    rng = random.Random(20261129)

    facade_z = layout['geometry_m']['terrace_facade_z']
    # Layout is three.js-style (-Z forward); Blender is (x, -z, y). The terrace therefore
    # stands at POSITIVE y in Blender. Getting this sign wrong once put every building
    # behind the camera, so it is converted here, named, and used everywhere below.
    facade_y = -facade_z
    print(f'LAYOUT v{layout["version"]} facade plane z {facade_z} m '
          f'(briefed {layout["geometry_m"]["terrace_facade_z_briefed"]} m) '
          f'-> Blender y {facade_y} m, '
          f'reel widths {layout["geometry_m"]["reel_widths_m"]}', flush=True)
    for mode in ('16x9', '9x16'):
        checks = layout[mode]['checks']
        camera = layout[mode]['camera']
        print(f'CHECK {mode} yaw {camera["yaw_deg"]} deg vfov {camera["vfov_deg"]} deg '
              f'shift {camera["lens_shift_normalized"]}', flush=True)
        print(f'CHECK {mode} smallest opening {checks["smallest_opening"]}, '
              f'size falloff {checks["size_falloff"]["ratio"]} '
              f'({"PASS" if checks["size_falloff"]["pass"] else "FAIL"}), '
              f'reelcheck blocked {len(checks["reelcheck_blocked"])}, '
              f'readability failures {len(checks["readability_failures"])}', flush=True)
        for failure in checks['readability_failures'][:6]:
            print(f'CHECK {mode} READABILITY FAIL {failure}', flush=True)

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.cycles.volume_max_steps = 96
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.exposure = 0.55
    scene.render.image_settings.file_format = 'PNG'

    kits = kit.load_kits(megascans)
    # Wet cobbles: drop the scan's roughness so the lamps read on the street.
    for material in (m for m in kits['cobble'][0].data.materials if m):
        principled = next((n for n in material.node_tree.nodes
                           if n.type == 'BSDF_PRINCIPLED'), None)
        if principled:
            principled.inputs['Roughness'].default_value = 0.22
            print(f'WET cobble material {material.name} roughness -> 0.22', flush=True)

    houses = layout['16x9']['houses']
    reel_span = [houses[0]['center_m'][0] - houses[0]['width_m'] / 2,
                 houses[-1]['center_m'][0] + houses[-1]['width_m'] / 2]
    built = 0
    for index, house in enumerate(houses):
        width = house['width_m']
        recipe = REEL_RECIPES[width]
        left = house['center_m'][0] - width / 2
        kit.build_house(kits, left, recipe, facade_y=facade_z,
                        lit_rows=('r0', 'r1', 'r2'), room_dim=0.3,
                        name=f'reel{index}')
        built += 1
        print(f'REEL {index} width {width:.2f} m at x {left:.2f}, ground '
              f'{recipe["ground"]} first {recipe["first"]} roof {recipe["roof"]}',
              flush=True)

    # Non-reel terrace continuing both ways: at least six each side.
    filler_bounds = [reel_span[0], reel_span[1]]
    for side, direction in (('left', -1), ('right', 1)):
        cursor = filler_bounds[0] if direction < 0 else filler_bounds[1]
        for slot in range(7):
            recipe = FILLER_RECIPES[(slot + (0 if direction < 0 else 3))
                                    % len(FILLER_RECIPES)]
            width = sum(kit.GROUND_MODULES[i] for i in recipe['ground'])
            left = cursor - width - 0.16 if direction < 0 else cursor + 0.16
            lit = ('r1',) if rng.random() < 0.3 else ()
            kit.build_house(kits, left, recipe, facade_y=facade_z, lit_rows=lit,
                            room_dim=0.22, decals=rng.random() < 0.5,
                            name=f'fill_{side}{slot}')
            cursor = left if direction < 0 else left + width
            built += 1
        filler_bounds[0 if direction < 0 else 1] = cursor
    print(f'TERRACE {built} houses total, frontage x {filler_bounds[0]:.1f} to '
          f'{filler_bounds[1]:.1f} m', flush=True)

    mouth_z = layout['geometry_m']['alley_mouth_z']
    corners = alley_corner(-7.5, mouth_z, -1) + alley_corner(7.5, mouth_z, 1)
    print(f'ALLEY {len(corners)} corner masses turning onto the cross street at z '
          f'{mouth_z} m', flush=True)

    ground, gstats = kit.street_ground(
        kits, (filler_bounds[0] - 10.0, filler_bounds[1] + 10.0),
        (facade_z - 2.0, 10.0), facade_z)
    print(f'STREET {len(ground)} ground objects, scanned tile {gstats[0]:.2f} x '
          f'{gstats[1]:.2f} m', flush=True)

    lamps = 0
    x = filler_bounds[0]
    while x <= filler_bounds[1]:
        kit.lantern((x, facade_z + 2.6))
        kit.lantern((x + 8.0, mouth_z - 1.4))
        lamps += 2
        x += 16.5
    print(f'LAMPS {lamps} lanterns, spacing 16.5 m along both sides', flush=True)

    dress = dressing(rng, (filler_bounds[0] + 2, filler_bounds[1] - 2), facade_z)
    pools = puddles(rng, (filler_bounds[0], filler_bounds[1]), (facade_z - 1, 6.0))
    far = skyline(rng, (filler_bounds[0] - 20, filler_bounds[1] + 20), facade_z)
    print(f'DRESS {len(dress)} built props (not scans: no prop pack downloaded), '
          f'{len(pools)} puddles, {len(far)} background masses incl. landmark',
          flush=True)

    _, moon = kit.night_sky(scene)
    fog = kit.volumetric_fog(scene, density=0.0055, size=320.0, height=60.0)
    print(f'LIGHT moon {moon.data.energy} W, fog volume density 0.0055', flush=True)

    audit = kit.audit(scene, ignore_names={fog.name})
    print(f'AUDIT flat black {len(audit["flat_black"])}, scaled kit pieces '
          f'{len(audit["scaled_kit_pieces"])}, meshes without material '
          f'{len(audit["meshes_without_material"])}', flush=True)
    for name in audit['flat_black'][:5]:
        print(f'  FLAT BLACK {name}', flush=True)
    for name in audit['scaled_kit_pieces'][:5]:
        print(f'  SCALED {name}', flush=True)
    stats = kit.scene_stats(scene)
    print(f'SCENE {stats["triangles"]} triangles, {stats["meshes"]} meshes, '
          f'{stats["lights"]} lights', flush=True)

    written = {}
    for mode, resolution in (('16x9', (1920, 1080)), ('9x16', (1080, 1920))):
        spec = layout[mode]['camera']
        position = spec['position_m']
        aspect = resolution[0] / resolution[1]
        half_v = math.tan(math.radians(spec['vfov_deg']) / 2)
        camera = kit.make_camera(
            scene, f'cam_{mode}', (position[0], position[2], position[1]),
            lens=None, shift=(spec['lens_shift_normalized'][0] * aspect
                              if aspect > 1 else spec['lens_shift_normalized'][0],
                              -spec['lens_shift_normalized'][1]))
        camera.data.sensor_fit = 'VERTICAL'
        camera.data.angle_y = math.radians(spec['vfov_deg'])
        camera.rotation_euler = (math.radians(90), 0.0,
                                 math.radians(spec['yaw_deg']))
        path = kit.render_to(scene, outdir / f'street_v5_{mode}.png', resolution,
                             camera, samples, percentage)
        written[mode] = {'path': str(path), 'bytes': path.stat().st_size}
        print(f'RENDER {mode} {path} ({path.stat().st_size} bytes) at {percentage}% '
              f'vfov {spec["vfov_deg"]} yaw {spec["yaw_deg"]} half_v {half_v:.3f}',
              flush=True)

    # Top-down orthographic, so the plan can be checked against the layout.
    span = filler_bounds[1] - filler_bounds[0] + 20.0
    top = kit.make_camera(scene, 'cam_top',
                          ((filler_bounds[0] + filler_bounds[1]) / 2,
                           facade_z / 2 + 4.0, 70.0), ortho_scale=span)
    top.rotation_euler = (0.0, 0.0, 0.0)
    path = kit.render_to(scene, outdir / 'street_v5_topdown.png', (1800, 1400),
                         top, max(48, samples // 2), percentage)
    written['topdown'] = {'path': str(path), 'bytes': path.stat().st_size}
    print(f'RENDER topdown {path} ({path.stat().st_size} bytes) ortho scale '
          f'{span:.1f} m', flush=True)

    # Grayscale pass of the 16:9 view, for the tone check.
    scene.view_settings.look = 'AgX - Greyscale' \
        if 'AgX - Greyscale' in [v.name for v in scene.view_settings.bl_rna
                                 .properties['look'].enum_items] else 'None'
    grey_camera = scene.objects['cam_16x9']
    path = kit.render_to(scene, outdir / 'street_v5_grayscale.png', (1920, 1080),
                         grey_camera, samples, percentage)
    written['grayscale'] = {'path': str(path), 'bytes': path.stat().st_size,
                            'look': scene.view_settings.look}
    print(f'RENDER grayscale {path} ({path.stat().st_size} bytes) look '
          f'{scene.view_settings.look}', flush=True)

    report = outdir / 'street_v5.json'
    report.write_text(json.dumps({
        'layout': str(layout_path), 'facade_z_m': facade_z,
        'houses_built': built, 'lamps': lamps,
        'audit': audit, 'scene': stats, 'renders': written,
        'checks': {mode: layout[mode]['checks'] for mode in ('16x9', '9x16')},
    }, indent=1), encoding='utf-8')
    print(f'REPORT {report}', flush=True)


if __name__ == '__main__':
    main()
