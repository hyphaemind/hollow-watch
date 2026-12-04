import json
from pathlib import Path
import subprocess
import sys
import unittest


class QuickdrawProbeTests(unittest.TestCase):
    def test_base_probe_weights_each_branch_by_configured_probability(self):
        root = Path(__file__).resolve().parent
        cmd = [sys.executable, '-B', str(root / 'probe_quickdraw.py'), '--config',
               str(root / 'candidate-v2.json'), '--seed', '700', '--n', '20', '--workers', '2']
        proc = subprocess.run(cmd, capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        result = json.loads(proc.stdout)
        rows = result['strata']
        self.assertEqual([row['count'] for row in rows], [0, 2, 3, 4, 5])
        self.assertEqual([row['probability'] for row in rows], [0.975, 0.01525, 0.00675, 0.002, 0.001])
        self.assertEqual([row['start'] for row in rows], [0, 20, 40, 60, 80])
        self.assertAlmostEqual(result['base_pp'], sum(row['mean_pp'] * row['probability'] for row in rows))
        self.assertGreater(result['base_half_width_pp'], 0)
