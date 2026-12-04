"""Fetch the CC0 PBR sets for Hollow Watch step 3 and record their provenance.

ambientCG publishes everything as CC0; this pulls the 1K JPG pack for each set and
keeps only the maps the runtime binds, so the repository never carries the archives.
"""
import io
import json
import sys
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path

API = 'https://ambientcg.com/api/v2/full_json'
# role -> candidate search terms, tried in order. One set per surface the greybox has.
WANTED = {
    'brick': ['Bricks'],
    'plaster': ['Plaster', 'Concrete'],
    'clapboard': ['WoodSiding', 'Planks', 'Wood'],
    'cobblestone': ['PavingStones', 'Cobblestone'],
    'slate': ['RoofingTiles', 'Rocks'],
    'rusted_metal': ['MetalPlates', 'Metal'],
}
KEEP = {'Color': 'color', 'NormalGL': 'normal', 'Roughness': 'roughness',
        'AmbientOcclusion': 'ao'}


def get(url):
    # ambientCG rejects urllib's default agent with a 403.
    request = urllib.request.Request(url, headers={
        'User-Agent': 'hollow-watch-asset-fetch/1.0 (+contact via repository owner)',
        'Accept': '*/*',
    })
    with urllib.request.urlopen(request, timeout=120) as response:
        return response.read()


def search(terms):
    for term in terms:
        query = urllib.parse.urlencode({
            'q': term, 'type': 'Material', 'sort': 'Popular', 'limit': 12,
            'include': 'downloadData',
        })
        payload = json.loads(get(f'{API}?{query}'))
        for asset in payload.get('foundAssets', []):
            zips = asset.get('downloadFolders', {}).get('default', {}).get('downloadFiletypeCategories', {}).get('zip', {}).get('downloads', [])
            hit = next((z for z in zips if z.get('attribute') == '1K-JPG'), None)
            if hit:
                return asset['assetId'], hit['downloadLink'], asset.get('displayName') or asset['assetId']
    raise RuntimeError(f'no 1K-JPG pack for any of {terms}')


def main():
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    manifest = {}
    for role, terms in WANTED.items():
        asset_id, link, title = search(terms)
        archive = zipfile.ZipFile(io.BytesIO(get(link)))
        saved = {}
        for name in archive.namelist():
            for suffix, short in KEEP.items():
                if name.endswith(f'_{suffix}.jpg'):
                    target = out / f'{role}_{short}.jpg'
                    target.write_bytes(archive.read(name))
                    saved[short] = {'file': target.name, 'bytes': target.stat().st_size}
        if 'color' not in saved:
            raise RuntimeError(f'{asset_id} has no colour map')
        manifest[role] = {
            'assetId': asset_id, 'title': title, 'source': 'ambientCG', 'licence': 'CC0 1.0',
            'url': f'https://ambientcg.com/view?id={asset_id}', 'pack': '1K-JPG', 'maps': saved,
        }
        print('FETCHED', role, asset_id, sorted(saved), flush=True)
    (out / 'materials.json').write_text(json.dumps(manifest, indent=2), encoding='utf-8')
    print('MANIFEST', out / 'materials.json')


if __name__ == '__main__':
    main()
