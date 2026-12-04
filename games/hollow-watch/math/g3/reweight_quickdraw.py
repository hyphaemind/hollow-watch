"""Change only Quickdraw size weights and reweight existing Base strata."""
import argparse
from copy import deepcopy
from fractions import Fraction as F
from hashlib import sha256
import json
from math import sqrt
from pathlib import Path
import runpy

import model as m
from refine_base import rates


def transfer(cfg, version, source, target, tickets, scale):
    weights = dict(cfg['quickdraw']['count'])
    if source == target or source not in weights or target not in weights or scale < 1 or tickets < 1:
        raise ValueError('invalid ticket transfer')
    if tickets >= weights[source] * scale:
        raise ValueError('ticket transfer must leave all original sizes reachable')
    candidate = deepcopy(cfg)
    candidate['version'] = version
    shift = {source: -tickets, target: tickets}
    candidate['quickdraw']['count'] = [[n, w * scale + shift.get(n, 0)] for n, w in weights.items()]
    return candidate


def reweight(original, candidate, strata):
    canonical = deepcopy(candidate)
    counts = canonical['quickdraw']['count']
    canonical['quickdraw']['count'] = original['quickdraw']['count']
    canonical['version'] = original['version']
    if canonical != original or {n for n, _ in counts} != {n for n, _ in original['quickdraw']['count']}:
        raise ValueError('only Quickdraw count weights and the candidate version may change')
    old, new = rates(original), rates(candidate)
    if set(old) != set(new):
        raise ValueError('conditioned strata support changed')
    by_key = {(r['quickdraw'], r['inner_colossi'], r['outer_colossi']): r for r in strata}
    if len(by_key) != len(strata) or set(by_key) != set(old):
        raise ValueError('missing or duplicate Base strata')
    means, variances = {}, {}
    for key, row in by_key.items():
        n, sum_, square = row['n'], row['credit_hundredths'], row['squares']
        if F(row['probability']) != old[key] or n < 2 or sum_ < 0 or n * square < sum_ * sum_:
            raise ValueError('Base strata probability or moments invalid')
        means[key] = F(sum_, n)
        variances[key] = F(n * square - sum_ * sum_, n * n * (n - 1))
    delta = {k: new[k] - old[k] for k in old}
    def estimate(law):
        mean = sum(w * means[k] for k, w in law.items())
        half = 1.96 * sqrt(sum(w * w * variances[k] for k, w in law.items()))
        return float(mean), half
    before, b_half = estimate(old)
    after, a_half = estimate(new)
    diff, d_half = estimate(delta)
    return dict(original_pp=before, original_half_width_pp=b_half, counterfactual_pp=after,
                counterfactual_half_width_pp=a_half, shift_pp=diff, shift_half_width_pp=d_half,
                total_variation=sum(map(abs, delta.values()), F(0)) / 2)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    for name in ('original', 'sample', 'output-config'):
        ap.add_argument('--' + name, type=Path, required=True)
    ap.add_argument('--version', required=True)
    for name in ('source', 'target', 'tickets', 'scale'):
        ap.add_argument('--' + name, type=int, required=True)
    args = ap.parse_args()
    original_bytes, sample_bytes = args.original.read_bytes(), args.sample.read_bytes()
    original, sample = m.parse_config(original_bytes), json.loads(sample_bytes)
    if sample['config_sha256'] != sha256(original_bytes).hexdigest():
        ap.error('Base sample is from a different config')
    candidate = transfer(original, args.version, args.source, args.target, args.tickets, args.scale)
    result = reweight(original, candidate, sample['strata'])
    entry = Path(__file__).resolve().parents[2] / 'tools/check-entry-reference.py'
    priority = runpy.run_path(str(entry))['entry_reference'](original)
    mass = sum(p for (boss, sigils, lanterns, _elders), p in priority.items() if boss or sigils or lanterns >= 3)
    variation = result.pop('total_variation')
    # Entry geometry is independent of Quickdraw size and targets cannot mutate scatters.
    # Total continuation credit is in [0,cap], so its expectation changes by at most
    # total variation times potential entry mass times cap, in hundredths = pp.
    bound = variation * mass * original['cap']
    payload = (json.dumps(candidate, indent=2) + '\n').encode()
    with args.output_config.open('xb') as f:
        f.write(payload)
    print(json.dumps(dict(**result, total_variation=str(variation), priority_entry_mass=str(mass),
                          continuation_shift_bound_pp=float(bound), seed=sample['seed'],
                          config_sha256=sha256(payload).hexdigest(),
                          input_config_sha256=sha256(original_bytes).hexdigest(),
                          sample_sha256=sha256(sample_bytes).hexdigest()), indent=2))


if __name__ == '__main__':
    main()
