"""Probe the Blender API facts the H2 pass pipeline depends on.

Two questions the fix-04 brief says to settle with a test rather than assume:

1. How are Cycles light groups created and exposed, on this exact build? The answer
   decides how the per-lamp passes are written.
2. Is the depth pass planar (distance along the camera axis) or radial (distance to the
   camera)? The runtime has to convert it correctly or live monsters will be occluded
   wrongly toward the frame edges, which is precisely where the side houses are.

Question 2 is answered with geometry: a plane perpendicular to the camera axis at a
known distance. Planar depth reads the same value everywhere on it; radial depth reads
larger toward the corners.

Run:
  blender --background --factory-startup --python-exit-code 1 --python probe_passes.py -- <outdir>
"""
import math
import sys
from pathlib import Path

import bpy


def report(label, value):
    print(f'PROBE {label}: {value}', flush=True)


def probe_lightgroups(view_layer):
    report('view_layer has lightgroups', hasattr(view_layer, 'lightgroups'))
    if hasattr(view_layer, 'lightgroups'):
        report('lightgroups type', type(view_layer.lightgroups).__name__)
        report('lightgroups add signature', [p for p in dir(view_layer.lightgroups) if not p.startswith('_')])
    light_data = bpy.data.lights.new('probe_light', type='POINT')
    obj = bpy.data.objects.new('probe_light', light_data)
    bpy.context.scene.collection.objects.link(obj)
    report('object has lightgroup property', hasattr(obj, 'lightgroup'))
    if hasattr(view_layer, 'lightgroups'):
        try:
            view_layer.lightgroups.add(name='probe_group')
            obj.lightgroup = 'probe_group'
            report('assigned lightgroup', obj.lightgroup)
            report('lightgroup names', [g.name for g in view_layer.lightgroups])
        except Exception as error:  # the build may differ; report rather than crash
            report('lightgroup assignment failed', repr(error))
    return obj


def probe_depth(outdir):
    """A plane square to the camera axis: planar depth is flat across it, radial is not."""
    scene = bpy.context.scene
    distance = 10.0
    camera_data = bpy.data.cameras.new('probe_cam')
    camera_data.sensor_fit = 'VERTICAL'
    camera_data.sensor_height = 24.0
    camera_data.lens = (24.0 / 2) / math.tan(math.radians(60) / 2)
    camera = bpy.data.objects.new('probe_cam', camera_data)
    camera.location = (0, 0, 0)
    camera.rotation_euler = (math.radians(90), 0, 0)
    scene.collection.objects.link(camera)
    scene.camera = camera

    import bmesh
    mesh = bpy.data.meshes.new('probe_plane')
    bm = bmesh.new()
    size = 40.0
    verts = [bm.verts.new((x, distance, z)) for x, z in
             ((-size, -size), (size, -size), (size, size), (-size, size))]
    bm.faces.new(verts)
    bm.to_mesh(mesh)
    bm.free()
    plane = bpy.data.objects.new('probe_plane', mesh)
    scene.collection.objects.link(plane)

    scene.render.engine = 'CYCLES'
    scene.cycles.samples = 1
    scene.cycles.use_denoising = False
    scene.view_layers[0].use_pass_z = True
    scene.render.resolution_x = 320
    scene.render.resolution_y = 320
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'OPEN_EXR'
    scene.render.image_settings.color_depth = '32'
    scene.use_nodes = True
    old = scene.compositing_node_group
    if old:
        bpy.data.node_groups.remove(old)
    # Blender 5.x: the scene compositor is a node group that must be created and
    # assigned; `use_nodes` alone leaves `compositing_node_group` as None.
    tree = bpy.data.node_groups.new('probe_depth', 'CompositorNodeTree')
    scene.compositing_node_group = tree
    layers = tree.nodes.new('CompositorNodeRLayers')
    layers.scene = scene
    output = tree.nodes.new('CompositorNodeOutputFile')
    output.directory = str(outdir)
    output.file_name = ''
    output.format.media_type = 'IMAGE'
    output.format.file_format = 'OPEN_EXR'
    output.format.color_depth = '32'
    output.file_output_items.clear()
    output.file_output_items.new('FLOAT', 'depth')
    report('Render Layers sockets', [s.name for s in layers.outputs])
    depth_socket = layers.outputs.get('Depth') or layers.outputs.get('Z')
    report('depth socket name', depth_socket.name if depth_socket else None)
    tree.links.new(depth_socket, output.inputs['depth'])
    scene.frame_set(1)
    bpy.ops.render.render(write_still=False)

    written = sorted(outdir.glob('depth*.exr'))
    report('depth file', [p.name for p in written])
    if not written:
        return
    image = bpy.data.images.load(str(written[-1]))
    width, height = image.size
    pixels = list(image.pixels)

    def at(px, py):
        index = (py * width + px) * image.channels
        return pixels[index]

    centre = at(width // 2, height // 2)
    corner = at(4, 4)
    report('plane distance along axis', distance)
    report('depth at centre', round(centre, 5))
    report('depth at corner', round(corner, 5))
    # The corner of a 60 degree vertical field at this aspect sits well off axis, so a
    # radial pass must read noticeably longer there than at the centre.
    kind = 'planar' if abs(corner - centre) < 0.01 else 'radial'
    report('depth pass is', kind)
    report('corner over centre ratio', round(corner / centre, 5) if centre else None)
    bpy.data.images.remove(image)


def main():
    outdir = Path(sys.argv[sys.argv.index('--') + 1])
    outdir.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    report('blender', bpy.app.version_string)
    report('engines', list(bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items.keys()))
    bpy.context.scene.render.engine = 'CYCLES'
    probe_lightgroups(bpy.context.view_layer)
    probe_depth(outdir)


if __name__ == '__main__':
    main()
