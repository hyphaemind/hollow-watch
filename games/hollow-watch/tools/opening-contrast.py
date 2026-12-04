"""Measure whether each opening actually reads as an opening in a plate.

A quad can sit in exactly the right place over solid wall and the numbers still pass.
This samples the mean luminance inside each cell quad and in a ring just outside it, and
reports the ratio. An opening with a lit room behind it is brighter than its wall; a
quad painted on masonry is not.
"""
import json
import sys
from pathlib import Path

from PIL import Image


def mean(pixels, width, height, box):
    x0, y0, x1, y1 = [max(0, int(v)) for v in box]
    x1, y1 = min(width, x1), min(height, y1)
    total, count = 0.0, 0
    for y in range(y0, y1):
        row = y * width
        for x in range(x0, x1):
            r, g, b = pixels[row + x][:3]
            total += 0.2126 * r + 0.7152 * g + 0.0722 * b
            count += 1
    return (total / count / 255) if count else 0.0


def main():
    layout = json.loads(Path(sys.argv[1]).read_text(encoding='utf-8'))
    mode = sys.argv[2]
    image = Image.open(sys.argv[3]).convert('RGB')
    width, height = image.size
    pixels = list(image.getdata())

    ratios = []
    for cell_id, cell in layout[mode]['cells'].items():
        xs = [p[0] * width for p in cell['quad']]
        ys = [p[1] * height for p in cell['quad']]
        # Inset so the sample is the opening, not its jamb.
        pad_x, pad_y = (max(xs) - min(xs)) * 0.22, (max(ys) - min(ys)) * 0.18
        inside = mean(pixels, width, height, [min(xs) + pad_x, min(ys) + pad_y, max(xs) - pad_x, max(ys) - pad_y])
        grow_x, grow_y = (max(xs) - min(xs)) * 0.7, (max(ys) - min(ys)) * 0.35
        outer = mean(pixels, width, height, [min(xs) - grow_x, min(ys) - grow_y, max(xs) + grow_x, max(ys) + grow_y])
        wall = (outer * (1 + 2 * 0.7) * (1 + 2 * 0.35) - inside) / max(1e-6, (1 + 2 * 0.7) * (1 + 2 * 0.35) - 1)
        ratio = inside / max(1e-6, wall)
        ratios.append((cell_id, inside, wall, ratio))
        print(f'  {cell_id} opening {inside:.4f} wall {wall:.4f} ratio {ratio:.2f}x')
    worst = min(r for _, _, _, r in ratios)
    print(f'{mode}: {sum(1 for _, _, _, r in ratios if r >= 1.5)}/15 openings at least 1.5x brighter than their wall, worst {worst:.2f}x')


if __name__ == '__main__':
    main()
