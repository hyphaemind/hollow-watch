"""Enumerate natural Base feature entry geometry, independently of the outcome model.

This marginalizes placement, not paying ways. Priority applies before accounting
for Base cap suppression; the resulting entry rates are upper bounds on awards.
"""
import argparse
from collections import defaultdict
from fractions import Fraction
import json
from pathlib import Path


# Bit i denotes opening i in reel-major order (three rows per reel).
COLUMNS = tuple(7 << (3 * reel) for reel in range(5))
MIDDLE = COLUMNS[1] | COLUMNS[2] | COLUMNS[3]
H2 = tuple(27 << top_left for top_left in (3, 4, 6, 7))
OUTER_SIGILS = (0, 2, 4)
EntryClass = tuple[bool, bool, int, int]


def place(states, footprint, weight, denominator):
    result = defaultdict(int)
    for (occupied, boss), mass in states.items():
        if occupied & footprint:
            result[occupied, boss] += mass * denominator
        else:
            if weight < denominator:
                result[occupied, boss] += mass * (denominator - weight)
            if weight:
                result[occupied | footprint, boss] += mass * weight
    return result


def entry_reference(cfg: dict) -> dict[EntryClass, Fraction]:
    d = cfg['proposal_denominator']
    base = cfg['base']
    p = base['proposals']
    if d <= 0 or any(not 0 <= w <= d for w in p.values()):
        raise ValueError('invalid placement weights')
    elder = dict(base['lantern'])
    z3e = Fraction(elder['Z3E'], elder['Z3'] + elder['Z3E'])
    sigil_p, lantern_p = Fraction(p['Z4'], d), Fraction(p['lantern'], d)
    states = {(0, False): 1}
    for reel, column in enumerate(COLUMNS):
        states = place(states, column, p['H3_outer' if reel in (0, 4) else 'H3_inner'], d)
    states = {(mask, mask & MIDDLE == MIDDLE): mass for (mask, _), mass in states.items()}
    for mask in H2:
        states = place(states, mask, p['H2'], d)
    for column in COLUMNS:
        states = place(states, column ^ (column & -column), p['H1'], d)
    denom = d ** (2 * len(COLUMNS) + len(H2))
    assert sum(states.values()) == denom

    # Only 0, 1, or >=2 empty cells matter after giants: the two
    # scatter proposals use at most one open cell each, in fixed order.
    vacancy = defaultdict(int)
    for (mask, boss), mass in states.items():
        empty = tuple(min(2, 3 - (mask & c).bit_count()) for c in COLUMNS)
        vacancy[boss, empty] += mass

    result = defaultdict(Fraction)
    for (boss, empty), initial in vacancy.items():
        scatter = {(True, 0, 0): Fraction(initial, denom)}
        for reel, available in enumerate(empty):
            outer = reel in OUTER_SIGILS
            sp = sigil_p if outer and available else 0
            next_scatter = defaultdict(Fraction)
            for (all_sigils, lanterns, elders), mass in scatter.items():
                for sigil, s_weight in ((False, 1 - sp), (True, sp)):
                    if not s_weight:
                        continue
                    has_sigils = all_sigils and (sigil or not outer)
                    lp = lantern_p if available > sigil else 0
                    for dl, de, lw in ((0, 0, 1 - lp), (1, 0, lp * (1 - z3e)), (1, 1, lp * z3e)):
                        if lw:
                            next_scatter[has_sigils, lanterns + dl, elders + de] += mass * s_weight * lw
            scatter = next_scatter
        for state, mass in scatter.items():
            result[boss, *state] += mass
    assert sum(result.values()) == 1
    return dict(result)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('config', type=Path)
    args = parser.parse_args()
    config = json.loads(args.config.read_bytes())
    distribution = entry_reference(config)
    rates = defaultdict(Fraction)
    for (boss, sigils, lanterns, elders), p in distribution.items():
        eligible = ('boss',) * boss + ('night',) * (lanterns >= 3) + ('descent',) * sigils
        for stage in eligible:
            rates[f'eligible:{stage}'] += p
        if eligible:
            rates[f'priority:{eligible[0]}'] += p
            if eligible[0] == 'night':
                rates[f'night:{lanterns}L/{elders}E'] += p
    print(f'{config["version"]}: exact entry mass = {sum(distribution.values())}; before Base cap')
    for key, p in sorted(rates.items()):
        print(f'{key}: {float(p):.8%} (1 in {float(1/p):.2f})')


if __name__ == '__main__':
    main()
