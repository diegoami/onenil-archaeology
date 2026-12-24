"""T661 (F656): the checker passes on the record and reports an altered one."""
import importlib.util
import unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location('t661_check', Path(__file__).resolve().parents[2] / 'runs/T661/check.py')
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)


class T661Tests(unittest.TestCase):
    def test_the_record_holds(self):
        self.assertEqual(check.problems(), [])

    def test_a_key_not_taken_is_reported(self):
        def read(path):
            doc = check.j(path)
            if path.name == 'run-r0001.json':
                doc['script_record']['keys'][5]['taken'] = False
            return doc
        self.assertIn('an entry missed or a key not taken', check.problems(read))


if __name__ == '__main__':
    unittest.main()
