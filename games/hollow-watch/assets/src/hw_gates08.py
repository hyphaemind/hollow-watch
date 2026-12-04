"""Fix 08 preflight on the assembled Blender scene. See tools/README-08gate.md."""
import json
import math
from pathlib import Path

import bpy
import numpy as np
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector
from mathutils.bvhtree import BVHTree

MODES = ('16x9', '9x16')
MIN_SIDE = 0.035
MIN_RATIO = 0.60
INWARD_M = 0.25
GRID = (-0.28, 0.0, 0.28)  # local offsets in opening widths/heights


def _write(path, report):
    path.write_text(json.dumps(report, indent=2, allow_nan=False) + '\n', encoding='utf-8')


def _world(point):
    x, y, z = point
    return Vector((x, -z, y))


def _project(scene, camera, point):
    p = world_to_camera_view(scene, camera, point)
    return float(p.x), float(1 - p.y), float(p.z)


def _overlap(quad, box):
    # Separating-axis overlap, so a bounding-box-only corner does not count.
    x0, y0, x1, y1 = box
    rect = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    axes = [(1, 0), (0, 1)] + [(b[1] - a[1], a[0] - b[0])
                                for a, b in zip(quad, quad[1:] + quad[:1])]
    for ux, uy in axes:
        if not (ux or uy):
            continue
        a, b = ([x * ux + y * uy for x, y in polygon] for polygon in (quad, rect))
        if max(a) <= min(b) or max(b) <= min(a):
            return False
    return True


def _render_members(scene, layer):
    """Render collection membership; hide_viewport / eye toggles are not hide_render."""
    members = set()

    def visit(node):
        if node.exclude or node.collection.hide_render or node.indirect_only:
            return
        members.update(ob.name for ob in node.collection.objects if not ob.hide_render)
        for child in node.children:
            visit(child)

    visit(layer.layer_collection)
    return members


class _Rays:
    """Closest hit against evaluated mesh instances, excluding the global volume only."""

    def __init__(self, depsgraph, members):
        self.depsgraph, self.entries, self.cache = depsgraph, [], {}
        self.excluded_fog, self.available = set(), set()
        for instance in depsgraph.object_instances:
            obj = instance.object
            source = obj.original
            parent = instance.parent.original if instance.is_instance and instance.parent else None
            if (source.hide_render or (parent.name if parent else source.name) not in members):
                continue
            if obj.type != 'MESH':
                continue
            if source.get('hw_global_fog') or source.name.split('.')[0] == 'fog_volume':
                self.excluded_fog.add(source.name)
                self.available.add(source.name)
                continue
            matrix = instance.matrix_world.copy()
            if abs(matrix.to_3x3().determinant()) < 1e-12:
                continue
            corners = [matrix @ Vector(v) for v in obj.bound_box]
            lo = tuple(min(v[i] for v in corners) - 1e-5 for i in range(3))
            hi = tuple(max(v[i] for v in corners) + 1e-5 for i in range(3))
            name = f'{parent.name}::{source.name}' if parent else source.name
            self.available.add(source.name)
            # Share raw evaluated geometry for unmodified linked kit modules only.
            key = ('mesh', obj.data.as_pointer()) if not source.modifiers else ('object', source.name)
            self.entries.append((lo, hi, matrix, matrix.inverted(), name, source, key))

    @staticmethod
    def _entry(lo, hi, origin, direction, far):
        near = 0.0
        for a, b, o, d in zip(lo, hi, origin, direction):
            if abs(d) <= 1e-10:
                if not a <= o <= b:
                    return None
                continue
            t0, t1 = sorted(((a - o) / d, (b - o) / d))
            near, far = max(near, t0), min(far, t1)
            if far < near:
                return None
        return near

    def cast(self, origin, target, min_distance=0):
        direction = target - origin
        far = direction.length
        if far <= min_distance:
            return None
        direction /= far
        origin += direction * min_distance
        far -= min_distance
        candidates = []
        for index, (lo, hi, *_) in enumerate(self.entries):
            entry = self._entry(lo, hi, origin, direction, far)
            if entry is not None:
                candidates.append((entry, index))
        best = None
        for t, index in sorted(candidates):
            if t > far:
                break
            _, _, matrix, inverse, name, source, key = self.entries[index]
            if key not in self.cache:
                self.cache[key] = BVHTree.FromObject(source, self.depsgraph)
            local_dir = inverse.to_3x3() @ direction
            hit, _, face, _ = self.cache[key].ray_cast(inverse @ origin, local_dir, far * local_dir.length)
            if hit is None:
                continue
            hit = matrix @ hit
            distance = (hit - origin).dot(direction)
            if 0 <= distance <= far:
                far = distance
                best = {'object': name, 'face': face, 'distance_m': distance + min_distance,
                        'world_blender_m': list(hit)}
        return best


def _probe(eye, matrix, width, height, clip_start, clip_end, camera_forward, rays):
    # The sight line goes through the *front* opening sample, then continues into
    # its reveal. Aiming at a pushed point instead would miss the aperture sample.
    normal = (matrix.to_3x3().inverted().transposed() @ Vector((0, 1, 0))).normalized()
    samples = []
    for v in GRID:
        for u in GRID:
            front = matrix @ Vector((u * width, 0, v * height))
            direction = (front - eye).normalized()
            inward = direction.dot(normal)
            camera_depth = direction.dot(camera_forward)
            sample = {'uv_in_spans': [u, v], 'front_blender_m': list(front), 'blocker': None}
            if inward <= 1e-6 or camera_depth <= 1e-6:
                sample['invalid'] = 'opening backfaces eye or sample is behind camera'
            else:
                target = front + direction * (INWARD_M / inward)
                if (front - eye).length * camera_depth <= clip_start:
                    sample['invalid'] = 'front sample is before camera near plane'
                elif (target - eye).length * camera_depth > clip_end:
                    sample['invalid'] = 'reveal sample exceeds camera far plane'
                else:
                    sample['end_blender_m'] = list(target)
                    sample['blocker'] = rays.cast(eye.copy(), target, clip_start / camera_depth)
            samples.append(sample)
    return samples


def _size_falloff(cells):
    per_house = {}
    for cell in cells:
        if 'width_fraction' in cell:
            per_house.setdefault(cell['house'], []).append(cell)
    if len(per_house) < 2:
        return {'pass': False, 'ratio': None, 'minimum': MIN_RATIO, 'reels': {}}
    reels = {key: {'depth_m': min(c['depth_m'] for c in group),
                   'width_fraction': max(c['width_fraction'] for c in group)}
             for key, group in per_house.items()}
    near = min(reels, key=lambda key: reels[key]['depth_m'])
    far = max(reels, key=lambda key: reels[key]['depth_m'])
    divisor = reels[near]['width_fraction']
    ratio = reels[far]['width_fraction'] / divisor if divisor else None
    return {'near_reel': near, 'far_reel': far, 'reels': reels, 'ratio': ratio,
            'pass': ratio is not None and ratio >= MIN_RATIO, 'minimum': MIN_RATIO}


def _inspect(scene, layout, cameras, depsgraph, rays, members):
    openings = {}
    invalid_tags = []
    expected = {f'reel{col}:r{row}' for col in range(5) for row in range(3)}
    for obj in scene.objects:
        if obj.type != 'EMPTY' or obj.get('hw_opening') != 1:
            continue
        key = f'{obj.get("house")}:{obj.get("row")}'
        if key not in expected:
            continue  # Tags on off-grid kit buildings are not gameplay apertures.
        width, height = obj.get('width'), obj.get('height')
        if (not obj.parent or obj.parent.type != 'MESH' or obj.parent.name not in members or
                obj.parent.name not in rays.available or
                not all(isinstance(v, (int, float)) and math.isfinite(v) and v > 0 for v in (width, height))):
            invalid_tags.append(obj.name)
            continue
        matrix = obj.evaluated_get(depsgraph).matrix_world.copy()
        if abs(matrix.to_3x3().determinant()) < 1e-12:
            invalid_tags.append(obj.name)
            continue
        openings.setdefault(key, []).append((obj.name, obj.parent.name, matrix, width, height))

    unavailable = sorted(name for name in members - rays.available
                         if (ob := scene.objects.get(name)) is not None and ob.type == 'MESH')
    report = {'schema': 'hw-reelcheck-08/v1', 'blender': bpy.app.version_string,
              'depsgraph_mode': depsgraph.mode, 'render_meshes_missing_from_ray_graph': unavailable,
              'invalid_aperture_tags': invalid_tags, 'excluded_fog': sorted(rays.excluded_fog),
              'inward_depth_m': INWARD_M, 'min_shortest_side_fraction': MIN_SIDE, 'modes': {}}
    for mode in MODES:
        spec = layout[mode]
        width_px, height_px = spec['canvas']
        scene.render.resolution_x, scene.render.resolution_y = width_px, height_px
        camera = cameras[mode].evaluated_get(depsgraph)
        eye = camera.matrix_world.translation
        forward = camera.matrix_world.to_quaternion() @ Vector((0, 0, -1))
        cells = []
        for cell_id, cell in sorted(spec['cells'].items()):
            house, row = f'reel{cell["reel"] - 1}', f'r{cell["row"]}'
            target = _world(cell['world_center_m'])
            matches = sorted(openings.get(f'{house}:{row}', []),
                             key=lambda m: ((m[2].translation - target).length, m[0]))
            record = {'cell': cell_id, 'house': house, 'row': row,
                      'layout_center_blender_m': list(target), 'failures': []}
            cells.append(record)
            failures = record['failures']
            if not matches:
                failures.append('missing tagged aperture')
                continue
            name, parent, matrix, width, height = matches[0]
            center = matrix.translation
            record.update(aperture=name, parent=parent, world_blender_m=list(center), span_m=[width, height],
                          offset_blender_m=list(center - target), offset_m=(center - target).length,
                          alternatives=[{'aperture': m[0], 'parent': m[1],
                                         'offset_blender_m': list(m[2].translation - target),
                                         'offset_m': (m[2].translation - target).length} for m in matches[1:]])
            corners = [_project(scene, camera, matrix @ Vector((x * width, 0, z * height)))
                       for x, z in ((-.5, -.5), (.5, -.5), (.5, .5), (-.5, .5))]
            depth = _project(scene, camera, center)[2]
            record['depth_m'] = depth
            samples = _probe(eye, matrix, width, height, camera.data.clip_start, camera.data.clip_end, forward, rays)
            record['samples'] = samples
            record['blocked_samples'] = sum(s['blocker'] is not None for s in samples)
            if record['blocked_samples']:
                failures.append('occluded samples')
            if any('invalid' in s for s in samples):
                failures.append('invalid sight line')
            if any(not camera.data.clip_start < z < camera.data.clip_end for _, _, z in corners):
                failures.append('opening crosses camera clipping plane')
                continue
            quad = [(x, y) for x, y, _ in corners]
            edges = [(x1 - x0, y1 - y0) for (x0, y0), (x1, y1) in zip(quad, quad[1:] + quad[:1])]
            side = min(math.hypot(x, y) for x, y in edges)
            if side < MIN_SIDE:
                failures.append('shortest side below minimum')
            if any(not (0 <= x <= 1 and 0 <= y <= 1) for x, y in quad):
                failures.append('opening cropped')
            hero = _overlap(quad, spec['hero']['bbox'])
            hud = _overlap(quad, spec['ui']['hud'])
            if hero:
                failures.append('hero overlap')
            if hud:
                failures.append('HUD overlap')
            record.update(quad=quad, shortest_side_fraction=side,
                          shortest_side_px=min(math.hypot(x * width_px, y * height_px) for x, y in edges),
                          width_fraction=max(x for x, _ in quad) - min(x for x, _ in quad),
                          hero_overlap=hero, hud_overlap=hud)
        sized = [c for c in cells if 'shortest_side_fraction' in c]
        smallest = min(sized, key=lambda c: c['shortest_side_fraction']) if sized else None
        falloff = _size_falloff(cells)
        miss = [c['cell'] for c in cells if 'aperture' not in c]
        correct_cells = {f'c{col}_r{row}' for col in range(5) for row in range(3)}
        modes = report['modes']
        modes[mode] = {'canvas': [width_px, height_px], 'cells': cells, 'missing_apertures': miss,
                       'smallest_opening': {k: smallest[k] for k in ('cell', 'shortest_side_fraction', 'shortest_side_px')}
                       if smallest else None, 'size_falloff': falloff,
                       'hero_box': spec['hero']['bbox'], 'hud_box': spec['ui']['hud'],
                       'pass': set(spec['cells']) == correct_cells and not unavailable and not invalid_tags
                       and falloff['pass'] and all(not c['failures'] for c in cells)}
        occluded = [c for c in cells if c.get('blocked_samples')]
        print(f'REELCHECK {mode} {len(cells) - len(miss)}/{len(cells)} tagged, '
              f'{len(occluded)} occluded, min {modes[mode]["smallest_opening"]}, '
              f'far/near {falloff["ratio"]}, {"PASS" if modes[mode]["pass"] else "FAIL"}', flush=True)
        for c in cells:
            if c['failures']:
                hits = [f'{s["uv_in_spans"]}:{s["blocker"]["object"]}' for s in c.get('samples', []) if s['blocker']]
                print(f'  {c["cell"]} {c.get("aperture", "-")} offset {c.get("offset_m", "n/a")} m: '
                      f'{", ".join(c["failures"])} {", ".join(hits)}', flush=True)
    report['pass'] = all(r['pass'] for r in report['modes'].values())
    return report


def _raster_blobs(path):
    """Scan the actual PNG; use thresholded components and flag any border contact."""
    image = bpy.data.images.load(str(path), check_existing=False)
    try:
        w, h = image.size
        rgba = np.empty(w * h * 4, dtype=np.float32)
        image.pixels.foreach_get(rgba)
        rgb = rgba.reshape((h, w, 4))[:, :, :3].max(axis=2)
        live = set(zip(*np.nonzero(rgb > 0.25)))
        blobs = []
        while live:
            seed = live.pop()
            stack, group = [seed], [seed]
            while stack:
                y, x = stack.pop()
                for p in ((y - 1, x), (y + 1, x), (y, x - 1), (y, x + 1)):
                    if p in live:
                        live.remove(p)
                        stack.append(p)
                        group.append(p)
            ys, xs = np.array(group).T
            weights = rgb[ys, xs]
            blobs.append({'x': float(np.average(xs + .5, weights=weights)),
                          'y': float(np.average(h - ys - .5, weights=weights)), 'pixels': len(group),
                          'touches_border': bool(xs.min() == 0 or xs.max() == w - 1 or ys.min() == 0 or ys.max() == h - 1)})
        return [w, h], sorted(blobs, key=lambda b: (b['x'], b['y']))
    finally:
        bpy.data.images.remove(image)


def _marker_render(scene, layout, cameras, outdir, depsgraph):
    """Copy evaluated final cameras into disposable scenes; never swap/hide final meshes."""
    report = {'blender': bpy.app.version_string, 'engine': 'BLENDER_EEVEE', 'modes': {}}
    for mode in MODES:
        spec = layout[mode]
        src = cameras[mode].evaluated_get(depsgraph)
        matrix, data = src.matrix_world.copy(), src.data.copy()
        temp = bpy.data.scenes.new(f'__08gate_{mode}')
        objects = []
        mesh = mat = None
        try:
            render = temp.render
            render.engine = report['engine']
            render.resolution_x, render.resolution_y = spec['canvas']
            render.resolution_percentage = 100
            render.pixel_aspect_x = scene.render.pixel_aspect_x
            render.pixel_aspect_y = scene.render.pixel_aspect_y
            render.image_settings.file_format = 'PNG'
            render.film_transparent = True
            temp.view_settings.view_transform = 'Standard'
            if hasattr(temp.eevee, 'taa_render_samples'):
                temp.eevee.taa_render_samples = 8
            camera = bpy.data.objects.new('__08gate_camera', data)
            objects.append(camera)
            temp.collection.objects.link(camera)
            camera.matrix_world = matrix
            temp.camera = camera
            mat = bpy.data.materials.new('__08gate_marker')
            mat.use_nodes = True
            tree = mat.node_tree
            tree.nodes.clear()
            emit = tree.nodes.new('ShaderNodeEmission')
            tree.links.new(emit.outputs[0], tree.nodes.new('ShaderNodeOutputMaterial').inputs['Surface'])
            mesh = bpy.data.meshes.new('__08gate_marker')
            mesh.from_pydata([(-.1,-.1,0), (.1,-.1,0), (.1,.1,0), (-.1,.1,0)], [], [(0,1,2,3)])
            mesh.materials.append(mat)
            for name, cell in spec['cells'].items():
                marker = bpy.data.objects.new(f'__08gate_{name}', mesh)
                objects.append(marker)
                temp.collection.objects.link(marker)
                marker.location = _world(cell['world_center_m'])
                marker.rotation_mode = 'QUATERNION'
                marker.rotation_quaternion = matrix.to_quaternion()
            path = outdir / f'blender-08gate-{mode}.png'
            render.filepath = str(path)
            if bpy.ops.render.render(scene=temp.name, write_still=True) != {'FINISHED'}:
                raise RuntimeError(f'Blender marker render did not finish: {mode}')
            canvas, blobs = _raster_blobs(path)
            report['modes'][mode] = {'canvas': canvas, 'expected': len(spec['cells']),
                                     'markers': blobs, 'render': path.name}
        finally:
            bpy.data.scenes.remove(temp)
            for obj in objects:
                bpy.data.objects.remove(obj, do_unlink=True)
            bpy.data.cameras.remove(data)
            if mesh:
                bpy.data.meshes.remove(mesh)
            if mat:
                bpy.data.materials.remove(mat)
    return report


def capture(scene, layout, cameras, outdir):
    """cameras maps aspect keys to the actual final Blender camera objects.

    Returns REELCHECK dict. Also writes independently rasterized Blender markers;
    run the JS companion to complete H1. No final scene render is triggered.
    """
    if scene != bpy.context.scene:
        raise ValueError('capture requires the assembled scene to be the active scene')
    outdir = Path(outdir).resolve()
    outdir.mkdir(parents=True, exist_ok=True)
    render = scene.render
    original = (render.resolution_x, render.resolution_y, render.resolution_percentage)
    bpy.context.view_layer.update()
    depsgraph = bpy.context.evaluated_depsgraph_get()
    members = _render_members(scene, bpy.context.view_layer)
    rays = _Rays(depsgraph, members)
    try:
        render.resolution_percentage = 100
        report = _inspect(scene, layout, cameras, depsgraph, rays, members)
    finally:
        render.resolution_x, render.resolution_y, render.resolution_percentage = original
    report['h1'] = 'PARTIAL: run tools/h1-08gate.mjs for independent Three.js raster comparison'
    _write(outdir / 'reelcheck-08gate.json', report)
    # Never leave an older H1 marker report available on marker-render failure.
    marker_report = outdir / 'blender-08gate.json'
    marker_report.unlink(missing_ok=True)
    _write(outdir / 'layout-08gate.json', layout)
    try:
        _write(marker_report, _marker_render(scene, layout, cameras, outdir, depsgraph))
    except Exception as exc:
        report['h1'] = f'PARTIAL: Blender marker raster failed: {exc}'
        _write(outdir / 'reelcheck-08gate.json', report)
        print(f'H1 {report["h1"]}', flush=True)
    return report
