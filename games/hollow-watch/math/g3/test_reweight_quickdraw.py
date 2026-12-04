from copy import deepcopy
from fractions import Fraction as F
import unittest

from reweight_quickdraw import reweight, transfer


def fixture():
    cfg = {'version': 'original', 'cap': 10000, 'quickdraw': {
        'attempt': [[True, 1], [False, 39]], 'count': [[3, 1], [5, 1]], 'replace': [['W', 1]]},
        'proposal_denominator': 2, 'base': {'proposals': {'H3_inner': 0, 'H3_outer': 0}}}
    target = deepcopy(cfg)
    target['version'] = 'trial'
    target['quickdraw']['count'] = [[3, 3], [5, 1]]
    rows = []
    for k, p, x, squares in [(0, '39/40', 10, 100), (3, '1/80', 20, 500), (5, '1/80', 100, 10000)]:
        rows.append(dict(quickdraw=k, inner_colossi=0, outer_colossi=0, probability=p,
                         n=2, credit_hundredths=2*x, squares=2*squares, caps=0))
    return cfg, target, rows


class ReweightTests(unittest.TestCase):
    def test_counterfactual_weights_preserve_sample_and_compute_paired_difference(self):
        cfg, target, rows = fixture()
        result = reweight(cfg, target, rows)
        self.assertEqual(result['original_pp'], 11.25)
        self.assertEqual(result['counterfactual_pp'], 10.75)
        self.assertEqual(result['shift_pp'], -0.5)
        self.assertAlmostEqual(result['shift_half_width_pp'], 1.96 / 16)
        self.assertEqual(result['total_variation'], F(1, 160))

    def test_nothing_except_count_weights_may_change(self):
        cfg, target, rows = fixture()
        target['quickdraw']['replace'] = [['Z2', 1]]
        with self.assertRaisesRegex(ValueError, 'only Quickdraw count'):
            reweight(cfg, target, rows)

    def test_missing_and_duplicate_strata_fail_closed(self):
        cfg, target, rows = fixture()
        for bad in (rows[:-1], rows + rows[:1]):
            with self.assertRaisesRegex(ValueError, 'strata'):
                reweight(cfg, target, bad)

    def test_transfer_preserves_activation_and_support(self):
        cfg, _, _ = fixture()
        self.assertEqual(transfer(cfg, 'trial', 5, 3, 1, 2)['quickdraw']['count'], [[3, 3], [5, 1]])
        self.assertEqual(cfg['quickdraw']['count'], [[3, 1], [5, 1]])
        with self.assertRaises(ValueError):
            transfer(cfg, 'trial', 5, 3, 2, 2)
