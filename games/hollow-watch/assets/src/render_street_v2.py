"""Render the layout v2 street from the locked cameras.

A preview pass for the H2 plate pipeline: Cycles, denoised, one image per aspect from
the camera the layout defines. Resolution is free to change because the lens shift is
normalized and the sensor fit is vertical, so the framing is resolution independent.

Run:
  blender --background --factory-startup --python-exit-code 1 <blend> \
    --python render_street_v2.py -- <layout.json> <outdir> <scale_percent> <samples>
"""
import json
import sys
from pathlib import Path

import bpy


def main():
    args = sys.argv[sys.argv.index('--') + 1:]
    layout = json.loads(Path(args[0]).read_text(encoding='utf-8'))
    outdir = Path(args[1])
    percent = int(args[2]) if len(args) > 2 else 100
    samples = int(args[3]) if len(args) > 3 else 64
    outdir.mkdir(parents=True, exist_ok=True)

    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    # Keep the plate scene-referred: the runtime applies tone mapping once, over the
    # composite, so baking a view transform into the pass would double it.
    scene.view_settings.view_transform = 'Standard'
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_depth = '16'

    for mode in ('16x9', '9x16'):
        camera = bpy.data.objects.get(f'cam_stop_{mode}')
        if not camera:
            raise SystemExit(f'missing camera cam_stop_{mode}')
        width, height = layout[mode]['canvas']
        scene.camera = camera
        scene.render.resolution_x = width
        scene.render.resolution_y = height
        scene.render.resolution_percentage = percent
        path = outdir / f'plate_{mode}.png'
        scene.render.filepath = str(path)
        bpy.ops.render.render(write_still=True)
        print(f'PLATE {mode} {path} {width}x{height} at {percent}% samples {samples}', flush=True)


if __name__ == '__main__':
    main()
