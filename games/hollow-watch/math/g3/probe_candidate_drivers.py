"""Compare temporary G3 rule ablations without editing the candidate on disk."""
from argparse import ArgumentParser
from copy import deepcopy

import model
from simulate import simulate


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--seed', type=int, default=24701)
    parser.add_argument('--n', type=int, default=20_000)
    args = parser.parse_args()
    candidate = model.load()
    recorded = model.CONFIG.read_bytes()
    original_ways = model.ways

    print(f'Seed {args.seed}; {args.n:,} paid rounds per diagnostic; not calibration')
    print('Probe | Base pp | Night Watch pp | Descent pp | Boss Hunt pp | Total % | Cap hits')
    try:
        for probe in ('unchanged', 'H3 pay neutralized', 'no natural Z2', 'no board Z1', 'holes ignored at payout'):
            cfg = deepcopy(candidate)
            if probe == 'H3 pay neutralized':
                cfg['pays']['H3'] = [0] * 3
            if probe in ('no natural Z2', 'no board Z1'):
                symbol = 'Z2' if probe == 'no natural Z2' else 'Z1'
                for mode in ('base', 'night'):
                    cfg[mode]['fill'] = [e for e in cfg[mode]['fill'] if e[0] != symbol]
            if probe == 'holes ignored at payout':
                def without_holes(values, grid, holes=model.NO_HOLES):
                    return original_ways(values, grid, model.NO_HOLES)
                model.ways = without_holes
            result = simulate(args.seed, 0, args.n, cfg).summary()
            values = [result['stages'][stage]['mean_pp'] for stage in ('base', 'night', 'descent', 'boss')]
            line = ' | '.join(f'{x:.2f}' for x in (*values, result['mean_pct']))
            print(f'{probe} | {line} | {result["cap_hits"]}')
    finally:
        model.ways = original_ways
        assert model.CONFIG.read_bytes() == recorded
    print('Candidate unchanged on disk. Effects interact; do not add these deltas.')


if __name__ == '__main__':
    main()
