import unittest

import model as m


class Tickets:
    """Deterministic draw witness. Each ticket must exist in the actual draw range."""

    def __init__(self, *tickets):
        self.tickets = iter(tickets)

    def below(self, n):
        t = next(self.tickets)
        assert 0 <= t < n, (t, n)
        return t

    def exhausted(self):
        return next(self.tickets, None) is None


def board(overrides):
    return tuple(overrides.get(p, m.Cell('Z3')) for p in range(15))


class GridTests(unittest.TestCase):
    def test_substitute_prefix_removed_and_identical_tuple_paid_once(self):
        b = board({0: m.Cell('Z2', 3), 3: m.Cell('W'), 6: m.Cell('W'), 9: m.Cell('L1'), 10: m.Cell('L2')})
        self.assertEqual([(w.cells, w.symbol, w.raw) for w in m.ways(m.load(), b)],
                         [((0, 3, 6, 9), 'L1', 75), ((0, 3, 6, 10), 'L2', 90)])
        b = board({0: m.Cell('W'), 3: m.Cell('W'), 6: m.Cell('W')})
        self.assertEqual([(w.symbol, w.raw) for w in m.ways(m.load(), b)], [('H3', 100)])

    def test_native_short_way_survives_other_longer_substitute_way(self):
        b = board({0: m.Cell('L3'), 1: m.Cell('W'), 3: m.Cell('W'), 6: m.Cell('W'), 9: m.Cell('L1')})
        self.assertEqual([(w.cells, w.symbol) for w in m.ways(m.load(), b)],
                         [((0, 3, 6), 'L3'), ((1, 3, 6, 9), 'L1')])

    def test_giant_uses_highest_footprint_hole_once_ties_first(self):
        h2 = m.Cell('H2', anchor=3)
        b = board({0: m.Cell('Z2', 3), 3: h2, 4: h2, 6: h2, 7: h2})
        holes = [0] * 15
        holes[4] = holes[7] = 8
        holes[0] = 2
        for w in m.ways(m.load(), b, holes):
            self.assertEqual((w.raw, w.multiplier, w.hole_sources), (910, 13, ((0, 2), (4, 8))))

    def test_quickdraw_targets_without_replacement_before_snapshot_burst(self):
        h1 = m.Cell('H1', anchor=4)
        initial = board({0: m.Cell('L1'), 1: m.Cell('L2'), 2: m.Cell('M3'), 3: m.Cell('Z1'),
                         4: h1, 5: h1, 6: m.Cell('L4'), 7: m.Cell('M2')})
        rng = Tickets(0, 3, 75, 70, 0)
        r = m.resolve_grid(m.load(), rng, initial, requested=2)
        self.assertTrue(rng.exhausted())
        self.assertEqual([(p, before.symbol, after.symbol) for p, before, after in r.mutations],
                         [(0, 'L1', 'Z2'), (7, 'M2', 'W'), (6, 'L4', 'W')])
        self.assertEqual(r.final[0].face, 3)
        self.assertEqual(r.final[6].origin, 'burst')
        self.assertIs(r.final[4], h1)
        self.assertEqual(r.activations, (3, 0))

    def test_cap_exact_and_overshoot_credit_only_until_terminal_way(self):
        b = board({0: m.Cell('L1'), 1: m.Cell('L1'), 3: m.Cell('L1'), 6: m.Cell('L1')})
        r = m.resolve_grid(m.load(), Tickets(), b)
        for headroom in (10, 7):
            ledger = m.Ledger(headroom)
            result = m.settle_grid(m.load(), r, ledger, 'base')
            self.assertEqual((ledger.total, ledger.cap_source), (headroom, 'base'))
            self.assertEqual([(a.raw, a.credit) for a in result.awards], [(10, headroom)])

    def test_giant_aim_is_first_coordinate_across_credited_ways(self):
        h2 = m.Cell('H2', anchor=4)
        b = board({0: m.Cell('W'), 3: m.Cell('W'), 4: h2, 5: h2, 7: h2, 8: h2})
        reveal = m.resolve_grid(m.load(), Tickets(), b)
        result = m.settle_grid(m.load(), reveal, m.Ledger(10000), 'night')
        first = result.awards[0].way
        assert first is not None
        self.assertEqual(first.cells, (0, 3, 7))
        self.assertEqual(result.shots, ((4, 'H2'),))

    def test_monster_targets_use_credited_cells_and_aim_giant_once(self):
        h2 = m.Cell('H2', anchor=3)
        b = board({0: m.Cell('W'), 3: h2, 4: h2, 6: h2, 7: h2, 8: m.Cell('Z2', 2), 12: m.Cell('Z1')})
        reveal = m.resolve_grid(m.load(), Tickets(), b)
        result = m.settle_grid(m.load(), reveal, m.Ledger(10000), 'night')
        self.assertEqual(result.shots, ((12, 'Z1'), (3, 'H2'), (8, 'Z2')))
        self.assertEqual(result.hole_hits, frozenset((3, 4, 6, 7, 8, 12)))


class FeatureTests(unittest.TestCase):
    def test_night_hole_under_sticky_persists_and_burst_w_not_sticky(self):
        cfg = m.load()
        state = m.NightState.enter(cfg, Tickets(), 3, 0)
        state.sticky.add(0)
        state.holes[0] = 8
        state.holes[4] = 256
        state.madness = 3
        start = board({0: m.Cell('W', origin='sticky'), 1: m.Cell('W'), 3: m.Cell('L1'), 4: m.Cell('Z1')})
        reveal = m.resolve_grid(cfg, Tickets(), start)
        ledger = m.Ledger(cfg['cap'])
        result = m.settle_grid(cfg, reveal, ledger, 'night', state.holes)
        state.begin_spin()
        grants = state.update(cfg, reveal, result)
        self.assertEqual(reveal.final[3].origin, 'burst')
        self.assertEqual(state.sticky, {0, 1})
        self.assertEqual((state.holes[0], state.holes[4]), (8, 256))
        self.assertEqual(grants, (('madness_4', 2, 2), ('lantern', 5, 5)))
        self.assertEqual((state.awarded, state.played, state.remaining), (15, 1, 14))

    def test_night_ceiling_keeps_madness_level_and_grant_order(self):
        cfg = m.load()
        state = m.NightState(49, 1, 48, 3, 0, list(m.NO_HOLES), set(), 7, {4})
        state.begin_spin()
        b = board({4: m.Cell('Z2', 2)})
        reveal = m.resolve_grid(cfg, Tickets(), b)
        result = m.settle_grid(cfg, reveal, m.Ledger(cfg['cap']), 'night')
        self.assertEqual(state.update(cfg, reveal, result), (('madness_8', 2, 1), ('lantern', 5, 0)))
        self.assertEqual((state.madness, state.thresholds, state.awarded, state.remaining), (8, {4, 8}, 50, 1))

    def test_eclipse_cap_stops_future_awards_updates_and_draws(self):
        cfg = m.load()
        rng = Tickets(*[0] * 5)
        ledger = m.Ledger(cfg['cap'])
        result = m.night_watch(cfg, rng, ledger, 3, 3, capture=True)
        self.assertTrue(rng.exhausted())
        self.assertEqual((ledger.total, ledger.cap_source), (1000000, 'night'))
        self.assertEqual((result.state.played, result.state.remaining, result.state.holes), (1, 7, [2] * 15))
        awards = result.steps[0].settlement.awards
        self.assertEqual((len(awards), awards[-1].raw, awards[-1].credit), (32, 32000, 8000))
        self.assertEqual(result.steps[0].grants, ())

    def test_descent_bullet_does_not_stack_and_banks_on_unshielded_lurker(self):
        cfg = m.load()
        rng = Tickets(0, 53, 95, 95, 80, 80)
        ledger = m.Ledger(cfg['cap'])
        result = m.descent(cfg, rng, ledger)
        self.assertTrue(rng.exhausted())
        self.assertEqual([f.shield for f in result.floors], [0, 0, 1, 1, 0, 0])
        self.assertEqual((result.reason, result.award.raw, ledger.total), ('lurker', 400, 400))

    def test_descent_last_floor_caps_through_aggregate_ledger(self):
        cfg = m.load()
        rng = Tickets(*[0] * 10)
        ledger = m.Ledger(cfg['cap'], total=25)
        result = m.descent(cfg, rng, ledger)
        self.assertTrue(rng.exhausted())
        self.assertEqual((result.award.raw, result.award.credit, ledger.cap_source), (1014100, 999975, 'descent'))

    def test_boss_z2_without_damage_times_out(self):
        cfg = m.load()
        rng = Tickets(*([95, 0] * 18))
        ledger = m.Ledger(cfg['cap'])
        result = m.boss_hunt(cfg, rng, ledger, capture=True)
        self.assertTrue(rng.exhausted())
        self.assertEqual((result.kills, result.reason, ledger.total), (0, 'timeout', 0))
        self.assertEqual([(s.raw_damage, s.hp, s.rounds) for s in result.steps], [(0, 10, 2), (0, 10, 1), (0, 10, 0)])

    def test_boss_three_bounties_clip_only_tier_three_after_all_h3_base(self):
        cfg = m.load()
        rng = Tickets(1, *([0] * 5), *([86] * (6 * (2 + 5 + 10))))
        r = m.play_round(cfg, rng, capture=True)
        self.assertTrue(rng.exhausted())
        self.assertEqual((r.eligible, r.awarded, r.total, r.cap_source), (('boss',), 'boss', 1000000, 'boss'))
        self.assertEqual(sum(a.credit for a in r.base.awards), 777600)
        feature = r.feature
        assert isinstance(feature, m.BossResult)
        self.assertEqual([a.credit for a in feature.awards], [5000, 50000, 167400])
        self.assertEqual(feature.steps[1].applied_damage, 4)
        self.assertEqual(feature.steps[2].hp, 19)

    def test_base_only_cap_suppresses_eligible_boss_and_later_draws(self):
        cfg = m.load()
        rng = Tickets(1, 0, 0, 0, 0, 999, 999, 999, 999, 132, 98, 132, 98, 132, 98)
        r = m.play_round(cfg, rng)
        self.assertTrue(rng.exhausted())
        self.assertEqual((r.eligible, r.awarded, r.total, r.cap_source), (('boss',), None, 1000000, 'base'))

    def test_natural_base_cap_witness_still_suppresses_boss(self):
        for name in ('candidate-v2.json', 'candidate-v3.json', 'candidate-v4.json'):
            with self.subTest(candidate=name):
                cfg = m.load(m.CONFIG.with_name(name))
                self.assertEqual(cfg['cap'], 1000000)
                self.assertGreaterEqual(cfg['pays']['H3'][2], 2500)
                miss = cfg['proposal_denominator'] - 1
                z2 = sum(w for _, w in cfg['base']['fill']) - 1
                face = sum(w for _, w in cfg['z2']) - 1
                rng = Tickets(1, 0, 0, 0, 0, miss, miss, miss, miss, z2, face, z2, face, z2, face)
                r = m.play_round(cfg, rng)
                self.assertTrue(rng.exhausted())
                self.assertEqual((r.eligible, r.awarded, r.total, r.cap_source), (('boss',), None, 1000000, 'base'))

    def test_trigger_precedence_with_overlapping_valid_scatter_layout(self):
        symbols = {0: 'Z4', 1: 'Z3', 3: 'Z3', 6: 'Z4', 7: 'Z3E', 12: 'Z4'}
        b = tuple(m.Cell(symbols.get(p, 'L1')) for p in range(15))
        self.assertEqual(m.entry(b), m.Entry(('night', 'descent'), 3, 1))


class PlacementTests(unittest.TestCase):
    def test_seeded_boards_preserve_row_locks_and_giant_identity(self):
        cfg = m.load()
        self.assertEqual(cfg['pays']['H3'], [100, 450, 3200])
        rng = m.IndexedRng(24701, 0)
        seen = set()
        for _ in range(200):
            b = m.draw_board(cfg, rng, 'base')
            seen.update(c.symbol for c in b)
            self.assertEqual(len(b), 15)
            for p, cell in enumerate(b):
                s = cell.symbol
                if s.startswith('M'):
                    self.assertEqual(int(s[1]), p % 3 + 1)
                if p < 3:
                    self.assertNotEqual(s, 'W')
                if s == 'Z4':
                    self.assertIn(p // 3, (0, 2, 4))
                if s.startswith('H'):
                    covered = tuple(i for i, c in enumerate(b) if c is cell)
                    a = covered[0]
                    self.assertEqual(cell.anchor, a)
                    self.assertEqual(covered, {'H1': (a, a + 1), 'H2': (a, a + 1, a + 3, a + 4), 'H3': (a, a + 1, a + 2)}[s])
                    if s == 'H1':
                        self.assertEqual(a % 3, 1)
                    if s == 'H2':
                        self.assertIn(a, (3, 4, 6, 7))
            for r in range(5):
                col = [c.symbol for c in b[3*r:3*r+3]]
                self.assertLessEqual(col.count('Z4'), 1)
                self.assertLessEqual(col.count('Z3') + col.count('Z3E'), 1)
        self.assertTrue({'W', 'M1', 'M2', 'M3', 'H1', 'H2', 'H3', 'Z4', 'Z3E'} <= seen)

    def test_full_sticky_board_blocks_all_proposals_and_draws(self):
        b = m.draw_board(m.load(), Tickets(), 'night', set(range(15)))
        self.assertTrue(all(c.symbol == 'W' and c.origin == 'sticky' for c in b))

    def test_all_h3_placements_are_distinct_and_use_five_tickets(self):
        rng = Tickets(*[0] * 5)
        b = m.draw_board(m.load(), rng, 'base')
        self.assertTrue(rng.exhausted())
        self.assertEqual([c.anchor for c in b], [0]*3 + [3]*3 + [6]*3 + [9]*3 + [12]*3)
        self.assertEqual({c.symbol for c in b}, {'H3'})

    def test_indexed_stream_reproducibility_and_bounds(self):
        def sample(i):
            rng = m.IndexedRng(123, i)
            return [rng.below(2**31 + 1) for _ in range(20)]
        expected = sample(4)
        self.assertEqual(sample(4), expected)
        self.assertNotEqual(sample(3), expected)
        self.assertTrue(all(0 <= x <= 2**31 for x in expected))

    def test_weight_lookup_boundaries(self):
        rng = Tickets(0, 1, 2, 4)
        table = ((2, 2), (3, 0), (5, 3))
        self.assertEqual([m.choose(rng, table) for _ in range(4)], [2, 2, 5, 5])
