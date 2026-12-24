"""T660 (F655): the checker passes on the record and reports an altered one."""
import importlib.util
import unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location('t660_check', Path(__file__).resolve().parents[2] / 'runs/T660/check.py')
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)


class T660Tests(unittest.TestCase):
    def test_the_record_holds(self):
        self.assertEqual(check.problems(), [])

    def test_an_altered_kick_is_reported(self):
        def read(path):
            doc = check.j(path)
            if path.name == 'run-r0001.json' and path.parent.name == 'T660':
                [e for e in doc['shootout'] if e['at'] == 'set-up'][4]['id'] = 1
            return doc
        self.assertIn('kick 5 in the table', check.problems(read))


if __name__ == '__main__':
    unittest.main()
