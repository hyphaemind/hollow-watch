"""Development-only Hollow Watch outcome model. All money is integer hundredths."""

from dataclasses import dataclass
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import struct
from typing import Protocol, Sequence, TypeVar

CONFIG = Path(__file__).with_name('candidate.json')
CELLS = tuple(range(15))
COLS = tuple(tuple(range(a, a + 3)) for a in range(0, 15, 3))
H2_ANCHORS = (3, 4, 6, 7)
OUTER_SIGILS = (0, 2, 4)


class Draws(Protocol):
    def below(self, n: int) -> int: ...


class IndexedRng:
    """SHA-256 counter stream of words keyed by mode, seed and logical round."""

    def __init__(self, seed: int, index: int):
        self.key = b'Hollow Watch G3 v1\x00base\x00' + struct.pack('>QQ', seed, index)
        self.counter = 0
        self.words = iter(())

    def below(self, n: int) -> int:
        if not 0 < n <= 2**32:
            raise ValueError('draw bound outside [1, 2**32]')
        limit = 2**32 - 2**32 % n
        while True:
            word = next(self.words, None)
            if word is None:
                digest = sha256(self.key + struct.pack('>Q', self.counter)).digest()
                self.counter += 1
                word, *rest = struct.unpack('>8I', digest)
                self.words = iter(rest)
            if word < limit:
                return word % n


def parse_config(payload: bytes) -> dict:
    def reject(value: str):
        raise ValueError(f'non-integer JSON number: {value}')
    return json.loads(payload.decode('utf-8'), parse_float=reject, parse_constant=reject)


def load(path: Path = CONFIG) -> dict:
    return parse_config(path.read_bytes())


T = TypeVar('T')


def choose(rng: Draws, table: Sequence[tuple[T, int]]) -> T:
    ticket = rng.below(sum(weight for _, weight in table))
    for value, weight in table:
        if ticket < weight:
            return value
        ticket -= weight
    raise AssertionError('draw outside weight table')


@dataclass(frozen=True, slots=True)
class Cell:
    symbol: str
    face: int = 0
    anchor: int | None = None
    origin: str = 'natural'


Board = tuple[Cell, ...]


def new_cell(cfg: dict, rng: Draws, symbol: str, origin: str = 'natural') -> Cell:
    return Cell(symbol, choose(rng, cfg['z2']) if symbol == 'Z2' else 0, origin=origin)


def draw_board(cfg: dict, rng: Draws, mode: str, sticky: set[int] | None = None) -> Board:
    rules = cfg[mode]
    odds = rules['proposals']
    denom = cfg['proposal_denominator']
    grid: dict[int, Cell] = {p: Cell('W', origin='sticky') for p in (sticky or ())}

    def place(symbol: str, key: str, footprint: tuple[int, ...]) -> None:
        if any(p in grid for p in footprint) or rng.below(denom) >= odds[key]:
            return
        cell = Cell(symbol, anchor=footprint[0])
        grid.update((p, cell) for p in footprint)

    for reel, col in enumerate(COLS):
        place('H3', 'H3_inner' if 1 <= reel <= 3 else 'H3_outer', col)
    for a in H2_ANCHORS:
        place('H2', 'H2', (a, a + 1, a + 3, a + 4))
    for _, a, b in COLS:
        place('H1', 'H1', (a, b))

    for key, reels in (('Z4', OUTER_SIGILS), ('lantern', range(5))):
        if not odds[key]:
            continue
        for r in reels:
            vacant = [p for p in COLS[r] if p not in grid]
            if vacant and rng.below(denom) < odds[key]:
                p = vacant[rng.below(len(vacant))]
                grid[p] = Cell(choose(rng, rules['lantern']) if key == 'lantern' else 'Z4')

    # Only reel 1 renormalizes; replace the row-locked family after the draw.
    full = rules['fill']
    first = [entry for entry in full if entry[0] != 'W']
    for p in CELLS:
        if p not in grid:
            s = choose(rng, first if p < 3 else full)
            grid[p] = new_cell(cfg, rng, f'M{p % 3 + 1}' if s == 'M' else s)
    return tuple(grid[p] for p in CELLS)


def local_target(symbol: str) -> bool:
    return symbol[0] in 'LM'


def select(rng: Draws, eligible: list[int], count: int) -> list[int]:
    return [eligible.pop(rng.below(len(eligible))) for _ in range(min(count, len(eligible)))]


def neighbors(p: int) -> tuple[int, ...]:
    r, y = divmod(p, 3)
    return tuple(c * 3 + b for c, b in ((r - 1, y), (r + 1, y), (r, y - 1), (r, y + 1))
                 if 0 <= c < 5 and 0 <= b < 3)


NEIGHBORS = tuple(map(neighbors, CELLS))


@dataclass(frozen=True, slots=True)
class Reveal:
    initial: Board
    final: Board
    requested: int
    mutations: tuple[tuple[int, Cell, Cell], ...]
    activations: tuple[int, ...]


def resolve_grid(cfg: dict, rng: Draws, initial: Board, requested: int = 0) -> Reveal:
    grid = list(initial)
    mutations = []

    def write(p: int, cell: Cell) -> None:
        mutations.append((p, grid[p], cell))
        grid[p] = cell

    if requested:
        targets = select(rng, [p for p in CELLS if local_target(initial[p].symbol)], requested)
        for p in targets:
            write(p, new_cell(cfg, rng, choose(rng, cfg['quickdraw']['replace']), 'quickdraw'))
    z1 = tuple(p for p in CELLS if grid[p].symbol == 'Z1')
    burst = {q for p in z1 for q in NEIGHBORS[p] if local_target(grid[q].symbol)}
    for p in sorted(burst):
        write(p, Cell('W', origin='burst'))
    z2 = tuple(p for p in CELLS if grid[p].symbol == 'Z2')
    return Reveal(initial, tuple(grid), requested, tuple(mutations), z1 + z2)


SUBSTITUTES = frozenset(('W', 'Z2'))
NO_HOLES = (0,) * 15


@dataclass(frozen=True, slots=True)
class Way:
    cells: tuple[int, ...]
    symbol: str
    pay: int
    multiplier: int
    z2_sources: tuple[tuple[int, int], ...]
    hole_sources: tuple[tuple[int, int], ...]

    @property
    def raw(self) -> int:
        return self.pay * self.multiplier


def ways(cfg: dict, grid: Board, holes: Sequence[int] = NO_HOLES):
    matches: dict[str, list[list[int]]] = {}
    substitutes = [[] for _ in COLS]
    for p, c in enumerate(grid):
        if c.symbol in SUBSTITUTES:
            substitutes[p // 3].append(p)
        elif c.symbol in cfg['pays']:
            matches.setdefault(c.symbol, [[] for _ in COLS])[p // 3].append(p)

    candidates: dict[tuple[int, ...], tuple[str, int]] = {}
    for symbol, pays in cfg['pays'].items():
        rows = []
        natural = matches.get(symbol)
        for r, subs in enumerate(substitutes):
            choices = (natural[r] + subs) if natural else subs
            if not choices:
                break
            rows.append(choices)
        if len(rows) >= 3:
            pay = pays[len(rows) - 3]
            for cells in product(*rows):
                if cells not in candidates or pay > candidates[cells][1]:
                    candidates[cells] = (symbol, pay)

    prefixes = {k[:n] for k in candidates for n in range(3, len(k))}
    giant_holes: dict[int, tuple[int, int]] = {}
    if any(holes):
        for p, c in enumerate(grid):
            if c.anchor is not None and holes[p] > giant_holes.get(c.anchor, (0, 0))[1]:
                giant_holes[c.anchor] = (p, holes[p])
    for cells, (symbol, pay) in sorted(candidates.items()):
        if cells in prefixes and all(grid[p].symbol in SUBSTITUTES for p in cells):
            continue
        z2 = tuple((p, grid[p].face) for p in cells if grid[p].face)
        selected_giants = {grid[p].anchor for p in cells}
        sources = [(p, holes[p]) for p in cells if grid[p].anchor is None and holes[p]]
        sources.extend(source for a, source in giant_holes.items() if a in selected_giants)
        multiplier = sum(v for _, v in z2) + sum(v for _, v in sources)
        yield Way(cells, symbol, pay, multiplier or 1, z2, tuple(sorted(sources)))


@dataclass(slots=True)
class Ledger:
    cap: int
    total: int = 0
    cap_source: str | None = None

    def apply(self, raw: int, source: str) -> int:
        assert raw >= 0 and self.cap_source is None and 0 <= self.total < self.cap
        credit = min(raw, self.cap - self.total)
        self.total += credit
        if self.total == self.cap:
            self.cap_source = source
        return credit


@dataclass(frozen=True, slots=True)
class Award:
    raw: int
    credit: int
    symbol: str
    multiplier: int = 1
    way: Way | None = None


@dataclass(frozen=True, slots=True)
class GridSettlement:
    awards: tuple[Award, ...]
    shots: tuple[tuple[int, str], ...]
    hole_hits: frozenset[int]


def settle_grid(cfg: dict, reveal: Reveal, ledger: Ledger, stage: str,
                holes: Sequence[int] = NO_HOLES) -> GridSettlement:
    grid = reveal.final
    awards = []
    marks = set(reveal.activations)
    other_shots = {p for p in marks if grid[p].symbol == 'Z2'}
    giants: dict[int, int] = {}
    for way in ways(cfg, grid, holes):
        credit = ledger.apply(way.raw, stage)
        awards.append(Award(way.raw, credit, way.symbol, way.multiplier, way))
        if credit:
            for p in way.cells:
                c = grid[p]
                if c.anchor is not None:
                    giants[c.anchor] = min(p, giants.get(c.anchor, p))
                    marks.add(p)
                elif c.symbol[0] == 'M':
                    marks.add(p)
                    other_shots.add(p)
        if ledger.cap_source:
            break
    z1 = [p for p in reveal.activations if grid[p].symbol == 'Z1']
    shots = tuple((p, grid[p].symbol) for p in z1 + sorted(other_shots | set(giants.values())))
    return GridSettlement(tuple(awards), shots, frozenset(marks))


@dataclass(frozen=True, slots=True)
class Entry:
    eligible: tuple[str, ...]
    lanterns: int
    elders: int


def entry(grid: Board) -> Entry:
    lantern_reels = {p // 3 for p, c in enumerate(grid) if c.symbol in ('Z3', 'Z3E')}
    elders = sum(c.symbol == 'Z3E' for c in grid)
    h3_anchors = {c.anchor for c in grid if c.symbol == 'H3'}
    sigil_reels = {p // 3 for p, c in enumerate(grid) if c.symbol == 'Z4'}
    eligible = tuple(stage for stage, ok in (
        ('boss', {3, 6, 9} <= h3_anchors), ('night', len(lantern_reels) >= 3),
        ('descent', set(OUTER_SIGILS) <= sigil_reels)) if ok)
    return Entry(eligible, len(lantern_reels), elders)


Grant = tuple[str, int, int]


@dataclass(slots=True)
class NightState:
    awarded: int
    remaining: int
    played: int
    lanterns: int
    elders: int
    holes: list[int]
    sticky: set[int]
    madness: int
    thresholds: set[int]

    @classmethod
    def enter(cls, cfg: dict, rng: Draws, lanterns: int, elders: int) -> 'NightState':
        assert 3 <= lanterns <= 5 and 0 <= elders <= lanterns
        rules = cfg['night_watch']
        count = rules['elder_cells'][min(elders, 3)]
        cells = CELLS if count == len(CELLS) else select(rng, list(CELLS), count)
        holes = [0] * 15
        for p in cells:
            holes[p] = rules['hole_start']
        spins = rules['entry_spins'][lanterns - 3]
        return cls(spins, spins, 0, lanterns, elders, holes, set(), 0, set())

    def begin_spin(self) -> None:
        assert self.remaining > 0
        self.remaining -= 1
        self.played += 1

    def update(self, cfg: dict, reveal: Reveal, settlement: GridSettlement) -> tuple[Grant, ...]:
        rules = cfg['night_watch']
        for p in settlement.hole_hits:
            self.holes[p] = min(self.holes[p] * 2 or rules['hole_start'], rules['hole_max'])
        self.sticky.update(p for p, c in enumerate(reveal.initial) if c.symbol == 'W' and c.origin == 'natural')
        self.madness = min(rules['thresholds'][-1], self.madness + len(reveal.activations))
        grants: list[Grant] = []

        def grant(name: str, request: int) -> None:
            amount = min(request, rules['max_awarded'] - self.awarded)
            self.awarded += amount
            self.remaining += amount
            grants.append((name, request, amount))

        for level in rules['thresholds']:
            if level <= self.madness and level not in self.thresholds:
                self.thresholds.add(level)
                grant(f'madness_{level}', rules['threshold_spins'])
        if entry(reveal.final).lanterns >= 3:
            grant('lantern', rules['retrigger_spins'])
        assert self.awarded == self.remaining + self.played <= rules['max_awarded']
        return tuple(grants)


@dataclass(frozen=True, slots=True)
class NightStep:
    reveal: Reveal
    settlement: GridSettlement
    opening_holes: tuple[int, ...]
    grants: tuple[Grant, ...]


@dataclass(frozen=True, slots=True)
class NightResult:
    awards: tuple[Award, ...]
    steps: tuple[NightStep, ...]
    state: NightState
    retriggers: int
    reason: str


def night_watch(cfg: dict, rng: Draws, ledger: Ledger, lanterns: int, elders: int,
                capture: bool = False) -> NightResult:
    state = NightState.enter(cfg, rng, lanterns, elders)
    awards = []
    steps = []
    retriggers = 0
    while state.remaining:
        state.begin_spin()
        holes = tuple(state.holes)
        reveal = resolve_grid(cfg, rng, draw_board(cfg, rng, 'night', state.sticky))
        paid = settle_grid(cfg, reveal, ledger, 'night', holes)
        awards.extend(paid.awards)
        grants = () if ledger.cap_source else state.update(cfg, reveal, paid)
        retriggers += sum(name == 'lantern' for name, _, _ in grants)
        if capture:
            steps.append(NightStep(reveal, paid, holes, grants))
        if ledger.cap_source:
            break
    return NightResult(tuple(awards), tuple(steps), state, retriggers, 'cap' if ledger.cap_source else 'exhausted')


@dataclass(frozen=True, slots=True)
class DescentFloor:
    floor: int
    outcome: str
    ammo: int
    factor: int
    shield: int


@dataclass(frozen=True, slots=True)
class DescentResult:
    award: Award
    floors: tuple[DescentFloor, ...]
    reason: str

    @property
    def awards(self) -> tuple[Award, ...]:
        return (self.award,)


def descent(cfg: dict, rng: Draws, ledger: Ledger) -> DescentResult:
    ammo, factor, shield = 0, 1, 0
    floors = []
    reason = 'last_floor'
    headroom = ledger.cap - ledger.total
    for floor, (aw, value, rw, step, lw, bw) in enumerate(cfg['descent'], start=1):
        outcome = choose(rng, (('ammo', aw), ('relic', rw), ('lurker', lw), ('bullet', bw)))
        stopped = False
        if outcome == 'ammo':
            ammo += value
        elif outcome == 'relic':
            factor += step
        elif outcome == 'bullet':
            shield = 1
        elif shield:
            shield = 0
        else:
            stopped = True
        floors.append(DescentFloor(floor, outcome, ammo, factor, shield))
        if stopped:
            reason = 'lurker'
            break
        if ammo * factor >= headroom:
            reason = 'cap'
            break
    raw = ammo * factor
    return DescentResult(Award(raw, ledger.apply(raw, 'descent'), 'ammo_bank', factor), tuple(floors), reason)


@dataclass(frozen=True, slots=True)
class BossStep:
    tier: int
    firing: tuple[Cell, ...]
    raw_damage: int
    applied_damage: int
    hp: int
    rounds: int


@dataclass(frozen=True, slots=True)
class BossResult:
    awards: tuple[Award, ...]
    steps: tuple[BossStep, ...]
    kills: int
    reason: str


def boss_hunt(cfg: dict, rng: Draws, ledger: Ledger, capture: bool = False) -> BossResult:
    rules = cfg['boss_hunt']
    steps = []
    awards = []
    for tier, (hp, bounty) in enumerate(zip(rules['hp'], rules['bounties']), start=1):
        rounds = rules['rounds']
        while hp and rounds:
            firing = tuple(new_cell(cfg, rng, choose(rng, rules['firing'])) for _ in range(6))
            hits = sum(rules['damage'].get(c.symbol, 0) for c in firing)
            raw = hits * max(1, sum(c.face for c in firing))
            damage = min(hp, raw)
            hp -= damage
            if hp:
                rounds = rules['rounds'] if damage else rounds - 1
            if capture:
                steps.append(BossStep(tier, firing, raw, damage, hp, rounds))
        if hp:
            return BossResult(tuple(awards), tuple(steps), len(awards), 'timeout')
        awards.append(Award(bounty, ledger.apply(bounty, 'boss'), f'tier_{tier}_bounty'))
        if ledger.cap_source:
            return BossResult(tuple(awards), tuple(steps), tier, 'cap')
    return BossResult(tuple(awards), tuple(steps), len(awards), 'all_tiers')


@dataclass(frozen=True, slots=True)
class Round:
    reveal: Reveal
    base: GridSettlement
    entry: Entry
    awarded: str | None
    feature: NightResult | BossResult | DescentResult | None
    total: int
    cap_source: str | None

    @property
    def eligible(self) -> tuple[str, ...]:
        return self.entry.eligible


def play_round(cfg: dict, rng: Draws, capture: bool = False) -> Round:
    quick = cfg['quickdraw']
    requested = choose(rng, quick['count']) if choose(rng, quick['attempt']) else 0
    reveal = resolve_grid(cfg, rng, draw_board(cfg, rng, 'base'), requested)
    ledger = Ledger(cfg['cap'])
    base = settle_grid(cfg, reveal, ledger, 'base')
    triggers = entry(reveal.final)
    awarded = triggers.eligible[0] if triggers.eligible and not ledger.cap_source else None
    feature = None
    if awarded == 'boss':
        feature = boss_hunt(cfg, rng, ledger, capture)
    elif awarded == 'night':
        feature = night_watch(cfg, rng, ledger, triggers.lanterns, triggers.elders, capture)
    elif awarded == 'descent':
        feature = descent(cfg, rng, ledger)
    return Round(reveal, base, triggers, awarded, feature, ledger.total, ledger.cap_source)


