from fractions import Fraction as F
from pathlib import Path
import runpy
import unittest

import model as m
from probe_night import NightPlan
from probe_headroom import PaidCurve, descent_banks, boss_bounties

ROOT = Path(__file__).resolve().parents[2]


class HeadroomTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cfg = m.load(Path(__file__).parent / 'candidate-night-trial-w320.json')

    def test_clip_at_positive_headroom_not_at_zero(self):
        curve = PaidCurve({0: F(1, 4), 50: F(1, 2), 300: F(1, 4)})
        self.assertEqual(curve.at(0), (0, 0))
        self.assertEqual(curve.at(50), (F(75, 2), F(3, 4)))
        self.assertEqual(curve.at(100), (50, F(1, 4)))
        self.assertEqual(curve.at(300), (100, F(1, 4)))
        self.assertEqual(curve.at(400), (100, 0))

    def test_exact_descent_keeps_face_weights_and_banks_on_lurker(self):
        floors = [(1, 100, 0, 0, 1, 0), (0, 0, 1, 1, 0, 0), (0, 0, 0, 0, 1, 0)]
        self.assertEqual(descent_banks(floors, 1_000), {0: F(1, 2), 200: F(1, 2)})

    def test_bonus_distributions_match_standalone_means_and_nonempty_tail(self):
        cfg = self.cfg
        ref = runpy.run_path(str(ROOT / 'tools/check-feature-reference.py'))
        banks = descent_banks(cfg['descent'], cfg['cap'])
        mean, rate = PaidCurve(banks).at(cfg['cap'])
        self.assertEqual((mean, rate), ref['descent_reference'](cfg['descent'], cfg['cap']))
        self.assertGreater(rate, 0)
        boss = cfg['boss_hunt']
        vals = dict(boss['firing'])
        _, expected = ref['boss_reference'](tuple(vals[k] for k in ('blank', 'W', 'Z1', 'Z2')),
            tuple(zip(*cfg['z2'])), list(zip(boss['hp'], boss['bounties'])))
        self.assertEqual(PaidCurve(boss_bounties(cfg)).at(cfg['cap']), (expected, 0))

    def test_sampled_priority_matches_exact_independent_rates(self):
        cfg = self.cfg
        ref = runpy.run_path(str(ROOT / 'tools/check-entry-reference.py'))['entry_reference'](cfg)
        for stage in ('boss', 'descent'):
            plan = NightPlan(cfg, feature=stage)
            expected = {(n, k): sum(p for (boss, sigils, count, elders), p in ref.items()
                        if (count, elders) == (n, k) and (boss if stage == 'boss' else not boss and sigils and count < 3))
                        for n, k in {(key[2], key[3]) for key in ref}}
            self.assertEqual(plan.rates, {k: p for k, p in expected.items() if p})
            for i, key in enumerate(plan.rates):
                for j in range(8):
                    entry = m.entry(plan.board(key, m.IndexedRng(1043, i * 8 + j)))
                    self.assertEqual((entry.eligible[0], entry.lanterns, entry.elders), (stage, *key))


if __name__ == '__main__':
    unittest.main()
