"""Exact Night Watch entry strata; simulate paid continuation with real Base headroom."""
import argparse
from bisect import bisect_right
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from fractions import Fraction
from hashlib import sha256
from itertools import accumulate
import json
from math import comb, sqrt
from pathlib import Path

import model as m


def choose_big(rng, total):
    bits = (total - 1).bit_length()
    while True:
        ticket = 0
        for offset in range(0, bits, 32):
            ticket |= rng.below(1 << min(32, bits - offset)) << offset
        if ticket < total:
            return ticket


class Table:
    def __init__(self, weighted):
        values, weights = zip(*weighted)
        self.values = values
        self.ends = tuple(accumulate(weights))
        self.total = self.ends[-1]

    def draw(self, rng):
        return self.values[bisect_right(self.ends, choose_big(rng, self.total))]


def mask(cells):
    return sum(1 << p for p in cells)


class NightPlan:
    def __init__(self, cfg, *, feature='night'):
        if feature not in ('night', 'boss', 'descent'):
            raise ValueError('unknown entry feature')
        self.cfg = cfg
        self.fill = cfg['base']['fill']
        self.left_fill = [(s, w) for s, w in self.fill if s != 'W']
        p = cfg['base']['proposals']
        d = cfg['proposal_denominator']
        giants = [('H3', c, p['H3_outer' if i in (0, 4) else 'H3_inner']) for i, c in enumerate(m.COLS)]
        giants += [('H2', (a, a + 1, a + 3, a + 4), p['H2']) for a in m.H2_ANCHORS]
        giants += [('H1', c[1:], p['H1']) for c in m.COLS]
        col_masks = [mask(c) for c in m.COLS]
        shape = [(s, c, mask(c), w) for s, c, w in giants]
        groups = defaultdict(list)

        def layouts(i, taken, occupied, mass):
            if i == 5 and (occupied & (511 << 3) == 511 << 3) != (feature == 'boss'):
                return  # A complete middle H3 trio takes priority over both other features.
            if i == len(shape):
                open_counts = tuple(min(2, 3 - (occupied & c).bit_count()) for c in col_masks)
                if (feature == 'boss' or (feature == 'night' and sum(c > 0 for c in open_counts) >= 3)
                        or (feature == 'descent' and all(open_counts[c] for c in m.OUTER_SIGILS))):
                    groups[open_counts].append((taken, mass))
                return
            symbol, cells, footprint, weight = shape[i]
            if occupied & footprint:
                layouts(i + 1, taken, occupied, mass * d)
            else:
                if weight < d:
                    layouts(i + 1, taken, occupied, mass * (d - weight))
                if weight:
                    layouts(i + 1, taken + ((symbol, cells),), occupied | footprint, mass * weight)

        layouts(0, (), 0, 1)
        self.profiles = {}
        weighted = defaultdict(list)
        for vacancies, geometries in sorted(groups.items()):
            scatters = defaultdict(list)

            def scatter(reel, sigils, lanterns, mass):
                if reel == len(vacancies):
                    if (feature == 'boss' or (feature == 'night' and len(lanterns) >= 3)
                            or (feature == 'descent' and sigils == m.OUTER_SIGILS and len(lanterns) < 3)):
                        scatters[len(lanterns)].append(((sigils, lanterns), mass))
                    return
                empty = vacancies[reel]
                side = reel in m.OUTER_SIGILS
                sw = p['Z4'] if side and empty else 0
                for sigil, ws in ((0, (d - sw) if side else 1), (1, sw)):
                    if not ws:
                        continue
                    lw = p['lantern'] if empty > sigil else 0
                    for lantern, wl in ((0, d - lw), (1, lw)):
                        if wl:
                            scatter(reel + 1, sigils + ((reel,) if sigil else ()),
                                    lanterns + ((reel,) if lantern else ()), mass * ws * wl)

            scatter(0, (), (), 1)
            if scatters:
                g = Table(geometries)
                self.profiles[vacancies] = (g, {n: Table(xs) for n, xs in scatters.items()})
                for n, t in self.profiles[vacancies][1].items():
                    weighted[n].append((vacancies, g.total * t.total))
        self.counts = {n: Table(xs) for n, xs in sorted(weighted.items())}
        elder = dict(cfg['base']['lantern'])
        e = Fraction(elder['Z3E'], sum(elder.values()))
        denom = d ** (len(shape) + len(col_masks) + len(m.OUTER_SIGILS))
        self.rates = {}
        for n, table in self.counts.items():
            for k in range(n + 1):
                chance = Fraction(table.total, denom) * comb(n, k) * e ** k * (1 - e) ** (n - k)
                if chance:
                    self.rates[n, k] = chance

    def board(self, key, rng):
        n, k = key
        geometry, scatter = self.profiles[self.counts[n].draw(rng)]
        board = {}
        for symbol, cells in geometry.draw(rng):
            cell = m.Cell(symbol, anchor=cells[0])
            board.update((p, cell) for p in cells)
        sigils, lanterns = scatter[n].draw(rng)
        elders = set(m.select(rng, list(lanterns), k))
        for reels, glyph in ((sigils, 'Z4'), (lanterns, 'Z3')):
            for reel in reels:
                vacant = [p for p in m.COLS[reel] if p not in board]
                board[vacant[rng.below(len(vacant))]] = m.Cell('Z3E' if glyph == 'Z3' and reel in elders else glyph)
        for p in m.CELLS:
            if p not in board:
                symbol = m.choose(rng, self.left_fill if p < 3 else self.fill)
                board[p] = m.new_cell(self.cfg, rng, f'M{p % 3 + 1}' if symbol == 'M' else symbol)
        return tuple(board[p] for p in m.CELLS)


def combine(rows):
    mean = variance = Fraction(0)
    for weight, n, total, square in rows:
        mean += weight * Fraction(total, n)
        variance += weight ** 2 * Fraction(n * square - total * total, n * n * (n - 1))
    return float(mean), 1.96 * sqrt(variance)


def sample(cfg, key, seed, start, n):
    plan = NightPlan(cfg)
    quick = cfg['quickdraw']
    total = square = caps = suppressed = headroom = 0
    for i in range(start, start + n):
        rng = m.IndexedRng(seed, i)
        board = plan.board(key, rng)
        requested = m.choose(rng, quick['count']) if m.choose(rng, quick['attempt']) else 0
        reveal = m.resolve_grid(cfg, rng, board, requested)
        ledger = m.Ledger(cfg['cap'])
        m.settle_grid(cfg, reveal, ledger, 'base')
        before = ledger.total
        headroom += ledger.cap - before
        if ledger.cap_source:
            suppressed += 1
        else:
            m.night_watch(cfg, rng, ledger, *key)
        value = ledger.total - before
        caps += ledger.cap_source == 'night'
        total += value
        square += value * value
    return dict(n=n, start=start, credit_hundredths=total, squares=square,
                caps=caps, suppressed=suppressed, mean_headroom_x=headroom / (100 * n))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', type=Path, required=True)
    parser.add_argument('--seed', type=int, required=True)
    parser.add_argument('--n', type=int, required=True, help='Conditioned Base rounds per entry class')
    parser.add_argument('--workers', type=int, default=1)
    args = parser.parse_args()
    payload = args.config.read_bytes()
    cfg = m.parse_config(payload)
    plan = NightPlan(cfg)
    if not (2 <= args.n and 1 <= args.workers <= 32 and 0 <= args.seed < 2**64
            and 0 < len(plan.rates) * args.n < 2**64):
        parser.error('invalid sample size, worker count, seed or zero Night Watch entry mass')
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        work = [(key, rate, pool.submit(sample, cfg, key, args.seed, index * args.n, args.n))
                for index, (key, rate) in enumerate(plan.rates.items())]
        rows = []
        for key, rate, task in work:
            row = task.result()
            mean = row['credit_hundredths'] / row['n'] / 100
            rows.append(dict(lanterns=key[0], elders=key[1], probability=str(rate),
                             conditional_mean_x=mean, weighted_night_pp=100 * float(rate) * mean, **row))
    mean, half = combine((Fraction(r['probability']), r['n'], r['credit_hundredths'], r['squares']) for r in rows)
    source = sha256(b'\0'.join(p.read_bytes() for p in (Path(__file__), Path(m.__file__))))
    print(json.dumps(dict(seed=args.seed, config_version=cfg['version'], config_sha256=sha256(payload).hexdigest(),
                          source_sha256=source.hexdigest(), night_pp=mean, half_width_pp=half,
                          entry_mass=str(sum(plan.rates.values())), strata=rows), indent=2))


if __name__ == '__main__':
    main()
