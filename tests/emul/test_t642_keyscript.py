"""T642 (F637): the key script's points, its record and the failure on a point never reached, on a fake guest."""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "runs/T642"))

import keyscript  # noqa: E402


class Guest:
    DS = 0

    def __init__(self):
        self.memory = bytearray(0x20000)
        self.caller = "0AB9:6AFE"

    def word_at(self, at):
        return self.memory[at] | self.memory[at + 1] << 8

    def rd(self, off, n=2):
        return int.from_bytes(self.memory[off:off + n], "little")

    def far(self, off):
        return 0x15000                       # the view byte lives here

    def mem(self, at, n):
        return bytes(self.memory[at:at + n])

    def put(self, at, raw):
        self.memory[at:at + len(raw)] = raw

    def stack_word(self, off):
        return 0

    def image_address(self, cs, ip):
        return self.caller

    def queued(self):
        return (self.word_at(keyscript.QUEUE_COUNT), self.word_at(keyscript.QUEUE))

    def take(self):
        self.put(keyscript.QUEUE_COUNT, bytes(2))


def script(*entries):
    ks = keyscript.KeyScript(list(entries))
    ks.draws = lambda: 7
    return ks, Guest()


class KeyScriptTests(unittest.TestCase):
    def test_a_poll_point_gives_its_key_once_and_records_whether_it_was_taken(self):
        ks, g = script({"at": {"poll": 3}, "key": "Esc"})
        ks.on_tick(g)
        for n in range(1, 6):
            ks.on_poll(g)
            if n == 3:
                self.assertEqual(g.queued(), (1, 1))
                g.take()
            ks.on_step_return(g)
        record = ks.record()
        self.assertEqual([(k["poll"], k["tick"], k["player"], k["taken"], k["draws_before"]) for k in record["keys"]], [(3, 1, 3, True, 7)])
        ks.finish()

    def test_a_key_left_in_the_queue_is_recorded_as_not_taken(self):
        ks, g = script({"at": {"poll": 1}, "key": "Down"})
        ks.on_poll(g)
        ks.on_step_return(g)
        self.assertEqual(ks.record()["keys"][0]["taken"], False)

    def test_goal_and_minute_points(self):
        ks, g = script({"at": {"after_goal": 1}, "key": "Left"}, {"at": {"minute": 10}, "key": "Right"})
        g.put(0xD0AE, (90).to_bytes(2, "little"))
        ks.on_poll(g)
        self.assertEqual(g.queued()[0], 0)
        ks.on_goal(g)
        ks.on_poll(g)
        self.assertEqual(g.queued(), (1, 7))
        g.take()
        ks.on_step_return(g)
        g.put(0xD0AE, (80).to_bytes(2, "little"))
        ks.on_poll(g)
        self.assertEqual(g.queued(), (1, 8))

    def test_screen_and_notice_points_count_their_waits(self):
        ks, g = script({"at": {"screen": "team", "n": 2}, "key": "Return"}, {"at": {"notice": 1}, "key": "space"})
        ks.enter("team", 1)
        ks.on_wait(g)                                   # before the first poll (the pre-match team screen): not counted
        self.assertEqual(ks.record()["screen_waits"]["team"], 0)
        ks.enter("team", -1)
        ks.on_poll(g)
        ks.on_wait(g)                                   # not on the team screen: not counted
        ks.enter("team", 1)
        ks.on_wait(g)
        self.assertEqual(g.queued()[0], 0)
        ks.on_wait(g)
        self.assertEqual(g.queued(), (1, 2))
        g.take()
        ks.enter("team", -1)
        ks.on_notice(g)
        self.assertEqual(g.queued(), (1, 0x20))
        g.take()
        ks.on_step_return(g)
        ks.finish()
        self.assertEqual([k["where"] for k in ks.record()["keys"]], ["team", "notice"])

    def test_a_point_never_reached_fails_with_its_name(self):
        ks, g = script({"at": {"poll": 1}, "key": "Esc"}, {"at": {"screen": "order", "n": 1}, "key": "Return"})
        ks.on_poll(g)
        with self.assertRaisesRegex(keyscript.Unreached, r"entry 1 .*order.*1 polls"):
            ks.finish()

    def test_an_empty_script_writes_nothing(self):
        ks, g = script()
        before = bytes(g.memory)
        ks.on_tick(g)
        ks.on_poll(g)
        ks.on_step_return(g)
        ks.enter("team", 1)
        ks.on_wait(g)
        ks.on_notice(g)
        self.assertEqual(bytes(g.memory), before)

    def test_a_bad_entry_is_refused(self):
        for bad in ({"at": {"poll": 1}, "key": "q"}, {"at": {"time": 3}, "key": "Esc"}, {"at": {"screen": "menu", "n": 1}, "key": "Esc"}):
            with self.assertRaises(ValueError):
                keyscript.KeyScript([bad])


if __name__ == "__main__":
    unittest.main()
