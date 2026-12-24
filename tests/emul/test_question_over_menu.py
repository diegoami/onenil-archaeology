"""T702: a yes-or-no question drawn with the main menu behind it (the job offer at a week's end, F625) is answered before the week can end."""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "runtime", "emul"))

import match  # noqa: E402
from savestate import Screen  # noqa: E402
from test_timed_delay import READKEY, FakeGuest  # noqa: E402


def screen(question):
    """the main menu's title and its highlighted row; `question`: a yes-or-no question on row 25"""
    chars, attrs = bytearray(b" " * 2000), bytearray(2000)
    for row, col, text in ((1, 58, "GAME NAME: SAVE1"), (3, 58, "PLAY NEXT GAME"), (24, 3, "Do you want to join CLUB 001 ? (Y/N)" if question else "F7-Save")):
        chars[row * 80 + col:row * 80 + col + len(text)] = text.encode()
    attrs[3 * 80 + 58:3 * 80 + 72] = b"\x70" * 14
    return Screen(chars, attrs)


class Guest(FakeGuest):
    def screen(self):
        return self.stops[self.at][1]


def play(screens, started):
    week = object.__new__(match.Week)
    week.g, week.events, week.draws, week.screen_i, week.run_on = Guest([(READKEY, s) for s in screens]), [], 0, 0, 0
    week.started, week.finished, week.board = started, False, None
    try:
        week.play()
    except match.guest.GuestError:
        pass
    return week.g.pressed, week.finished


class QuestionOverMenuTests(unittest.TestCase):
    def test_a_question_at_the_week_s_end_is_answered_and_the_menu_after_it_ends_the_week(self):
        self.assertEqual(play([screen(True), screen(False)], started=True), ([(0, "n")], True))

    def test_the_question_alone_does_not_end_the_week(self):
        self.assertEqual(play([screen(True)], started=True), ([(0, "n")], False))

    def test_a_question_standing_when_a_call_starts_is_answered_before_play_next_game(self):
        self.assertEqual(play([screen(True), screen(False), screen(False)], started=False), ([(0, "n"), (1, "Return")], True))


if __name__ == "__main__":
    unittest.main()
