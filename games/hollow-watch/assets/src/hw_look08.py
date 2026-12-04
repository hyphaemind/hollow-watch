"""Hollow Watch fix-08 finish. Street-facing surfaces point toward negative Y.

Uses the existing Megascans kit and local Poly Haven assets; no network access.
Set kits['asset_root'] or HW_ASSET_ROOT to the folder with models/ and textures/
when not using the studio's staged asset cache. Base layout/kit meshes stay put.
"""
import math
import os
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

import hw_kit as kit


# scan, tile metres, coverage, lower ashlar tint, upper scan tint, trim tint
_STYLES = (
    ('brick_wall_006', 1.85, .64, (.79, .67, .60), (1.06, .74, .61), (.79, .70, .63)),
    ('plastered_wall', 2.80, .83, (.76, .85, .79), (.72, .91, .80), (.72, .85, .78)),
    ('brick_moss_001', 1.85, .60, (.66, .72, .69), (.76, .82, .79), (.78, .84, .83)),
    ('plastered_stone_wall', 2.65, .79, (.90, .82, .67), (.98, .86, .66), (.94, .82, .66)),
    ('broken_wall', 2.55, .72, (.74, .78, .92), (.72, .79, .96), (.74, .80, .91)),
)


def _root(kits):
    override = kits.get('asset_root') or os.getenv('HW_ASSET_ROOT')
    if override:
        return Path(override)
    local = Path(os.getenv('LOCALAPPDATA', Path.home() / 'AppData' / 'Local'))
    return local / 'hermes/cache/scratch/hw-assets-src'


def _bsdf(mat):
    return next((n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None) if mat.node_tree else None


def _wire(tree, value, socket):
    if isinstance(value, bpy.types.NodeSocket):
        tree.links.new(value, socket)
    else:
        socket.default_value = value


def _previous(socket):
    return socket.links[0].from_socket if socket.is_linked else socket.default_value


def _math(tree, operation, a, b):
    node = tree.nodes.new('ShaderNodeMath')
    node.operation = operation
    _wire(tree, a, node.inputs[0])
    _wire(tree, b, node.inputs[1])
    return node.outputs[0]


def _ramp(tree, value, start, end, low=0., high=1.):
    node = tree.nodes.new('ShaderNodeMapRange')
    node.clamp = True
    node.interpolation_type = 'SMOOTHERSTEP'
    for key, x in zip(('From Min', 'From Max', 'To Min', 'To Max'), (start, end, low, high)):
        node.inputs[key].default_value = x
    _wire(tree, value, node.inputs['Value'])
    return node.outputs['Result']


def _mix(tree, mode, amount, a, b):
    node = tree.nodes.new('ShaderNodeMixRGB')
    node.blend_type = mode
    for i, value in enumerate((amount, a, b)):
        _wire(tree, value, node.inputs[i])
    return node.outputs[0]


def _coords(tree):
    pos = tree.nodes.new('ShaderNodeNewGeometry').outputs['Position']
    sep = tree.nodes.new('ShaderNodeSeparateXYZ')
    _wire(tree, pos, sep.inputs[0])
    return pos, sep.outputs['X'], sep.outputs['Y'], sep.outputs['Z']


def _vector(tree, operation, value, other):
    node = tree.nodes.new('ShaderNodeVectorMath')
    node.operation = operation
    _wire(tree, value, node.inputs[0])
    _wire(tree, other, node.inputs['Scale'] if operation == 'SCALE' else node.inputs[1])
    return node.outputs['Vector']


def _noise(tree, coords, scale, detail=3.):
    node = tree.nodes.new('ShaderNodeTexNoise')
    node.inputs['Scale'].default_value = scale
    node.inputs['Detail'].default_value = detail
    node.inputs['Roughness'].default_value = .68
    _wire(tree, coords, node.inputs['Vector'])
    return node.outputs['Fac']


def _scan(tree, root, key, map_name, coords):
    path = root / 'textures' / key / f'{key}_{map_name}_2k.jpg'
    image = bpy.data.images.load(str(path), check_existing=True)
    if map_name != 'diff':
        image.colorspace_settings.is_data = True
    node = tree.nodes.new('ShaderNodeTexImage')
    node.image = image
    node.projection = 'BOX'
    node.projection_blend = .24
    _wire(tree, coords, node.inputs['Vector'])
    return node.outputs['Color']


def _facade_material(source, kind, index, name, facade_y, root):
    cache_name = f'HW08 {name} {kind} {source.name}'
    existing = bpy.data.materials.get(cache_name)
    if existing:
        return existing
    mat = source.copy()
    mat.name = cache_name
    tree = mat.node_tree
    shader = _bsdf(mat)
    scan, tile, coverage, base_tint, scan_tint, trim_tint = _STYLES[index]
    base = shader.inputs['Base Color']
    rgba = _previous(base)
    if kind == 'trim':
        _wire(tree, _mix(tree, 'MULTIPLY', .78, rgba, (*trim_tint, 1.)), base)
        return mat

    pos, _, y, z = _coords(tree)
    # Atlas slot is shared by stone, door and sash. The measured wall-depth band
    # is in front of actual opening reveals; blend on the skin, not on the atlas.
    face = _ramp(tree, y, facade_y + .045, facade_y + (.115 if kind == 'ground' else .103), 1., 0.)
    if kind == 'first':
        uvw = _vector(tree, 'SCALE', pos, 1 / tile)
        scan_color = _scan(tree, root, scan, 'diff', uvw)
        toned = _mix(tree, 'MULTIPLY', .85, scan_color, (*scan_tint, 1.))
        uneven = _ramp(tree, _noise(tree, pos, 1.7), .19, .79, coverage * .71, coverage)
        rgba = _mix(tree, 'MIX', _math(tree, 'MULTIPLY', face, uneven), rgba, toned)
        # Keep the atlas normal and roughness, adding only a small scan height term.
        normal = shader.inputs['Normal']
        bump = tree.nodes.new('ShaderNodeBump')
        if normal.is_linked:
            _wire(tree, _previous(normal), bump.inputs['Normal'])
        bump.inputs['Distance'].default_value = .012
        _wire(tree, _math(tree, 'MULTIPLY', face, .46), bump.inputs['Strength'])
        _wire(tree, _scan(tree, root, scan, 'disp', uvw), bump.inputs['Height'])
        _wire(tree, bump.outputs[0], normal)
    else:
        rgba = _mix(tree, 'MULTIPLY', face, rgba, (*base_tint, 1.))

    # Broad irregular damp fingers, broken up again at mortar/grit scale. The
    # depth guard leaves the recessed door/sash untouched, including empty apertures.
    streak_pos = _vector(tree, 'MULTIPLY', pos, (2.3, 1.2, .84))
    fingers = _ramp(tree, _noise(tree, streak_pos, 2.1), .39, .69)
    speckle = _ramp(tree, _noise(tree, pos, 22.), .28, .71, .23, 1.)
    if kind == 'ground':
        height = _math(tree, 'ADD', .28 + .065 * index, _math(tree, 'MULTIPLY', fingers, .72))
        dirt = _ramp(tree, _math(tree, 'SUBTRACT', z, height), -.42, .06, 1., 0.)
        dirt_color = (.39, .47, .27, 1.)
    else:
        edge = _ramp(tree, z, 4.72 + .05 * index, 5.28 + .02 * index, .72, .13)
        dirt = _math(tree, 'MULTIPLY', fingers, edge)
        dirt_color = (.46, .45, .36, 1.)
    dirt = _math(tree, 'MULTIPLY', _math(tree, 'MULTIPLY', face, dirt), speckle)
    _wire(tree, _mix(tree, 'MULTIPLY', dirt, rgba, dirt_color), base)
    return mat


def _detail_material(root, name, scan, tint, tile):
    mat = bpy.data.materials.get(name)
    if mat:
        return mat
    mat = kit.stone_material(name, tint, .74)
    tree = mat.node_tree
    shader = _bsdf(mat)
    pos, *_ = _coords(tree)
    coords = _vector(tree, 'SCALE', pos, 1 / tile)
    albedo = _scan(tree, root, scan, 'diff', coords)
    _wire(tree, _mix(tree, 'MULTIPLY', 1., albedo, (*tint, 1.)), shader.inputs['Base Color'])
    _wire(tree, _scan(tree, root, scan, 'rough', coords), shader.inputs['Roughness'])
    bump = tree.nodes.new('ShaderNodeBump')
    bump.inputs['Distance'].default_value = .012
    bump.inputs['Strength'].default_value = .45
    _wire(tree, _scan(tree, root, scan, 'disp', coords), bump.inputs['Height'])
    _wire(tree, bump.outputs[0], shader.inputs['Normal'])
    return mat


def _mesh(collection, name, verts, faces, mat):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    # Also provide metres-based UVs for downstream audits/export; rendered scans
    # on architectural additions read world-space projection to avoid stretching.
    uv = mesh.uv_layers.new(name='Metres')
    for face in mesh.polygons:
        dominant = max(range(3), key=lambda j: abs(face.normal[j]))
        axes = [j for j in range(3) if j != dominant]
        for idx in face.loop_indices:
            co = mesh.vertices[mesh.loops[idx].vertex_index].co
            uv.data[idx].uv = (co[axes[0]], co[axes[1]])
    ob = bpy.data.objects.new(name, mesh)
    collection.objects.link(ob)
    mesh.materials.append(mat)
    return ob


def _extrude(collection, name, a, b, mat):
    n = len(a)
    faces = [tuple(reversed(range(n))), tuple(range(n, 2 * n))]
    faces += [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)]
    return _mesh(collection, name, a + b, faces, mat)


def _stringcourse(collection, name, left, width, y, index, mat):
    # One stepped stone section, capped at both ends; no coplanar stacked boxes.
    z = 4.085 + .017 * index
    reach = (.128, .169, .111, .190, .151)[index]
    profile = ((.025, 0.), (.025, .22), (-reach * .64, .22),
               (-reach, .175), (-reach, .113), (-reach * .72, .113),
               (-reach * .72, .037), (-reach * .42, 0.))
    return _extrude(collection, name,
                    [(left + .018, y + dy, z + dz) for dy, dz in profile],
                    [(left + width - .018, y + dy, z + dz) for dy, dz in profile], mat)


def _pilaster(collection, name, x, y, z, height, width, depth, mat):
    # Chamfered engaged stone, buried into the scan at the back. The narrow outer
    # edges or the recipe's blind 0.5 m bay are clear of all opening reveals.
    h = width / 2
    profile = ((-h, .032), (-h, -depth * .57), (-h * .69, -depth),
               (h * .69, -depth), (h, -depth * .57), (h, .032))
    return _extrude(collection, name,
                    [(x + dx, y + dy, z) for dx, dy in profile],
                    [(x + dx, y + dy, z + height) for dx, dy in profile], mat)


def _model(root, asset):
    path = root / 'models' / asset / f'{asset}_2k.gltf'
    token = str(path.resolve())
    for obj in bpy.data.objects:
        if obj.get('HW08 source model') == token:
            return obj
    if not path.is_file():
        raise FileNotFoundError(f'Hollow Watch artist model not staged: {path}')
    fresh = kit.import_kit(path.parent)
    bpy.context.view_layer.update()
    # The clean shutter is exported alongside a displaced graffiti variant.
    source = next(obj for obj in fresh if obj.name.strip().split('.')[0].endswith(asset))
    matrix = source.matrix_world.copy()
    source.parent = None
    source.matrix_world = matrix
    source['HW08 source model'] = token
    source.hide_render = source.hide_viewport = True
    for obj in fresh:
        if obj != source:
            bpy.data.objects.remove(obj, do_unlink=True)
    return source


def _shutter(root, collection, name, x, y):
    source = _model(root, 'rollershutter_window_02')
    obj = kit.instance(source, collection)
    del obj['HW08 source model']
    obj.name = name
    obj.matrix_world = Matrix.Translation((x, y + .025, 4.975)) @ source.matrix_world
    return obj


def _sign(root, collection, name, x, y):
    wood = _detail_material(root, 'HW08 Salt House painted timber', 'distressed_painted_planks',
                            (.33, .27, .19), 1.18)
    z = 4.49
    outline = ((-.72, -.080), (-.64, -.147), (.64, -.147), (.72, -.080),
               (.72, .080), (.64, .147), (-.64, .147), (-.72, .080))
    board = _extrude(collection, name, [(x + u, y + .025, z + v) for u, v in outline],
                     [(x + u, y - .044, z + v) for u, v in outline], wood)
    lettering = bpy.data.materials.get('HW08 weathered sign lettering') or kit.stone_material(
        'HW08 weathered sign lettering', (.62, .46, .28), .8)
    curve = bpy.data.curves.new(name + ' inscription', 'FONT')
    curve.body = 'S A L T   H O U S E'
    curve.align_x = 'CENTER'
    curve.align_y = 'CENTER'
    curve.size = .105
    curve.extrude = .001
    text = bpy.data.objects.new(name + '_lettering', curve)
    collection.objects.link(text)
    text.location = (x, y - .046, z)
    text.rotation_euler.x = math.pi / 2
    curve.materials.append(lettering)
    return [board, text]


def _broken_pane(collection, name, x, y):
    mat = bpy.data.materials.get('HW08 broken cold glass') or kit.stone_material(
        'HW08 broken cold glass', (.43, .57, .57), .20)
    shader = _bsdf(mat)
    shader.inputs['Transmission Weight'].default_value = .84
    shader.inputs['IOR'].default_value = 1.46
    # Edge fragments only: leave the missing center and the primary reel window open.
    shards = (((-.38, .07), (-.38, .57), (-.13, .57), (-.24, .32), (-.21, .21)),
              ((.37, -.54), (.37, -.08), (.23, -.21), (.29, -.33), (.08, -.54)))
    out = []
    for i, points in enumerate(shards):
        a = [(x + u, y + .205 + .013 * u, 5.74 + v) for u, v in points]
        b = [(xx, yy + .005, zz) for xx, yy, zz in a]
        out.append(_extrude(collection, f'{name}_{i}', a, b, mat))
    return out


def style_house(kits, objects, x_left, width, facade_y, name, recipe, style_index):
    """Apply per-house object material overrides; return only newly linked details."""
    courses = {c: [ob for ob in objects if ob.type == 'MESH' and
                   ob.name.startswith(f'{name}_{c}_')] for c in ('ground', 'first', 'trim')}
    if not courses['first']:
        return []
    marker = f'{name}_look08_'
    if bpy.context.scene.objects.get(marker + 'stepped_course'):
        return []
    root = _root(kits)
    index = style_index % len(_STYLES)
    for course, members in courses.items():
        for ob in members:
            # Slots are object-level: don't mutate meshes or the source material.
            for slot in ob.material_slots:
                if slot.material and _bsdf(slot.material):
                    styled = _facade_material(slot.material, course, index, name, facade_y, root)
                    slot.link = 'OBJECT'
                    slot.material = styled

    col = courses['first'][0].users_collection[0]
    stone = _detail_material(root, f'HW08 carved ashlar {index}', 'medieval_blocks_02',
                             _STYLES[index][5], 1.48)
    made = [_stringcourse(col, marker + 'stepped_course', x_left, width, facade_y, index, stone)]
    cursor = x_left
    blind, windows = [], []
    for module in recipe['first']:
        size = kit.FIRST_MODULES[module]
        if module == 4:
            blind.append(cursor + size / 2)
        elif module in (0, 1):
            windows.append(cursor + size / 2)
        cursor += size
    edges = [x_left + .127, x_left + width - .127]
    positions = (edges[:1], edges[1:], blind[:1] or edges,
                 (blind[::2] or edges)[:2], edges)[index]
    pilaster_width = (.164, .154, .224, .213, .178)[index]
    for j, x in enumerate(positions):
        made.append(_pilaster(col, marker + f'pilaster_{j}', x, facade_y, 4.32 + .016 * index,
                              3.18 - .016 * index, pilaster_width, (.082 + .014 * index), stone))

    # The leftmost sash is the gameplay cell. Dress only a secondary kit bay.
    if len(windows) > 1 and index == 1:
        made.append(_shutter(root, col, marker + 'artist_shutter', windows[-1], facade_y))
    elif index == 2:
        made.extend(_sign(root, col, marker + 'salt_house_sign', x_left + width * .53, facade_y))
    elif len(windows) > 1 and index == 3:
        made.extend(_broken_pane(col, marker + 'broken_glass', windows[-1], facade_y))
    return made


def wet_ground(kits):
    """Wire continuous world-space wet patches into the shared cobble materials."""
    changed = []
    for mat in dict.fromkeys(slot.material for ob in kits['cobble'] for slot in ob.material_slots):
        if mat is None or mat.get('HW08 wet ground'):
            continue
        shader = _bsdf(mat)
        if shader is None:
            continue
        tree = mat.node_tree
        pos, *_ = _coords(tree)
        stretched = _vector(tree, 'MULTIPLY', pos, (.71, 1.38, 1.))
        patch = _ramp(tree, _noise(tree, stretched, .92), .38, .65, .17, .91)
        rough = shader.inputs['Roughness']
        # Keep the ORM signal, even in the wettest parts, rather than editing
        # the unconnected default socket of a textured material.
        wet_factor = _ramp(tree, patch, 0., 1., .91, .24)
        _wire(tree, _math(tree, 'MAXIMUM', .11, _math(tree, 'MULTIPLY', _previous(rough), wet_factor)), rough)
        coat = shader.inputs['Coat Weight']
        film = _math(tree, 'MULTIPLY', patch, .58)
        _wire(tree, _math(tree, 'MAXIMUM', _previous(coat), film), coat)
        shader.inputs['Coat Roughness'].default_value = .19
        mat['HW08 wet ground'] = True
        changed.append(mat)
    return changed


def _lamp_finishes(source):
    for slot in source.material_slots:
        mat = slot.material
        shader = _bsdf(mat)
        if mat.name.startswith('street_lamp_01_glass'):
            # Retain imported glass color/alpha while reducing specular glare.
            tree = mat.node_tree
            rough = shader.inputs['Roughness']
            _wire(tree, _math(tree, 'MAXIMUM', _previous(rough), .23), rough)
            shader.inputs['Transmission Weight'].default_value = .24
            shader.inputs['Emission Color'].default_value = (1., .64, .30, 1.)
            shader.inputs['Emission Strength'].default_value = .12
        elif mat.name.startswith('street_lamp_01_bulb'):
            strength = shader.inputs['Emission Strength']
            for link in list(strength.links):
                mat.node_tree.links.remove(link)
            shader.inputs['Emission Color'].default_value = (1., .71, .40, 1.)
            strength.default_value = 1.65


def lantern(kits, xy):
    """Instance the full textured artist lamp; return (mesh parts, external light)."""
    source = _model(_root(kits), 'street_lamp_01')
    if not source.get('HW08 frosted'):
        _lamp_finishes(source)
        source['HW08 frosted'] = True
    # The stock artist model already has a nominal 12 cm stem. Keep its cast-iron
    # foot, shaft, lantern, cage, glasses and bulb; do not stack a second stem.
    x, y = xy[:2]
    col = bpy.context.scene.collection
    lamp = kit.instance(source, col)
    del lamp['HW08 source model']
    lamp.name = 'hw08_street_lamp_01'
    lamp.matrix_world = Matrix.Translation((x, y, 0.)) @ source.matrix_world
    data = bpy.data.lights.new('hw08_lamp_pool', 'SPOT')
    data.color = (1., .69, .40)
    data.energy = 840.
    data.shadow_soft_size = .15
    data.spot_size = math.radians(112.)
    data.spot_blend = .72
    light = bpy.data.objects.new(data.name, data)
    col.objects.link(light)
    # The outlet sits outside both the housing and shaft; slight streetward
    # aim prevents the native opaque bowl from intercepting the warm pool.
    light.location = (x, y - .235, 3.035)
    light.rotation_euler = Vector((0., -.16, -1.)).to_track_quat('-Z', 'Y').to_euler()
    return [lamp], light
