"""T638: the keys of the shoot-out's two screens: Return at the kick order (the loop), Escape on the squad screen inside a shoot-out only (the launcher, F392)."""
import importlib.util
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "runtime", "emul"))

from test_timed_delay import READKEY, play  # noqa: E402

spec = importlib.util.spec_from_file_location("t638_match", os.path.join(ROOT, "runs/T638/match.py"))
launcher = importlib.util.module_from_spec(spec)
spec.loader.exec_module(launcher)

SQUAD = "  the squad      MAKE SUBSTITUTION      Esc-exit"


class ShootoutKeyTests(unittest.TestCase):
    def setUp(self):
        launcher.SHOOTOUT.clear()

    def test_the_kick_order_gets_return_each_time(self):
        pressed, _, _ = play([(READKEY, "select the order for the PENALTY SHOOT OUT   Esc-undo")] * 11)
        self.assertEqual([k for _, k in pressed], ["Return"] * 11)

    def test_escape_on_the_squad_screen_inside_a_shoot_out_only(self):
        self.assertIsNone(launcher.screen_keys(None, SQUAD, []))
        launcher.SHOOTOUT.append({"at": "shootout-start"})
        self.assertEqual(launcher.screen_keys(None, SQUAD, []), ["Escape"])
        self.assertIsNone(launcher.screen_keys(None, "another screen", []))
        launcher.SHOOTOUT.append({"at": "shootout-end"})
        self.assertIsNone(launcher.screen_keys(None, SQUAD, []))


if __name__ == "__main__":
    unittest.main()
