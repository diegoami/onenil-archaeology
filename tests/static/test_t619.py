"""T619 (F614): the checker passes on the records and reports an altered one."""
import importlib.util
import unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location('t619_check', Path(__file__).resolve().parents[2] / 'runs/T619/check.py')
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)


class T619Tests(unittest.TestCase):
    def test_the_records_hold(self):
        self.assertEqual(check.problems(), [])

    def test_an_altered_week_is_reported(self):
        def read(path):
            doc = check.j(path)
            if path.name == 'week-21-r0001.json':
                doc['entry']['draws'] += 1
            return doc
        found = check.problems(read)
        self.assertTrue(any(f.startswith('week 21') for f in found), found)


if __name__ == '__main__':
    unittest.main()
