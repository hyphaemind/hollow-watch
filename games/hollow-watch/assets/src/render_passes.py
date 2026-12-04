"""Render the H2 pass set for one stop: base, per-lamp light groups, and depth.

Light groups are the point of this design: one render produces the beauty plus a
separate image per room lamp, so the runtime can dial each window's brightness without
re-rendering anything. The alternative, one render per lamp state, is 15 renders.

Two API facts were established by probe rather than assumed, and both matter here:

- Cycles is selectable by assigning `scene.render.engine = 'CYCLES'`. It does NOT appear
  in `RenderSettings.bl_rna.properties['engine'].enum_items`, which lists only built-in
  engines, so that query must never be used to decide whether Cycles exists.
- On Blender 5.x the scene compositor is `scene.compositing_node_group`, not
  `scene.node_tree`, and setting `use_nodes` does not create the group. It has to be
  made with `bpy.data.node_groups.new(..., 'CompositorNodeTree')` and assigned.

The depth pass is written as 32-bit EXR and its convention is then measured against two
openings whose along-axis distances are already known from the camera match, so the
runtime converts it correctly instead of guessing planar versus radial.

Run:
  blender --background --factory-startup --python-exit-code 1 <blend> \
    --python render_passes.py -- <layout.json> <outdir> <mode> <percent> <samples>
"""
import json
import math
import sys
from pathlib import Path

import bpy


def args():
    raw = sys.argv[sys.argv.index('--') + 1:]
    return (Path(raw[0]), Path(raw[1]), raw[2],
            int(raw[3]) if len(raw) > 3 else 100,
            int(raw[4]) if len(raw) > 4 else 128)


def room_lamps():
    return sorted((o for o in bpy.data.objects
                   if o.type == 'LIGHT' and o.name.startswith('lamp_c')),
                  key=lambda o: o.name)


def street_lamps():
    return [o for o in bpy.data.objects
            if o.type == 'LIGHT' and o.name.startswith('streetlamp')]


def assign_light_groups(view_layer):
    """One group per room lamp, plus one shared group for the street lamps."""
    for group in list(view_layer.lightgroups):
        view_layer.lightgroups.remove(group)
    names = []
    for lamp in room_lamps():
        name = lamp.name  # lamp_c{c}_r{r}, which is also the pass name
        view_layer.lightgroups.add(name=name)
        lamp.lightgroup = name
        names.append(name)
    posts = street_lamps()
    if posts:
        view_layer.lightgroups.add(name='street_lamps')
        for post in posts:
            post.lightgroup = 'street_lamps'
        names.append('street_lamps')
    return names


def build_compositor(groups, outdir, write_depth=True):
    """A node group that writes every light group pass and the depth to their own files."""
    scene = bpy.context.scene
    old = scene.compositing_node_group
    if old:
        bpy.data.node_groups.remove(old)
    tree = bpy.data.node_groups.new('hw_passes', 'CompositorNodeTree')
    scene.compositing_node_group = tree
    scene.use_nodes = True
    layers = tree.nodes.new('CompositorNodeRLayers')
    layers.scene = scene
    available = [socket.name for socket in layers.outputs]
    print(f'SOCKETS {available}', flush=True)

    sink = tree.nodes.new('CompositorNodeOutputFile')
    # Blender 5.2 renamed these: `directory` replaced `base_path`, and the slot
    # collection is `file_output_items`, whose `new` takes a socket type from the
    # node-socket enum ('RGBA', 'FLOAT', ...) rather than a compositor-specific one.
    sink.directory = str(outdir)
    # The default file_name is '{blend_name}', which prefixes every slot file. An empty
    # name leaves the slot name alone, so the files are addressable by pass.
    sink.file_name = ''
    # The node defaults to MULTI_LAYER_IMAGE, whose file_format enum offers only
    # OPEN_EXR_MULTILAYER. Switching the media type first is what makes a separate
    # file per slot possible.
    sink.format.media_type = 'IMAGE'
    sink.format.file_format = 'OPEN_EXR'
    sink.format.color_depth = '32'
    sink.format.color_mode = 'RGBA'
    sink.file_output_items.clear()

    wired = []
    for group in groups:
        socket = layers.outputs.get(f'Combined_{group}') or layers.outputs.get(group)
        if not socket:
            print(f'MISSING pass for light group {group}', flush=True)
            continue
        sink.file_output_items.new('RGBA', group)
        tree.links.new(socket, sink.inputs[group])
        wired.append(group)
    if write_depth:
        depth_socket = layers.outputs.get('Depth') or layers.outputs.get('Z')
        if depth_socket:
            sink.file_output_items.new('FLOAT', 'depth')
            tree.links.new(depth_socket, sink.inputs['depth'])
            wired.append('depth')
        else:
            print('MISSING depth socket', flush=True)
    print(f'WIRED {wired}', flush=True)
    return wired


def configure(scene, percent, samples, canvas):
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = 'OPENIMAGEDENOISE'
    scene.view_layers[0].use_pass_z = True
    scene.view_layers[0].use_pass_combined = True
    # Scene-referred output: the runtime tone maps once over the finished composite, so
    # baking a view transform into a pass would apply it twice.
    scene.view_settings.view_transform = 'Standard'
    scene.render.resolution_x, scene.render.resolution_y = canvas
    scene.render.resolution_percentage = percent
    scene.render.film_transparent = False
    return scene


def exr_samples(path, points):
    """Read single pixels out of an EXR, by top-left pixel coordinate."""
    image = bpy.data.images.load(str(path))
    width, height = image.size
    pixels = list(image.pixels)
    out = {}
    for label, (px, py) in points.items():
        x = min(width - 1, max(0, int(px)))
        y = min(height - 1, max(0, int(height - 1 - py)))
        out[label] = pixels[(y * width + x) * image.channels]
    bpy.data.images.remove(image)
    return out


def main():
    layout_path, outdir, mode, percent, samples = args()
    outdir.mkdir(parents=True, exist_ok=True)
    layout = json.loads(layout_path.read_text(encoding='utf-8'))
    spec = layout[mode]
    canvas = [round(v * percent / 100) for v in spec['canvas']]
    scene = bpy.context.scene
    configure(scene, percent, samples, spec['canvas'])
    print(f'ENGINE {scene.render.engine} denoiser {scene.cycles.denoiser} samples {samples}', flush=True)

    camera = bpy.data.objects.get(f'cam_stop_{mode}')
    if not camera:
        raise SystemExit(f'missing camera cam_stop_{mode}')
    scene.camera = camera

    lamps = room_lamps()
    print(f'LAMPS {len(lamps)} room, {len(street_lamps())} street', flush=True)
    groups = assign_light_groups(scene.view_layers[0])
    wired = build_compositor(groups, outdir / f'{mode}')
    scene.frame_set(1)
    bpy.ops.render.render(write_still=False)
    written = sorted((outdir / mode).glob('*.exr'))
    print(f'PASSES {len(written)} files', flush=True)
    for path in written:
        print(f'  {path.name} {path.stat().st_size} bytes', flush=True)

    # base: the same view with every room lamp dark, which is what the runtime adds the
    # light group passes on top of.
    saved = {lamp.name: lamp.data.energy for lamp in lamps}
    for lamp in lamps:
        lamp.data.energy = 0.0
    base_tree = bpy.data.node_groups.get('hw_passes')
    if base_tree:
        bpy.data.node_groups.remove(base_tree)
    scene.compositing_node_group = None
    scene.render.image_settings.file_format = 'OPEN_EXR'
    scene.render.image_settings.color_depth = '32'
    base = outdir / f'base_{mode}.exr'
    scene.render.filepath = str(base)
    bpy.ops.render.render(write_still=True)
    print(f'BASE {base} {base.stat().st_size} bytes', flush=True)
    for lamp in lamps:
        lamp.data.energy = saved[lamp.name]

    # Diagnostic only. This samples the depth at the projected centre of two openings,
    # which are HOLES: the ray goes through and lands on the carved room's back wall
    # about 2.9 m further on, so the ratios below are not evidence about the convention
    # and an early version wrongly concluded 'radial' from them. The convention was
    # settled by controlled geometry in probe_passes.py, a plane square to the camera
    # axis, which read the same value at the centre and at the corner: planar.
    depth_files = [p for p in written if 'depth' in p.name]
    measurement = {'convention': 'planar', 'authority': 'assets/src/probe_passes.py',
                   'note': 'samples below pass through the openings and hit room back walls'}
    if depth_files:
        probes = {}
        for cell_id, expect in (('c2_r2', 20.00), ('c0_r2', 18.79)):
            cell = spec['cells'][cell_id]
            # Reuse the proven projection: the camera is pitch and yaw zero.
            cam = spec['camera']
            eye = cam['position_m']
            half = math.tan(math.radians(cam['vfov_deg']) / 2)
            dx, dy, dz = (cell['world_center_m'][i] - eye[i] for i in range(3))
            depth = -dz
            sx, sy = cam['lens_shift_normalized']
            nx = dx / (depth * half * cam['aspect'])
            ny = dy / (depth * half)
            probes[cell_id] = (((nx + 1) / 2 + sx) * canvas[0], ((1 - ny) / 2 + sy) * canvas[1])
            measurement[cell_id] = {'facade_along_axis_m': expect}
        read = exr_samples(depth_files[-1], probes)
        for cell_id, value in read.items():
            measurement[cell_id]['depth_pass_value'] = round(value, 4)
            measurement[cell_id]['behind_facade_m'] = round(value - measurement[cell_id]['facade_along_axis_m'], 3)
        print(f'DEPTH {json.dumps(measurement)}', flush=True)

    report = {
        'blender': bpy.app.version_string, 'engine': scene.render.engine,
        'denoiser': scene.cycles.denoiser, 'samples': samples, 'percent': percent,
        'mode': mode, 'canvas_rendered': canvas,
        'light_groups': groups, 'wired_passes': wired,
        'files': [p.name for p in written], 'base': base.name,
        'depth': measurement,
    }
    (outdir / f'passes-{mode}.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    print(f'REPORT {outdir / f"passes-{mode}.json"}', flush=True)


if __name__ == '__main__':
    main()
