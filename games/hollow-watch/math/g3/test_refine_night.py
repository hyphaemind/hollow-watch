from fractions import Fraction as F
from pathlib import Path
import json
import subprocess
import sys
import unittest

from refine_night import allocate

ROOT = Path(__file__).resolve().parent


class RefineNightTests(unittest.TestCase):
    def test_allocates_exact_budget_and_keeps_a_floor_on_quiet_classes(self):
        self.assertEqual(allocate({(3, 0): 9., (4, 0): 1., (5, 5): 0.}, 100, 10),
                         {(3, 0): 73, (4, 0): 17, (5, 5): 10})
        with self.assertRaises(ValueError):
            allocate({(3, 0): 1.}, 2, 10)

    def test_new_seed_keeps_natural_probabilities_and_split_is_reproducible(self):
        pilot = ROOT / 'night-trial-w320-770041.json'
        cmd = [sys.executable, '-B', str(ROOT / 'refine_night.py'), '--config', str(ROOT / 'candidate-v3.json'),
               '--pilot-config', str(ROOT / 'candidate-night-trial-w320.json'), '--pilot', str(pilot),
               '--total', '32', '--minimum', '2', '--chunk', '2']
        a = subprocess.check_output([*cmd, '--seed', '902177', '--workers', '1'])
        b = subprocess.check_output([*cmd, '--seed', '902177', '--workers', '3'])
        self.assertEqual(a, b)
        report = json.loads(a)
        original = json.loads(pilot.read_bytes())
        self.assertEqual({(r['lanterns'], r['elders']): F(r['probability']) for r in report['strata']},
                         {(r['lanterns'], r['elders']): F(r['probability']) for r in original['strata']})
        self.assertEqual(sum(r['n'] for r in report['strata']), 32)
        bad = subprocess.run([*cmd, '--seed', str(original['seed'])], capture_output=True, text=True)
        self.assertNotEqual(bad.returncode, 0)
        self.assertIn('different seed', bad.stderr)


if __name__ == '__main__':
    unittest.main()
