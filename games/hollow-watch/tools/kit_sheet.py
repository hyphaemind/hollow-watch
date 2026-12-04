"""Render a labelled contact sheet of every Megascans kit piece.

Fab exports the pieces with hash names (`vb3hcbpdw_LOD0_TIER2_000_MatID_1_0`), so there
is no way to tell a wall from a window from a buttress by name. Assembling from a guess
is how the previous pass produced a paper slab. This lays each kit out in a row with its
index, renders a front elevation and a three quarter view, and prints an index-to-size
table so the assembly script can refer to pieces by a verified index.

  blender --background --factory-startup --python-exit-code 1 \
    --python kit_sheet.py -- <megascans_dir> <outdir>
"""
import glob
import json
import math
import sys
from pathlib import Path

import bpy
import mathutils
from mathutils import Vector

KITS = (
    'modular_building_ground_floor_kit',
    'modular_building_1st_floor_kit',
    'modular_building_roof_kit',
    'modular_building_trim_kit',
    'street_cobblestone',
)


def studio(scene):
    """Neutral three-point-ish light so form reads, not mood. This is a QA sheet."""
    world = bpy.data.worlds.new('sheet')
    world.use_nodes = True
    background = world.node_tree.nodes.get('Background')
    background.inputs['Color'].default_value = (0.045, 0.05, 0.06, 1.0)
    background.inputs['Strength'].default_value = 1.0
    scene.world = world
    for name, rotation, energy, colour in (
        ('key', (math.radians(58), 0.0, math.radians(-40)), 3.2, (1.0, 0.96, 0.9)),
        ('fill', (math.radians(70), 0.0, math.radians(130)), 1.1, (0.7, 0.8, 1.0)),
    ):
        data = bpy.data.lights.new(name, type='SUN')
        data.energy = energy
        data.color = colour
        data.angle = math.radians(6)
        obj = bpy.data.objects.new(name, data)
        obj.rotation_euler = rotation
        scene.collection.objects.link(obj)


def label(text, location, height=0.42):
    curve = bpy.data.curves.new(type='FONT', name=f'txt_{text}')
    curve.body = text
    curve.size = height
    curve.align_x = 'CENTER'
    obj = bpy.data.objects.new(f'txt_{text}', curve)
    obj.location = Vector(location)
    obj.rotation_euler = (math.radians(90), 0.0, 0.0)
    material = bpy.data.materials.new(f'mat_txt_{text}')
    material.use_nodes = True
    nodes = material.node_tree.nodes
    emission = nodes.new('ShaderNodeEmission')
    emission.inputs['Color'].default_value = (1.0, 0.95, 0.4, 1.0)
    emission.inputs['Strength'].default_value = 4.0
    output = next(n for n in nodes if n.type == 'OUTPUT_MATERIAL')
    material.node_tree.links.new(emission.outputs['Emission'], output.inputs['Surface'])
    obj.data.materials.append(material)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def lay_out(kit_dir):
    """Import a kit and stand its pieces in a row, each on the ground, left to right."""
    paths = glob.glob(str(Path(kit_dir) / '*.gltf'))
    if not paths:
        return [], 0.0, 0.0
    bpy.ops.import_scene.gltf(filepath=paths[0])
    pieces = sorted((o for o in bpy.context.scene.objects if o.type == 'MESH'),
                    key=lambda o: o.name)
    cursor = 0.0
    gap = 0.9
    rows = []
    tallest = 0.0
    for index, obj in enumerate(pieces):
        size = obj.dimensions.copy()
        # Drop each piece onto z = 0 and butt it against the previous one.
        corners = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
        low = Vector((min(c.x for c in corners), min(c.y for c in corners),
                      min(c.z for c in corners)))
        centre_x = (min(c.x for c in corners) + max(c.x for c in corners)) / 2
        centre_y = (min(c.y for c in corners) + max(c.y for c in corners)) / 2
        obj.matrix_world = (mathutils.Matrix.Translation(Vector((
            cursor + size.x / 2 - centre_x, -centre_y, -low.z))) @ obj.matrix_world)
        label(str(index), (cursor + size.x / 2, -2.2, 0.15))
        rows.append({'index': index, 'name': obj.name,
                     'dim': [round(size.x, 2), round(size.y, 2), round(size.z, 2)]})
        cursor += size.x + gap
        tallest = max(tallest, size.z)
    return rows, cursor, tallest


def main():
    args = sys.argv[sys.argv.index('--') + 1:]
    megascans, outdir = Path(args[0]), Path(args[1])
    outdir.mkdir(parents=True, exist_ok=True)
    manifest = {}
    for kit in KITS:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        scene = bpy.context.scene
        scene.render.engine = 'CYCLES'
        scene.cycles.samples = 64
        scene.cycles.use_denoising = True
        scene.view_settings.view_transform = 'AgX'
        scene.render.image_settings.file_format = 'PNG'
        studio(scene)
        rows, width, tallest = lay_out(megascans / kit)
        if not rows:
            print(f'SHEET {kit}: no gltf', flush=True)
            continue
        manifest[kit] = rows

        for view, (location, target, ortho) in {
            'front': ((width / 2, -max(width, tallest) * 1.6, tallest / 2),
                      (width / 2, 0.0, tallest / 2), True),
            'three_quarter': ((width * 0.95, -width * 0.9, tallest * 1.25),
                              (width / 2, 0.0, tallest * 0.45), False),
        }.items():
            camera_data = bpy.data.cameras.new(f'cam_{view}')
            if ortho:
                camera_data.type = 'ORTHO'
                camera_data.ortho_scale = width * 1.12
            else:
                camera_data.lens = 45.0
            camera = bpy.data.objects.new(f'cam_{view}', camera_data)
            camera.location = Vector(location)
            camera.rotation_euler = (Vector(target) - Vector(location)) \
                .to_track_quat('-Z', 'Y').to_euler()
            scene.collection.objects.link(camera)
            scene.camera = camera
            aspect = max(1.4, width / max(tallest, 0.6))
            scene.render.resolution_x = 1800
            scene.render.resolution_y = max(560, int(1800 / aspect))
            scene.render.resolution_percentage = 100
            path = outdir / f'{kit}__{view}.png'
            scene.render.filepath = str(path)
            bpy.ops.render.render(write_still=True)
            print(f'SHEET {kit} {view} -> {path} ({path.stat().st_size} bytes) '
                  f'{scene.render.resolution_x}x{scene.render.resolution_y}', flush=True)
        print(f'KIT {kit}: ' + ', '.join(
            f'[{r["index"]}] {r["dim"][0]}x{r["dim"][1]}x{r["dim"][2]}' for r in rows),
            flush=True)

    out = outdir / 'kit-sheet-index.json'
    out.write_text(json.dumps(manifest, indent=1), encoding='utf-8')
    print(f'INDEX {out}', flush=True)


if __name__ == '__main__':
    main()
