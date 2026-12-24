"""T687 (F682): the checker's records hold and an altered one is reported."""
import importlib.util
import unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location('t687_check', Path(__file__).resolve().parents[2] / 'runs/T687/check.py')
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)


class T687Tests(unittest.TestCase):
    def test_the_configuration_box_is_drawn_as_recorded(self):
        self.assertEqual(check.record_problems(['configuration', 'configuration-other-bytes']), [])

    def test_an_altered_cell_is_reported(self):
        record = check.FORM.latest('configuration')
        record['states'][0]['cells'][0][3] ^= 1
        self.assertTrue(check.FORM.differences(record, check.draw('configuration')))


if __name__ == '__main__':
    unittest.main()
