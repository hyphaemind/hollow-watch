import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

ROOT = Path(__file__).resolve().parent


def invoke(script, *args):
    return subprocess.run([sys.executable, '-B', str(ROOT / script), *map(str, args)],
                          capture_output=True, text=True)


class NaturalCheckpointTests(unittest.TestCase):
    def test_resume_matches_uninterrupted_report_and_reuses_existing_chunk(self):
        with TemporaryDirectory() as scratch:
            directory = Path(scratch)
            base = ['--seed', '90011', '--config', ROOT / 'candidate-v3.json']
            resume = [*base, '--directory', directory, '--chunk', '100', '--workers', '2']
            first = invoke('checkpoint_natural.py', *resume, '--n', '100')
            self.assertEqual(first.returncode, 0, first.stderr)
            saved = next(directory.glob('chunk-*.json'))
            stamp = saved.stat().st_mtime_ns
            extended = invoke('checkpoint_natural.py', *resume, '--n', '300')
            self.assertEqual(extended.returncode, 0, extended.stderr)
            direct = invoke('simulate.py', *base, '--n', '300')
            self.assertEqual(direct.returncode, 0, direct.stderr)
            self.assertEqual(json.loads(extended.stdout), json.loads(direct.stdout))
            self.assertEqual(saved.stat().st_mtime_ns, stamp)
            self.assertEqual(len(list(directory.glob('chunk-*.json'))), 3)

    def test_checkpoints_from_another_seed_are_rejected(self):
        with TemporaryDirectory() as scratch:
            directory = Path(scratch)
            opts = ['--directory', directory, '--chunk', '10', '--n', '10']
            first = invoke('checkpoint_natural.py', *opts, '--seed', '100')
            self.assertEqual(first.returncode, 0, first.stderr)
            wrong = invoke('checkpoint_natural.py', *opts, '--seed', '101')
            self.assertNotEqual(wrong.returncode, 0)
            self.assertIn('checkpoint identity mismatch', wrong.stderr)

    def test_corrupt_saved_chunk_fails_instead_of_silently_replacing_it(self):
        with TemporaryDirectory() as scratch:
            directory = Path(scratch)
            opts = ['--directory', directory, '--chunk', '10', '--n', '10', '--seed', '100']
            first = invoke('checkpoint_natural.py', *opts)
            self.assertEqual(first.returncode, 0, first.stderr)
            saved = next(directory.glob('chunk-*.json'))
            payload = json.loads(saved.read_bytes())
            payload['stats']['total'] += 1
            saved.write_text(json.dumps(payload), encoding='utf-8')
            bad = invoke('checkpoint_natural.py', *opts)
            self.assertNotEqual(bad.returncode, 0)
            self.assertIn('checkpoint stats digest mismatch', bad.stderr)
