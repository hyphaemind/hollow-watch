"""Exact, standalone reference for Boss Hunt and The Descent.

This reads design tables or development JSON, not the model or an RGS. Results use full
starting headroom and are not main-game RTP estimates or production odds.
"""
import argparse
from collections import Counter
from fractions import Fraction
from functools import cache
import json
from pathlib import Path

DESIGN = Path(__file__).resolve().parents[1] / 'design' / 'MATH_DESIGN.md'


def rows(title, following, doc):
    section = doc.split(title, 1)[1].split(following, 1)[0]
    return [tuple(x.strip() for x in line.strip('|').split('|'))
            for line in section.splitlines() if line.startswith('|')]


def boss_reference(firing, z_weights, tiers, *, rounds=3, wild_damage=1, burst_damage=2):
    blank, wild, burst, multiplier = firing
    values, faces = z_weights
    bins = sum(faces)
    cells = [(0, 0, blank * bins), (wild_damage, 0, wild * bins), (burst_damage, 0, burst * bins)]
    cells.extend((0, v, multiplier * w) for v, w in zip(values, faces, strict=True))
    joint = {(0, 0): 1}
    for _ in range(6):
        joined = Counter()
        for (hits, mul), mass in joint.items():
            for dh, dm, w in cells:
                joined[hits + dh, mul + dm] += mass * w
        joint = joined
    damage = Counter()
    for (hits, mul), weight in joint.items():
        damage[hits * max(1, mul)] += weight
    denominator = sum(firing) ** 6 * bins ** 6
    assert sum(damage.values()) == denominator
    probability = {d: Fraction(w, denominator) for d, w in damage.items()}

    @cache
    def kill(hp, remaining):
        if hp <= 0:
            return Fraction(1)
        if remaining == 0:
            return Fraction(0)
        return probability[0] * kill(hp, remaining - 1) + sum(
            p * kill(hp - d, rounds) for d, p in probability.items() if d)

    all_clears = Fraction(1)
    mean = Fraction(0)
    chances = []
    for hp, bounty in tiers:
        conditional = kill(hp, rounds)
        chances.append(conditional)
        all_clears *= conditional
        mean += all_clears * bounty
    assert all(0 < p < 1 for p in chances)
    return chances, mean


def descent_reference(floors, cap=10_000):
    # Terminal values are lifted to the common denominator for the remaining
    # floors. This counts exact weight without expanding already-ended paths.
    length = len(floors)
    suffix_mass = [1] * (length + 1)
    for i in range(length - 1, -1, -1):
        aw, _, rw, _, lw, bw = floors[i]
        weights = (aw, rw, lw, bw)
        if min(weights) < 0 or not sum(weights):
            raise ValueError(f'invalid outcome weights on floor {i + 1}')
        suffix_mass[i] = suffix_mass[i + 1] * sum(weights)

    @cache
    def step(i, ammo, mult, shield):
        bank = ammo * mult
        if i == length or bank >= cap:
            mass = suffix_mass[i]
            return min(bank, cap) * mass, int(bank >= cap) * mass
        aw, value, rw, inc, lw, bw = floors[i]
        ammo_gain = step(i + 1, ammo + value, mult, shield)
        relic = step(i + 1, ammo, mult + inc, shield)
        lurker = step(i + 1, ammo, mult, False) if shield else (bank * suffix_mass[i + 1], 0)
        bullet = step(i + 1, ammo, mult, True)
        return tuple(sum(w * r[j] for w, r in ((aw, ammo_gain), (rw, relic), (lw, lurker), (bw, bullet)))
                     for j in range(2))

    mean, cap_mass = step(0, 0, 1, False)
    return Fraction(mean, suffix_mass[0]), Fraction(cap_mass, suffix_mass[0])


def print_reference(label, chances, boss_mean, h3_per_middle, descent_mean, descent_cap):
    print(f'Exact standalone {label}; full headroom, not main-game RTP')
    print('Boss conditional clears:', ', '.join(f'{float(p):.4%}' for p in chances))
    print(f'Boss full-headroom expected bounty: {float(boss_mean):.4f}x')
    if h3_per_middle:
        print(f'Boss base eligibility before cap: 1 in {float(1 / h3_per_middle**3):.0f}')
    print(f'Boss contribution upper bound: {float(boss_mean * h3_per_middle**3):.4%}')
    print(f'Descent full-headroom expected bank: {float(descent_mean):.4f}x')
    print(f'Descent full-headroom cap probability: {float(descent_cap):.6%}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', type=Path)
    args = parser.parse_args()
    if args.config is not None:
        config = json.loads(args.config.read_bytes())
        boss = config['boss_hunt']
        if sum(boss['bounties']) > config['cap']:
            parser.error('standalone Boss recurrence requires total bounties at or below the cap')
        firing = dict(boss['firing'])
        tiers = zip(boss['hp'], (Fraction(b, 100) for b in boss['bounties']), strict=True)
        chances, boss_mean = boss_reference(
            tuple(firing[key] for key in ('blank', 'W', 'Z1', 'Z2')),
            tuple(zip(*config['z2'], strict=True)), tiers, rounds=boss['rounds'],
            wild_damage=boss['damage']['W'], burst_damage=boss['damage']['Z1'])
        descent_mean, descent_cap = descent_reference(config['descent'], cap=config['cap'])
        h3 = Fraction(config['base']['proposals']['H3_inner'], config['proposal_denominator'])
        print_reference(config['version'], chances, boss_mean, h3, descent_mean / 100, descent_cap)
        return

    doc = DESIGN.read_text(encoding='utf-8')
    boss = rows('### A2.4 Boss Hunt', '### A2.5', doc)
    firing = tuple(map(int, next(r[1:] for r in boss if r[0] == 'Provisional weight')))
    tiers = [(int(r[2]), int(r[3])) for r in boss if r[0].isdigit()]
    paymod = rows('### A1.1 Weighted placement candidate', '### A1.2', doc)
    z = tuple(tuple(map(int, next(r[1:] for r in paymod if r[0] == name)))
              for name in ('Z2 value', 'Weight'))
    h3_per_middle = Fraction(int(next(r[2] for r in paymod if r[1].startswith('H3, one candidate'))), 1000)
    floors = [tuple(map(int, r[1:])) for r in rows('### A2.3 The Descent', '### A2.4', doc) if r[0].isdigit()]
    assert descent_reference([(100, 7, 0, 0, 0, 0)]) == (Fraction(7), Fraction(0))
    assert descent_reference([(100, 11, 0, 0, 0, 0)], cap=10) == (Fraction(10), Fraction(1))
    chances, boss_mean = boss_reference(firing, z, tiers)
    assert 0 < boss_mean < sum(bounty for _, bounty in tiers)
    descent_mean, descent_cap = descent_reference(floors)
    assert 0 < descent_mean < 10_000 and 0 < descent_cap < 1
    print_reference('G2 candidates', chances, boss_mean, h3_per_middle, descent_mean, descent_cap)


if __name__ == '__main__':
    main()
