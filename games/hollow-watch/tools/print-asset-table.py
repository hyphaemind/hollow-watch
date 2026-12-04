"""Print the ASSETS.md provenance table from the fetched CC0 manifest."""
import json
import sys
from pathlib import Path

TILE = {'brick': 2.05, 'plaster': 2.6, 'clapboard': 1.6,
        'cobblestone': 2.4, 'slate': 1.8, 'rusted_metal': 1.2}
USE = {
    'brick': 'Front and right facades',
    'plaster': 'Left facade, room interiors, the alley return',
    'clapboard': 'Opening reveals',
    'cobblestone': 'Street surface',
    'slate': 'Window sills and the facade string course',
    'rusted_metal': 'Reserved for fittings, not yet bound',
}

manifest = json.loads(Path(sys.argv[1]).read_text(encoding='utf-8'))
print('| Role | Set | Asset ID | Source | Licence | Maps | Metres per tile | Used on |')
print('| --- | --- | --- | --- | --- | --- | ---: | --- |')
for role, entry in manifest.items():
    maps = ', '.join(sorted(entry['maps']))
    print(f"| {role} | {entry['title']} | `{entry['assetId']}` | [{entry['source']}]({entry['url']}) | "
          f"{entry['licence']} | {maps} | {TILE[role]} | {USE[role]} |")
