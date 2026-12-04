"""Unpack the Fab / Megascans zips and report exactly what is in each one.

The downloads are named `<item>_<hash>_<format>_mid.zip`, so the item name is recoverable
from the filename and nothing has to be typed twice. Each archive is extracted to
assets_src/megascans/<item>/ and then INSPECTED rather than assumed: meshes, textures,
their sizes and the texture resolutions actually present, because "Medium quality" on Fab
means different pixel counts for a mesh kit and for a texture set, and the material wiring
later depends on which maps exist.

  python unpack-megascans.py <megascans_dir>
"""
import json
import re
import sys
import zipfile
from collections import Counter
from pathlib import Path

MESH_EXT = {'.gltf', '.glb', '.fbx', '.obj', '.usdz', '.usdc', '.abc', '.ztl'}
TEX_EXT = {'.jpg', '.jpeg', '.png', '.exr', '.tga', '.tif', '.tiff'}
# Map-name fragments Megascans uses, so the report says what can be wired, not just
# how many files there are.
MAP_HINTS = ('albedo', 'basecolor', 'base_color', 'diffuse', 'normal', 'roughness',
             'rough', 'metal', 'ao', 'occlusion', 'opacity', 'alpha', 'displacement',
             'height', 'cavity', 'gloss', 'specular', 'translucency', 'orm', 'arm',
             'mask', 'emissive', 'bump', 'curvature')


def item_name(filename):
    """`modular_building_roof_kit_vjrxedtdw_gltf_mid.zip` -> `modular_building_roof_kit`."""
    stem = Path(filename).stem
    # Strip the trailing quality/format/hash segments Fab appends.
    stem = re.sub(r'_(gltf|glb|fbx|ue|unity|2k|4k|1k|8k|mid|high|low|raw)(?=_|$)', '',
                  stem, flags=re.I)
    stem = re.sub(r'_[a-z0-9]{5,12}$', '', stem)
    return stem.strip('_')


def resolution_of(path):
    """Pixel size from the file header, without a decoding dependency."""
    try:
        data = path.open('rb').read(32)
    except OSError:
        return None
    if data[:8] == b'\x89PNG\r\n\x1a\n':
        return (int.from_bytes(data[16:20], 'big'), int.from_bytes(data[20:24], 'big'))
    if data[:2] == b'\xff\xd8':
        # JPEG: walk the segment chain for a start-of-frame marker.
        try:
            with path.open('rb') as handle:
                handle.read(2)
                while True:
                    marker = handle.read(2)
                    if len(marker) < 2 or marker[0] != 0xFF:
                        return None
                    if 0xC0 <= marker[1] <= 0xCF and marker[1] not in (0xC4, 0xC8, 0xCC):
                        handle.read(3)
                        height = int.from_bytes(handle.read(2), 'big')
                        width = int.from_bytes(handle.read(2), 'big')
                        return (width, height)
                    length = int.from_bytes(handle.read(2), 'big')
                    handle.seek(length - 2, 1)
        except OSError:
            return None
    return None


def main():
    root = Path(sys.argv[1])
    zips = sorted((root / '_zips').glob('*.zip'))
    if not zips:
        raise SystemExit(f'no zips under {root / "_zips"}')
    report = []
    for archive in zips:
        name = item_name(archive.name)
        target = root / name
        target.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(archive) as zf:
            members = zf.namelist()
            zf.extractall(target)
        files = [p for p in target.rglob('*') if p.is_file()]
        meshes = [p for p in files if p.suffix.lower() in MESH_EXT]
        textures = [p for p in files if p.suffix.lower() in TEX_EXT]
        others = [p for p in files
                  if p.suffix.lower() not in MESH_EXT | TEX_EXT]
        maps = Counter()
        for texture in textures:
            low = texture.name.lower()
            hit = next((h for h in MAP_HINTS if h in low), 'unknown')
            maps[hit] += 1
        resolutions = Counter()
        for texture in textures:
            size = resolution_of(texture)
            if size:
                resolutions[f'{size[0]}x{size[1]}'] += 1
        row = {
            'item': name,
            'zip': archive.name,
            'zip_bytes': archive.stat().st_size,
            'members': len(members),
            'unpacked_bytes': sum(p.stat().st_size for p in files),
            'meshes': [{'file': str(p.relative_to(target)), 'bytes': p.stat().st_size}
                       for p in sorted(meshes)],
            'texture_count': len(textures),
            'texture_bytes': sum(p.stat().st_size for p in textures),
            'maps': dict(maps.most_common()),
            'resolutions': dict(resolutions.most_common()),
            'other_files': [str(p.relative_to(target)) for p in sorted(others)][:8],
            'dir': str(target),
        }
        report.append(row)
        print(f'=== {name}', flush=True)
        print(f'    zip {archive.stat().st_size} bytes -> unpacked '
              f'{row["unpacked_bytes"]} bytes in {len(files)} files', flush=True)
        for mesh in row['meshes']:
            print(f'    MESH    {mesh["file"]}  {mesh["bytes"]} bytes', flush=True)
        print(f'    TEXTURES {len(textures)} files, {row["texture_bytes"]} bytes, '
              f'resolutions {row["resolutions"]}', flush=True)
        print(f'    MAPS    {row["maps"]}', flush=True)
        if row['other_files']:
            print(f'    OTHER   {row["other_files"]}', flush=True)

    out = root / 'megascans-inventory.json'
    out.write_text(json.dumps(report, indent=1), encoding='utf-8')
    print(f'INVENTORY {out} ({out.stat().st_size} bytes), {len(report)} items, '
          f'{sum(r["unpacked_bytes"] for r in report)} bytes unpacked total', flush=True)


if __name__ == '__main__':
    main()
