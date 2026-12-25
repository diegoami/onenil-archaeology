"""T712 (F702): the checker passes on the record and reports an altered pointer."""
import importlib.util
import unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location('t712_check', Path(__file__).resolve().parents[2] / 'runs/T712/check.py')
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)


class T712Tests(unittest.TestCase):
    def test_the_record_holds(self):
        self.assertEqual(check.problems(), [])

    def test_an_altered_segment_is_reported(self):
        def read(path):
            doc = check.j(path)
            doc['save_loaded']['cells']['DCCC']['segment'] += 1
            return doc
        self.assertIn('DCCC: its row in the finding', check.problems(read))


if __name__ == '__main__':
    unittest.main()
