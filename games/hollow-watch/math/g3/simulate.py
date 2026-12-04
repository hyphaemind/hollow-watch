"""Stream natural Base rounds using the G3 model, with no forced outcomes."""

import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass, field, fields
from hashlib import sha256
import json
import math
from pathlib import Path

import model as m


STAGES = ('base', 'night', 'descent', 'boss')
FEATURES = STAGES[1:]
BIN_LIMITS = (0, 100, 200, 500, 1000, 5000, 10000, 100000, 500000)
BIN_LABELS = ('0', '(0,1]', '(1,2]', '(2,5]', '(5,10]', '(10,50]', '(50,100]', '(100,1000]',
              '(1000,5000]', '(5000,10000)', '10000')


def estimates(total: int, square: int, n: int) -> tuple[float, float | None, float | None]:
    """Mean in percentage points; SD and mean half-width in the same units."""
    if n < 2:
        return total / n, None, None
    sd = math.sqrt((n * square - total * total) / (n * (n - 1)))
    return total / n, sd, 1.96 * sd / math.sqrt(n)


def wilson(k: int, n: int) -> tuple[float, float]:
    p = k / n
    z = 1.96
    scale = 1 + z*z/n
    center = (p + z*z/(2*n)) / scale
    spread = z * math.sqrt(p*(1-p)/n + z*z/(4*n*n)) / scale
    return max(0.0, 100*(center-spread)), min(100.0, 100*(center+spread))


@dataclass
class Stats:
    n: int = 0
    total: int = 0
    square: int = 0
    quick_attempts: int = 0
    quick_mutations: int = 0
    night_spins: int = 0
    night_retriggers: int = 0
    max_credit: int = 0
    credit: Counter = field(default_factory=Counter)
    stage_squares: Counter = field(default_factory=Counter)
    eligible: Counter = field(default_factory=Counter)
    awarded: Counter = field(default_factory=Counter)
    bins: Counter = field(default_factory=Counter)
    caps: Counter = field(default_factory=Counter)
    symbols: Counter = field(default_factory=Counter)
    multipliers: Counter = field(default_factory=Counter)
    holes: Counter = field(default_factory=Counter)
    elders: Counter = field(default_factory=Counter)
    boss_kills: Counter = field(default_factory=Counter)
    boss_reach: Counter = field(default_factory=Counter)

    def add(self, r: m.Round) -> None:
        self.n += 1
        self.total += r.total
        self.square += r.total**2
        self.max_credit = max(self.max_credit, r.total)
        self.eligible.update(r.eligible)
        if r.awarded:
            self.awarded[r.awarded] += 1
        if r.cap_source:
            self.caps[r.cap_source] += 1
        index = next((i for i, b in enumerate(BIN_LIMITS) if r.total <= b), 10 if r.cap_source else 9)
        self.bins[BIN_LABELS[index]] += 1
        self.quick_attempts += bool(r.reveal.requested)
        self.quick_mutations += sum(new.origin == 'quickdraw' for _, _, new in r.reveal.mutations)
        awarded_sum = 0
        grouped = [('base', r.base.awards)]
        if r.awarded and r.feature is not None:
            grouped.append((r.awarded, r.feature.awards))
        for stage, awards in grouped:
            subtotal = sum(a.credit for a in awards)
            self.credit[stage] += subtotal
            self.stage_squares[stage] += subtotal**2
            awarded_sum += subtotal
            for a in awards:
                self.symbols[f'{stage}:{a.symbol}'] += a.credit
                self.multipliers[f'{stage}:x{a.multiplier}'] += a.credit
        assert awarded_sum == r.total
        if isinstance(r.feature, m.NightResult):
            f = r.feature
            self.night_spins += f.state.played
            self.night_retriggers += f.retriggers
            self.elders[f'{f.state.lanterns}L/{f.state.elders}E'] += 1
            self.holes.update((p, v) for p, v in enumerate(f.state.holes))
        if isinstance(r.feature, m.BossResult):
            self.boss_kills.update(range(1, 1 + r.feature.kills))
            self.boss_reach.update(range(1, 1 + r.feature.kills + (r.feature.reason == 'timeout')))

    def merge(self, other: 'Stats') -> None:
        for item in fields(self):
            current, added = getattr(self, item.name), getattr(other, item.name)
            if isinstance(current, Counter):
                current.update(added)
            else:
                setattr(self, item.name, max(current, added) if item.name == 'max_credit' else current + added)

    def summary(self) -> dict:
        assert self.n and self.total == sum(self.credit.values()) == sum(self.symbols.values()) == sum(self.multipliers.values())
        assert self.n == sum(self.bins.values())
        n = self.n
        mean, sd, half = estimates(self.total, self.square, n)
        hits = n - self.bins['0']
        cap_hits = sum(self.caps.values())
        hole_rows: Counter = Counter()
        for (p, v), count in self.holes.items():
            hole_rows[f'row{p%3+1}:x{v}'] += count
        stages = {}
        for stage in STAGES:
            sm, _, sh = estimates(self.credit[stage], self.stage_squares[stage], n)
            stages[stage] = {'credit_hundredths': self.credit[stage], 'mean_pp': sm, 'half_width_pp': sh}
            if stage in FEATURES:
                e, a = self.eligible[stage], self.awarded[stage]
                stages[stage].update(eligible=e, awarded=a, awarded_one_in=n/a if a else None,
                                     awarded_rate_wilson_pct=wilson(a, n),
                                     conditional_mean_x=self.credit[stage]/(100*a) if a else None)
        concise_boss = {}
        for i in range(1, 4):
            reach, kills = self.boss_reach[i], self.boss_kills[i]
            concise_boss[i] = {'reach': reach, 'kills': kills, 'conditional_pct': 100*kills/reach if reach else None,
                               'conditional_wilson_pct': wilson(kills, reach) if reach else None}
        hit_low = self.bins['(0,1]']
        return {
            'n': n, 'credited_hundredths': self.total, 'sum_squared_hundredths': self.square,
            'mean_pct': mean, 'sample_sd_x': sd/100 if sd is not None else None,
            'volatility_index_x': 1.96*sd/100 if sd is not None else None,
            'mean_half_width_pp': half, 'mean_interval_pct': [mean-half, mean+half] if half is not None else None,
            'hit_pct': 100*hits/n, 'positive_at_or_below_stake_pct': 100*hit_low/n,
            'positive_at_or_below_stake_given_hit_pct': 100*hit_low/hits if hits else None,
            'above_stake_pct': 100*(hits-hit_low)/n, 'max_observed_x': self.max_credit/100,
            'stages': stages, 'quick_attempts': self.quick_attempts, 'quick_mutations': self.quick_mutations,
            'cap_hits': cap_hits, 'cap_one_in': n/cap_hits if cap_hits else None,
            'cap_upper_95_pct': -100*math.expm1(math.log(0.05)/n) if not cap_hits else None,
            'cap_wilson_pct': wilson(cap_hits, n) if cap_hits else None,
            'cap_sources': {s: self.caps[s] for s in STAGES},
            'cap_source_share_over_80_pct': [s for s in STAGES if cap_hits and self.caps[s]*5 > cap_hits*4],
            'bins': {label: self.bins[label] for label in BIN_LABELS}, 'boss_tiers': concise_boss,
            'night_spins': self.night_spins, 'night_retriggers_requested': self.night_retriggers,
            'night_awarded_by_lanterns_elders': dict(self.elders), 'final_holes_by_row': dict(hole_rows),
            'final_holes_by_cell': {f'reel{p//3+1}row{p%3+1}:x{v}': c for (p, v), c in self.holes.items()},
            'credited_hundredths_by_stage_symbol': dict(self.symbols),
            'credited_hundredths_by_stage_multiplier': dict(self.multipliers),
        }


def simulate(seed: int, start: int, count: int, cfg: dict | None = None) -> Stats:
    if not (0 <= seed < 2**64 and 0 <= start < 2**64 and 0 < count <= 2**64-start):
        raise ValueError('seed and round indices must fit uint64, and count must be positive')
    cfg = m.load() if cfg is None else cfg
    stats = Stats()
    for index in range(start, start + count):
        stats.add(m.play_round(cfg, m.IndexedRng(seed, index)))
    return stats


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--seed', required=True, type=int)
    parser.add_argument('--start', type=int, default=0)
    parser.add_argument('--n', required=True, type=int)
    parser.add_argument('--config', type=Path, default=m.CONFIG, help='Versioned development config JSON')
    parser.add_argument('--workers', type=int, default=1, help='Number of indexed simulation partitions')
    args = parser.parse_args()
    if not 1 <= args.workers <= min(32, args.n):
        parser.error('--workers must be between 1 and the lesser of 32 and --n')
    here = Path(__file__).parent
    try:
        payload = args.config.read_bytes()
        cfg = m.parse_config(payload)
        if args.workers == 1:
            stats = simulate(args.seed, args.start, args.n, cfg)
        else:
            bounds = [args.start + i * args.n // args.workers for i in range(args.workers + 1)]
            stats = Stats()
            with ProcessPoolExecutor(max_workers=args.workers) as pool:
                futures = [pool.submit(simulate, args.seed, a, b - a, cfg) for a, b in zip(bounds, bounds[1:])]
                for future in futures:
                    stats.merge(future.result())
        report = stats.summary()
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    source = sha256(b'\0'.join((here / name).read_bytes() for name in ('model.py', 'simulate.py'))).hexdigest()
    report.update(mode='base', seed=args.seed, start=args.start, source_sha256=source,
                  config_sha256=sha256(payload).hexdigest(), config_version=cfg['version'])
    print(json.dumps(report, indent=2, sort_keys=True, allow_nan=False))


if __name__ == '__main__':
    main()
