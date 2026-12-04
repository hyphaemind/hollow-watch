"""H1 camera match, Blender side.

Builds the layout v2 cameras in Blender, renders an emissive marker at every cell
anchor, and reports each marker's measured pixel centroid so it can be compared with
the runtime projection.

Nothing about Blender's camera model is assumed. Focal length, sensor fit and the
units of shift_x / shift_y are all derived by probe render: a marker is placed on the
camera axis, rendered with no shift and then with a known shift, and the measured pixel
displacement gives the conversion. The result is written to the report for
docs/CAMERA_MATCH.md.

Run:
  blender --background --python-exit-code 1 --python camera_match.py -- <layout.json> <outdir>
"""
import json
import math
import sys
from pathlib import Path

import bpy


def argv():
    args = sys.argv[sys.argv.index('--') + 1:]
    return Path(args[0]), Path(args[1])


def pick_engine():
    """Prefer EEVEE, but only name an engine the installed build actually offers."""
    available = list(bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items.keys())
    for name in ('BLENDER_EEVEE_NEXT', 'BLENDER_EEVEE', 'CYCLES'):
        if name in available:
            return name, available
    return available[0], available


def clear():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def to_blender(point):
    """three (x, y, z) -> blender (x, -z, y); see tools/camera-match.mjs."""
    x, y, z = point
    return (x, -z, y)


def make_camera(spec, name):
    data = bpy.data.cameras.new(name)
    obj = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = to_blender(spec['position_m'])
    # three's camera looks down -Z with +Y up; the same orientation in Blender is a
    # +90 deg rotation about X. Pitch is about the camera's own right axis, yaw about
    # world up, which in Blender is Z.
    obj.rotation_euler = (math.radians(90 + spec['pitch_deg']), 0.0, math.radians(spec['yaw_deg']))
    # Vertical fit makes sensor_height the fitted dimension, so the vertical field of
    # view is exactly three's `fov` with no aspect reasoning in between.
    data.sensor_fit = 'VERTICAL'
    data.sensor_height = 24.0
    data.lens = (data.sensor_height / 2) / math.tan(math.radians(spec['vfov_deg']) / 2)
    data.shift_x = 0.0
    data.shift_y = 0.0
    return obj


def emissive(name, location, radius):
    mesh = bpy.data.meshes.new(name)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    bpy.context.view_layer.objects.active = obj
    import bmesh
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=3, radius=radius)
    bm.to_mesh(mesh)
    bm.free()
    material = bpy.data.materials.new(f'mat_{name}')
    material.use_nodes = True
    tree = material.node_tree
    tree.nodes.clear()
    out = tree.nodes.new('ShaderNodeOutputMaterial')
    emit = tree.nodes.new('ShaderNodeEmission')
    emit.inputs['Strength'].default_value = 50.0
    tree.links.new(emit.outputs['Emission'], out.inputs['Surface'])
    obj.data.materials.append(material)
    obj.location = location
    return obj


def render(path, width, height, camera, samples=8):
    scene = bpy.context.scene
    scene.camera = camera
    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.render.resolution_percentage = 100
    scene.render.filepath = str(path)
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGB'
    scene.render.film_transparent = False
    if hasattr(scene, 'eevee'):
        for attr in ('taa_render_samples', 'taa_samples'):
            if hasattr(scene.eevee, attr):
                setattr(scene.eevee, attr, samples)
    if hasattr(scene, 'cycles'):
        scene.cycles.samples = samples
    bpy.ops.render.render(write_still=True)
    return path


def blobs(path, threshold=0.25):
    """Connected bright regions and their intensity-weighted centroids, in pixels."""
    image = bpy.data.images.load(str(path))
    width, height = image.size
    pixels = list(image.pixels)
    bright = [False] * (width * height)
    for i in range(width * height):
        if max(pixels[i * 4], pixels[i * 4 + 1], pixels[i * 4 + 2]) > threshold:
            bright[i] = True
    found, seen = [], [False] * (width * height)
    for start in range(width * height):
        if not bright[start] or seen[start]:
            continue
        stack, cells = [start], []
        seen[start] = True
        while stack:
            index = stack.pop()
            cells.append(index)
            x, y = index % width, index // width
            for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
                if 0 <= nx < width and 0 <= ny < height:
                    n = ny * width + nx
                    if bright[n] and not seen[n]:
                        seen[n] = True
                        stack.append(n)
        weight = sum(max(pixels[i * 4], pixels[i * 4 + 1], pixels[i * 4 + 2]) for i in cells)
        cx = sum((i % width) * max(pixels[i * 4], pixels[i * 4 + 1], pixels[i * 4 + 2]) for i in cells) / weight
        cy = sum((i // width) * max(pixels[i * 4], pixels[i * 4 + 1], pixels[i * 4 + 2]) for i in cells) / weight
        # Blender images are bottom-up; report top-left origin like the layout does.
        found.append({'x': cx + 0.5, 'y': height - (cy + 0.5), 'pixels': len(cells)})
    bpy.data.images.remove(image)
    return sorted(found, key=lambda b: (b['x'], b['y']))


def probe_shift(outdir, spec, width, height, camera, probe):
    """Measure what one unit of shift_x and shift_y does, in pixels."""
    camera.data.shift_x = 0.0
    camera.data.shift_y = 0.0
    base = blobs(render(outdir / 'probe_zero.png', width, height, camera))
    assert len(base) == 1, f'probe expected one marker, found {len(base)}'
    step = 0.1
    camera.data.shift_x = step
    moved_x = blobs(render(outdir / 'probe_x.png', width, height, camera))
    camera.data.shift_x = 0.0
    camera.data.shift_y = step
    moved_y = blobs(render(outdir / 'probe_y.png', width, height, camera))
    camera.data.shift_y = 0.0
    assert len(moved_x) == 1 and len(moved_y) == 1, 'probe markers were lost off frame'
    px_per_unit_x = (moved_x[0]['x'] - base[0]['x']) / step
    px_per_unit_y = (moved_y[0]['y'] - base[0]['y']) / step
    return {
        'centre_no_shift': [base[0]['x'], base[0]['y']],
        'px_per_unit_shift_x': px_per_unit_x,
        'px_per_unit_shift_y': px_per_unit_y,
        'larger_dimension': max(width, height),
        'x_unit_is_fraction_of': 'width' if abs(abs(px_per_unit_x) - width) < 2 else
                                 ('height' if abs(abs(px_per_unit_x) - height) < 2 else 'unknown'),
        'y_unit_is_fraction_of': 'width' if abs(abs(px_per_unit_y) - width) < 2 else
                                 ('height' if abs(abs(px_per_unit_y) - height) < 2 else 'unknown'),
        'probe_marker_world_m': probe,
    }


def main():
    layout_path, outdir = argv()
    outdir.mkdir(parents=True, exist_ok=True)
    layout = json.loads(layout_path.read_text(encoding='utf-8'))
    engine, available = pick_engine()
    report = {'blender': bpy.app.version_string, 'engine': engine, 'engines_available': available, 'modes': {}}
    print('ENGINE', engine, 'of', available, flush=True)

    for mode in ('16x9', '9x16'):
        spec = layout[mode]
        width, height = spec['canvas']
        clear()
        bpy.context.scene.render.engine = engine
        world = bpy.data.worlds.new('black')
        world.use_nodes = True
        bg = world.node_tree.nodes.get('Background')
        if bg:
            bg.inputs['Color'].default_value = (0, 0, 0, 1)
            bg.inputs['Strength'].default_value = 0.0
        bpy.context.scene.world = world
        camera = make_camera(spec['camera'], f'cam_stop_{mode}')

        # Probe with a single marker straight down the camera axis.
        eye = spec['camera']['position_m']
        probe_point = [eye[0], eye[1], eye[2] - 20.0]
        marker = emissive('probe', to_blender(probe_point), 0.12)
        probe = probe_shift(outdir, spec['camera'], width, height, camera, probe_point)
        print(f'PROBE {mode} {json.dumps(probe)}', flush=True)
        bpy.data.objects.remove(marker, do_unlink=True)

        # Apply the layout's normalized image shift using the measured conversion, then
        # render every anchor at once; the anchors are hundreds of pixels apart.
        # Both axes use the same form: no hand-written negation. The probe already
        # carries the sign, and px_per_unit_shift_x came out negative on this build
        # while px_per_unit_shift_y came out positive.
        shift_x_norm, shift_y_norm = spec['camera']['lens_shift_normalized']
        camera.data.shift_x = shift_x_norm * width / probe['px_per_unit_shift_x'] if probe['px_per_unit_shift_x'] else 0.0
        camera.data.shift_y = shift_y_norm * height / probe['px_per_unit_shift_y'] if probe['px_per_unit_shift_y'] else 0.0
        print(f'SHIFT {mode} shift_x {camera.data.shift_x:.6f} shift_y {camera.data.shift_y:.6f} '
              f'lens {camera.data.lens:.4f} sensor_height {camera.data.sensor_height} fit {camera.data.sensor_fit}', flush=True)

        ids = []
        for cell_id, cell in spec['cells'].items():
            emissive(f'anchor_{cell_id}', to_blender(cell['world_center_m']), 0.1)
            ids.append(cell_id)
        shot = render(outdir / f'markers_{mode}.png', width, height, camera)
        measured = blobs(shot)
        print(f'MARKERS {mode} found {len(measured)} of {len(ids)}', flush=True)
        report['modes'][mode] = {
            'canvas': [width, height], 'probe': probe,
            'camera': {'lens': camera.data.lens, 'sensor_height': camera.data.sensor_height,
                       'sensor_fit': camera.data.sensor_fit,
                       'shift_x': camera.data.shift_x, 'shift_y': camera.data.shift_y,
                       'location': list(camera.location), 'rotation_euler': list(camera.rotation_euler)},
            'markers': measured, 'render': str(shot),
        }

    (outdir / 'camera-match-blender.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    print('REPORT', outdir / 'camera-match-blender.json', flush=True)


if __name__ == '__main__':
    main()
