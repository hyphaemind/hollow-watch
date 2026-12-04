"""Build the step 3 concept gate plate and print the histogram both sides measure.

Mood only: the plate exists to compare value structure and material feel, never framing.
"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw


def stats(image):
    grey = image.convert('L')
    values = sorted(grey.getdata())
    n = len(values)
    mean = sum(values) / n / 255
    below = sum(1 for v in values if v < 0.15 * 255) / n
    pick = lambda q: values[int(q * (n - 1))] / 255
    return mean, below, (pick(.1), pick(.5), pick(.9))


def label(draw, box, text):
    draw.rectangle(box, fill=(0, 0, 0))
    draw.text((box[0] + 10, box[1] + 8), text, fill=(255, 255, 255))


def main():
    concept = Image.open(sys.argv[1]).convert('RGB')
    build = Image.open(sys.argv[2]).convert('RGB')
    out = Path(sys.argv[3])

    for name, image in (('CONCEPT', concept), ('BUILD', build)):
        mean, below, (p10, p50, p90) = stats(image)
        print(f'{name} mean {mean:.4f} below.15 {below * 100:.1f} p10/p50/p90 '
              f'[{p10:.3f}, {p50:.3f}, {p90:.3f}]')

    width = 1280
    pair = [im.resize((width, round(width * im.height / im.width))) for im in (concept, build)]
    bar = 34
    plate = Image.new('RGB', (width, sum(im.height + bar for im in pair) + 44), (12, 14, 16))
    draw = ImageDraw.Draw(plate)
    y = 0
    for text, im in zip(('A: CONCEPT  (mood target only, never framing)',
                         'B: LIVE BUILD  (three.js, CC0 PBR sets, step 3)'), pair):
        label(draw, (0, y, width, y + bar), text)
        plate.paste(im, (0, y + bar))
        y += bar + im.height
    label(draw, (0, y, width, y + 44),
          'FRAMING COMES FROM layout/hollow-watch-layout.json. CONCEPT IS NEVER TRACED OR SAMPLED.')
    plate.save(out, quality=92)
    print('PLATE', out, out.stat().st_size, plate.size)


if __name__ == '__main__':
    main()
