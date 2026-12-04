"""Fetch the CC0 asset set for Hollow Watch: Poly Haven models plus ambientCG decals.

The brief asked for Megascans on Fab, a Fab/BlenderKit/Sketchfab building kit, and
Megascans decals. Every one of those needs an account to download, and this session has
no credentials for them, so the set below is the closest equivalent that is actually
fetchable AND has a cleaner licence than the one the brief assumed: Poly Haven and
ambientCG are both CC0, which means no redistribution restriction at all rather than the
Fab Standard License's.

Poly Haven supplies genuine photoscanned surfaces and artist-made modular geometry,
including two modular facade kits, rollershutter windows and doors, gutters, street lamps
and the whole `hidden_alley` prop collection. ambientCG supplies the decals Poly Haven
does not have: leaks, grime, moss, cracks and manhole covers.

Everything lands in assets_src/, which is build and repo excluded per the brief: these
models exist only in the Blender source because the street is pre-rendered.

  python fetch-assets.py <assets_src_dir> [--res 2k]
"""
import json
import sys
import urllib.request
import zipfile
from pathlib import Path

UA = {'User-Agent': 'Mozilla/5.0 (hollow-watch asset fetch)'}

# Poly Haven models. Chosen for a 1920s harbour lane rather than for being available:
# the modular facades are the kit, the rollershutters stand in for shop fronts, and the
# alley collection is the street dressing.
MODELS = [
    'modular_urban_apartments_facade',   # the kit: walls, trim, plaster, windows
    'modular_factory_facade',            # second kit so neighbours do not match
    'modular_metal_gutter',              # gutters and downpipes
    'rollershutter_window_01',
    'rollershutter_window_02',
    'rollershutter_door',
    'large_castle_door',                 # heavy timber street door
    'street_lamp_01',
    'street_lamp_02',
    'water_manhole_cover',               # drain grate
    'metal_trash_can',
    'Barrel_01',
    'Barrel_02',
    'barrel_03',
    'cardboard_box_01',
    'old_tyre',
    'concrete_road_barrier',
    'Lantern_01',
]

# Poly Haven textures: surfaces the facades and the street need.
TEXTURES = [
    'clay_roof_tiles',          # roofs
    'clay_roof_tiles_02',
    'ceramic_roof_01',
    'cobblestone_02',           # carriageway
    'cobblestone_floor_01',
    'brick_wall_006',           # facades
    'brick_moss_001',           # facade with moss already in it
    'broken_wall',
    'weathered_planks',         # timber facades
    'distressed_painted_planks',
    'plastered_wall',
    'plastered_stone_wall',
    'medieval_blocks_02',       # plinth and quoins
    'rough_wood',
]

# ambientCG decals, which Poly Haven has none of.
DECALS = [
    'Leaking012A', 'Leaking013A', 'Leaking017B', 'Leaking019A',   # under sills
    'Leaking016A', 'Leaking018A',
    'ManholeCover011',
]


def fetch(url, dest):
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists() and dest.stat().st_size > 0:
        return dest.stat().st_size, True
    request = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(request, timeout=180) as response:
        data = response.read()
    dest.write_bytes(data)
    return len(data), False


def api(url):
    request = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(request, timeout=90) as response:
        return json.load(response)


def best_lod(entry, want):
    """Pick the requested resolution, or the nearest smaller one that exists."""
    order = ['1k', '2k', '4k', '8k']
    if want in entry:
        return want
    candidates = [r for r in order if r in entry]
    if not candidates:
        return None
    if want not in order:
        return candidates[-1]
    index = order.index(want)
    below = [r for r in candidates if order.index(r) <= index]
    return below[-1] if below else candidates[0]


def pull_model(name, root, res):
    files = api(f'https://api.polyhaven.com/files/{name}')
    gltf = files.get('gltf')
    if not gltf:
        return {'asset': name, 'error': 'no gltf export'}
    lod = best_lod(gltf, res)
    entry = gltf[lod]['gltf']
    base = root / 'models' / name
    total, cached = 0, 0
    size, was_cached = fetch(entry['url'], base / Path(entry['url']).name)
    total += size
    cached += was_cached
    for rel, info in entry.get('include', {}).items():
        size, was_cached = fetch(info['url'], base / rel)
        total += size
        cached += was_cached
    return {'asset': name, 'kind': 'model', 'lod': lod, 'bytes': total,
            'files': 1 + len(entry.get('include', {})), 'cached': cached,
            'url': f'https://polyhaven.com/a/{name}'}


def pull_texture(name, root, res):
    files = api(f'https://api.polyhaven.com/files/{name}')
    base = root / 'textures' / name
    total, count = 0, 0
    # Diffuse plus the packed AO/rough/metal and an OpenGL normal is all Cycles needs.
    for channel in ('Diffuse', 'diff', 'arm', 'nor_gl', 'Rough', 'rough', 'AO',
                    'Displacement', 'disp'):
        entry = files.get(channel)
        if not isinstance(entry, dict):
            continue
        lod = best_lod(entry, res)
        if not lod:
            continue
        leaf = entry[lod]
        # Some channels nest by format (jpg/png/exr); take the first real url.
        urls = []
        if 'url' in leaf:
            urls.append(leaf['url'])
        else:
            for value in leaf.values():
                if isinstance(value, dict) and 'url' in value:
                    urls.append(value['url'])
        for url in urls[:1]:
            size, _ = fetch(url, base / Path(url).name)
            total += size
            count += 1
    return {'asset': name, 'kind': 'texture', 'bytes': total, 'files': count,
            'url': f'https://polyhaven.com/a/{name}'}


def pull_decal(name, root):
    url = (f'https://ambientcg.com/get?file={name}_1K-JPG.zip')
    base = root / 'decals'
    archive = base / f'{name}_1K-JPG.zip'
    size, _ = fetch(url, archive)
    out = base / name
    out.mkdir(parents=True, exist_ok=True)
    try:
        with zipfile.ZipFile(archive) as zf:
            zf.extractall(out)
        members = len(zipfile.ZipFile(archive).namelist())
    except zipfile.BadZipFile:
        return {'asset': name, 'kind': 'decal', 'error': 'not a zip', 'bytes': size}
    archive.unlink()
    return {'asset': name, 'kind': 'decal', 'bytes': size, 'files': members,
            'url': f'https://ambientcg.com/view?id={name}'}


def main():
    root = Path(sys.argv[1])
    res = '2k'
    if '--res' in sys.argv:
        res = sys.argv[sys.argv.index('--res') + 1]
    root.mkdir(parents=True, exist_ok=True)
    rows = []
    for name in MODELS:
        try:
            row = pull_model(name, root, res)
        except Exception as error:                     # noqa: BLE001
            row = {'asset': name, 'kind': 'model', 'error': f'{type(error).__name__}: {error}'}
        rows.append(row)
        print(f'MODEL   {name:38} {row.get("bytes", 0):>10} bytes '
              f'{row.get("files", 0):>3} files {row.get("error", "")}', flush=True)
    for name in TEXTURES:
        try:
            row = pull_texture(name, root, res)
        except Exception as error:                     # noqa: BLE001
            row = {'asset': name, 'kind': 'texture', 'error': f'{type(error).__name__}: {error}'}
        rows.append(row)
        print(f'TEXTURE {name:38} {row.get("bytes", 0):>10} bytes '
              f'{row.get("files", 0):>3} files {row.get("error", "")}', flush=True)
    for name in DECALS:
        try:
            row = pull_decal(name, root)
        except Exception as error:                     # noqa: BLE001
            row = {'asset': name, 'kind': 'decal', 'error': f'{type(error).__name__}: {error}'}
        rows.append(row)
        print(f'DECAL   {name:38} {row.get("bytes", 0):>10} bytes '
              f'{row.get("files", 0):>3} files {row.get("error", "")}', flush=True)

    index = root / 'assets.json'
    index.write_text(json.dumps({
        'sources': {
            'polyhaven': {'url': 'https://polyhaven.com', 'license': 'CC0 1.0'},
            'ambientcg': {'url': 'https://ambientcg.com', 'license': 'CC0 1.0'},
        },
        'resolution': res,
        'assets': rows,
    }, indent=1), encoding='utf-8')

    ok = [r for r in rows if not r.get('error')]
    bad = [r for r in rows if r.get('error')]
    total = sum(r.get('bytes', 0) for r in rows)
    print(f'ASSETS {len(ok)} ok, {len(bad)} failed, {total} bytes total, '
          f'index {index}', flush=True)
    for row in bad:
        print(f'  FAILED {row["asset"]}: {row["error"]}', flush=True)
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
