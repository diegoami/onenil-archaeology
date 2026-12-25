"""T694 (F689): the checker passes on the records and reports an altered one."""
import importlib.util
import unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location('t694_check', Path(__file__).resolve().parents[2] / 'runs/T694/check.py')
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)


class T694Tests(unittest.TestCase):
    def test_the_records_hold(self):
        self.assertEqual(check.problems(), [])

    def test_a_passed_screen_is_reported(self):
        def read(path):
            doc = check.j(path)
            if path.name == 'keeper-none-escape-r0001.json':
                doc['image_sha256'] = '0'
            return doc
        self.assertIn('none, escape: passed the screen', check.problems(read))


if __name__ == '__main__':
    unittest.main()
