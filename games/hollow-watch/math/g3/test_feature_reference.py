from fractions import Fraction
import json
from pathlib import Path
import runpy
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest


REFERENCE = Path(__file__).resolve().parents[2] / 'tools' / 'check-feature-reference.py'


class FeatureReferenceTests(unittest.TestCase):
    def test_descent_exact_with_per_floor_denominators(self):
        descent = runpy.run_path(str(REFERENCE))['descent_reference']
        # One guaranteed ammo, then a 1/4 capped ammo branch and a 3/4 relic branch.
        self.assertEqual(descent([(7, 3, 0, 0, 0, 0), (1, 9, 3, 1, 0, 0)], cap=10),
                         (Fraction(7), Fraction(1, 4)))

    def test_exact_entry_respects_vacancy_and_priority(self):
        run = runpy.run_path(str(REFERENCE.with_name('check-entry-reference.py')))['entry_reference']
        cfg = {'proposal_denominator': 2, 'base': {
            'proposals': dict(H3_inner=0, H3_outer=0, H2=0, H1=0, Z4=2, lantern=2),
            'lantern': [['Z3', 1], ['Z3E', 0]],
        }}
        result = run(cfg)
        self.assertEqual(result, {(False, True, 5, 0): Fraction(1)})
        # One open cell per reel: sigils take all three shared slots before lanterns.
        cfg['base']['proposals']['H1'] = 2
        self.assertEqual(run(cfg), {(False, True, 2, 0): Fraction(1)})
        cfg['base']['proposals']['H3_inner'] = 2
        self.assertEqual(run(cfg), {(True, False, 0, 0): Fraction(1)})

    def test_configured_reference_values_hundredths_and_uses_requested_file(self):
        candidate = REFERENCE.parents[1] / 'math' / 'g3' / 'candidate.json'
        cfg = json.loads(candidate.read_bytes())
        cfg.update(version='test-reference', descent=[[7, 325, 0, 0, 0, 0]])
        with TemporaryDirectory() as work:
            alternate = Path(work) / 'alternate.json'
            alternate.write_text(json.dumps(cfg), encoding='utf-8')
            proc = subprocess.run([sys.executable, '-B', str(REFERENCE), '--config', str(alternate)],
                                  capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn('test-reference', proc.stdout)
        self.assertIn('Descent full-headroom expected bank: 3.2500x', proc.stdout)
