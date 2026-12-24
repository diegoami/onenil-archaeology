"""T688 (F683): the checker's records hold and an altered one is reported."""
import importlib.util
import unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location('t688_check', Path(__file__).resolve().parents[2] / 'runs/T688/check.py')
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)


class T688Tests(unittest.TestCase):
    def test_the_new_game_squad_is_drawn_as_recorded(self):
        self.assertEqual(check.record_problems(['new-game']), [])

    def test_an_altered_cell_is_reported(self):
        record = check.FORM.latest('own-club')
        record['states'][1]['cells'][0][3] ^= 1
        self.assertTrue(check.FORM.differences(record, check.draw('own-club')))


if __name__ == '__main__':
    unittest.main()
