"""Build the Hollow Watch street in Blender from layout v2.

Layout v2 is physically correct: five terraced houses on a 20 m crescent, one per reel,
with every opening given as a world centre in metres. The rule is to build in metres
exactly as given and then place the camera, never to bend a wall to hit a quad. So this
script reads only metres out of the layout and treats the normalized quads purely as
something to verify afterwards.

Openings are cut with an exact boolean through a 0.4 m wall, so the reveal is real
geometry and is visible in every opening, as fix-03 requires. The script then checks
that the cut actually landed where the layout asked, by looking for mesh vertices at
each opening's four corners.

Run:
  blender --background --factory-startup --python-exit-code 1 \
    --python street_v2.py -- <layout.json> <outdir>
"""
import json
import math
import sys
from pathlib import Path

import bmesh
import bpy
import mathutils
from mathutils import Vector

WALL_T = 0.4          # fix-03: at least 0.4 m, visible in every opening
HOUSE_DEPTH = 8.0
EAVE_H = 6.3          # party wall eaves; the gable apex is RIDGE_H over the facade centre
RIDGE_H = 9.6
ROOM_D = 2.5
FLANK_PER_SIDE = 3    # houses beyond the five, so the street leaves the frame
CROW_STEPS = 3        # crow-stepped gable coping, the street's silhouette
RELIEF = 0.15         # how far a pilaster or string course stands proud of the wall


def argv():
    args = sys.argv[sys.argv.index('--') + 1:]
    return Path(args[0]), Path(args[1])


def to_blender(point):
    """three (x, y, z) -> blender (x, -z, y); proven in docs/CAMERA_MATCH.md."""
    x, y, z = point
    return Vector((x, -z, y))


def grey(name, value, roughness=0.9):
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    bsdf = material.node_tree.nodes.get('Principled BSDF')
    bsdf.inputs['Base Color'].default_value = (value, value, value, 1)
    bsdf.inputs['Roughness'].default_value = roughness
    return material


# Metres of world space one texture tile covers, per role. Brick courses are about 7 cm,
# and a 1K brick tile holds roughly a dozen of them, so a one metre tile reads at the
# right scale from twenty metres away.
TILE_M = {
    'brick': 1.6,
    'plaster': 2.4,
    'clapboard': 1.8,
    'cobblestone': 2.2,
    'slate': 1.4,
    'rusted_metal': 1.2,
}


def textured(name, role, library, tint=None, roughness_boost=0.0, normal_strength=1.0):
    """A PBR material from the CC0 library, box projected so no unwrapping is needed.

    The geometry here is generated boxes and prisms with no UVs. Rather than unwrap
    every one, the colour, roughness and normal maps are sampled from object coordinates
    with box projection, which tiles correctly on any axis-aligned face and keeps the
    scale in metres: a facade twice as wide gets twice as many brick courses instead of
    stretched ones.

    Falls back to flat grey when a map is missing, so a partial library still renders.
    """
    entry = library.get('sets', {}).get(role) if library else None
    if not entry:
        return grey(f'{name}_fallback', 0.42, 0.9)

    material = bpy.data.materials.new(name)
    material.use_nodes = True
    tree = material.node_tree
    bsdf = tree.nodes.get('Principled BSDF')
    bsdf.inputs['Roughness'].default_value = 0.85

    coords = tree.nodes.new('ShaderNodeTexCoord')
    mapping = tree.nodes.new('ShaderNodeMapping')
    scale = 1.0 / TILE_M.get(role, 2.0)
    mapping.inputs['Scale'].default_value = (scale, scale, scale)
    tree.links.new(coords.outputs['Object'], mapping.inputs['Vector'])

    def image_node(map_name, non_colour):
        path = library['dir'] / entry['maps'][map_name]['file']
        node = tree.nodes.new('ShaderNodeTexImage')
        node.image = bpy.data.images.load(str(path), check_existing=True)
        if non_colour:
            node.image.colorspace_settings.name = 'Non-Color'
        node.projection = 'BOX'
        node.projection_blend = 0.3
        node.extension = 'REPEAT'
        tree.links.new(mapping.outputs['Vector'], node.inputs['Vector'])
        return node

    maps = entry['maps']
    if 'color' in maps:
        colour = image_node('color', False)
        if tint:
            mix = tree.nodes.new('ShaderNodeMixRGB')
            mix.blend_type = 'MULTIPLY'
            mix.inputs['Fac'].default_value = 1.0
            mix.inputs['Color2'].default_value = (*tint, 1.0)
            tree.links.new(colour.outputs['Color'], mix.inputs['Color1'])
            tree.links.new(mix.outputs['Color'], bsdf.inputs['Base Color'])
        else:
            tree.links.new(colour.outputs['Color'], bsdf.inputs['Base Color'])
    if 'roughness' in maps:
        rough = image_node('roughness', True)
        if roughness_boost:
            adjust = tree.nodes.new('ShaderNodeMath')
            adjust.operation = 'ADD'
            adjust.inputs[1].default_value = roughness_boost
            adjust.use_clamp = True
            tree.links.new(rough.outputs['Color'], adjust.inputs[0])
            tree.links.new(adjust.outputs['Value'], bsdf.inputs['Roughness'])
        else:
            tree.links.new(rough.outputs['Color'], bsdf.inputs['Roughness'])
    if 'normal' in maps:
        normal = image_node('normal', True)
        normal_map = tree.nodes.new('ShaderNodeNormalMap')
        normal_map.inputs['Strength'].default_value = normal_strength
        tree.links.new(normal.outputs['Color'], normal_map.inputs['Color'])
        tree.links.new(normal_map.outputs['Normal'], bsdf.inputs['Normal'])
    return material


def load_library(root):
    """Read the CC0 set index written by tools/fetch-cc0-materials.py."""
    index = Path(root) / 'materials.json'
    if not index.exists():
        print(f'LIBRARY missing {index}, falling back to flat grey', flush=True)
        return None
    sets = json.loads(index.read_text(encoding='utf-8'))
    print(f'LIBRARY {len(sets)} CC0 sets from {index}', flush=True)
    return {'dir': Path(root), 'sets': sets}


def box(name, size, matrix, material):
    """An axis-aligned box of `size`, then placed by `matrix`."""
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.matrix_world = matrix
    obj.data.materials.append(material)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def prism(name, profile, y0, y1, matrix, material):
    """A polygon given in the house's local (x, z) plane, extruded from y0 to y1.

    The crow-stepped gable is concave, so the faces are triangulated before they reach
    the boolean solver rather than left as two concave n-gons.
    """
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    front = [bm.verts.new((x, y0, z)) for x, z in profile]
    back = [bm.verts.new((x, y1, z)) for x, z in profile]
    bm.faces.new(front)
    bm.faces.new(list(reversed(back)))
    count = len(profile)
    for i in range(count):
        j = (i + 1) % count
        bm.faces.new((front[i], back[i], back[j], front[j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.matrix_world = matrix
    obj.data.materials.append(material)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def gable_profile(width, eave, ridge, steps):
    """Crow-stepped gable outline in local (x, z), counter-clockwise from the base.

    A straight gable slant rises about a pixel per few columns, which the relief tool
    counts as zero silhouette steps by design. Crow steps are what a Baltic or Dutch
    harbour terrace actually has, and each riser is a measurable vertical jump.
    """
    half = width / 2
    tread = half / steps
    riser = (ridge - eave) / steps
    points = [(-half, 0.0), (half, 0.0), (half, eave)]
    x, z = half, eave
    for i in range(steps):
        z += riser
        points.append((x, z))
        x = half - (i + 1) * tread
        points.append((x, z))
    for px, pz in reversed(points[2:-1]):
        points.append((-px, pz))
    return points


def plain_profile(width, eave, ridge):
    """The same house without the steps, for the block the roof slabs cap."""
    half = width / 2
    return [(-half, 0.0), (half, 0.0), (half, eave), (0.0, ridge), (-half, eave)]


def house_matrix(center_m, yaw_deg, local=(0, 0, 0)):
    """House local space: +Z faces the camera, +X is facade right, origin on the facade."""
    rotation = mathutils.Matrix.Rotation(math.radians(yaw_deg), 4, 'Z')
    base = mathutils.Matrix.Translation(to_blender(center_m)) @ rotation
    return base @ mathutils.Matrix.Translation(Vector(local))


def cut(target, cutters):
    """Exact boolean difference, applied, so the result is real geometry."""
    for cutter in cutters:
        modifier = target.modifiers.new(name='cut', type='BOOLEAN')
        modifier.operation = 'DIFFERENCE'
        modifier.solver = 'EXACT'
        modifier.object = cutter
        cutter.hide_render = True
        cutter.hide_viewport = True
    bpy.context.view_layer.objects.active = target
    for modifier in list(target.modifiers):
        bpy.ops.object.modifier_apply(modifier=modifier.name)
    for cutter in cutters:
        bpy.data.objects.remove(cutter, do_unlink=True)


def build_house(spec, cells, materials, with_openings=True):
    """One terraced house, gable fronted, with the facade relief the street gate asks for.

    Local +Y runs INTO the building. The houses sit at +Y in Blender and the camera at
    the arc centre, so local -Y points at the camera. Structure therefore lives at
    positive local Y; the only things at negative local Y are relief, which is exactly
    what standing proud of the wall means. The facade's front face is local y = 0, the
    plane every world_center_m lies on, so the opening plane and the layout agree by
    construction.

    The roof used to be two slabs tilted about local X, which put their high edge on the
    facade plane: measured, that made reel 3's silhouette a constant 29 px across its
    whole width at a world height of 9.67 m, and for reel 1 that edge already sat at row
    2.5, so nothing above it could be in frame at all. The layout's own five point
    outline asks for a gable FRONTED house, apex over the facade centre and eaves at the
    party walls, which is what this builds, with a crow-stepped coping for the steps.
    """
    reel = spec.get('reel')
    width = spec['width_m']
    half = width / 2
    tag = f'r{reel}' if reel else f'flank{spec["yaw_deg"]:.0f}'
    parts = []

    def place(local):
        return house_matrix(spec['center_m'], spec['yaw_deg'], local)

    facade = prism(f'geo_facade_{tag}', gable_profile(width, EAVE_H, RIDGE_H, CROW_STEPS),
                   0.0, WALL_T, place((0, 0, 0)), materials['wall'])
    parts.append(facade)

    # Every opening is now cut in the one facade wall, including the top row, which the
    # gable pediment reaches: at the top of that opening the stepped profile is still
    # 1.16 m half width against the 0.65 m the opening needs.
    cutters = []
    if with_openings:
        for cell_id, cell in cells.items():
            if cell['reel'] != reel:
                continue
            w, h = cell['size_m']
            local_y = cell['world_center_m'][1]
            cutters.append(box(f'cut_{cell_id}', (w, WALL_T * 3, h),
                               place((0, WALL_T / 2, local_y)), materials['wall']))
    if cutters:
        cut(facade, cutters)

    # Body behind the facade, plain gable so the roof slabs cap it, and a room carved
    # out of it behind every opening.
    parts.append(prism(f'geo_body_{tag}', plain_profile(width, EAVE_H, RIDGE_H),
                       WALL_T, WALL_T + HOUSE_DEPTH, place((0, 0, 0)), materials['body']))

    # Roof: two slabs from a ridge running front to back over x = 0, down to the eaves
    # at both party walls. Ry(+pitch) takes local +X down, which is the right hand
    # slope; the slab is pushed out along its own normal so it caps the body.
    depth = WALL_T + HOUSE_DEPTH
    pitch = math.atan2(RIDGE_H - EAVE_H, half)
    slope = math.hypot(half, RIDGE_H - EAVE_H)
    for sign in (-1, 1):
        tilt = mathutils.Matrix.Rotation(sign * pitch, 4, 'Y')
        normal = Vector((sign * math.sin(pitch), 0.0, math.cos(pitch)))
        centre = Vector((sign * half / 2, depth / 2,
                         (EAVE_H + RIDGE_H) / 2)) + normal * 0.14
        parts.append(box(f'geo_roof_{tag}_{"left" if sign < 0 else "right"}',
                         (slope + 0.12, depth, 0.28), place(tuple(centre)) @ tilt,
                         materials['roof']))

    # A chimney stack on the lower crow step, at the facade plane so it is part of the
    # silhouette and not something hiding behind the ridge.
    step_top = EAVE_H + (RIDGE_H - EAVE_H) / CROW_STEPS
    parts.append(box(f'geo_chimney_{tag}', (0.40, 0.90, 1.85),
                     place((-half + 0.20, 0.40, step_top + 0.72)), materials['roof']))

    # Facade relief. Horizontal bands only cross two or three scanlines, so the relief
    # the measurement actually sees comes from the vertical pilasters, which every
    # scanline crosses. They sit between 1.17 m and 1.70 m from the facade centre, which
    # is outside the grown opening quads (1.125 m) and inside the party wall (1.745 m),
    # so they are measured as masonry rather than swallowed as a jamb.
    for side in (-1, 1):
        parts.append(box(f'geo_pilaster_in_{tag}_{side}', (0.18, RELIEF, EAVE_H),
                         place((side * half * 0.722, -RELIEF / 2, EAVE_H / 2)),
                         materials['wall']))
        parts.append(box(f'geo_pilaster_out_{tag}_{side}', (0.25, RELIEF, EAVE_H),
                         place((side * half * 0.903, -RELIEF / 2, EAVE_H / 2)),
                         materials['wall']))
        # Plinth flanking the ground floor opening, which runs to 0.15 m above the
        # street, so a full width plinth would stand in front of it.
        parts.append(box(f'geo_plinth_{tag}_{side}', (0.80, RELIEF + 0.03, 1.0),
                         place((side * half * 0.771, -(RELIEF + 0.03) / 2, 0.5)),
                         materials['wall']))
    # String courses in the two bands that carry no opening: 2.65 to 3.40 m and 5.20 to
    # 6.30 m, so these can run the full width without blocking a window.
    for level in (3.05, 5.75):
        parts.append(box(f'geo_string_{tag}_{int(level * 100)}', (width, RELIEF, 0.22),
                         place((0, -RELIEF / 2, level)), materials['wall']))
    # Downpipe, pushed clear of the outer pilaster it now shares a column with.
    parts.append(box(f'geo_downpipe_{tag}', (0.12, 0.12, EAVE_H),
                     place((half - 0.08, -0.21, EAVE_H / 2)), materials['metal']))
    return {'parts': parts}


def build_rooms(spec, cells, materials, body):
    """Carve a shallow room behind each opening, and put the light group's lamp in it.

    The room is cut out of the house body rather than placed inside it. A box sitting
    inside a solid block is still inside a solid block: the lamp is then embedded in
    geometry and no light reaches the opening, which is what made the first render
    black. Every row carves from the same body now that the facade is a full gable
    wall, so the top row is a gable window and not a bolted-on dormer.
    """
    made = []
    cuts = []
    for cell_id, cell in cells.items():
        if cell['reel'] != spec['reel']:
            continue
        w, h = cell['size_m']
        local_y = cell['world_center_m'][1]
        depth = ROOM_D
        cuts.append(box(f'cut_room_{cell_id}', (w + 0.6, depth, h + 0.5),
                        house_matrix(spec['center_m'], spec['yaw_deg'],
                                     (0, WALL_T + depth / 2 - 0.02, local_y)),
                        materials['room']))
        lamp_data = bpy.data.lights.new(f'lamp_{cell_id}', type='POINT')
        # Sized so no window clips: the first pass peaked at 0.9996, pure white.
        lamp_data.energy = 150.0
        lamp_data.color = (1.0, 0.72, 0.42)
        lamp_data.shadow_soft_size = 0.18
        lamp = bpy.data.objects.new(f'lamp_{cell_id}', lamp_data)
        lamp.matrix_world = house_matrix(spec['center_m'], spec['yaw_deg'],
                                         (0, WALL_T + depth * 0.6, local_y + 0.2))
        bpy.context.scene.collection.objects.link(lamp)
        made.append(lamp)
    if cuts:
        cut(body, cuts)
    return made


def build_street(layout_mode, materials):
    """Cobbles as an annulus under the crescent, wide enough to leave the frame."""
    street = layout_mode['street']
    radius = street['radius_m']
    mesh = bpy.data.meshes.new('geo_street')
    bm = bmesh.new()
    inner_r, outer_r = 1.5, radius + 2.0
    steps = 96
    span = math.radians(150)
    ring_in, ring_out = [], []
    for i in range(steps + 1):
        angle = -span / 2 + span * i / steps
        # The crescent opens toward -Z in three, and to_blender maps (x, y, z) to
        # (x, -z, y), so three -Z becomes Blender +Y. An earlier comment here claimed
        # -Y and the sweep followed it, which put the entire cobbled street behind the
        # camera: world bounds ran Y -22.0 to -0.39 while every facade sits at Y +18.79
        # to +20. The street rendered as a black void and it was blamed on normals, on
        # the world, and on lamp energy before anyone printed the bounds.
        direction = Vector((math.sin(angle), math.cos(angle), 0))
        ring_in.append(bm.verts.new(direction * inner_r))
        ring_out.append(bm.verts.new(direction * outer_r))
    for i in range(steps):
        bm.faces.new((ring_in[i], ring_in[i + 1], ring_out[i + 1], ring_out[i]))
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new('geo_street', mesh)
    obj.data.materials.append(materials['cobble'])
    bpy.context.scene.collection.objects.link(obj)
    # Print the extent, because the ground has twice looked like a lighting problem when
    # the question was whether it is even in shot. Compare against the camera below.
    corners = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
    lo = [round(min(c[i] for c in corners), 2) for i in range(3)]
    hi = [round(max(c[i] for c in corners), 2) for i in range(3)]
    print(f'GROUND geo_street inner_r {inner_r} outer_r {outer_r:.1f} '
          f'span {math.degrees(span):.0f} deg, world bounds {lo} to {hi}, '
          f'material {materials["cobble"].name}', flush=True)
    return obj


def build_night_world(scene):
    """An explicit night sky, because the factory default is a light grey dome.

    With no world set, Blender lights the whole scene with a uniform grey ambient. That
    is why the cobbles came out exactly the same colour as the sky and the street read as
    an empty void: the ground was not dark, it was flat lit by a default nobody chose.
    A dark sky makes the lamps the only real light, which is the point of the set.
    """
    world = bpy.data.worlds.new('night')
    world.use_nodes = True
    tree = world.node_tree
    tree.nodes.clear()
    output = tree.nodes.new('ShaderNodeOutputWorld')
    background = tree.nodes.new('ShaderNodeBackground')
    # A gradient so the sky is darkest overhead and lifts a little at the horizon, which
    # is what a sea haze under a moon does and what separates the rooflines.
    gradient = tree.nodes.new('ShaderNodeTexGradient')
    gradient.gradient_type = 'EASING'
    mapping = tree.nodes.new('ShaderNodeMapping')
    mapping.inputs['Rotation'].default_value = (math.radians(90), 0, 0)
    mapping.inputs['Location'].default_value = (0, 0, 0.5)
    mapping.inputs['Scale'].default_value = (1, 1, 0.5)
    coords = tree.nodes.new('ShaderNodeTexCoord')
    ramp = tree.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].color = (0.004, 0.008, 0.016, 1)
    ramp.color_ramp.elements[1].color = (0.030, 0.045, 0.065, 1)
    tree.links.new(coords.outputs['Generated'], mapping.inputs['Vector'])
    tree.links.new(mapping.outputs['Vector'], gradient.inputs['Vector'])
    tree.links.new(gradient.outputs['Fac'], ramp.inputs['Fac'])
    tree.links.new(ramp.outputs['Color'], background.inputs['Color'])
    background.inputs['Strength'].default_value = 1.0
    tree.links.new(background.outputs['Background'], output.inputs['Surface'])
    scene.world = world
    return world


def recalculate_normals():
    """Make every generated face point outward, and every open sheet point up.

    Two separate problems, measured rather than assumed.

    A closed solid has an inside, so `recalc_face_normals` can orient it. An open sheet
    does not, so the same call picks a side arbitrarily, and it picked down: the cobbled
    street came out with all 96 faces at (0, 0, -1) and the roof slopes at z -0.884.
    With the moon arriving from (0.439, -0.628, 0.643) the ground's lit side was its
    underside, which is why the street rendered as a black void and one gable read as a
    black triangle. Blanket recalculation alone does not fix this and is what hid it.

    So: recalculate, then for sheets that are not closed, flip any whose area weighted
    normal points downward. Ground and roofs are the only open sheets here and up is
    right for both.
    """
    fixed, flipped = 0, []
    for obj in bpy.context.scene.objects:
        if obj.type != 'MESH' or not obj.name.startswith('geo_'):
            continue
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        closed = all(len(edge.link_faces) == 2 for edge in bm.edges)
        if not closed and bm.faces:
            average = Vector((0, 0, 0))
            for face in bm.faces:
                average += face.normal * face.calc_area()
            if average.z < 0:
                bmesh.ops.reverse_faces(bm, faces=bm.faces)
                flipped.append(obj.name)
        bm.to_mesh(obj.data)
        bm.free()
        obj.data.update()
        fixed += 1
    print(f'NORMALS recalculated on {fixed} generated meshes, '
          f'{len(flipped)} open sheets flipped up: {sorted(flipped)[:6]}', flush=True)
    return fixed


def emissive(name, colour, strength):
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    tree = material.node_tree
    tree.nodes.clear()
    out = tree.nodes.new('ShaderNodeOutputMaterial')
    emit = tree.nodes.new('ShaderNodeEmission')
    emit.inputs['Color'].default_value = (*colour, 1.0)
    emit.inputs['Strength'].default_value = strength
    tree.links.new(emit.outputs['Emission'], out.inputs['Surface'])
    return material


def build_street_lamps(spec, materials):
    """Harbour gas lamps on the near side of the crescent, as their own light group.

    fix-03 asks for warm pools under each street lamp. They are separate from the room
    lamps because the runtime flickers them together, so they share one light group.

    The point light hangs BELOW the lantern housing, not inside it. Inside a solid box
    the light is trapped and the whole group contributes nothing: the first version
    peaked at 0.0042, which is indistinguishable from black.
    """
    street = spec['street']
    radius = street['radius_m']
    glass = emissive('mat_lamp_glass', (1.0, 0.72, 0.4), 4.0)
    made = []
    for index, yaw_deg in enumerate((-26.0, 26.0)):
        angle = math.radians(yaw_deg)
        # Stand them inside the arc, between the houses and the camera.
        stand = radius - 5.5
        centre = Vector((stand * math.sin(-angle), stand * math.cos(angle), 0.0))
        base = house_matrix([centre.x, 0.0, -centre.y], yaw_deg)
        for name, size, offset, material in (
            ('post', (0.16, 0.16, 3.4), (0, 0, 1.7), materials['metal']),
            ('arm', (0.1, 0.9, 0.1), (0, -0.4, 3.35), materials['metal']),
            ('lantern', (0.42, 0.42, 0.62), (0, -0.78, 3.05), glass),
        ):
            made.append(box(f'geo_streetlamp{index}_{name}', size,
                            base @ mathutils.Matrix.Translation(Vector(offset)), material))
        light_data = bpy.data.lights.new(f'streetlamp{index}', type='POINT')
        # Raised from 220 W, where the lamp delivered nothing at ground distance. 2500 W
        # was tried and washed the facades out: opening contrast fell from 5.79x to
        # 2.54x, so the lamps light the walls long before they light the cobbles.
        light_data.energy = 700.0
        light_data.color = (1.0, 0.68, 0.36)
        light_data.shadow_soft_size = 0.22
        light = bpy.data.objects.new(f'streetlamp{index}', light_data)
        light.matrix_world = base @ mathutils.Matrix.Translation(Vector((0, -0.78, 2.6)))
        bpy.context.scene.collection.objects.link(light)
        made.append(light)
    return made


def export_shadow_proxy(path):
    """The street as a GLB for live contact shadows in the runtime.

    The whole street is already low poly, so the proxy is the street: walls, ground,
    sills and roofs, with the cut-out cutters and the lights left behind.
    """
    for obj in bpy.context.scene.objects:
        obj.select_set(obj.type == 'MESH' and obj.name.startswith('geo_'))
    bpy.ops.export_scene.gltf(filepath=str(path), export_format='GLB',
                              use_selection=True, export_apply=True,
                              export_yup=True, export_materials='NONE',
                              export_normals=True, export_texcoords=False)
    return path


def make_camera(spec, name, canvas):
    data = bpy.data.cameras.new(name)
    obj = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = to_blender(spec['position_m'])
    obj.rotation_euler = (math.radians(90 + spec['pitch_deg']), 0.0, math.radians(spec['yaw_deg']))
    data.sensor_fit = 'VERTICAL'
    data.sensor_height = 24.0
    data.lens = (data.sensor_height / 2) / math.tan(math.radians(spec['vfov_deg']) / 2)
    # Measured conversion, docs/CAMERA_MATCH.md: one unit of shift is the render height
    # on both axes under a vertical fit, shift_x runs negative, shift_y runs positive.
    shift_x, shift_y = spec['lens_shift_normalized']
    data.shift_x = -shift_x * spec['aspect']
    data.shift_y = shift_y
    data.clip_end = 300.0
    return obj


def verify_openings(cells, houses, report):
    """Every opening corner must exist as a vertex in its own wall, or the cut missed."""
    missing = []
    for cell_id, cell in cells.items():
        spec = houses[cell['reel']]
        # Every opening, including the gable one, is cut in the single facade wall.
        targets = [t for t in [bpy.data.objects.get(f'geo_facade_r{cell["reel"]}')] if t]
        w, h = cell['size_m']
        local_y = cell['world_center_m'][1]
        base = house_matrix(spec['center_m'], spec['yaw_deg'])
        worst = float('inf')
        for target in targets:
            points = [target.matrix_world @ v.co for v in target.data.vertices]
            gap = 0.0
            for sx in (-1, 1):
                for sy in (-1, 1):
                    want = base @ Vector((sx * w / 2, 0.0, local_y + sy * h / 2))
                    gap = max(gap, min((p - want).length for p in points))
            worst = min(worst, gap)
        report.append({'cell': cell_id, 'worst_corner_gap_m': worst})
        if worst > 0.01:
            missing.append((cell_id, round(worst, 4)))
    return missing


def main():
    layout_path, outdir = argv()
    outdir.mkdir(parents=True, exist_ok=True)
    layout = json.loads(layout_path.read_text(encoding='utf-8'))
    mode = '16x9'
    spec = layout[mode]

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES' if 'CYCLES' in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items.keys() else 'BLENDER_EEVEE'
    library = load_library(sys.argv[sys.argv.index('--') + 3]
                           if len(sys.argv) > sys.argv.index('--') + 3
                           else 'C:/Users/Garza/AppData/Local/hermes/cache/scratch/hw-cc0')
    materials = {
        # Real CC0 PBR, box projected in metres. These were already wired into the
        # three.js runtime but not into the scene that renders the plate, which is why
        # every plate so far read as grey slabs with lit rectangles in them.
        'wall': textured('mat_wall', 'brick', library, normal_strength=1.4),
        'body': textured('mat_body', 'plaster', library, tint=(0.52, 0.55, 0.54)),
        'roof': textured('mat_roof', 'slate', library, tint=(0.46, 0.49, 0.54),
                         normal_strength=1.2),
        'metal': textured('mat_metal', 'rusted_metal', library, tint=(0.38, 0.38, 0.40)),
        'room': textured('mat_room', 'plaster', library, tint=(0.78, 0.66, 0.52),
                         roughness_boost=0.1),
        'cobble': textured('mat_cobble', 'cobblestone', library, tint=(0.62, 0.65, 0.68),
                           normal_strength=1.6),
    }

    houses = {h['reel']: h for h in spec['houses']}
    for house in spec['houses']:
        build_house(house, spec['cells'], materials)
        build_rooms(house, spec['cells'], materials,
                    bpy.data.objects[f'geo_body_r{house["reel"]}'])

    # Flanking houses continue the crescent past the playfield on both sides.
    street = spec['street']
    step = street['house_step_deg']
    radius = street['radius_m']
    for side in (-1, 1):
        for i in range(1, FLANK_PER_SIDE + 1):
            yaw = side * (step * (2 + i))
            angle = math.radians(yaw)
            centre = [radius * math.sin(-angle), 0.0, -radius * math.cos(angle)]
            build_house({'center_m': centre, 'yaw_deg': yaw, 'width_m': 3.49},
                        {}, materials, with_openings=False)

    build_street(spec, materials)
    build_street_lamps(spec, materials)

    # Moon key with soft shadows. The facades face the camera, so the key has to travel
    # from the camera side toward them; a sun aimed the other way backlights every
    # facade into silhouette, which is what the first render showed.
    sun_data = bpy.data.lights.new('moon', type='SUN')
    sun_data.energy = 0.55
    sun_data.color = (0.62, 0.74, 1.0)
    sun_data.angle = math.radians(2.5)
    sun = bpy.data.objects.new('moon', sun_data)
    sun.rotation_euler = (math.radians(50), 0.0, math.radians(35))
    scene.collection.objects.link(sun)
    build_night_world(scene)
    recalculate_normals()

    cameras = {m: make_camera(layout[m]['camera'], f'cam_stop_{m}', layout[m]['canvas'])
               for m in ('16x9', '9x16')}

    corner_report = []
    missing = verify_openings(spec['cells'], houses, corner_report)
    triangles = 0
    for obj in scene.objects:
        if obj.type == 'MESH':
            obj.data.calc_loop_triangles()
            triangles += len(obj.data.loop_triangles)

    blend = outdir / 'street_v2.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(blend))
    proxy = export_shadow_proxy(outdir / 'shadow_proxy.glb')
    print(f'PROXY {proxy} {proxy.stat().st_size} bytes', flush=True)

    report = {
        'blender': bpy.app.version_string, 'engine': scene.render.engine,
        'triangles': triangles,
        'meshes': sum(1 for o in scene.objects if o.type == 'MESH'),
        'lights': sum(1 for o in scene.objects if o.type == 'LIGHT'),
        'wall_thickness_m': WALL_T, 'eave_m': EAVE_H, 'ridge_m': RIDGE_H,
        'crow_steps': CROW_STEPS, 'relief_m': RELIEF,
        'flank_houses_per_side': FLANK_PER_SIDE,
        'opening_corners': corner_report,
        'opening_cuts_missing': missing,
        'shadow_proxy': 'shadow_proxy.glb',
        'street_lamps': sum(1 for o in scene.objects if o.name.startswith('streetlamp')),
        'cameras': {m: {'lens': c.data.lens, 'shift_x': c.data.shift_x, 'shift_y': c.data.shift_y,
                        'location': list(c.location)} for m, c in cameras.items()},
        'blend': str(blend),
    }
    (outdir / 'street-v2-report.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    print(f'STREET triangles {triangles} meshes {report["meshes"]} lights {report["lights"]}', flush=True)
    print(f'CUTS missing {len(missing)} worst_corner_gap '
          f'{max((r["worst_corner_gap_m"] for r in corner_report), default=0):.6f} m', flush=True)
    print(f'BLEND {blend}', flush=True)
    if missing:
        raise SystemExit(f'opening cuts missed: {missing}')


if __name__ == '__main__':
    main()
