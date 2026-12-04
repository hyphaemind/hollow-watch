"""Integrate exact Boss/Descent payouts over sampled conditional Base headroom."""
import argparse
from bisect import bisect_left
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from fractions import Fraction as F
from hashlib import sha256
from itertools import accumulate
import json
from math import fsum, log, sqrt
from pathlib import Path
import runpy

import model as m
from probe_night import NightPlan

REFERENCE = Path(__file__).resolve().parents[2] / 'tools/check-feature-reference.py'


class PaidCurve:
    def __init__(self, distribution):
        items = sorted((amount, rate) for amount, rate in distribution.items() if rate)
        self.amounts, weights = zip(*items)
        if sum(weights) != 1 or min(weights) < 0 or self.amounts[0] < 0:
            raise ValueError('invalid payout distribution')
        self.prob = (0, *accumulate(weights))
        self.credit = (0, *accumulate(a * p for a, p in items))

    def at(self, headroom):
        if headroom <= 0:
            return 0, 0  # The feature is not awarded when Base reaches the cap.
        i = bisect_left(self.amounts, headroom)
        tail = 1 - self.prob[i]
        return self.credit[i] + headroom * tail, tail


def boss_bounties(cfg):
    reference = runpy.run_path(str(REFERENCE))['boss_reference']
    rules = cfg['boss_hunt']
    firing = dict(rules['firing'])
    tiers = list(zip(rules['hp'], rules['bounties'], strict=True))
    clears, _ = reference(tuple(firing[k] for k in ('blank', 'W', 'Z1', 'Z2')),
                          tuple(zip(*cfg['z2'])), tiers, rounds=rules['rounds'],
                          wild_damage=rules['damage']['W'], burst_damage=rules['damage']['Z1'])
    mass, bank = F(1), 0
    result = defaultdict(F)
    for p, (_, bounty) in zip(clears, tiers, strict=True):
        result[bank] += mass * (1 - p)
        mass *= p
        bank += bounty
    result[bank] += mass
    return dict(result)


def descent_banks(floors, cap):
    suffix = [1] * (len(floors) + 1)
    for i in range(len(floors) - 1, -1, -1):
        aw, _, rw, _, lw, bw = floors[i]
        weights = aw, rw, lw, bw
        if min(weights) < 0 or not sum(weights):
            raise ValueError('invalid Descent weights')
        suffix[i] = suffix[i + 1] * sum(weights)
    states = {(0, 1, False): 1}
    terminal = Counter()
    for i, (aw, value, rw, step, lw, bw) in enumerate(floors):
        following = Counter()
        for (ammo, factor, shield), mass in states.items():
            for weight, a, f, s, stop in ((aw, ammo + value, factor, shield, False),
                                          (rw, ammo, factor + step, shield, False),
                                          (lw, ammo, factor, False, not shield),
                                          (bw, ammo, factor, True, False)):
                if not weight:
                    continue
                bank = a * f
                if stop or bank >= cap or i + 1 == len(floors):
                    terminal[min(bank, cap)] += mass * weight * suffix[i + 1]
                else:
                    following[a, f, s] += mass * weight
        states = following
    assert sum(terminal.values()) == suffix[0]
    return {a: F(n, suffix[0]) for a, n in terminal.items()}


def headroom_samples(cfg, stage, key, seed, start, n):
    plan = NightPlan(cfg, feature=stage)
    quick = cfg['quickdraw']
    histogram = Counter()
    for i in range(start, start + n):
        rng = m.IndexedRng(seed, i)
        board = plan.board(key, rng)
        requested = m.choose(rng, quick['count']) if m.choose(rng, quick['attempt']) else 0
        reveal = m.resolve_grid(cfg, rng, board, requested)
        ledger = m.Ledger(cfg['cap'])
        m.settle_grid(cfg, reveal, ledger, 'base')
        histogram[ledger.cap - ledger.total] += 1
    return histogram


def summarize(distributions, rates, histograms, cap):
    result = {}
    for stage, pmf in distributions.items():
        curve = PaidCurve(pmf)
        full = float(curve.at(cap)[0])
        rows = []
        for key, prob in rates[stage].items():
            hist = histograms[stage, key]
            n = sum(hist.values())
            mapped = [(count, *map(float, curve.at(room))) for room, count in hist.items()]
            mean = fsum(c * v for c, v, _ in mapped) / n
            variance = fsum(c * (v - mean) ** 2 for c, v, _ in mapped) / (n - 1)
            rows.append(dict(lanterns=key[0], elders=key[1], probability=str(prob), n=n,
                             suppressed=hist[0], mean_pp=float(prob) * mean,
                             headroom_counts=dict(sorted(hist.items())),
                             variance_pp=float(prob) ** 2 * variance / n,
                             cap_probability=float(prob) * fsum(c * p for c, _, p in mapped) / n))
        total_rate = sum(rates[stage].values())
        radius = full * sqrt(log(40) / 2 * fsum(float(F(r['probability'])) ** 2 / r['n'] for r in rows))
        result[stage] = dict(priority_entry=str(total_rate), exact_upper_pp=full * float(total_rate),
                             credited_pp=fsum(r['mean_pp'] for r in rows),
                             mean_hoeffding_95_half_width_pp=radius,
                             mean_normal_95_half_width_pp=1.96 * sqrt(fsum(r['variance_pp'] for r in rows)),
                             cap_probability_estimate=fsum(r['cap_probability'] for r in rows), strata=rows)
    return result


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--config', required=True, type=Path)
    ap.add_argument('--seed', required=True, type=int)
    ap.add_argument('--n', required=True, type=int, help='Sampled Base boards per priority stratum')
    ap.add_argument('--workers', type=int, default=1)
    args = ap.parse_args()
    payload = args.config.read_bytes()
    cfg = m.parse_config(payload)
    rates = {k: NightPlan(cfg, feature=k).rates for k in ('boss', 'descent')}
    jobs = [(stage, key) for stage, strata in rates.items() for key in strata]
    if not (2 <= args.n and 1 <= args.workers <= 32 and 0 <= args.seed < 2**64
            and 0 < len(jobs) * args.n < 2**64):
        ap.error('invalid draw parameters')
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        pending = {job: pool.submit(headroom_samples, cfg, *job, args.seed, i * args.n, args.n) for i, job in enumerate(jobs)}
        distributions = {'boss': boss_bounties(cfg), 'descent': descent_banks(cfg['descent'], cfg['cap'])}
        result = summarize(distributions, rates, {job: f.result() for job, f in pending.items()}, cfg['cap'])
    source = (Path(__file__), Path(__file__).with_name('probe_night.py'), Path(m.__file__), REFERENCE)
    print(json.dumps(dict(config_version=cfg['version'], config_sha256=sha256(payload).hexdigest(),
                          source_sha256=sha256(b'\0'.join(p.read_bytes() for p in source)).hexdigest(),
                          seed=args.seed, estimated=result), indent=2))


if __name__ == '__main__':
    main()
