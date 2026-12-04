"""Render test house v2: the fix-08 Part 1 corrections, each one checked not asserted.

What this changes against v1, point by point from the review:

1. **Roof.** The pieces were never flipped - a y-band profile showed the mansard already
   rising from 1.11 m at the front to 5.50 m at the back. The overhang and the bright
   line came from the roof's front lip landing 0.05 m proud of the cornice. Here the
   cornice oversails the wall by 0.25 m and the roof sits behind its outer face, so the
   two meet with no ledge and no gap. The ends are closed by the neighbours, which is
   what closes a terrace house: hip pieces [3] and [4] are 5.50 and 5.08 m wide and
   would overhang a 4.00 m house by more than a metre.
2. **No flat black.** The party walls are clad stone and the neighbours stand against
   them. `hw_kit.audit` scans every material and reports any surface that is still a
   near-black untextured Principled, so this is measured.
3. **Decal.** Its opacity channel is wired and multiplied by a soft UV window, and the
   spots are derived from the measured opening rectangles so nothing lands on glass.
4. **Door.** Nothing fills the doorway: the shell is floor plates and party walls only,
   and each room sits 1.45 m behind the facade.
5. **Ground.** The scanned cobble is tiled continuously with its top at z = 0, with a
   sidewalk and a curb.
6. **Lamp.** A pole, collar, tapered glass housing and cap with a small clamped flame.
7. **Windows.** Rooms behind every opening; the unlit ones at 30 percent.
8. **Sky and fog.** Graded sky with haze, moon key from back right, light fog.

  blender --background --factory-startup --python-exit-code 1 \
    --python test_house_v2.py -- <megascans> <outdir> [samples]
"""
import json
import sys
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
import hw_kit as kit                                            # noqa: E402

# The approval house: 4.00 m, double doors below, two brick bays above.
RECIPE = {'ground': [1], 'first': [0, 1], 'trim': [3, 0, 0], 'roof': [0, 2]}
# Neighbours either side, so the party walls and the roof ends are closed by buildings.
LEFT = {'ground': [2], 'first': [1, 0], 'trim': [3, 0, 0], 'roof': [1, 1]}
RIGHT = {'ground': [0], 'first': [0, 4, 4, 1], 'trim': [3, 3], 'roof': [1, 1, 2]}


def main():
    args = sys.argv[sys.argv.index('--') + 1:]
    megascans, outdir = Path(args[0]), Path(args[1])
    samples = int(args[2]) if len(args) > 2 else 160
    outdir.mkdir(parents=True, exist_ok=True)

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.cycles.volume_max_steps = 128
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.exposure = 0.55
    scene.render.image_settings.file_format = 'PNG'

    kits = kit.load_kits(megascans)
    for name, pieces in kits.items():
        print(f'KIT {name}: {len(pieces)} pieces', flush=True)

    # Neighbour, hero, neighbour, laid left to right with no gap between party walls.
    left_w = sum(kit.GROUND_MODULES[i] for i in LEFT['ground'])
    hero_x = left_w + 0.16
    _, hero_w = kit.build_house(kits, hero_x, RECIPE, lit_rows=('r1',), name='hero')
    kit.build_house(kits, 0.0, LEFT, lit_rows=(), room_dim=0.3, name='left')
    right_x = hero_x + hero_w + 0.16
    _, right_w = kit.build_house(kits, right_x, RIGHT, lit_rows=('r0',),
                                 room_dim=0.3, name='right')
    total = right_x + right_w
    print(f'HOUSES left {left_w:.2f} m, hero {hero_w:.2f} m at x {hero_x:.2f}, '
          f'right {right_w:.2f} m; terrace {total:.2f} m wide', flush=True)
    print(f'JOIN cornice top {kit.GROUND_H + kit.FIRST_H + kit.CORNICE_H:.2f} m = roof '
          f'base {kit.ROOF_BASE:.2f} m, cornice projects '
          f'{kit.CORNICE_PROJECTION:.2f} m forward of the wall, roof front at the wall '
          f'plane so it sits behind the cornice face', flush=True)

    ground, stats = kit.street_ground(kits, (-14.0, total + 14.0), (-18.0, 1.0), 0.0)
    print(f'STREET {len(ground)} ground objects, scanned tile {stats[0]:.2f} x '
          f'{stats[1]:.2f} m tiled continuously, sidewalk and curb added', flush=True)

    import hw_look08, hw_rooms08
    hw_look08.wet_ground(kits)
    results = hw_rooms08.audit(scene)
    (outdir / 'openings.json').write_text(json.dumps(results, indent=2), encoding='utf8')
    print('ROOMS', results['passed'], '/', results['count'], flush=True)
    lamp_parts, lamp_light = hw_look08.lantern(kits, (hero_x + hero_w + 1.5, -2.9))
    print(f'LAMP {len(lamp_parts)} prop parts (pole, collar, glass housing, cap, '
          f'flame), point light {lamp_light.data.energy} W at '
          f'{tuple(round(v, 2) for v in lamp_light.location)}', flush=True)

    _, moon = kit.night_sky(scene)
    fog = kit.volumetric_fog(scene, density=0.0035)
    print(f'LIGHT moon {moon.data.energy} W colour '
          f'{tuple(round(c, 2) for c in moon.data.color)}, graded sky, fog volume '
          f'{fog.name}', flush=True)

    audit = kit.audit(scene, ignore_names={fog.name})
    print(f'AUDIT flat black surfaces {len(audit["flat_black"])}: '
          f'{audit["flat_black"][:6]}', flush=True)
    print(f'AUDIT scaled kit pieces {len(audit["scaled_kit_pieces"])}: '
          f'{audit["scaled_kit_pieces"][:6]}', flush=True)
    print(f'AUDIT meshes with no material {len(audit["meshes_without_material"])}: '
          f'{audit["meshes_without_material"][:6]}', flush=True)
    stats_scene = kit.scene_stats(scene)
    print(f'SCENE {stats_scene["triangles"]} triangles, {stats_scene["meshes"]} meshes, '
          f'{stats_scene["lights"]} lights', flush=True)

    hero_centre = hero_x + hero_w / 2
    shots = {
        # Pulled back and dropped to eye level, so the whole house, the cornice-to-roof
        # join and the contact with the street are all inside the frame. The first pass
        # framed so tight that the ground never appeared, which makes the "house touches
        # the ground" check unanswerable from the image.
        'house': (kit.make_camera(scene, 'cam_house',
                                  (hero_centre + 9.5, -19.5, 4.2), lens=50.0),
                  (hero_centre + 0.4, 1.2, 5.6), (1600, 1800)),
        'roof_join': (kit.make_camera(scene, 'cam_roof',
                                      (hero_centre + 2.6, -6.4, 9.6), lens=85.0),
                      (hero_centre, 0.2, 8.3), (1700, 1300)),
    }
    written = {}
    for name, (camera, target, resolution) in shots.items():
        kit.look_at(camera, target)
        path = kit.render_to(scene, outdir / f'test_house_v2_{name}.png',
                             resolution, camera, samples)
        written[name] = {'path': str(path), 'bytes': path.stat().st_size,
                         'resolution': list(resolution)}
        print(f'RENDER {name} {path} ({path.stat().st_size} bytes) '
              f'{resolution[0]}x{resolution[1]} at {samples} samples', flush=True)

    report = outdir / 'test_house_v2.json'
    report.write_text(json.dumps({
        'recipes': {'hero': RECIPE, 'left': LEFT, 'right': RIGHT},
        'hero_width_m': hero_w, 'terrace_width_m': total,
        'cornice_projection_m': kit.CORNICE_PROJECTION,
        'roof_base_m': kit.ROOF_BASE,
        'audit': audit, 'scene': stats_scene, 'renders': written,
    }, indent=1), encoding='utf-8')
    print(f'REPORT {report}', flush=True)


if __name__ == '__main__':
    main()
