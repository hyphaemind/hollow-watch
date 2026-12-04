"""Exercise the gate with a minimal aperture fixture, not the full street."""
import json
import sys
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / 'assets' / 'src'))
from hw_gates08 import MODES, _world, capture
from hw_kit import layout_camera


def mesh(scene, name, verts, faces):
    data = bpy.data.meshes.new(name)
    data.from_pydata(verts, [], faces)
    data.update()
    obj = bpy.data.objects.new(name, data)
    scene.collection.objects.link(obj)
    return obj


def panel(scene, name, center, sx, sz):
    ob = mesh(scene, name, [(-sx, 0, -sz), (sx, 0, -sz), (sx, 0, sz), (-sx, 0, sz)], [(0, 1, 2, 3)])
    ob.location = center
    return ob


out = Path(sys.argv[sys.argv.index('--') + 1]).resolve()
layout = json.loads((ROOT / 'layout' / 'hollow-watch-layout-v5.json').read_text(encoding='utf-8'))
scene = bpy.context.scene
for obj in list(scene.objects):
    bpy.data.objects.remove(obj, do_unlink=True)
cameras = {mode: layout_camera(scene, 'Fixture ' + mode, layout[mode]['camera'], layout[mode]['canvas'])
           for mode in MODES}
for cell_id, cell in layout['16x9']['cells'].items():
    center = _world(cell['world_center_m'])
    w, h = cell['size_m']
    # A real frame, four coplanar quads sharing one parent mesh; the centre is empty.
    verts = [(x * w, 0, z * h) for x, z in ((-.56,-.56),(.56,-.56),(.56,.56),(-.56,.56),
                                                          (-.5,-.5),(.5,-.5),(.5,.5),(-.5,.5))]
    frame = mesh(scene, 'frame_' + cell_id, verts, [(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)])
    frame.location = center
    tag = bpy.data.objects.new('opening_' + cell_id, None)
    scene.collection.objects.link(tag)
    tag.parent = frame
    for key, value in {'hw_opening': 1, 'house': f'reel{cell["reel"] - 1}', 'row': f'r{cell["row"]}',
                       'width': w, 'height': h}.items():
        tag[key] = value
    if cell_id == 'c2_r1':
        other = tag.copy()
        other.name = 'farther_duplicate_c2_r1'
        scene.collection.objects.link(other)
        other.location.x += .8
        target = center + Vector((.035, 0, 0))
        tag.location.x += .035
        panel(scene, 'fixture_centred_shutter', target + Vector((0, -.12, 0)), .19, .21)
        panel(scene, 'fixture_left_trim', target + Vector((-.38, .10, 0)), .12, .21)
        hidden = panel(scene, 'fixture_hidden_panel', center + Vector((0, -.45, 0)), 3.0, 3.0)
        hidden.hide_render = True
# Production volume name; a front face that would block every line if included.
panel(scene, 'fog_volume', (0, 7, 6), 100, 100)
scene.camera = cameras['9x16']
scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = 715, 501, 46

def state():
    r = scene.render
    return (scene.camera.name, r.resolution_x, r.resolution_y, r.resolution_percentage,
            r.engine, r.filepath, *(tuple(sorted(x.keys())) for x in (bpy.data.scenes, bpy.data.objects,
                                                                     bpy.data.meshes, bpy.data.cameras,
                                                                     bpy.data.materials, bpy.data.images)))

before = state()
report = capture(scene, layout, cameras, out)
assert state() == before and bpy.context.scene == scene, 'assembled scene or datablocks changed'
marker_report = json.loads((out / 'blender-08gate.json').read_text(encoding='utf-8'))
assert report['excluded_fog'] == ['fog_volume']
assert not report['pass'], 'obstructed fixture must fail'
for mode in MODES:
    cells = {cell['cell']: cell for cell in report['modes'][mode]['cells']}
    assert len(cells) == 15 and not report['modes'][mode]['missing_apertures']
    clear, blocked = cells['c0_r0'], cells['c2_r1']
    assert not clear['blocked_samples'], clear
    assert blocked['aperture'] == 'opening_c2_r1' and blocked['alternatives'][0]['aperture'] == 'farther_duplicate_c2_r1'
    assert abs(blocked['offset_blender_m'][0] - .035) < 1e-5, blocked
    blockers = {s['blocker']['object'] for s in blocked['samples'] if s['blocker']}
    assert blockers == {'fixture_centred_shutter', 'fixture_left_trim'}, blockers
    assert marker_report['modes'][mode]['canvas'] == layout[mode]['canvas']
    print(f'FIXTURE {mode}: 15 tagged, clear recess and two real blockers distinguishable; fog and hidden panel excluded', flush=True)
print('FIXTURE PASS: final scene and temporary datablocks restored', flush=True)
