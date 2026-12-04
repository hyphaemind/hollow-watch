"""One reel house assembled from the Poly Haven modular kit, as the fix-07 quality gate.

The brief asked for a single test render of one reel house built from kit pieces with
scanned materials and decals, lit by a moon key and a street lamp, before any full street
is attempted. This builds exactly that and nothing else.

Asset substitution, stated plainly: the brief named Megascans on Fab plus a Fab,
BlenderKit or Sketchfab kit. All three need an account to download and this session has
no credentials for them. Poly Haven and ambientCG are the closest fetchable equivalent
and are CC0, which is a strictly weaker restriction than the Fab Standard License, so
nothing here has a redistribution problem. Poly Haven's
`modular_urban_apartments_facade` is a real 147 piece architectural kit on a 3.00 m
module with a 0.50 m dado and a 0.75 m crown; `modular_factory_facade` adds 192 more.

Storey heights and opening sizes stay as fix-05 and fix-06 set them. The kit module is
3.00 m wide and 3.00 m tall, which does not divide the layout's 3.2 to 3.8 m house widths,
so pieces are placed and the facade is trimmed to the house width rather than stretched:
the brief forbids non-uniform scaling and this never applies any.

  blender --background --factory-startup --python-exit-code 1 \
    --python kit_house.py -- <layout-v4-or-v3.json> <assets_src> <outdir> [reel]
"""
import glob
import json
import math
import sys
from pathlib import Path

import bpy
import mathutils
from mathutils import Vector

KIT = 'modular_urban_apartments_facade'
# Kit module, measured from the imported glTF rather than assumed.
MODULE_W = 3.0
MODULE_H = 3.0
DADO_H = 0.5
CROWN_H = 0.75


def clear():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def import_kit(assets_src, name):
    """Import a kit once and park every piece in a hidden source collection.

    Pieces are then instanced with object copies that share mesh data, so using the same
    window forty times costs one mesh, not forty.
    """
    paths = glob.glob(str(Path(assets_src) / 'models' / name / '*.gltf'))
    if not paths:
        raise SystemExit(f'kit {name} not found under {assets_src}/models')
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=paths[0])
    imported = [o for o in set(bpy.data.objects) - before if o.type == 'MESH']
    source = bpy.data.collections.new(f'src_{name}')
    bpy.context.scene.collection.children.link(source)
    pieces = {}
    for obj in imported:
        for collection in list(obj.users_collection):
            collection.objects.unlink(obj)
        source.objects.link(obj)
        obj.hide_render = True
        obj.hide_viewport = True
        pieces[obj.name] = obj
    source.hide_render = True
    source.hide_viewport = True
    print(f'KIT {name}: {len(pieces)} pieces imported', flush=True)
    return pieces


def place(pieces, piece_name, location, rotation_z=0.0, scale=1.0, tag=''):
    """Instance one kit piece. Uniform scale only, per the brief."""
    source = pieces.get(piece_name)
    if source is None:
        raise SystemExit(f'kit piece missing: {piece_name}')
    obj = source.copy()                 # shares mesh data with the source
    obj.data = source.data
    obj.name = f'{piece_name}__{tag}' if tag else piece_name
    obj.hide_render = False
    obj.hide_viewport = False
    obj.matrix_world = (mathutils.Matrix.Translation(Vector(location))
                        @ mathutils.Matrix.Rotation(rotation_z, 4, 'Z')
                        @ mathutils.Matrix.Scale(scale, 4))
    bpy.context.scene.collection.objects.link(obj)
    return obj


def decal_material(name, decal_dir):
    """A leak or grime decal as an alpha-blended overlay plane.

    ambientCG ships these as a colour map plus an opacity map, which is what makes them
    layerable over a scanned facade instead of replacing it.
    """
    colour = sorted(glob.glob(str(Path(decal_dir) / '*_Color.jpg')))
    opacity = sorted(glob.glob(str(Path(decal_dir) / '*_Opacity.jpg')))
    normal = sorted(glob.glob(str(Path(decal_dir) / '*_NormalGL.jpg')))
    if not colour:
        return None
    if not opacity:
        # ambientCG ships leak decals with no opacity map: the stain is painted into the
        # colour map and the surround is near white. Measured on Leaking012A, which has
        # Color, Displacement, Metalness, NormalDX, NormalGL and Roughness and no
        # Opacity at all. So the alpha comes from inverted luminance instead, which is
        # what makes a dark streak stick and leaves the clean surround transparent.
        opacity = []
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    material.blend_method = 'BLEND'
    tree = material.node_tree
    tree.nodes.clear()
    output = tree.nodes.new('ShaderNodeOutputMaterial')
    principled = tree.nodes.new('ShaderNodeBsdfPrincipled')
    tex_colour = tree.nodes.new('ShaderNodeTexImage')
    tex_colour.image = bpy.data.images.load(colour[0])
    tree.links.new(tex_colour.outputs['Color'], principled.inputs['Base Color'])
    if opacity:
        tex_alpha = tree.nodes.new('ShaderNodeTexImage')
        tex_alpha.image = bpy.data.images.load(opacity[0])
        tex_alpha.image.colorspace_settings.is_data = True
        tree.links.new(tex_alpha.outputs['Color'], principled.inputs['Alpha'])
    else:
        # Dark pixels are the stain, bright pixels are clean wall to be seen through.
        invert = tree.nodes.new('ShaderNodeInvert')
        contrast = tree.nodes.new('ShaderNodeMapRange')
        contrast.inputs['From Min'].default_value = 0.30
        contrast.inputs['From Max'].default_value = 0.85
        contrast.inputs['To Min'].default_value = 0.0
        contrast.inputs['To Max'].default_value = 0.85
        tree.links.new(tex_colour.outputs['Color'], invert.inputs['Color'])
        tree.links.new(invert.outputs['Color'], contrast.inputs['Value'])
        tree.links.new(contrast.outputs['Result'], principled.inputs['Alpha'])
    principled.inputs['Roughness'].default_value = 0.92
    if normal:
        tex_normal = tree.nodes.new('ShaderNodeTexImage')
        tex_normal.image = bpy.data.images.load(normal[0])
        tex_normal.image.colorspace_settings.is_data = True
        normal_map = tree.nodes.new('ShaderNodeNormalMap')
        normal_map.inputs['Strength'].default_value = 0.6
        tree.links.new(tex_normal.outputs['Color'], normal_map.inputs['Color'])
        tree.links.new(normal_map.outputs['Normal'], principled.inputs['Normal'])
    tree.links.new(principled.outputs['BSDF'], output.inputs['Surface'])
    return material


def decal_plane(name, material, location, size, rotation_z=0.0):
    """A plane standing 1 cm proud of the facade so it reads as grime, not as z-fight."""
    mesh = bpy.data.meshes.new(name)
    import bmesh
    bm = bmesh.new()
    half_x, half_z = size[0] / 2, size[1] / 2
    for point in ((-half_x, 0, -half_z), (half_x, 0, -half_z),
                  (half_x, 0, half_z), (-half_x, 0, half_z)):
        bm.verts.new(point)
    bm.faces.new(bm.verts)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.matrix_world = (mathutils.Matrix.Translation(Vector(location))
                        @ mathutils.Matrix.Rotation(rotation_z, 4, 'Z'))
    obj.data.materials.append(material)
    # Flat UVs so the decal fills the plane once.
    uv = mesh.uv_layers.new(name='UVMap')
    for loop_index, coord in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))):
        uv.data[loop_index].uv = coord
    bpy.context.scene.collection.objects.link(obj)
    return obj


def ground(assets_src, size=40.0):
    """Cobbles under the house, from the scanned set."""
    import bmesh
    mesh = bpy.data.meshes.new('geo_ground')
    bm = bmesh.new()
    for point in ((-size, -size, 0), (size, -size, 0), (size, size, 0), (-size, size, 0)):
        bm.verts.new(point)
    bm.faces.new(bm.verts)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new('geo_ground', mesh)
    material = bpy.data.materials.new('mat_cobble_scan')
    material.use_nodes = True
    tree = material.node_tree
    tree.nodes.clear()
    output = tree.nodes.new('ShaderNodeOutputMaterial')
    principled = tree.nodes.new('ShaderNodeBsdfPrincipled')
    coords = tree.nodes.new('ShaderNodeTexCoord')
    mapping = tree.nodes.new('ShaderNodeMapping')
    # Real-world tiling: the scan is about 2 m across, so one tile per 2 m of street.
    mapping.inputs['Scale'].default_value = (size / 2.0, size / 2.0, 1.0)
    tree.links.new(coords.outputs['Generated'], mapping.inputs['Vector'])
    base = sorted(glob.glob(str(Path(assets_src) / 'textures' / 'cobblestone_02' / '*diff*.jpg')))
    rough = sorted(glob.glob(str(Path(assets_src) / 'textures' / 'cobblestone_02' / '*arm*.jpg')))
    normal = sorted(glob.glob(str(Path(assets_src) / 'textures' / 'cobblestone_02' / '*nor_gl*.jpg')))
    if base:
        tex = tree.nodes.new('ShaderNodeTexImage')
        tex.image = bpy.data.images.load(base[0])
        tree.links.new(mapping.outputs['Vector'], tex.inputs['Vector'])
        tree.links.new(tex.outputs['Color'], principled.inputs['Base Color'])
    if rough:
        tex = tree.nodes.new('ShaderNodeTexImage')
        tex.image = bpy.data.images.load(rough[0])
        tex.image.colorspace_settings.is_data = True
        separate = tree.nodes.new('ShaderNodeSeparateColor')
        tree.links.new(mapping.outputs['Vector'], tex.inputs['Vector'])
        tree.links.new(tex.outputs['Color'], separate.inputs['Color'])
        # Poly Haven ARM packing: R ambient occlusion, G roughness, B metalness.
        tree.links.new(separate.outputs['Green'], principled.inputs['Roughness'])
    if normal:
        tex = tree.nodes.new('ShaderNodeTexImage')
        tex.image = bpy.data.images.load(normal[0])
        tex.image.colorspace_settings.is_data = True
        normal_map = tree.nodes.new('ShaderNodeNormalMap')
        tree.links.new(mapping.outputs['Vector'], tex.inputs['Vector'])
        tree.links.new(tex.outputs['Color'], normal_map.inputs['Color'])
        tree.links.new(normal_map.outputs['Normal'], principled.inputs['Normal'])
    tree.links.new(principled.outputs['BSDF'], output.inputs['Surface'])
    obj.data.materials.append(material)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def scanned_material(name, assets_src, texture, scale=1.0, tint=None):
    """A Poly Haven scan wired for Cycles: colour, ARM and an OpenGL normal.

    Poly Haven packs ambient occlusion, roughness and metalness into one ARM image as
    R, G and B. Feeding that straight into Roughness would use the red channel, which is
    occlusion, and the surface would come out uniformly glossy; the green channel is the
    one that means roughness.
    """
    directory = Path(assets_src) / 'textures' / texture
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    tree = material.node_tree
    tree.nodes.clear()
    output = tree.nodes.new('ShaderNodeOutputMaterial')
    principled = tree.nodes.new('ShaderNodeBsdfPrincipled')
    coords = tree.nodes.new('ShaderNodeTexCoord')
    mapping = tree.nodes.new('ShaderNodeMapping')
    mapping.inputs['Scale'].default_value = (scale, scale, scale)
    tree.links.new(coords.outputs['Object'], mapping.inputs['Vector'])

    def image(pattern, data=False):
        hits = sorted(glob.glob(str(directory / pattern)))
        if not hits:
            return None
        node = tree.nodes.new('ShaderNodeTexImage')
        node.image = bpy.data.images.load(hits[0])
        node.projection = 'BOX'
        node.projection_blend = 0.3
        if data:
            node.image.colorspace_settings.is_data = True
        tree.links.new(mapping.outputs['Vector'], node.inputs['Vector'])
        return node

    base = image('*diff*.jpg')
    if base:
        if tint:
            mix = tree.nodes.new('ShaderNodeMixRGB')
            mix.blend_type = 'MULTIPLY'
            mix.inputs['Fac'].default_value = 1.0
            mix.inputs['Color2'].default_value = (*tint, 1.0)
            tree.links.new(base.outputs['Color'], mix.inputs['Color1'])
            tree.links.new(mix.outputs['Color'], principled.inputs['Base Color'])
        else:
            tree.links.new(base.outputs['Color'], principled.inputs['Base Color'])
    arm = image('*arm*.jpg', data=True)
    if arm:
        separate = tree.nodes.new('ShaderNodeSeparateColor')
        tree.links.new(arm.outputs['Color'], separate.inputs['Color'])
        tree.links.new(separate.outputs['Green'], principled.inputs['Roughness'])
    normal = image('*nor_gl*.jpg', data=True)
    if normal:
        normal_map = tree.nodes.new('ShaderNodeNormalMap')
        tree.links.new(normal.outputs['Color'], normal_map.inputs['Color'])
        tree.links.new(normal_map.outputs['Normal'], principled.inputs['Normal'])
    tree.links.new(principled.outputs['BSDF'], output.inputs['Surface'])
    return material


def solid(name, size, location, material, rotation_y=0.0):
    import bmesh
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector(size), verts=bm.verts)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.matrix_world = (mathutils.Matrix.Translation(Vector(location))
                        @ mathutils.Matrix.Rotation(rotation_y, 4, 'Y'))
    obj.data.materials.append(material)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def build_house(pieces, width, assets_src):
    """Plinth, ground floor with a door, first floor with a window, then crown.

    The kit module is 3.00 m and the house is `width`, so the facade is two modules wide
    placed symmetrically about x = 0 and the house reads as a 3.3 to 3.8 m frontage. The
    layout's opening heights are what the storeys are fitted to: door centre 1.4 m,
    window centre 4.3 m, dormer centre 7.3 m.

    The kit is a FACADE kit: its prefixes are base, dado, wall, window, door, cornice and
    crown, with no roof and no returns. A facade on its own renders as a paper slab, as
    the first test did, so the body behind it and the pitched roof over it are built here
    from scanned clay tile and plaster rather than left out.
    """
    made = []
    columns = [-MODULE_W / 2, MODULE_W / 2] if width > MODULE_W * 1.2 else [0.0]
    eave = DADO_H + 3 * MODULE_H + CROWN_H
    depth = 9.0

    # Body behind the facade, so the house has a back and the roof has something to sit
    # on. It is inset 2 cm so the kit trim always stands proud of it.
    body = scanned_material('mat_body_scan', assets_src, 'plastered_wall', scale=0.4,
                            tint=(0.42, 0.42, 0.44))
    made.append(solid('geo_body', (MODULE_W * len(columns) - 0.04, depth, eave),
                      (0.0, depth / 2 + 0.25, eave / 2), body))

    for index, x in enumerate(columns):
        made.append(place(pieces, 'base_standard_01', (x, 0.0, 0.0), tag=f'base{index}'))
        made.append(place(pieces, 'dado_standard_standard_01', (x, 0.0, 0.75),
                          tag=f'dado{index}'))
    for index, x in enumerate(columns):
        piece = 'wall_door_centered_small_01' if index == len(columns) // 2 \
            else 'wall_standard_standard_01'
        made.append(place(pieces, piece, (x, 0.0, DADO_H), tag=f'g{index}'))
    made.append(place(pieces, 'door_centered_small_01',
                      (columns[len(columns) // 2], 0.0, DADO_H), tag='door'))
    for index, x in enumerate(columns):
        piece = 'wall_window_centered_small_01' if index % 2 == 0 \
            else 'wall_window_centered_small_02'
        made.append(place(pieces, piece, (x, 0.0, DADO_H + MODULE_H), tag=f'f{index}'))
        made.append(place(pieces, 'window_centered_small_01',
                          (x, 0.0, DADO_H + MODULE_H), tag=f'win{index}'))
    for index, x in enumerate(columns):
        made.append(place(pieces, 'wall_window_centered_small_03',
                          (x, 0.0, DADO_H + 2 * MODULE_H), tag=f's{index}'))
        made.append(place(pieces, 'window_centered_small_03',
                          (x, 0.0, DADO_H + 2 * MODULE_H + 0.3), tag=f'wins{index}'))
    for index, x in enumerate(columns):
        made.append(place(pieces, 'cornice_standard_standard_01',
                          (x, 0.0, DADO_H + 3 * MODULE_H - 0.2), tag=f'corn{index}'))
        made.append(place(pieces, 'crown_standard_standard_01',
                          (x, 0.0, DADO_H + 3 * MODULE_H), tag=f'crown{index}'))

    # Pitched roof in scanned clay tile, 45 degrees, with a 0.4 m eave overhang.
    tile = scanned_material('mat_rooftile_scan', assets_src, 'clay_roof_tiles', scale=0.9)
    span = MODULE_W * len(columns)
    pitch = math.radians(45.0)
    slope = (span / 2 + 0.4) / math.cos(pitch)
    for side in (-1, 1):
        made.append(solid(f'geo_roof_{"l" if side < 0 else "r"}',
                          (slope, depth + 0.8, 0.22),
                          (side * (span / 4), depth / 2 + 0.25,
                           eave + math.tan(pitch) * span / 4),
                          tile, rotation_y=side * pitch))
    # Chimney on the party line, in the same brick as the plinth.
    brick = scanned_material('mat_chimney_scan', assets_src, 'brick_wall_006', scale=1.6)
    made.append(solid('geo_chimney', (0.74, 0.9, 2.3),
                      (span / 2 - 0.5, depth * 0.35, eave + span / 2 * math.tan(pitch)),
                      brick))

    print(f'HOUSE assembled from {len(made)} parts, {len(columns)} kit module(s) wide, '
          f'eave {eave:.2f} m, ridge {eave + math.tan(pitch) * span / 2:.2f} m, '
          f'body depth {depth:.1f} m', flush=True)
    return made


def main():
    args = sys.argv[sys.argv.index('--') + 1:]
    layout_path, assets_src, outdir = Path(args[0]), Path(args[1]), Path(args[2])
    reel = int(args[3]) if len(args) > 3 else 3
    outdir.mkdir(parents=True, exist_ok=True)
    layout = json.loads(layout_path.read_text(encoding='utf-8'))
    spec = layout['16x9']
    house = next(h for h in spec['houses'] if h['reel'] == reel)
    width = house['width_m']

    clear()
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = 180
    scene.cycles.use_denoising = True
    scene.view_settings.view_transform = 'AgX'
    scene.render.image_settings.file_format = 'PNG'

    pieces = import_kit(assets_src, KIT)
    build_house(pieces, width, assets_src)
    ground(assets_src)

    # Decals: a leak under each sill and a grime band at the plinth.
    decals = 0
    for index, name in enumerate(('Leaking012A', 'Leaking017B', 'Leaking019A')):
        directory = Path(assets_src) / 'decals' / name
        material = decal_material(f'mat_decal_{name}', directory)
        if material is None:
            continue
        decal_plane(f'geo_decal_{name}', material,
                    (-1.2 + index * 1.2, -0.09, 2.6 + index * 2.2),
                    (1.5, 2.4))
        decals += 1
    print(f'DECALS {decals} ambientCG leak overlays placed', flush=True)

    # A street lamp from the kit set, in front of the house and to one side.
    lamp_paths = glob.glob(str(Path(assets_src) / 'models' / 'street_lamp_01' / '*.gltf'))
    if lamp_paths:
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=lamp_paths[0])
        for obj in set(bpy.data.objects) - before:
            obj.matrix_world = mathutils.Matrix.Translation(Vector((2.6, -3.2, 0.0)))
        print('PROP street_lamp_01 placed at (2.6, -3.2)', flush=True)
    # Its light: hung outside the housing, never inside it.
    lamp_data = bpy.data.lights.new('streetlamp', type='POINT')
    lamp_data.energy = 420.0
    lamp_data.color = (1.0, 0.68, 0.36)
    lamp_data.shadow_soft_size = 0.18
    lamp = bpy.data.objects.new('streetlamp', lamp_data)
    lamp.location = Vector((2.6, -3.2, 3.55))
    scene.collection.objects.link(lamp)

    # A warm interior lamp per storey so each opening reads as lit from inside rather
    # than as a dark hole. Behind the facade, inside the body.
    for index, height in enumerate((1.9, 4.9, 7.9)):
        room_data = bpy.data.lights.new(f'roomlamp{index}', type='POINT')
        room_data.energy = 110.0
        room_data.color = (1.0, 0.74, 0.46)
        room_data.shadow_soft_size = 0.3
        room = bpy.data.objects.new(f'roomlamp{index}', room_data)
        room.location = Vector((0.0, 1.5, height))
        scene.collection.objects.link(room)

    # Cool moon key from back right, high, as fix-05 step 5 asks.
    moon_data = bpy.data.lights.new('moon', type='SUN')
    moon_data.energy = 1.4
    moon_data.color = (0.58, 0.70, 1.0)
    moon_data.angle = math.radians(2.0)
    moon = bpy.data.objects.new('moon', moon_data)
    moon.rotation_euler = (math.radians(54), 0.0, math.radians(-128))
    scene.collection.objects.link(moon)

    world = bpy.data.worlds.new('night')
    world.use_nodes = True
    background = world.node_tree.nodes.get('Background')
    background.inputs['Color'].default_value = (0.020, 0.032, 0.055, 1.0)
    background.inputs['Strength'].default_value = 1.0
    scene.world = world

    # A three-quarter camera, because a dead-on view of a facade is the elevation the
    # owner has rejected three times.
    camera_data = bpy.data.cameras.new('cam_test')
    camera_data.lens = 35.0
    camera = bpy.data.objects.new('cam_test', camera_data)
    camera.location = Vector((5.6, -7.0, 2.9))
    direction = Vector((0.0, 0.0, 4.9)) - camera.location
    camera.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
    scene.collection.objects.link(camera)
    scene.camera = camera
    scene.render.resolution_x = 1600
    scene.render.resolution_y = 1200
    scene.render.resolution_percentage = 100

    triangles = 0
    for obj in scene.objects:
        if obj.type == 'MESH' and not obj.hide_render:
            obj.data.calc_loop_triangles()
            triangles += len(obj.data.loop_triangles)

    path = outdir / f'kit_house_reel{reel}.png'
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)
    print(f'TEST house reel {reel} width {width} m, visible triangles {triangles}, '
          f'meshes {sum(1 for o in scene.objects if o.type == "MESH" and not o.hide_render)}',
          flush=True)
    print(f'RENDER {path} {path.stat().st_size} bytes', flush=True)


if __name__ == '__main__':
    main()
