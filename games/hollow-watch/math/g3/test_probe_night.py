from fractions import Fraction
from pathlib import Path
import runpy
import unittest

import model as m
import probe_night as probe


class NightProbeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root = Path(__file__).parent
        cls.cfg = m.load(root / 'candidate-v2.json')
        cls.plan = probe.NightPlan(cls.cfg)
        cls.reference = staticmethod(runpy.run_path(str(root.parents[1] / 'tools' / 'check-entry-reference.py'))['entry_reference'])

    def test_exact_class_masses_match_independent_geometry(self):
        from collections import Counter
        expected = Counter()
        for (boss, _sigils, lanterns, elders), p in self.reference(self.cfg).items():
            if not boss and lanterns >= 3 and p:
                expected[lanterns, elders] += p
        self.assertEqual(self.plan.rates, expected)

    def test_conditioned_boards_keep_giants_scatter_priority_and_row_locks(self):
        for i, (lanterns, elders) in enumerate(self.plan.rates):
            for j in range(12):
                grid = self.plan.board((lanterns, elders), m.IndexedRng(5001, 20 * i + j))
                entry = m.entry(grid)
                self.assertEqual((entry.eligible[0], entry.lanterns, entry.elders), ('night', lanterns, elders))
                self.assertNotIn('W', [x.symbol for x in grid[:3]])
                for p, cell in enumerate(grid):
                    if cell.symbol.startswith('M'):
                        self.assertEqual(cell.symbol, f'M{p % 3 + 1}')
                    if cell.symbol == 'H3':
                        self.assertTrue(all(c == cell for c in grid[p // 3 * 3:p // 3 * 3 + 3]))

    def test_weighted_estimator_tracks_integer_credits_and_variance(self):
        # Three independent samples in each stratum, credited hundredths.
        rows = [(Fraction(1, 20), 3, 600, 140000), (Fraction(1, 10), 3, 1200, 560000)]
        mean, half = probe.combine(rows)
        self.assertAlmostEqual(mean, 50)
        self.assertAlmostEqual(half, 1.96 * (425 / 3) ** .5)


if __name__ == '__main__':
    unittest.main()
