"""Overlay the layout v2 quads on a render, so the fit is checked by eye as well as by number.

The numeric check lives in tools/check-layout-v2.mjs. This exists because a number can
pass while the picture is wrong: the quad can be in the right place and the hole behind
it can still be solid wall.
"""
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw


def main():
    layout = json.loads(Path(sys.argv[1]).read_text(encoding='utf-8'))
    mode = sys.argv[2]
    source = Path(sys.argv[3])
    target = Path(sys.argv[4])

    image = Image.open(source).convert('RGB')
    width, height = image.size
    draw = ImageDraw.Draw(image, 'RGBA')
    for cell_id, cell in layout[mode]['cells'].items():
        points = [(x * width, y * height) for x, y in cell['quad']]
        draw.polygon(points, outline=(0, 255, 140, 255))
        draw.text((points[0][0] + 3, points[0][1] + 3), cell_id, fill=(0, 255, 140, 255))
    for name, colour in (('hero', (255, 120, 0, 255)),):
        x0, y0, x1, y1 = layout[mode][name]['bbox']
        draw.rectangle([x0 * width, y0 * height, x1 * width, y1 * height], outline=colour)
    for name, colour in layout[mode]['ui'].items():
        x0, y0, x1, y1 = layout[mode]['ui'][name]
        draw.rectangle([x0 * width, y0 * height, x1 * width, y1 * height], outline=(80, 160, 255, 160))
        draw.text((x0 * width + 3, y0 * height + 3), name, fill=(80, 160, 255, 200))
    image.save(target)
    print(f'OVERLAY {target} {image.size} {target.stat().st_size} bytes')


if __name__ == '__main__':
    main()
