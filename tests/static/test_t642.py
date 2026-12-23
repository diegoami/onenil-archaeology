"""T642 (F637): the checker passes on the records and reports an altered one."""
import importlib.util
import unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location('t642_check', Path(__file__).resolve().parents[2] / 'runs/T642/check.py')
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)


class T642Tests(unittest.TestCase):
    def test_the_records_hold(self):
        self.assertEqual(check.problems(), [])

    def test_an_altered_stretch_is_reported(self):
        def read(path):
            doc = check.j(path)
            if path.name == 'stretch-empty-r0001.json':
                doc['image_sha256'] = '0' * 64
            return doc
        self.assertIn('with no script', ' '.join(check.problems(read)))


if __name__ == '__main__':
    unittest.main()
