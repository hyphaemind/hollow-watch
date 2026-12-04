"""Run via blender -b -P tools/check-rooms08.py -- <private megascans dir> <outdir>."""
import json
import sys
from pathlib import Path
import bpy
from mathutils import Vector
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'assets/src'))
import hw_kit as kit
import hw_rooms08 as rooms
from test_house_v2 import RECIPE, LEFT, RIGHT

asset_dir, out = [Path(x).resolve() for x in sys.argv[sys.argv.index('--')+1:]]
out.mkdir(exist_ok=True, parents=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
s = bpy.context.scene
assets = kit.load_kits(asset_dir)
for name, x, recipe in [('hero', 0, RECIPE), ('left', -4, LEFT), ('right', 4, RIGHT)]:
    kit.build_house(assets, x, recipe, name=name, decals=False, lit_rows=('r0', 'r1'))
positive = rooms.audit(s)
anchor = next(o for o in s.objects if o.get('hw_opening') and o['row'] == 'r0')
shade = next(o for o in anchor.children if o.get('room_part') == 'shade')
backup = shade.location.copy()
shade.location.y = -1
negative = rooms.audit(s)['openings'][anchor.name]
shade.location = backup
bpy.context.view_layer.update()
(out/'room-containment-test.json').write_text(json.dumps({'nominal':positive,'injected_outside':negative},indent=2))
assert positive['count'] == positive['passed'] == 10 and not negative['pass']
s.render.engine='CYCLES';s.cycles.samples=12;s.cycles.use_denoising=True;s.view_settings.view_transform='AgX';s.view_settings.exposure=0
kit.night_sky(s)
focus=anchor.matrix_world.translation
cam=kit.make_camera(s,'review_dormer',focus+Vector((.85,-5,.16)),lens=59)
kit.look_at(cam,focus+Vector((0,.05,0)))
kit.render_to(s,out/'dormer-mesh-test.png',(720,480),cam,12,100)
print('CONTAINMENT',positive['passed'],'/',positive['count'],'negative detected:',negative['issues'],'FILES:',out,flush=True)
