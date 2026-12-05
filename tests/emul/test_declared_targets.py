"""T166: public declared-target row invariants; no original artifacts required."""
import copy
import importlib.util
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "runtime" / "emul"))
import team_selection as ts  # noqa: E402
import match  # noqa: E402
import savestate  # noqa: E402

SPEC = importlib.util.spec_from_file_location("declared_targets", ROOT / "runs/T166/target.py")
target = importlib.util.module_from_spec(SPEC)
# Other tests may already have imported tools/data/league.py under this name.
# T159's loader needs its sibling league.py; retain that object in the target's
# dependency chain without changing the rest of the pytest process's binding.
previous_league = sys.modules.pop("league", None)
try:
    SPEC.loader.exec_module(target)
finally:
    sys.modules.pop("league", None)
    if previous_league is not None:
        sys.modules["league"] = previous_league


class TargetRecordTests(unittest.TestCase):
    def setUp(self):
        self.old = {
            "from": "source", "from_sha256": "source-digest",
            "to": "target", "to_sha256": "same-final",
            "stopped": {"week": 55, "screen_line": "ineligible"},
        }
        self.prefix = {"from": "source", "to": "target", "final_sha256": "same-final"}
        self.row = {
            "schema": target.SCHEMA, "rule": ts.POLICY,
            "from": "source", "from_sha256": "source-digest",
            "to": "target", "to_sha256": "same-final", "stopped": self.old["stopped"],
            "t163_record_sha256": ts.sha(target.encoded(self.prefix)),
            "start_week": 55, "target_week": 55, "start_sha256": "same-final",
            "weeks": [], "final_sha256": "same-final",
            "verdict": "identical", "differing_blocks": [],
        }

    def verify(self, row=None, target_week=None):
        row = self.row if row is None else row
        old = {**self.old, "to_sha256": row["to_sha256"]}
        target.verify(old, self.prefix, row, target_week)

    def test_zero_week_identical_target_and_prefix_binding(self):
        self.verify(target_week=55)

    def test_zero_week_difference_is_not_an_identity(self):
        row = copy.deepcopy(self.row)
        row["to_sha256"] = "human-target"
        row["verdict"] = "differs"
        row["differing_blocks"] = [{"block": "[DS:D7C2]", "bytes_differing": 2, "size": 10912}]
        self.verify(row, target_week=55)

    def test_a_completed_suffix_binds_its_last_image_and_rules(self):
        row = copy.deepcopy(self.row)
        row["target_week"] = 56
        row["weeks"] = [{"week": 56, "image_sha256": "week-56", "rules": {"errors": []},
                         "team_selections": []}]
        row["final_sha256"] = row["to_sha256"] = "week-56"
        self.verify(row, target_week=56)
        row["weeks"][0]["rules"]["errors"] = ["mutated rule"]
        with self.assertRaisesRegex(SystemExit, "rule errors"):
            self.verify(row, target_week=56)

    def test_mutations_of_the_prefix_verdict_weeks_and_final_are_refused(self):
        mutations = []
        row = copy.deepcopy(self.row)
        row["t163_record_sha256"] = "wrong-prefix"
        mutations.append((row, "prefix binding"))
        row = copy.deepcopy(self.row)
        row["verdict"] = "differs"
        mutations.append((row, "verdict/digests"))
        row = copy.deepcopy(self.row)
        row["final_sha256"] = "wrong-final"
        mutations.append((row, "final image"))
        row = copy.deepcopy(self.row)
        row["target_week"] = 54
        mutations.append((row, "precedes"))
        row = copy.deepcopy(self.row)
        row["weeks"] = [{"week": 56, "image_sha256": "unexpected", "rules": {"errors": []},
                         "team_selections": []}]
        mutations.append((row, "suffix weeks"))
        for row, message in mutations:
            with self.subTest(message=message), self.assertRaisesRegex(SystemExit, message):
                self.verify(row)

    def test_an_ordinary_screen_compacts_only_the_diagnostic_service_log(self):
        chars = bytearray(b" " * 2000)
        attrs = bytearray(2000)
        line = b"GAME NAME                         PLAY NEXT GAME"
        chars[:len(line)] = line
        screen = savestate.Screen(chars, attrs)

        class FakeGuest:
            wait_caller = match.guest.READKEY_LOOP
            services = [(0x21, 0x2500, "one"), (0x21, 0x2501, "duplicate-function"),
                        (0x21, 0x2500, "duplicate"), (0x33, 1, "mouse-one"), (0x33, 2, "mouse-two")]

            def run(self, max_steps):
                return True

            def screen(self):
                return screen

        week = match.Week.__new__(match.Week)
        week.g = FakeGuest()
        week.events, week.draws = [], 0
        week.started, week.finished = True, False
        week.board = None
        week.screen_i = week.run_on = 0
        self.assertIs(week.play(), screen)
        self.assertTrue(week.finished)
        self.assertEqual(week.g.services, [(0x21, 0x2500, "one"), (0x33, 1, "mouse-one"),
                                           (0x33, 2, "mouse-two")])
        self.assertEqual(week.events[0]["action"], "main menu after the week: stop")


if __name__ == "__main__":
    unittest.main()
