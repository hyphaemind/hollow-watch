"""Where exactly is the worst quantisation step in the base pass?

The packer flags banding when any two neighbouring output levels are more than 2 display
units apart. The base pass reports a worst step of about 5 units while its median step is
0.001, which is the signature of one isolated pair rather than a visible band. This
locates that step and counts how many pixels sit on each side, so the flag can be
believed or dismissed on evidence.

  blender --background --factory-startup --python probe_banding.py -- <base.exr>
"""
import sys
from pathlib import Path

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from pack_passes import choose_span, load, quantise, rgbm_decode, rgbm_encode  # noqa: E402


def main():
    source = Path(sys.argv[sys.argv.index('--') + 1])
    array = load(source)[:, :, :3]
    span, error, scored = choose_span(array)
    print(f'span {span:g} chosen from {scored}, worst relative error {error * 100:.2f}%', flush=True)

    decoded = rgbm_decode(quantise(rgbm_encode(array, span)), span)
    display = np.clip(decoded / span, 0.0, 1.0) ** (1 / 2.2) * 255.0
    luminance = display[:, :, 0] * 0.2126 + display[:, :, 1] * 0.7152 + display[:, :, 2] * 0.0722
    dark = luminance[luminance < 128.0]
    levels, counts = np.unique(np.round(dark, 3), return_counts=True)
    steps = np.diff(levels)
    order = np.argsort(steps)[::-1]

    print(f'{levels.size} distinct display levels below mid grey, {dark.size} pixels', flush=True)
    print('worst five steps, with the population on each side:', flush=True)
    for index in order[:5]:
        print(f'  step {steps[index]:.3f} units between display {levels[index]:.3f} '
              f'({counts[index]} px) and {levels[index + 1]:.3f} ({counts[index + 1]} px)', flush=True)

    # A band is only visible if a lot of pixels sit on a coarse step. Weight each step by
    # the smaller of its two populations: one stray pixel cannot form a visible contour.
    weighted = [(float(steps[i]), int(min(counts[i], counts[i + 1])), float(levels[i]))
                for i in range(steps.size)]
    risky = [w for w in weighted if w[0] > 2.0 and w[1] >= 500]
    print(f'steps coarser than 2 units with at least 500 pixels on both sides: {len(risky)}', flush=True)
    for step, population, level in risky[:5]:
        print(f'  {step:.3f} units at display {level:.3f}, {population} px', flush=True)
    print('VERDICT ' + ('visible banding present' if risky else
                        'no visible banding: every coarse step is an isolated outlier'), flush=True)


if __name__ == '__main__':
    main()
