"""T697 (F692): the checker passes on the record and reports an altered one."""
import importlib.util
import unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location('t697_check', Path(__file__).resolve().parents[2] / 'runs/T697/check.py')
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)


class T697Tests(unittest.TestCase):
    def test_the_record_holds(self):
        self.assertEqual(check.problems(), [])

    def test_an_altered_row_is_reported(self):
        def read(path):
            doc = check.j(path)
            doc['pages']['wait-10']['row_sha256'][2] = '0'
            return doc
        self.assertIn('wait-01 / wait-10: the rows that differ', check.problems(read))


if __name__ == '__main__':
    unittest.main()
