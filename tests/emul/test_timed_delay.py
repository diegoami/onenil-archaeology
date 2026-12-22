"""T619 (F614): the harness's week presses nothing while the original's timed delay 24BC:19A6 runs."""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "runtime", "emul"))

import match  # noqa: E402
from savestate import Screen  # noqa: E402


def written(text):
    cells = bytearray(2000)
    cells[:len(text)] = text.encode("cp437")
    return Screen(cells, bytes(2000))


class FakeGuest:
    services = []

    def __init__(self, stops):
        """`stops`: (the caller the stop's poll returns to, the screen) for each stop, in order"""
        self.stops, self.pressed, self.at = list(stops), [], -1
        self.wait_caller = None

    def run(self, max_steps):
        self.at += 1
        if self.at >= len(self.stops):
            return False
        self.wait_caller = self.stops[self.at][0]
        return True

    def screen(self):
        return written(self.stops[self.at][1])

    def press(self, *keys):
        self.pressed.append((self.at, *keys))

    def where(self):
        return "-"


def play(stops, **kwargs):
    """`Week.play` on the stops: the keys pressed with the stop they answered, the events, and the error that ended it"""
    week = object.__new__(match.Week)
    week.g, week.events, week.draws, week.screen_i, week.run_on = FakeGuest(stops), [], 0, 0, 0
    week.started, week.finished, week.board = True, False, None
    try:
        week.play(**kwargs)
    except match.guest.GuestError as e:
        return week.g.pressed, week.events, str(e)
    return week.g.pressed, week.events, None


READKEY = match.guest.READKEY_LOOP
UNDER = "SUBSTITUTION OPPORTUNITY  press any key"


class TimedDelayTests(unittest.TestCase):
    def test_no_key_while_the_delay_runs_and_the_next_wait_gets_its_key(self):
        pressed, events, error = play([(match.DELAY_POLL, UNDER), (match.DELAY_POLL, UNDER), (READKEY, "press any key")])
        self.assertEqual(pressed, [(2, "space")])
        self.assertEqual([e["kind"] for e in events], ["delay", "delay", "screen"])
        self.assertIn("no key wait", error)

    def test_an_ordinary_wait_still_gets_its_space(self):
        pressed, events, _ = play([(READKEY, "press any key")])
        self.assertEqual(pressed, [(0, "space")])
        self.assertEqual([e["kind"] for e in events], ["screen"])

    def test_a_delay_that_never_ends_fails(self):
        _, _, error = play([(match.DELAY_POLL, "x")] * 5, max_delays=3)
        self.assertIn("timed delays still running after 3", error)

    def test_the_limit_is_per_call_of_play(self):
        week = object.__new__(match.Week)
        week.g, week.events, week.draws, week.screen_i, week.run_on = FakeGuest([(match.DELAY_POLL, "x")] * 3 + [(READKEY, "GAME NAME PLAY NEXT GAME")] + [(match.DELAY_POLL, "x")] * 3
                                                                           + [(READKEY, "GAME NAME PLAY NEXT GAME")]), [], 0, 0, 0
        week.board = None
        for _ in range(2):                      # two weeks of one Week, as runtime/emul/oracle.py plays them
            week.started, week.finished = True, False
            week.play(max_delays=3)
        self.assertEqual([e["kind"] for e in week.events].count("delay"), 6)

    def test_the_delay_is_the_listing_s_poll(self):
        self.assertEqual(match.DELAY_POLL, "24BC:19CE")


if __name__ == "__main__":
    unittest.main()
