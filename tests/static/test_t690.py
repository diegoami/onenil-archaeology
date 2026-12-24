"""T690 (F685): the checker passes on the records and reports an altered one."""
import importlib.util
import unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location('t690_check', Path(__file__).resolve().parents[2] / 'runs/T690/check.py')
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)


class T690Tests(unittest.TestCase):
    def test_the_records_hold(self):
        self.assertEqual(check.problems(), [])

    def test_a_change_at_half_time_is_reported(self):
        def read(path):
            doc = check.j(path)
            if path.name == 'half-time-r0001.json':
                doc['differences'] = [{'block': 'x'}]
            return doc
        self.assertIn('half time: a change', check.problems(read))


if __name__ == '__main__':
    unittest.main()
