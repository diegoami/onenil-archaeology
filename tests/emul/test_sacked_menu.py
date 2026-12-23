"""T619 (F614): PLAY NEXT GAME is found when the dismissed manager's box shares its row's highlight attribute."""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "runtime", "emul"))

import match  # noqa: E402
from savestate import Screen  # noqa: E402
from test_timed_delay import READKEY, FakeGuest  # noqa: E402


def menu(highlighted):
    """the main menu's two rows with the notice's 0x70 text on their left; `highlighted` is the menu item's row"""
    chars, attrs = bytearray(b" " * 2000), bytearray(2000)
    for row, box, item in ((2, "| YOU'VE BEEN |", "GAME NAME: SAVE1"), (4, "|    SACKED    |", "PLAY NEXT GAME"), (6, "| AND CURRENTLY |", "Players")):
        for col, text in ((27, box), (58, item)):
            chars[row * 80 + col:row * 80 + col + len(text)] = text.encode()
        attrs[row * 80 + 27:row * 80 + 27 + len(box)] = b"\x70" * len(box)
        if row == highlighted:
            attrs[row * 80 + 58:row * 80 + 72] = b"\x70" * 14
    return Screen(chars, attrs)


class Guest(FakeGuest):
    def screen(self):
        return self.stops[self.at][1]


def press(row):
    week = object.__new__(match.Week)
    week.g, week.events, week.draws, week.screen_i, week.run_on = Guest([(READKEY, menu(row))]), [], 0, 0, 0
    week.started, week.finished, week.board = False, False, None
    try:
        week.play()
    except match.guest.GuestError:
        pass
    return week.g.pressed


class SackedMenuTests(unittest.TestCase):
    def test_return_when_play_next_game_is_highlighted(self):
        self.assertEqual(press(4), [(0, "Return")])

    def test_down_when_another_row_is_highlighted(self):
        self.assertEqual(press(6), [(0, "Down")])


if __name__ == "__main__":
    unittest.main()
