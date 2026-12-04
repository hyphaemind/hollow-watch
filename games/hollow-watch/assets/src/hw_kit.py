"""Shared assembly library for Hollow Watch: real Megascans kit pieces, nothing scaled.

Both the test house and the full street are built from this, so a fix lands in one place
instead of drifting between two scripts. Everything here is placement, rotation and
material wiring of artist geometry; no kit piece is ever resized.

Measured facts this module relies on, all produced by tools in this repo rather than
assumed:

* `tools/kit_sheet.py` rendered a labelled contact sheet, which is where the piece
  indices come from.
* `tools/measure_openings.py` raycast the pieces: the ground floor wall plane sits
  0.22 m behind its bounding box front, the brick first floor 0.06 m. Aligning bounding
  boxes instead of these planes buries the brick inside the stone.
* A y-band profile of the roof kit showed the mansard rising from 1.11 m at the front to
  5.50 m at the back, so the pieces import already facing the street. The earlier
  "roof overhangs and sits on a ledge" was not a flipped piece: the roof's front lip
  landed 0.05 m PROUD of the cornice. Here the cornice projects 0.25 m forward of the
  wall and the roof sits behind its outer face, which is how the two actually meet.
"""
import glob
import math
from pathlib import Path

import bpy
import mathutils
from mathutils import Vector

# ---------------------------------------------------------------- measured dimensions
GROUND_H = 4.00
FIRST_H = 3.50
CORNICE_H = 0.52
ROOF_BASE = GROUND_H + FIRST_H + CORNICE_H      # 8.02 m
CORNICE_PROJECTION = 0.25                        # how far the cornice oversails the wall
WALL_PLANE = {'ground': 0.22, 'first': 0.06}

DOOR = {'size_m': (2.36, 3.28), 'centre_z': 1.64}
WINDOW = {'size_m': (1.28, 1.96), 'centre_z': GROUND_H + 1.78}
DORMER = {'size_m': (1.76, 1.44), 'centre_z': ROOF_BASE + 2.00}

GROUND_MODULES = {0: 5.00, 1: 4.00, 2: 4.00, 3: 0.50, 4: 1.24, 5: 0.82}
FIRST_MODULES = {0: 2.00, 1: 2.00, 2: 0.56, 3: 0.87, 4: 0.50}
TRIM_MODULES = {0: 0.50, 1: 1.13, 2: 0.95, 3: 3.00}
ROOF_MODULES = {0: 3.50, 1: 2.00, 2: 0.50, 3: 5.50, 4: 5.08}

KIT_DIR = {
    'ground': 'modular_building_ground_floor_kit',
    'first': 'modular_building_1st_floor_kit',
    'trim': 'modular_building_trim_kit',
    'roof': 'modular_building_roof_kit',
    'cobble': 'street_cobblestone',
    'decal': 'industrial_decal_leak_02',
}


def import_kit(path):
    """Import a glTF and return its meshes in a stable order."""
    before = set(bpy.context.scene.objects)
    files = sorted(glob.glob(str(Path(path) / '*.gltf'))
                   or glob.glob(str(Path(path) / '*.glb')))
    if not files:
        raise SystemExit(f'no glTF under {path}')
    bpy.ops.import_scene.gltf(filepath=files[0])
    fresh = [o for o in bpy.context.scene.objects
             if o not in before and o.type == 'MESH']
    return sorted(fresh, key=lambda o: o.name)


def load_kits(megascans):
    """Import every kit once; houses are built from linked copies of these."""
    megascans = Path(megascans)
    kits = {name: import_kit(megascans / folder) for name, folder in KIT_DIR.items()}
    for piece in (p for pieces in kits.values() for p in pieces):
        piece.hide_render = True
        piece.hide_viewport = True
    return kits


def bbox(obj):
    corners = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
    return (Vector((min(c.x for c in corners), min(c.y for c in corners),
                    min(c.z for c in corners))),
            Vector((max(c.x for c in corners), max(c.y for c in corners),
                    max(c.z for c in corners))))


def instance(source, collection=None):
    """A render-visible linked copy: same mesh data, own transform, no extra memory."""
    copy = source.copy()
    copy.data = source.data
    copy.hide_render = False
    copy.hide_viewport = False
    (collection or bpy.context.scene.collection).objects.link(copy)
    return copy


def place(obj, x_left, y_front, z_base, rotation_z=0.0):
    """Position a piece by its left edge, front face and base. Rigid transform only."""
    if rotation_z:
        pivot = bbox(obj)
        centre = (pivot[0] + pivot[1]) / 2
        obj.matrix_world = (
            mathutils.Matrix.Translation(centre)
            @ mathutils.Matrix.Rotation(math.radians(rotation_z), 4, 'Z')
            @ mathutils.Matrix.Translation(-centre) @ obj.matrix_world)
    low, _ = bbox(obj)
    obj.matrix_world = mathutils.Matrix.Translation(
        Vector((x_left - low.x, y_front - low.y, z_base - low.z))) @ obj.matrix_world
    return obj


# --------------------------------------------------------------------------- materials
def stone_material(name, colour, roughness=0.86, metallic=0.0):
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    principled = next(n for n in material.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    principled.inputs['Base Color'].default_value = (*colour, 1.0)
    principled.inputs['Roughness'].default_value = roughness
    principled.inputs['Metallic'].default_value = metallic
    return material


def emission_material(name, colour, strength):
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    nodes = material.node_tree.nodes
    emission = nodes.new('ShaderNodeEmission')
    emission.inputs['Color'].default_value = (*colour, 1.0)
    emission.inputs['Strength'].default_value = strength
    output = next(n for n in nodes if n.type == 'OUTPUT_MATERIAL')
    material.node_tree.links.new(emission.outputs['Emission'], output.inputs['Surface'])
    return material


def wire_decal_alpha(material, fade=0.22):
    """Make the leak decal a real decal: use its opacity and fade its edges.

    The scan ships one `_B_O` texture - base colour in RGB, opacity in alpha - and the
    glTF import leaves the material opaque, which is why the first pass stamped a hard
    dark rectangle across the windows. This connects the alpha channel AND multiplies it
    by a soft window on UV so the rectangle's edges dissolve instead of cutting.
    """
    material.blend_method = 'BLEND'
    if hasattr(material, 'shadow_method'):
        material.shadow_method = 'HASHED'
    tree = material.node_tree
    nodes, links = tree.nodes, tree.links
    principled = next((n for n in nodes if n.type == 'BSDF_PRINCIPLED'), None)
    image_node = next((n for n in nodes if n.type == 'TEX_IMAGE' and n.image), None)
    if principled is None or image_node is None:
        return False

    coord = nodes.new('ShaderNodeTexCoord')
    split = nodes.new('ShaderNodeSeparateXYZ')
    links.new(coord.outputs['UV'], split.inputs['Vector'])

    def window(channel):
        """1 in the middle of the decal, ramping to 0 within `fade` of either edge."""
        near = nodes.new('ShaderNodeMapRange')
        near.inputs['From Min'].default_value = 0.0
        near.inputs['From Max'].default_value = fade
        near.clamp = True
        links.new(channel, near.inputs['Value'])
        far = nodes.new('ShaderNodeMapRange')
        far.inputs['From Min'].default_value = 1.0 - fade
        far.inputs['From Max'].default_value = 1.0
        far.inputs['To Min'].default_value = 1.0
        far.inputs['To Max'].default_value = 0.0
        far.clamp = True
        links.new(channel, far.inputs['Value'])
        combine = nodes.new('ShaderNodeMath')
        combine.operation = 'MULTIPLY'
        links.new(near.outputs['Result'], combine.inputs[0])
        links.new(far.outputs['Result'], combine.inputs[1])
        return combine.outputs['Value']

    both = nodes.new('ShaderNodeMath')
    both.operation = 'MULTIPLY'
    links.new(window(split.outputs['X']), both.inputs[0])
    links.new(window(split.outputs['Y']), both.inputs[1])

    final = nodes.new('ShaderNodeMath')
    final.operation = 'MULTIPLY'
    links.new(image_node.outputs['Alpha'], final.inputs[0])
    links.new(both.outputs['Value'], final.inputs[1])
    links.new(final.outputs['Value'], principled.inputs['Alpha'])
    return True


# ------------------------------------------------------------------------------ house
def build_house(kits, x_left, recipe, facade_y=0.0, lit_rows=('r1',), room_dim=0.3,
                decals=True, name='house'):
    """Assemble one terrace house from whole kit modules.

    `recipe` carries the module index lists per course. Rooms go BEHIND the glass and
    the door, never inside the opening: the door leaf is the reel cell and has to stay
    visible and lit, and a box in the doorway is what hid it last time.
    """
    objects = []
    width = sum(GROUND_MODULES[i] for i in recipe['ground'])

    cursor = x_left
    for index in recipe['ground']:
        piece = place(instance(kits['ground'][index]), cursor,
                      facade_y - WALL_PLANE['ground'], 0.0)
        piece.name = f'{name}_ground_{index}'
        objects.append(piece)
        cursor += GROUND_MODULES[index]

    cursor = x_left
    for index in recipe['first']:
        piece = place(instance(kits['first'][index]), cursor,
                      facade_y - WALL_PLANE['first'], GROUND_H)
        piece.name = f'{name}_first_{index}'
        objects.append(piece)
        cursor += FIRST_MODULES[index]

    # The cornice oversails the wall; the roof then sits behind its outer face.
    cursor = x_left
    for index in recipe['trim']:
        piece = place(instance(kits['trim'][index]), cursor,
                      facade_y - CORNICE_PROJECTION, GROUND_H + FIRST_H)
        piece.name = f'{name}_trim_{index}'
        objects.append(piece)
        cursor += TRIM_MODULES[index]

    cursor = x_left
    for index in recipe['roof']:
        piece = place(instance(kits['roof'][index]), cursor, facade_y, ROOF_BASE)
        piece.name = f'{name}_roof_{index}'
        objects.append(piece)
        cursor += ROOF_MODULES[index]

    objects += house_shell(x_left, width, facade_y, name)
    import hw_rooms08
    objects += hw_rooms08.build(objects, name, lit_rows, room_dim)
    if decals:
        import hw_look08
        import zlib
        style = int(name[4:]) if name.startswith('reel') and name[4:].isdigit() else {'hero': 0, 'left': 3, 'right': 4}.get(name, zlib.crc32(name.encode()) % 5)
        objects += hw_look08.style_house(kits, objects, x_left, width, facade_y, name, recipe, style) or []
    return objects, width


def house_shell(x_left, width, facade_y, name, depth=5.05):
    """Party walls, back wall and floor plates, clad in the kit's own stone colours.

    No surface may render flat black, so these are a dark but lit stone rather than an
    untextured box, and in the terrace they are hidden by the neighbours anyway.
    """
    stone = bpy.data.materials.get('mat_shell') \
        or stone_material('mat_shell', (0.075, 0.069, 0.061), roughness=0.9)
    made = []
    for suffix, centre, size in (
        ('party_l', (x_left - 0.08, facade_y + depth / 2, ROOF_BASE / 2),
         (0.16, depth, ROOF_BASE)),
        ('party_r', (x_left + width + 0.08, facade_y + depth / 2, ROOF_BASE / 2),
         (0.16, depth, ROOF_BASE)),
        ('back', (x_left + width / 2, facade_y + depth, ROOF_BASE / 2),
         (width, 0.2, ROOF_BASE)),
        # Floor plates only: the doorway and the window reveals stay clear.
        ('plate_first', (x_left + width / 2, facade_y + depth / 2 + 0.9, GROUND_H),
         (width, depth - 1.8, 0.2)),
        ('plate_roof', (x_left + width / 2, facade_y + depth / 2 + 0.9, ROOF_BASE),
         (width, depth - 1.8, 0.2)),
    ):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=centre)
        box = bpy.context.active_object
        box.name = f'{name}_{suffix}'
        box.scale = size              # a plain built element, not a kit piece
        bpy.ops.object.transform_apply(scale=True)
        box.data.materials.append(stone)
        made.append(box)
    return made


def house_rooms(x_left, width, facade_y, lit_rows, room_dim, name, rng=None):
    """A real room behind every opening, sized so it stays inside the building.

    Two defects drove this rewrite.

    * **Glowing paper.** A big emissive back wall fills the opening with one flat value,
      which is exactly what a lit window should not look like. Here the light comes from
      a SMALL warm lamp card plus a 2700 K point light, so it falls off across the back
      wall and leaves the reveal and the glazing bars readable, and a curtain and a
      furniture silhouette break the light up.
    * **Dormer boxes poking through the roof.** The mansard curves back as it rises, so
      a room box offset from the FACADE plane leaves the roof entirely. The dormer room
      is therefore placed relative to the dormer window itself and kept shallow enough
      to sit inside the dormer cheek: the y-band profile of roof piece [0] shows the
      dormer volume reaching only about 1.0 m back from the front before the slope takes
      over, so r0 gets a 0.72 m deep room against 1.55 m for the storeys below.
    """
    rng = rng or random.Random(hash(name) & 0xffff)
    made = []
    spec = (
        ('r2', x_left + width / 2, DOOR['centre_z'], min(2.3, width - 0.9), 2.6, 1.55),
        ('r1', x_left + width / 4, WINDOW['centre_z'], 1.55, 1.85, 1.55),
        ('r0', x_left + width / 2, DORMER['centre_z'], 1.5, 1.2, 0.72),
    )
    for row, x_centre, z_centre, room_w, room_h, depth in spec:
        lit = row in lit_rows
        level = 1.0 if lit else room_dim
        back_y = facade_y + depth
        dark = stone_material(f'mat_{name}_{row}_walls', (0.020, 0.017, 0.014), 0.95)
        # Back wall is a surface, not a light: it is LIT by the lamp in front of it.
        for suffix, centre, size, material in (
            ('back', (x_centre, back_y, z_centre), (room_w, 0.06, room_h),
             stone_material(f'mat_{name}_{row}_back', (0.085, 0.062, 0.040), 0.92)),
            ('top', (x_centre, facade_y + depth / 2, z_centre + room_h / 2),
             (room_w, depth, 0.05), dark),
            ('bottom', (x_centre, facade_y + depth / 2, z_centre - room_h / 2),
             (room_w, depth, 0.05), dark),
            ('left', (x_centre - room_w / 2, facade_y + depth / 2, z_centre),
             (0.05, depth, room_h), dark),
            ('right', (x_centre + room_w / 2, facade_y + depth / 2, z_centre),
             (0.05, depth, room_h), dark),
        ):
            bpy.ops.mesh.primitive_cube_add(size=1.0, location=centre)
            box = bpy.context.active_object
            box.name = f'{name}_{row}_{suffix}'
            box.scale = size
            bpy.ops.object.transform_apply(scale=True)
            box.data.materials.append(material)
            made.append(box)

        # The lamp itself: a small warm card set to one side and low, so the falloff
        # across the back wall reads as a room rather than a panel.
        lamp_x = x_centre + rng.choice((-1, 1)) * room_w * 0.26
        lamp_z = z_centre - room_h * 0.16
        bpy.ops.mesh.primitive_plane_add(size=1.0,
                                         location=(lamp_x, back_y - 0.1, lamp_z))
        card = bpy.context.active_object
        card.name = f'{name}_{row}_lampcard'
        card.rotation_euler = (math.radians(90), 0.0, 0.0)
        card.scale = (0.26, 0.3, 1.0)
        bpy.ops.object.transform_apply(scale=True)
        card.data.materials.append(emission_material(
            f'mat_{name}_{row}_lampcard', (1.0, 0.70, 0.36), 2.6 * level))
        made.append(card)

        light_data = bpy.data.lights.new(f'{name}_{row}_lamp', type='POINT')
        light_data.energy = (34.0 if row != 'r2' else 52.0) * level
        light_data.color = (1.0, 0.69, 0.42)             # about 2700 K
        light_data.shadow_soft_size = 0.12
        light_data.use_shadow = True
        light = bpy.data.objects.new(f'{name}_{row}_lamp', light_data)
        light.location = Vector((lamp_x, back_y - 0.22, lamp_z))
        bpy.context.scene.collection.objects.link(light)

        # A curtain down one side and a furniture silhouette, to break up the light.
        if rng.random() < 0.75:
            side = rng.choice((-1, 1))
            bpy.ops.mesh.primitive_cube_add(
                size=1.0, location=(x_centre + side * room_w * 0.34,
                                    facade_y + 0.16, z_centre + room_h * 0.05))
            curtain = bpy.context.active_object
            curtain.name = f'{name}_{row}_curtain'
            curtain.scale = (room_w * 0.3, 0.04, room_h * 0.86)
            bpy.ops.object.transform_apply(scale=True)
            curtain.data.materials.append(stone_material(
                f'mat_{name}_{row}_curtain', (0.10, 0.072, 0.048), 0.95))
            made.append(curtain)
        if rng.random() < 0.7:
            bpy.ops.mesh.primitive_cube_add(
                size=1.0, location=(x_centre + rng.uniform(-0.3, 0.3),
                                    back_y - 0.45,
                                    z_centre - room_h * 0.5 + room_h * 0.22))
            prop = bpy.context.active_object
            prop.name = f'{name}_{row}_furniture'
            prop.scale = (rng.uniform(0.4, 0.8), 0.28, room_h * 0.44)
            bpy.ops.object.transform_apply(scale=True)
            prop.data.materials.append(dark)
            made.append(prop)
    return made


def house_decals(kits, x_left, width, facade_y, recipe, name):
    """Drips under the sills and a grime band at the plinth. Never across glass.

    The decal is authored as a horizontal ground plane, so it is stood up with a rigid
    90 degree turn about X. Positions are chosen from the measured opening rectangles:
    a sill drip starts below the window bottom, and the plinth band sits under the door
    opening's base, so no decal can land on the door leaf or the glass.
    """
    source = kits['decal'][0]
    for material in (m for m in source.data.materials if m):
        wire_decal_alpha(material)
    window_bottom = WINDOW['centre_z'] - WINDOW['size_m'][1] / 2
    spots = [
        (x_left + width / 4, window_bottom - 1.05),
        (x_left + 3 * width / 4, window_bottom - 1.25),
        (x_left + width / 2, 0.55),
    ]
    made = []
    for index, (x_centre, z_centre) in enumerate(spots):
        copy = instance(source)
        copy.name = f'{name}_decal_{index}'
        copy.matrix_world = (mathutils.Matrix.Rotation(math.radians(90), 4, 'X')
                             @ copy.matrix_world)
        low, high = bbox(copy)
        centre = (low + high) / 2
        copy.matrix_world = mathutils.Matrix.Translation(Vector((
            x_centre - centre.x, facade_y - 0.018 - low.y,
            z_centre - centre.z))) @ copy.matrix_world
        made.append(copy)
    del recipe
    return made


# ----------------------------------------------------------------------------- street
def street_ground(kits, x_span, z_span, facade_y, sidewalk=2.0, curb=0.14):
    """A continuous cobbled street with a sidewalk and a curb in front of the houses.

    The first pass dropped one scanned slab on the ground and it read as a floating
    tilted tile. This tiles the scan across the whole span with its top at z = 0, so
    every building meets the ground, and adds the sidewalk and curb the brief asks for.
    """
    source = kits['cobble'][0]
    low, high = bbox(source)
    tile_x, tile_y = high.x - low.x, high.y - low.y
    made = []
    nx = int((x_span[1] - x_span[0]) / tile_x) + 2
    ny = int((z_span[1] - z_span[0]) / tile_y) + 2
    for ix in range(nx):
        for iy in range(ny):
            copy = instance(source)
            copy.name = f'cobble_{ix}_{iy}'
            lo, hi = bbox(copy)
            copy.matrix_world = mathutils.Matrix.Translation(Vector((
                x_span[0] + ix * tile_x - lo.x,
                z_span[0] + iy * tile_y - lo.y,
                -hi.z))) @ copy.matrix_world
            made.append(copy)

    stone = stone_material('mat_pavement', (0.09, 0.088, 0.082), roughness=0.78)
    for suffix, centre, size in (
        ('sidewalk', ((x_span[0] + x_span[1]) / 2, facade_y - sidewalk / 2, 0.06),
         (x_span[1] - x_span[0], sidewalk, 0.12)),
        ('curb', ((x_span[0] + x_span[1]) / 2, facade_y - sidewalk - curb / 2, 0.08),
         (x_span[1] - x_span[0], curb, 0.16)),
    ):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=centre)
        box = bpy.context.active_object
        box.name = f'street_{suffix}'
        box.scale = size
        bpy.ops.object.transform_apply(scale=True)
        box.data.materials.append(stone)
        made.append(box)
    return made, (tile_x, tile_y, len(made))


def lantern(location, height=4.4):
    """A cast-iron gas lamp: thin pole, frosted lantern, inner bulb, clamped flame.

    The previous lantern still clipped: a 42 then 9 strength emitter on clear glass puts
    a pure white blob on screen whatever the exposure. Three changes fix it at source -
    the emitter is small and weak, the glass is frosted so it scatters rather than
    showing the filament, and the pool comes from the point light, not from the visible
    bulb. The pole is 12 cm across, as asked, instead of the 14.4 cm stub.
    """
    iron = bpy.data.materials.get('mat_lamp_iron') \
        or stone_material('mat_lamp_iron', (0.014, 0.015, 0.016), 0.42, metallic=0.9)
    glass = bpy.data.materials.get('mat_lamp_glass')
    if glass is None:
        glass = bpy.data.materials.new('mat_lamp_glass')
        glass.use_nodes = True
        principled = next(n for n in glass.node_tree.nodes
                          if n.type == 'BSDF_PRINCIPLED')
        principled.inputs['Base Color'].default_value = (0.94, 0.90, 0.80, 1.0)
        principled.inputs['Roughness'].default_value = 0.34      # frosted, not clear
        principled.inputs['Transmission Weight'].default_value = 0.78
        principled.inputs['IOR'].default_value = 1.46
    bulb = bpy.data.materials.get('mat_lamp_bulb') \
        or emission_material('mat_lamp_bulb', (1.0, 0.76, 0.46), 2.6)

    made = []
    x, y = location[0], location[1]
    bpy.ops.mesh.primitive_cylinder_add(radius=0.06, depth=height,
                                        location=(x, y, height / 2))
    pole = bpy.context.active_object
    pole.name = 'lamp_pole'
    pole.data.materials.append(iron)
    made.append(pole)

    bpy.ops.mesh.primitive_cylinder_add(radius=0.16, depth=0.09,
                                        location=(x, y, height + 0.045))
    collar = bpy.context.active_object
    collar.name = 'lamp_collar'
    collar.data.materials.append(iron)
    made.append(collar)

    bpy.ops.mesh.primitive_cone_add(radius1=0.24, radius2=0.16, depth=0.60,
                                    location=(x, y, height + 0.40))
    housing = bpy.context.active_object
    housing.name = 'lamp_glass'
    housing.data.materials.append(glass)
    made.append(housing)

    bpy.ops.mesh.primitive_cone_add(radius1=0.29, radius2=0.03, depth=0.24,
                                    location=(x, y, height + 0.83))
    cap = bpy.context.active_object
    cap.name = 'lamp_cap'
    cap.data.materials.append(iron)
    made.append(cap)

    # Small inner bulb: visible through the frost, far too small to read as a blob.
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.035,
                                         location=(x, y, height + 0.36))
    wick = bpy.context.active_object
    wick.name = 'lamp_bulb'
    wick.data.materials.append(bulb)
    made.append(wick)

    light_data = bpy.data.lights.new('lamp_point', type='POINT')
    light_data.energy = 1150.0
    light_data.color = (1.0, 0.68, 0.38)
    light_data.shadow_soft_size = 0.26
    light = bpy.data.objects.new('lamp_point', light_data)
    light.location = Vector((x, y, height + 0.36))
    bpy.context.scene.collection.objects.link(light)
    return made, light


def night_sky(scene, horizon=(0.030, 0.042, 0.062), zenith=(0.006, 0.010, 0.022),
              moon_azimuth=214.0):
    """A graded night sky with haze instead of a flat blue fill."""
    world = bpy.data.worlds.new('hollow_night')
    world.use_nodes = True
    tree = world.node_tree
    nodes, links = tree.nodes, tree.links
    for node in list(nodes):
        if node.type != 'OUTPUT_WORLD':
            nodes.remove(node)
    output = next(n for n in nodes if n.type == 'OUTPUT_WORLD')

    coord = nodes.new('ShaderNodeTexCoord')
    split = nodes.new('ShaderNodeSeparateXYZ')
    links.new(coord.outputs['Generated'], split.inputs['Vector'])
    ramp = nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].position = 0.42
    ramp.color_ramp.elements[0].color = (*horizon, 1.0)
    ramp.color_ramp.elements[1].position = 0.78
    ramp.color_ramp.elements[1].color = (*zenith, 1.0)
    links.new(split.outputs['Z'], ramp.inputs['Fac'])
    background = nodes.new('ShaderNodeBackground')
    background.inputs['Strength'].default_value = 1.0
    links.new(ramp.outputs['Color'], background.inputs['Color'])
    links.new(background.outputs['Background'], output.inputs['Surface'])
    scene.world = world

    moon = bpy.data.lights.new('moon_key', type='SUN')
    moon.energy = 2.6
    moon.color = (0.58, 0.70, 1.0)
    moon.angle = math.radians(1.2)
    moon_obj = bpy.data.objects.new('moon_key', moon)
    moon_obj.rotation_euler = (math.radians(54), 0.0, math.radians(moon_azimuth))
    scene.collection.objects.link(moon_obj)
    return world, moon_obj


def volumetric_fog(scene, density=0.004, size=220.0, height=40.0):
    """Light fog that thickens with distance, as a world-scale volume cube."""
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, -size / 4, height / 2))
    cube = bpy.context.active_object
    cube.name = 'fog_volume'
    cube.scale = (size, size, height)
    bpy.ops.object.transform_apply(scale=True)
    material = bpy.data.materials.new('mat_fog')
    material.use_nodes = True
    tree = material.node_tree
    for node in list(tree.nodes):
        if node.type != 'OUTPUT_MATERIAL':
            tree.nodes.remove(node)
    output = next(n for n in tree.nodes if n.type == 'OUTPUT_MATERIAL')
    scatter = tree.nodes.new('ShaderNodeVolumeScatter')
    scatter.inputs['Color'].default_value = (0.52, 0.60, 0.74, 1.0)
    scatter.inputs['Density'].default_value = density
    scatter.inputs['Anisotropy'].default_value = 0.35
    tree.links.new(scatter.outputs['Volume'], output.inputs['Volume'])
    cube.data.materials.append(material)
    cube.visible_shadow = False
    del scene
    return cube


# ------------------------------------------------------------------------- diagnostics
def audit(scene, ignore_names=()):
    """Report what the self-check asks about: flat black surfaces and scaled kit pieces.

    A flat black surface here means a mesh whose every material is a non-emissive
    Principled with base colour below 0.012 in all channels and no image texture: that
    is the untextured box the review flagged, and it is detectable rather than a matter
    of opinion.
    """
    black, scaled, untextured = [], [], []
    for obj in scene.objects:
        if obj.type != 'MESH' or obj.name in ignore_names:
            continue
        if any(abs(s - 1.0) > 1e-6 for s in obj.scale):
            scaled.append(obj.name)
        materials = [m for m in obj.data.materials if m]
        if not materials:
            untextured.append(obj.name)
            continue
        for material in materials:
            if not material.use_nodes:
                continue
            nodes = material.node_tree.nodes
            if any(n.type in ('EMISSION', 'VOLUME_SCATTER') for n in nodes):
                continue
            if any(n.type == 'TEX_IMAGE' and n.image for n in nodes):
                continue
            principled = next((n for n in nodes if n.type == 'BSDF_PRINCIPLED'), None)
            if principled is None:
                continue
            colour = principled.inputs['Base Color'].default_value
            if max(colour[0], colour[1], colour[2]) < 0.012:
                black.append(f'{obj.name}/{material.name}')
    return {'flat_black': black, 'scaled_kit_pieces': scaled,
            'meshes_without_material': untextured}


def scene_stats(scene):
    triangles = 0
    meshes = 0
    for obj in scene.objects:
        if obj.type == 'MESH' and not obj.hide_render:
            obj.data.calc_loop_triangles()
            triangles += len(obj.data.loop_triangles)
            meshes += 1
    lights = len([o for o in scene.objects if o.type == 'LIGHT'])
    return {'triangles': triangles, 'meshes': meshes, 'lights': lights}


def render_to(scene, path, resolution, camera, samples=128, percentage=100):
    scene.camera = camera
    scene.render.resolution_x, scene.render.resolution_y = resolution
    scene.render.resolution_percentage = percentage
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)
    return Path(path)


def look_at(camera, target):
    camera.rotation_euler = (Vector(target) - camera.location) \
        .to_track_quat('-Z', 'Y').to_euler()
    return camera


def layout_camera(scene, name, spec, resolution):
    """Build a Blender camera from a layout v5 camera block, by the measured convention.

    Two conversions here were established by probe render, not by reading docs:

    * **Axes.** The layout is three.js-style - +Y up, -Z forward - and Blender is +Z up.
      A layout point (x, y, z) is Blender (x, -z, y), and the camera carries
      `rotation_euler = (90 deg + pitch, 0, yaw)`. The earlier street render used
      (x, z, y), which put the whole terrace BEHIND the camera and rendered the alley
      corner mass filling frame.
    * **Lens shift.** With `sensor_fit='VERTICAL'` a probe measured one unit of shift to
      be worth exactly the frame HEIGHT in both 16:9 and 9:16 (-360/+360 px at 640x360,
      -640/+640 px at 360x640), with X negated. The layout's shift is a fraction of
      WIDTH with v increasing downward, so x converts through the aspect ratio and both
      axes flip sign.
    """
    width, height = resolution
    aspect = width / height
    data = bpy.data.cameras.new(name)
    data.sensor_fit = 'VERTICAL'
    data.sensor_height = 24.0
    data.lens = (data.sensor_height / 2) / math.tan(math.radians(spec['vfov_deg']) / 2)
    shift_x_norm, shift_y_norm = spec['lens_shift_normalized']
    data.shift_x = -shift_x_norm * aspect
    data.shift_y = shift_y_norm  # Blender positive Y shift moves pixels down in the top-left image
    camera = bpy.data.objects.new(name, data)
    position = spec['position_m']
    camera.location = Vector((position[0], -position[2], position[1]))
    camera.rotation_euler = (math.radians(90.0 + spec.get('pitch_deg', 0.0)), 0.0,
                             math.radians(spec['yaw_deg']))
    scene.collection.objects.link(camera)
    return camera


def make_camera(scene, name, location, lens=None, ortho_scale=None, shift=(0.0, 0.0)):
    data = bpy.data.cameras.new(name)
    if ortho_scale is not None:
        data.type = 'ORTHO'
        data.ortho_scale = ortho_scale
    else:
        data.lens = lens or 42.0
    data.shift_x, data.shift_y = shift
    camera = bpy.data.objects.new(name, data)
    camera.location = Vector(location)
    scene.collection.objects.link(camera)
    return camera
