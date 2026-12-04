"""Stratified, development-only estimate of Base credit, not total main-mode RTP."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from fractions import Fraction
from hashlib import sha256
import json
import math
from pathlib import Path

import model as m
from simulate import estimates, simulate


def stratum(seed: int, start: int, n: int, cfg: dict, count: int) -> tuple[float, float]:
    quick = cfg['quickdraw'] | {'attempt': [(bool(count), 1)], 'count': [(count, 1)]}
    stats = simulate(seed, start, n, cfg | {'quickdraw': quick})
    mean, _, half = estimates(stats.credit['base'], stats.stage_squares['base'], n)
    assert half is not None  # The CLI requires at least two rounds per stratum.
    return mean, half


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', type=Path, required=True)
    parser.add_argument('--seed', type=int, required=True)
    parser.add_argument('--n', type=int, required=True, help='Rounds per Quickdraw count stratum')
    parser.add_argument('--workers', type=int, default=1)
    args = parser.parse_args()
    if args.n < 2 or not 1 <= args.workers <= 32:
        parser.error('at least two rounds per stratum and between one and 32 workers are required')
    payload = args.config.read_bytes()
    cfg = m.parse_config(payload)
    quick = cfg['quickdraw']
    attempt = dict(quick['attempt'])
    p = Fraction(attempt[True], sum(attempt.values()))
    counts = dict(quick['count'])
    if 0 in counts:
        parser.error('count zero is reserved for no attempt')
    probabilities = {0: 1 - p} | {k: p * Fraction(w, sum(counts.values())) for k, w in counts.items()}
    active = [(count, rate) for count, rate in probabilities.items() if rate]
    with ProcessPoolExecutor(max_workers=min(args.workers, len(active))) as pool:
        jobs = [pool.submit(stratum, args.seed, i * args.n, args.n, cfg, count)
                for i, (count, _) in enumerate(active)]
        rows = []
        for i, ((count, rate), job) in enumerate(zip(active, jobs, strict=True)):
            mean, half = job.result()
            rows.append(dict(count=count, probability=float(rate), n=args.n, start=i*args.n,
                             mean_pp=mean, half_width_pp=half))
    pp = math.fsum(row['probability'] * row['mean_pp'] for row in rows)
    half = math.sqrt(math.fsum((row['probability'] * row['half_width_pp'])**2 for row in rows))
    here = Path(__file__).resolve().parent
    source = sha256(b'\0'.join((here / name).read_bytes() for name in ('model.py', 'simulate.py', Path(__file__).name)))
    summary = dict(seed=args.seed, config_version=cfg['version'], config_sha256=sha256(payload).hexdigest(),
                   source_sha256=source.hexdigest(), base_pp=pp, base_half_width_pp=half, strata=rows)
    print(json.dumps(summary, indent=2, sort_keys=True, allow_nan=False))


if __name__ == '__main__':
    main()
