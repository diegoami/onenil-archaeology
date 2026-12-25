"""T710 (F702): the checker passes on the record and reports a write."""
import importlib.util
import unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location('t710_check', Path(__file__).resolve().parents[2] / 'runs/T710/check.py')
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)


class T710Tests(unittest.TestCase):
    def test_the_record_holds(self):
        self.assertEqual(check.problems(), [])

    def test_a_write_is_reported(self):
        def read(path):
            doc = check.j(path)
            if path.name == 'writes-r0001.json':
                doc['writes'] = [{'pc': 'x'}]
            return doc
        self.assertIn('the byte changed', check.problems(read))


if __name__ == '__main__':
    unittest.main()
