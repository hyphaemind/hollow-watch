from collections import Counter
from fractions import Fraction as F
from pathlib import Path
import unittest

import model as m
import refine_base as p


class BaseRefinementTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cfg = m.load(Path(__file__).parent / 'candidate-v3.json')

    def test_joint_strata_preserve_quickdraw_and_three_middle_colossi_mass(self):
        laws = p.rates(self.cfg)
        props = self.cfg['base']['proposals']
        inner = F(props['H3_inner'], self.cfg['proposal_denominator'])
        self.assertEqual(sum(laws.values()), 1)
        self.assertEqual(sum(a for (q, _i, _o), a in laws.items() if q != 0), F(1, 40))
        self.assertEqual(sum(a for (_q, i, _o), a in laws.items() if i == 3), inner ** 3)

    def test_conditioned_boards_have_requested_colossi_and_normal_fill(self):
        observed = Counter()
        for i in range(100):
            board = p.conditioned_board(self.cfg, m.IndexedRng(130, i), 1, 1)
            h3 = tuple(c[0] for c in m.COLS if board[c[0]].symbol == 'H3')
            self.assertEqual(len(h3), 2)
            self.assertEqual(sum(p in (3, 6, 9) for p in h3), 1)
            self.assertNotIn('W', [c.symbol for c in board[:3]])
            observed.update(h3)
        self.assertEqual(set(observed), {0, 3, 6, 9, 12})


if __name__ == '__main__':
    unittest.main()
