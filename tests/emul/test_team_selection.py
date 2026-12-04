"""T163: the declared team policy, without original bytes or an emulator."""
import inspect
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "runtime" / "emul"))
import oracle  # noqa: E402
import team_selection as ts  # noqa: E402


def players(bad=(), fitness=50):
    out = {pid: {"reasons": []} for pid in range(1, 30)}
    for pid in bad:
        out[pid]["reasons"] = ["suspended"]
    out[1]["fitness"] = fitness
    return out


class PolicyTests(unittest.TestCase):
    def test_signed_fitness_and_every_cant_play_bit(self):
        self.assertEqual(ts.reasons(0, 0), ["fitness 0"])
        self.assertEqual(ts.reasons(255, 0), ["fitness -1"])
        self.assertEqual(ts.reasons(1, 0), [])
        for bit, name in ((8, "suspended"), (6, "sent off"), (2, "international duty"), (3, "substituted")):
            self.assertEqual(ts.reasons(50, 1 << (bit - 1)), [name])
        self.assertEqual(ts.reasons(50, 0xA6), [
            "suspended", "sent off", "international duty", "substituted"])

    def test_first_ineligible_starter_and_first_eligible_remaining_player(self):
        roster = list(range(1, 21))
        values = players(bad=(2, 12))
        self.assertEqual(ts.choose(roster, values), (1, 12))
        self.assertEqual(ts.plan(roster, values), [(1, 12, 2, 13)])

    def test_multiple_choices_are_recomputed_after_the_original_reorders(self):
        # Two bad starters and one bad bench player need three distinct replacements.
        roster = list(range(1, 21))
        values = players(bad=(1, 2, 11))
        choices = []
        for _ in range(3):
            outgoing, incoming = ts.choose(roster, values)
            choices.append((roster[outgoing], roster[incoming]))
            roster[outgoing], roster[incoming] = roster[incoming], roster[outgoing]
            # 7777 is allowed to reorder the XI: the next choice must use the new list.
            roster[:11] = sorted(roster[:11], key=lambda pid: values[pid]["reasons"] != [], reverse=True)
        self.assertEqual({pid for pid, _ in choices}, {1, 2, 11})
        self.assertEqual(len({pid for _, pid in choices}), 3)
        with self.assertRaisesRegex(ts.ChoiceError, "no occupied"):
            ts.choose(roster, values)

    def test_zero_ids_and_no_candidate_are_not_repaired_by_this_rule(self):
        with self.assertRaisesRegex(ts.ChoiceError, "no occupied"):
            ts.choose([0] + list(range(2, 21)), players())
        with self.assertRaisesRegex(ts.ChoiceError, "no eligible"):
            ts.choose(list(range(1, 21)), players(bad=(1, *range(11, 21))))

    def test_the_oracle_is_opt_out_by_default_and_the_ui_has_no_direct_write(self):
        self.assertIsNone(inspect.signature(oracle.Oracle).parameters["team_policy"].default)
        self.assertNotIn(".put(", (ROOT / "runtime/emul/team_selection.py").read_text())
        self.assertNotIn("set_reg(", (ROOT / "runtime/emul/team_selection.py").read_text())


if __name__ == "__main__":
    unittest.main()
