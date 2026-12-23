"""T638 (F633): the checker passes on the records and reports an altered one."""
import importlib.util
import unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location('t638_check', Path(__file__).resolve().parents[2] / 'runs/T638/check.py')
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)


class T638Tests(unittest.TestCase):
    def test_the_records_hold(self):
        self.assertEqual(check.problems(), [])

    def test_an_altered_kick_is_reported(self):
        def read(path):
            doc = check.j(path)
            if path.name == 'run-A-r0001.json':
                doc['shootout'][-2]['D0C4_D0C5'] = [3, 3]
            return doc
        found = check.problems(read)
        self.assertTrue(any(f.startswith('A: ') for f in found), found)


if __name__ == '__main__':
    unittest.main()
