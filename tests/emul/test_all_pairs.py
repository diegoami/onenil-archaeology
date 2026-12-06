"""T168: the all-pairs record's binding, continuity, verdicts and inputs; no originals needed."""
import copy
import importlib.util
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "runtime" / "emul"))
import configuration as cfg  # noqa: E402
import team_selection as ts  # noqa: E402

SPEC = importlib.util.spec_from_file_location("t168chain", ROOT / "runs/T168/chain.py")
chain = importlib.util.module_from_spec(SPEC)
# As in test_declared_targets: T159's loader binds its own league.py; keep the process's binding.
previous_league = sys.modules.pop("league", None)
try:
    SPEC.loader.exec_module(chain)
finally:
    sys.modules.pop("league", None)
    if previous_league is not None:
        sys.modules["league"] = previous_league


def week(number, digest, selections=()):
    return {"week": number, "image_sha256": digest, "rules": {"errors": []},
            "team_selections": list(selections)}


class WeeksTests(unittest.TestCase):
    def test_week_sequences_and_the_season_end(self):
        self.assertEqual(chain.expected_weeks(4, 5), [5])
        self.assertEqual(chain.expected_weeks(56, 0), [57, 0])
        self.assertEqual(chain.expected_weeks(9, 9), [])
        with self.assertRaises(ValueError):
            chain.expected_weeks(0, 58)                     # no week 58

    def test_source_week_from_the_t160_row(self):
        self.assertEqual(chain.source_week({"weeks": [{"week": 57}, {"week": 0}]}), 56)
        self.assertEqual(chain.source_week({"weeks": [], "stopped": {"week": 10}}), 9)


class RecordTests(unittest.TestCase):
    def setUp(self):
        self.old = {"from": "src", "from_sha256": "a" * 64, "to": "dst", "to_sha256": "f" * 64,
                    "weeks": [week(57, "1" * 64), week(0, "f" * 64)], "verdict": "identical"}
        self.row = {
            "schema": chain.SCHEMA, "rule": chain.RULE, "from": "src", "from_sha256": "a" * 64,
            "to": "dst", "to_sha256": "f" * 64, "t160_record_sha256": ts.sha(chain.encoded(self.old)),
            "source_week": 56, "target_week": 0, "setting": None,
            "weeks": [week(57, "1" * 64), week(0, "f" * 64)], "final_sha256": "f" * 64,
            "verdict": "identical", "stopped": None, "differing_blocks": [],
        }

    def setting(self):
        return {"setting": "Watch match", "want": 0, "before": 1, "after": 0, "draws": 0,
                "before_sha256": "a" * 64, "after_sha256": "b" * 64, "main_row_before": 17,
                "keys": [{"key": k, "row": r} for k, r in chain.t167.ROUTE]}

    def test_a_valid_row_across_the_season_end(self):
        chain.verify(self.old, self.row)

    def test_a_valid_setting_and_a_stopped_row(self):
        row = copy.deepcopy(self.row)
        row["setting"] = self.setting()
        row["weeks"][1]["image_sha256"] = "9" * 64      # after an input, the weeks may leave T160's
        row["final_sha256"], row["verdict"] = "9" * 64, "differs"
        row["differing_blocks"] = [{"block": "[DS:D7CE]", "bytes_differing": 3, "size": 10208}]
        chain.verify(self.old, row)
        stopped = copy.deepcopy(self.row)
        stopped["weeks"] = stopped["weeks"][:1]
        stopped["final_sha256"] = "1" * 64
        stopped["verdict"], stopped["stopped"] = "stopped", {"week": 0, "screen_line": "no eligible player"}
        chain.verify(self.old, stopped)

    def test_mutations_are_refused(self):
        def bad(change):
            row = copy.deepcopy(self.row)
            change(row)
            with self.assertRaises(SystemExit):
                chain.verify(self.old, row)
        bad(lambda r: r.__setitem__("rule", ts.POLICY))                       # not the declared rule
        bad(lambda r: r.__setitem__("from_sha256", "e" * 64))                 # not T160's source
        bad(lambda r: r.__setitem__("t160_record_sha256", "0" * 64))          # unbound from T160
        bad(lambda r: r.__setitem__("source_week", 55))                       # not T160's start
        bad(lambda r: r["weeks"].pop(0))                                      # a week missing
        bad(lambda r: r["weeks"][0].__setitem__("week", 58))                  # discontinuous
        bad(lambda r: r["weeks"][0].__setitem__("image_sha256", "3" * 64))    # leaves T160 with no input
        bad(lambda r: r["weeks"][1]["rules"].__setitem__("errors", ["x"]))    # a rule error
        bad(lambda r: r.__setitem__("verdict", "differs"))                    # contradicts digests
        bad(lambda r: r.__setitem__("final_sha256", "4" * 64))                # not the last week's
        bad(lambda r: r.__setitem__("stopped", {"week": 0, "screen_line": "x"}))  # stop on a full row
        bad(lambda r: r.__setitem__("setting", {**self.setting(), "draws": 2}))   # the setting drew
        bad(lambda r: r.__setitem__("setting", {**self.setting(), "keys": []}))   # not the menu's route
        bad(lambda r: r.__setitem__("setting", {**self.setting(), "after": 1}))   # not the declared value

    def test_a_selection_must_pass_t163s_validator(self):
        row = copy.deepcopy(self.row)
        row["weeks"][0]["team_selections"] = [{"differing_blocks": ["[DS:D7CE]"], "draws_delta": 0,
                                               "files_unchanged": True, "unsupported_delta": 0}]
        with self.assertRaises(SystemExit):
            chain.verify(self.old, row)


class AgreementTests(unittest.TestCase):
    def rows(self, final="d" * 64):
        identity = {"from": chain.t160.IDENTITY[0], "to": chain.t160.IDENTITY[1], "verdict": "identical",
                    "final_sha256": "i" * 64}
        stopped = {"from": "s", "to": "t", "verdict": "differs", "final_sha256": final}
        shipped = {"from": chain.t167.REPLAY[0], "to": chain.t167.REPLAY[1], "verdict": "identical",
                   "final_sha256": "w" * 64}
        return [identity, stopped, shipped]

    def test_earlier_finals_must_be_reached_again(self):
        t166 = [{"from": "s", "to": "t", "final_sha256": "d" * 64}]
        t167 = [{"from": chain.t167.REPLAY[0], "to": chain.t167.REPLAY[1], "final_sha256": "w" * 64}]
        self.assertEqual(len(chain.agreements(self.rows(), t166, t167)), 2)
        with self.assertRaises(SystemExit):
            chain.agreements(self.rows(final="e" * 64), t166, t167)          # not T166's final
        rows = self.rows()
        rows[0]["verdict"] = "differs"
        with self.assertRaises(SystemExit):
            chain.agreements(rows, t166, t167)                               # identity lost
        rows = self.rows()
        rows[2]["final_sha256"] = "x" * 64
        with self.assertRaises(SystemExit):
            chain.agreements(rows, t166, t167)                               # not T167's final


if __name__ == "__main__":
    unittest.main()
