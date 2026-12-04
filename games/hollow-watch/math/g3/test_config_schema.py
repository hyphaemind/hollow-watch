import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

ROOT = Path(__file__).resolve().parent


def verify(*paths):
    return subprocess.run([sys.executable, '-B', str(ROOT / 'check_config.py'), *map(str, paths)],
                          capture_output=True, text=True)


class CandidateSchemaTests(unittest.TestCase):
    def test_every_archived_candidate_meets_the_contract(self):
        candidates = sorted(p for p in ROOT.glob('candidate*.json') if not p.name.endswith('.schema.json'))
        self.assertIn(ROOT / 'candidate-v3.json', candidates)
        result = verify(*candidates)
        self.assertEqual(result.returncode, 0, result.stderr)
        for path in candidates:
            self.assertIn(f'{path.name}: valid', result.stdout)

    def test_malformed_weight_and_silent_probability_errors_fail(self):
        original = (ROOT / 'candidate-v3.json').read_bytes()
        mutations = [
            (lambda c: c['pays']['L1'].__setitem__(0, 1.5), 'pays.L1.0'),
            (lambda c: c['base']['proposals'].__setitem__('H3_inner', 10**6), 'base.proposals.H3_inner'),
            (lambda c: c['base']['fill'].__setitem__(1, ['L1', 42]), 'base.fill'),
            (lambda c: c['descent'].__setitem__(0, [0, 200, 0, 1, 0, 0]), 'descent.0'),
        ]
        with TemporaryDirectory() as td:
            path = Path(td) / 'bad.json'
            for mutate, message in mutations:
                with self.subTest(message=message):
                    candidate = json.loads(original)
                    mutate(candidate)
                    path.write_text(json.dumps(candidate), encoding='utf-8')
                    result = verify(path)
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn(message, result.stderr)
