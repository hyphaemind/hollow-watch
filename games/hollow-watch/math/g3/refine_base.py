"""Probe Base credit by exact Quickdraw and initial Colossus count strata."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from fractions import Fraction
from hashlib import sha256
from itertools import product
import json
from math import comb, fsum, sqrt
from pathlib import Path

import model as m
from probe_night import combine
from refine_night import allocate


def rates(cfg):
    q = cfg['quickdraw']
    attempt = dict(q['attempt'])
    p = Fraction(attempt[True], sum(attempt.values()))
    draw = {0: 1 - p} | {k: p * Fraction(w, sum(v for _, v in q['count'])) for k, w in q['count']}
    d = cfg['proposal_denominator']
    props = cfg['base']['proposals']
    inside, edge = (Fraction(props[k], d) for k in ('H3_inner', 'H3_outer'))
    def chance(n, k, rate):
        return comb(n, k) * rate ** k * (1 - rate) ** (n - k)
    law = {}
    for k, i, o in product(draw, range(4), range(3)):
        prob = draw[k] * chance(3, i, inside) * chance(2, o, edge)
        if prob:
            law[k, i, o] = prob
    assert sum(law.values()) == 1
    return law


class ColossusDraws:
    def __init__(self, rng, mask, denominator):
        self.rng = rng
        self.tickets = iter(0 if i in mask else denominator - 1 for i in range(5))
        self.denominator = denominator

    def below(self, n):
        ticket = next(self.tickets, None)
        if ticket is None:
            return self.rng.below(n)
        if n != self.denominator:
            raise ValueError('initial Colossus draw contract changed')
        return ticket


def conditioned_board(cfg, rng, inner, outer):
    mask = set(m.select(rng, [1, 2, 3], inner) + m.select(rng, [0, 4], outer))
    # The first five proposals are disjoint full-column placements on the empty Base grid.
    return m.draw_board(cfg, ColossusDraws(rng, mask, cfg['proposal_denominator']), 'base')


def measure(cfg, key, seed, start, n):
    q, inner, outer = key
    total = square = caps = 0
    for i in range(start, start + n):
        rng = m.IndexedRng(seed, i)
        board = conditioned_board(cfg, rng, inner, outer)
        reveal = m.resolve_grid(cfg, rng, board, q)
        ledger = m.Ledger(cfg['cap'])
        m.settle_grid(cfg, reveal, ledger, 'base')
        total += ledger.total
        square += ledger.total ** 2
        caps += bool(ledger.cap_source)
    return n, total, square, caps


def results(pool, cfg, counts, seed, chunk):
    start = 0
    for_key = {}
    for key, n in counts.items():
        for_key[key] = [pool.submit(measure, cfg, key, seed, i, min(chunk, start + n - i))
                        for i in range(start, start + n, chunk)]
        start += n
    return {k: tuple(map(sum, zip(*(f.result() for f in futures), strict=True))) for k, futures in for_key.items()}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--config', type=Path, required=True)
    for key in ('seed', 'pilot-seed', 'pilot-per-class', 'total'):
        ap.add_argument('--' + key, type=int, required=True)
    ap.add_argument('--minimum', type=int, default=2000)
    ap.add_argument('--workers', type=int, default=1)
    ap.add_argument('--chunk', type=int, default=30000)
    args = ap.parse_args()
    payload = args.config.read_bytes()
    cfg = m.parse_config(payload)
    law = rates(cfg)
    if not (0 <= args.seed < 2**64 and 0 <= args.pilot_seed < 2**64 and args.seed != args.pilot_seed
            and 2 <= args.pilot_per_class < 2**64 // len(law) and args.minimum >= 2
            and args.minimum * len(law) <= args.total < 2**64 and args.chunk >= 1 and 1 <= args.workers <= 32):
        ap.error('invalid sample sizes, worker count or seeds')
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        pilot = results(pool, cfg, dict.fromkeys(law, args.pilot_per_class), args.pilot_seed, args.chunk)
        scores = {k: float(law[k]) * sqrt(Fraction(n * t2 - t * t, n * (n - 1))) for k, (n, t, t2, _) in pilot.items()}
        counts = allocate(scores, args.total, args.minimum)
        final = results(pool, cfg, counts, args.seed, args.chunk)
    mean, half = combine((law[k], *r[:3]) for k, r in final.items())
    rows = [dict(quickdraw=k[0], inner_colossi=k[1], outer_colossi=k[2], probability=str(law[k]),
                 n=n, credit_hundredths=t, squares=t2, caps=c, pilot_n=pilot[k][0], pilot_score=scores[k])
            for k, (n, t, t2, c) in final.items()]
    uniform = [args.total // len(law) + (i < args.total % len(law)) for i in range(len(law))]
    ratio = sqrt(fsum(scores[k] ** 2 / counts[k] for k in law)
                 / fsum(scores[k] ** 2 / n for k, n in zip(law, uniform))) if any(scores.values()) else None
    sources = (Path(__file__), Path(m.__file__), Path(__file__).with_name('refine_night.py'), Path(__file__).with_name('probe_night.py'))
    print(json.dumps(dict(config_version=cfg['version'], config_sha256=sha256(payload).hexdigest(),
                          source_sha256=sha256(b'\0'.join(p.read_bytes() for p in sources)).hexdigest(),
                          seed=args.seed, pilot_seed=args.pilot_seed, base_pp=mean, half_width_pp=half,
                          estimated_half_width_ratio_vs_equal_from_pilot=ratio, strata=rows), indent=2))


if __name__ == '__main__':
    main()
