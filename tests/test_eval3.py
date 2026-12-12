import importlib.util
from pathlib import Path
import tempfile
import unittest


spec = importlib.util.spec_from_file_location(
    'run_eval3', Path(__file__).resolve().parents[1] / 'eval' / 'run_eval3.py')
run_eval3 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(run_eval3)


class ProbeTests(unittest.TestCase):
    def test_each_candidate_starts_with_fresh_import_state(self):
        with tempfile.TemporaryDirectory() as root:
            pkg = Path(root) / 'fixture_pkg'
            pkg.mkdir()
            (pkg / '__init__.py').write_text('def child(): pass\n')
            (pkg / 'child.py').write_text('def member(): pass\n')
            (pkg / 'side.py').write_text('import fixture_pkg.child\n')
            candidates = ['child.absent', 'side', 'child.member']
            expected = {'child.absent': False, 'side': True, 'child.member': False}
            self.assertEqual(run_eval3.probe(root, 'fixture_pkg', candidates), expected)
            self.assertEqual(run_eval3.probe(root, 'fixture_pkg', candidates[::-1]), expected)
