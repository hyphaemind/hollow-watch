"""Re-open an offline Brick Inn blend and inspect the opening kit and EXR."""
# pyright: reportMissingImports=false
import json
import sys
from pathlib import Path

import bpy
import numpy as np

sys.path.insert(0, str(Path(sys.argv[sys.argv.index('--') + 1])))
import qa_check

home = Path(bpy.data.filepath).parent
packed = bpy.data.images['brick_inn_shell_lightmap']
assert list(packed.size) == [2048, 2048] and packed.packed_file
image = bpy.data.images.load(str(home / 'brick-inn-shell-lightmap.exr'), check_existing=False)
raw = np.empty((2048, 2048, 4), dtype=np.float32)
image.pixels.foreach_get(raw.reshape(-1))
fractions = [round(float(np.any(raw[205:1842, x:x+542, :3] > .001, axis=2).mean()), 3) for x in (72, 754, 1437)]
assert min(fractions) > .20, fractions
print('ATLAS', list(image.size), fractions, flush=True)
reports = {}
for scene in bpy.data.scenes:
    bpy.context.window.scene = scene
    headings = ('geo_front_', 'geo_left_', 'geo_right_')
    names = [ob.name for ob in scene.objects if ob.name.startswith('geo_leaf_') or (
        ob.name.startswith(headings) and ob.name.split('.')[0].split('_', 2)[2].split('_', 1)[0] in {'shell', 'jamb', 'hinge'}
    )]
    qa = qa_check.run(objects=names, profile='render')
    reports[scene.name] = {key: qa[key] for key in ('pass', 'errors', 'warnings')}
    reports[scene.name]['objects'] = len(names)
    print(scene.name, len(names), qa['pass'], qa['errors'], qa['warnings'][:5], flush=True)
(home / 'geometry-qa.json').write_text(json.dumps({'shell_atlas_nonzero_fraction': fractions, 'opening_kit': reports}, indent=2))
assert all(report['pass'] for report in reports.values()), 'Opening kit has geometry errors; see geometry-qa.json'
