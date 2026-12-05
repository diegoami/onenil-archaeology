"""T163: the declared team policy, without original bytes or an emulator."""
import inspect
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "runtime" / "emul"))
sys.path.insert(0, str(ROOT / "tools" / "data"))
import oracle  # noqa: E402
import save  # noqa: E402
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

    def test_v2_fills_the_first_empty_slot_but_v1_still_refuses_it(self):
        roster = list(range(1, 21))
        roster[10] = 0
        with self.assertRaisesRegex(ts.ChoiceError, "no occupied"):
            ts.choose(roster, players())
        self.assertEqual(ts.choose(roster, players(), fill_empty=True), (10, 11))
        self.assertEqual(ts.plan(roster, players(), fill_empty=True), [(10, 11, 0, 12)])

    def test_v2_applies_ineligible_exchanges_before_empty_slots_and_requires_a_candidate(self):
        roster = list(range(1, 21))
        roster[10] = 0
        values = players(bad=(2, 12))
        self.assertEqual(ts.choose(roster, values, fill_empty=True), (1, 12))
        with self.assertRaisesRegex(ts.ChoiceError, "no eligible"):
            ts.choose(roster, players(bad=range(12, 21)), fill_empty=True)

    def test_the_oracle_is_opt_out_by_default_and_the_ui_has_no_direct_write(self):
        self.assertIsNone(inspect.signature(oracle.Oracle).parameters["team_policy"].default)
        self.assertNotIn(".put(", (ROOT / "runtime/emul/team_selection.py").read_text())
        self.assertNotIn("set_reg(", (ROOT / "runtime/emul/team_selection.py").read_text())

    def images(self):
        before = bytearray(save.SIZE)
        roster = list(range(1, 21))
        at = ts.R28
        for slot, pid in enumerate(roster):
            before[at + 2 * slot:at + 2 * slot + 2] = pid.to_bytes(2, "little")
        after = bytearray(before)
        after[at:at + 2], after[at + 2:at + 4] = after[at + 2:at + 4], after[at:at + 2]
        return before, after, roster, [2, 1, *range(3, 21)]

    def test_only_the_original_reorders_empty_player_sentinel_is_allowed(self):
        before, after, roster_before, roster_after = self.images()
        after[3 + 6] = 14
        ts.verify_images(before, after, 1, roster_before, roster_after)

    def test_real_player_writes_and_wrong_sentinel_transitions_are_refused(self):
        for player, byte, value in ((1, 6, 14), (0, 6, 13), (0, 7, 14), (3920, 0, 1)):
            before, after, roster_before, roster_after = self.images()
            after[3 + 8 * player + byte] = value
            with self.assertRaisesRegex(ts.ChoiceError, "sentinel|unrelated"):
                ts.verify_images(before, after, 1, roster_before, roster_after)


if __name__ == "__main__":
    unittest.main()
