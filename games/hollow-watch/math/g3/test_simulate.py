from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from simulate import Stats, simulate


class SimulationTests(unittest.TestCase):
    def test_indexed_partitions_merge_to_same_integer_statistics(self):
        whole = simulate(24701, 0, 200)
        merged = Stats()
        merged.merge(simulate(24701, 100, 100))
        merged.merge(simulate(24701, 0, 100))
        self.assertEqual(whole, merged)
        self.assertEqual(sum(whole.bins.values()), 200)
        self.assertEqual(sum(whole.credit.values()), whole.total)
        self.assertEqual(sum(whole.symbols.values()), whole.total)
        self.assertEqual(sum(whole.multipliers.values()), whole.total)
        self.assertGreater(whole.total, 0)

    def test_zero_caps_have_upper_bound_not_a_point_odds_claim(self):
        summary = simulate(24701, 0, 20).summary()
        self.assertEqual(summary['cap_hits'], 0)
        self.assertIsNone(summary['cap_one_in'])
        self.assertGreater(summary['cap_upper_95_pct'], 0)

    def test_cli_simulates_requested_config_and_records_its_hash(self):
        script = Path(__file__).with_name('simulate.py')
        candidate = script.with_name('candidate.json')
        config = json.loads(candidate.read_text(encoding='utf-8'))
        config['version'] = 'test-candidate'
        config['pays'] = {symbol: [0, 0, 0] for symbol in config['pays']}
        payload = json.dumps(config).encode('utf-8')
        with TemporaryDirectory() as work:
            alternate = Path(work) / 'alternate.json'
            alternate.write_bytes(payload)
            proc = subprocess.run([sys.executable, '-B', str(script), '--seed', '24701', '--n', '200',
                                   '--config', str(alternate)], capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        report = json.loads(proc.stdout)
        self.assertEqual(report['config_sha256'], sha256(payload).hexdigest())
        self.assertEqual(report['config_version'], 'test-candidate')
        self.assertEqual(report['stages']['base']['credit_hundredths'], 0)
        self.assertGreater(simulate(24701, 0, 200).credit['base'], 0)

    def test_cli_workers_preserve_report_for_uneven_indexed_ranges(self):
        cmd = [sys.executable, '-B', str(Path(__file__).with_name('simulate.py')),
               '--seed', '24701', '--start', '13', '--n', '101']
        single = subprocess.run(cmd, check=True, capture_output=True, text=True)
        parallel = subprocess.run([*cmd, '--workers', '3'], capture_output=True, text=True)
        self.assertEqual(parallel.returncode, 0, parallel.stderr)
        self.assertEqual(parallel.stdout, single.stdout)
