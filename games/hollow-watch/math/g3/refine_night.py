"""Allocate a fresh Night Watch probe from a disjoint pilot's class variances."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from fractions import Fraction
from hashlib import sha256
import json
from math import fsum, isfinite, sqrt
from pathlib import Path

import model as m
from probe_night import NightPlan, combine, sample


def allocate(scores, budget, minimum):
    remaining = budget - minimum * len(scores)
    if not scores or minimum < 2 or remaining < 0 or any(v < 0 or not isfinite(v) for v in scores.values()):
        raise ValueError('invalid sample budget, floor or pilot variance')
    total = fsum(scores.values())
    quotas = {k: remaining * (v / total if total else 1 / len(scores)) for k, v in scores.items()}
    counts = {k: minimum + int(v) for k, v in quotas.items()}
    order = sorted(counts, key=lambda k: (int(quotas[k]) - quotas[k], k))
    for k in order[:budget - sum(counts.values())]:
        counts[k] += 1
    assert sum(counts.values()) == budget
    return counts


def pilot_scores(cfg, original, report, rates, seed):
    if seed == report['seed']:
        raise ValueError('a different seed is required from the allocation pilot')
    irrelevant = {'version', 'boss_hunt', 'descent', 'descent_columns'}
    if ({k: v for k, v in cfg.items() if k not in irrelevant}
            != {k: v for k, v in original.items() if k not in irrelevant}):
        raise ValueError('pilot uses different Base or Night Watch rules')
    rows = {(r['lanterns'], r['elders']): r for r in report['strata']}
    if rates != {k: Fraction(r['probability']) for k, r in rows.items()}:
        raise ValueError('pilot strata or probabilities do not match the exact class law')
    scores = {}
    for k, row in rows.items():
        n, total, square = row['n'], row['credit_hundredths'], row['squares']
        variance = Fraction(n * square - total * total, n * (n - 1))
        scores[k] = float(rates[k]) * sqrt(variance)
    return scores


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    for key in ('config', 'pilot-config', 'pilot'):
        ap.add_argument('--' + key, type=Path, required=True)
    for key in ('total', 'seed'):
        ap.add_argument('--' + key, type=int, required=True)
    ap.add_argument('--minimum', type=int, default=1000)
    ap.add_argument('--chunk', type=int, default=24000)
    ap.add_argument('--workers', type=int, default=1)
    args = ap.parse_args()
    if not (0 <= args.seed < 2**64 and 0 < args.total < 2**64 and args.chunk > 0 and 1 <= args.workers <= 32):
        ap.error('invalid seed, count, chunk or workers')
    payload, pilot_payload, pilot_log = (p.read_bytes() for p in (args.config, args.pilot_config, args.pilot))
    cfg, original = m.parse_config(payload), m.parse_config(pilot_payload)
    pilot = json.loads(pilot_log)
    if pilot['config_sha256'] != sha256(pilot_payload).hexdigest():
        ap.error('pilot config hash mismatch')
    rates = NightPlan(cfg).rates
    try:
        scores = pilot_scores(cfg, original, pilot, rates, args.seed)
        counts = allocate(scores, args.total, args.minimum)
    except ValueError as e:
        ap.error(str(e))
    start = 0
    rows = []
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        work = {}
        for k in rates:
            n = counts[k]
            tasks = [(offset, min(args.chunk, start + n - offset)) for offset in range(start, start + n, args.chunk)]
            work[k] = (start, [pool.submit(sample, cfg, k, args.seed, i, count) for i, count in tasks])
            start += n
        for k, (begin, tasks) in work.items():
            runs = [f.result() for f in tasks]
            stats = {field: sum(r[field] for r in runs) for field in ('n', 'credit_hundredths', 'squares', 'caps', 'suppressed')}
            rows.append(dict(lanterns=k[0], elders=k[1], probability=str(rates[k]), start=begin, **stats))
    mean, half = combine((rates[r['lanterns'], r['elders']], r['n'], r['credit_hundredths'], r['squares']) for r in rows)
    equal = [args.total // len(rates) + (i < args.total % len(rates)) for i in range(len(rates))]
    pilot_ratio = sqrt(fsum(scores[k] ** 2 / counts[k] for k in rates)
                       / fsum(scores[k] ** 2 / n for k, n in zip(rates, equal))) if any(scores.values()) else None
    paths = Path(__file__), Path(__file__).with_name('probe_night.py'), Path(m.__file__)
    print(json.dumps(dict(config_version=cfg['version'], config_sha256=sha256(payload).hexdigest(),
                          source_sha256=sha256(b'\0'.join(p.read_bytes() for p in paths)).hexdigest(),
                          seed=args.seed, pilot_sha256=sha256(pilot_log).hexdigest(), pilot_seed=pilot['seed'],
                          estimated_half_width_ratio_vs_equal_from_pilot=pilot_ratio,
                          night_pp=mean, half_width_pp=half, strata=rows), indent=2))


if __name__ == '__main__':
    main()
