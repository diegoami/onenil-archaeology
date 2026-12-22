"""T611 (F606): the harness's week presses Escape at the under-18 wage screen 06E8:3B6B, whose stored box is DS:2FA4."""
import importlib.util
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "runtime", "emul"))

import match  # noqa: E402
from savestate import Screen  # noqa: E402

spec = importlib.util.spec_from_file_location("t611_t216", os.path.join(ROOT, "runs", "T216", "check.py"))
T216 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(T216)          # F213's decoder of the stored screens (24BC:0000) and the data segment's image


def screen(buf):
    return Screen(buf[0:4000:2], buf[1:4000:2])


def stored(address):
    """The stored block at DS:address drawn on an empty page."""
    buf = bytearray(T216.CELLS)
    T216.decode_block(address, buf)
    return screen(buf)


def written(*rows):
    buf = bytearray(4000)
    for r, text in enumerate(rows):
        for c, ch in enumerate(text.encode("cp437")):
            buf[160 * r + 2 * c] = ch
    return screen(buf)


class FakeGuest:
    wait_caller, services = None, []

    def __init__(self, shown):
        self.shown, self.pressed = shown, []

    def run(self, max_steps):
        return True

    def screen(self):
        return self.shown

    def press(self, *keys):
        self.pressed += keys


def keys_pressed(shown):
    """The keys `Week.play` presses at one key wait on the screen; None when it stops as on an unknown screen."""
    week = object.__new__(match.Week)
    week.g, week.events, week.draws, week.screen_i, week.run_on = FakeGuest(shown), [], 0, 0, 0
    week.started, week.finished, week.board = True, False, None
    try:
        week.play(max_screens=1)
    except match.guest.GuestError as e:
        if "unknown screen" in str(e):
            return None
    return week.g.pressed


class TrialScreenTests(unittest.TestCase):
    def test_the_wage_box_is_answered_with_escape(self):
        box = stored(0x2FA4)
        self.assertIn("TRIAL PERIOD IS NOW", box.text())
        self.assertNotIn("TRIAL PERIOD IS NOW OVER", box.text())        # the box breaks the line after NOW
        self.assertIn("OVER.YOU MUST DECIDE", box.text())
        self.assertEqual(keys_pressed(box), ["Escape"])

    def test_the_other_rules_are_unchanged(self):
        self.assertEqual(keys_pressed(written("PLAYER CONTRACT")), ["Return"])
        self.assertEqual(keys_pressed(written("SAVE THE GAME? (Y/N)")), ["n"])
        self.assertIsNone(keys_pressed(written("SELECT TRIAL PERIOD")))       # T51's screen: the choice of the trial's length


if __name__ == "__main__":
    unittest.main()
