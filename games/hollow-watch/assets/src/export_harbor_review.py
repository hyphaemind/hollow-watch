"""Build a local browser art review from the saved Brick Inn scenes.

The authored materials carry the surface detail (noise, ramps, roughness, bump), so
the merge keeps them and Cycles bakes material *and* lighting into one texture atlas
per stop camera. Vertex colours cannot hold that detail: one merged street only has
~100k vertices, which is a lightmap of roughly 300x300 pixels for the whole block.
"""
# pyright: reportMissingImports=false
import json
import sys
from pathlib import Path

import bpy
from mathutils import Vector

BAKED = 'mat_harbor_baked'


def excluded(ob):
    name = ob.name
    return (name.startswith(('geo_leaf_', 'geo_fog_', 'geo_rain_', 'room_preview_'))
            or '_interior_bulb_' in name)


def merged_mesh(scene):
    """One mesh in world space that still points at every authored material."""
    graph = bpy.context.evaluated_depsgraph_get()
    verts, triangles, slots, faces = [], [], [], []
    index_of = {}
    for source in scene.objects:
        if source.type not in {'MESH', 'CURVE', 'FONT'} or excluded(source):
            continue
        ob = source.evaluated_get(graph)
        mesh = ob.to_mesh()
        if not mesh:
            continue
        try:
            mesh.calc_loop_triangles()
            index = len(verts)
            verts.extend(ob.matrix_world @ v.co for v in mesh.vertices)
            local = []
            for mat in (list(mesh.materials) or [None]):
                key = mat.name if mat else ''
                if key not in index_of:
                    index_of[key] = len(slots)
                    slots.append(mat)
                local.append(index_of[key])
            for tri in mesh.loop_triangles:
                corners = [verts[index + i] for i in tri.vertices]
                if (corners[1] - corners[0]).cross(corners[2] - corners[0]).length_squared <= 1e-18:
                    continue
                triangles.append(tuple(index + i for i in tri.vertices))
                faces.append(local[min(tri.material_index, len(local) - 1)])
        finally:
            ob.to_mesh_clear()
    data = bpy.data.meshes.new('geo_harbor_review')
    data.from_pydata(verts, [], triangles)
    data.validate(verbose=False)
    for mat in slots:
        data.materials.append(mat)
    data.polygons.foreach_set('material_index', faces)
    data.update()
    item = bpy.data.objects.new(data.name, data)
    scene.collection.objects.link(item)
    return item, len(slots)


def unwrap(ob, margin):
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=1.15192, island_margin=0.0,
                             correct_aspect=False, scale_to_bounds=False)
    # smart_project alone leaves most of the atlas empty on a set this fragmented;
    # the concave packer is what actually buys texel density.
    bpy.ops.uv.select_all(action='SELECT')
    bpy.ops.uv.pack_islands(rotate=True, scale=True, margin=margin,
                            shape_method='CONCAVE', margin_method='FRACTION')
    bpy.ops.object.mode_set(mode='OBJECT')
    return ob.data.uv_layers.active.name


def bake_to_image(scene, ob, size, samples):
    """Bake the authored materials and the lamps-off night into one atlas."""
    image = bpy.data.images.new('harbor_atlas', size, size, alpha=False, float_buffer=True)
    for mat in ob.data.materials:
        node = mat.node_tree.nodes.new('ShaderNodeTexImage')
        node.image = image
        node.label = 'Bake target'
        mat.node_tree.nodes.active = node
        node.select = True
    # The merged copy is coincident with the objects it was built from, so those would
    # shadow it; everything else (lights, fog, the switched-off room bulbs) keeps the
    # visibility main() gave it, so the bake sees the same night as the reference render.
    restore = [(other, other.hide_render) for other in scene.objects if other is not ob]
    for other, _ in restore:
        if other.type in {'MESH', 'CURVE', 'FONT'} and not excluded(other):
            other.hide_render = True
    bake = scene.render.bake
    bake.target = 'IMAGE_TEXTURES'
    bake.use_pass_direct = True
    bake.use_pass_indirect = True
    bake.use_pass_diffuse = True
    bake.use_pass_glossy = True
    bake.use_clear = True
    bake.margin = max(4, size // 256)
    previous, scene.cycles.samples = scene.cycles.samples, samples
    denoise, scene.cycles.use_denoising = scene.cycles.use_denoising, True
    try:
        assert bpy.ops.object.bake(type='COMBINED') == {'FINISHED'}
    finally:
        scene.cycles.samples = previous
        scene.cycles.use_denoising = denoise
        for other, hidden in restore:
            other.hide_render = hidden
    return image


def unlit_material(image):
    """Three.js shades the atlas unlit, so the bake must survive as emission."""
    mat = bpy.data.materials.new(BAKED)
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    shader = next(n for n in nodes if n.type == 'BSDF_PRINCIPLED')
    tex = nodes.new('ShaderNodeTexImage')
    tex.image = image
    links.new(tex.outputs['Color'], shader.inputs['Base Color'])
    links.new(tex.outputs['Color'], shader.inputs['Emission Color'])
    shader.inputs['Emission Strength'].default_value = 1.0
    shader.inputs['Roughness'].default_value = 1.0
    shader.inputs['Specular IOR Level'].default_value = 0.0
    return mat


def reproject(ob, eye, scale):
    """Map the baked mesh into the greybox world space of this stop camera.

    This happens after the bake: moving the geometry away from the authored lamps
    first would bake the wrong falloff, which matters most in portrait.
    """
    for v in ob.data.vertices:
        v.co = eye + (v.co - eye) / scale
    ob.data.update()


def main():
    args = sys.argv[sys.argv.index('--') + 1:]
    src, out = Path(args[0]), Path(args[1])
    size = int(args[2]) if len(args) > 2 else 4096
    samples = int(args[3]) if len(args) > 3 else 64
    out.mkdir(parents=True, exist_ok=True)
    poses = json.loads(src.read_text(encoding='utf-8'))
    rows = {}
    for mode, slug in [('16x9', 'landscape'), ('9x16', 'portrait')]:
        scene = bpy.data.scenes[f'brick_inn_{slug}']
        bpy.context.window.scene = scene
        assert scene.camera.name == poses[mode]['camera']['name']
        eye = Vector(scene.camera.location)
        reference = next(c for w in poses[mode]['walls'] for c in w['cells'] if c['id'] == 'cell_c2_r2')['corners']
        height = ((reference[0][2] - reference[3][2]) + (reference[1][2] - reference[2][2])) / 2
        scale = 1.90 / height
        for ob in scene.objects:
            # Keep the physical atmosphere in the reference capture, not in the browser mesh.
            if excluded(ob) and not ob.name.startswith('geo_fog_'):
                ob.hide_render = True
        scene.cycles.samples = 32
        scene.render.resolution_percentage = 100
        scene.render.image_settings.file_format = 'PNG'
        scene.render.filepath = str(out / f'{slug}.png')
        assert bpy.ops.render.render(write_still=True) == {'FINISHED'}
        # Selection flags live on the object, so clearing only the active view layer can
        # leave the previous pose's mesh selected and export both of them into one file.
        for other in bpy.data.objects:
            other.select_set(False, view_layer=scene.view_layers[0])
        mesh, slots = merged_mesh(scene)
        mesh.select_set(True)
        bpy.context.view_layer.objects.active = mesh
        uv = unwrap(mesh, 1.6 / size)
        image = bake_to_image(scene, mesh, size, samples)
        atlas = out / f'{slug}-atlas.png'
        # save_render applies the scene's view transform, so the atlas carries the
        # same AgX grade as the reference render instead of raw linear values.
        image.save_render(str(atlas), scene=scene)
        image.source = 'FILE'
        image.filepath = str(atlas)
        image.reload()
        mesh.data.materials.clear()
        mesh.data.materials.append(unlit_material(image))
        reproject(mesh, eye, scale)
        assert bpy.ops.export_scene.gltf(filepath=str(out / f'{slug}.glb'), export_format='GLB',
                                         use_selection=True, export_yup=True,
                                         export_materials='EXPORT', export_normals=True,
                                         export_image_format='WEBP', export_image_quality=92,
                                         export_animations=False) == {'FINISHED'}
        rows[mode] = {'pose': slug, 'triangles': len(mesh.data.polygons), 'materials_baked': slots,
                      'atlas': size, 'samples': samples, 'uv': uv, 'source_scale': scale}
        data = mesh.data
        bpy.data.objects.remove(mesh, do_unlink=True)
        bpy.data.meshes.remove(data)
        print('HARBOUR_EXPORT', mode, json.dumps(rows[mode]), flush=True)
    (out / 'export-report.json').write_text(json.dumps(rows, indent=2), encoding='utf-8')


if __name__ == '__main__':
    main()
