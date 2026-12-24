"""T677 (F672): the checker passes on the records and reports an altered one."""
import importlib.util
import unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location('t677_check', Path(__file__).resolve().parents[2] / 'runs/T677/check.py')
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)


class T677Tests(unittest.TestCase):
    def test_the_records_hold(self):
        self.assertEqual(check.problems(), [])

    def test_an_altered_swap_is_reported(self):
        def read(path):
            doc = check.j(path)
            if path.name == 'injury-return-swap-r0001.json':
                doc['state_at_end']['D6E2'] = 1
            return doc
        self.assertIn('injury: the swap', check.problems(read))


if __name__ == '__main__':
    unittest.main()
