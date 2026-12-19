"""T323: the new-game oracle record's checker: its screen readers, its row validator and its record; no originals."""
import copy
import importlib.util
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "runtime" / "emul"))
SPEC = importlib.util.spec_from_file_location("t323run", ROOT / "runs/T323/run.py")
run = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(run)


class FakeScreen:
    def __init__(self, lines):
        self._lines = lines + [""] * (25 - len(lines))

    def lines(self):
        return self._lines

    def text(self):
        return "\n".join(self._lines)


def row_for(declared):
    d = {k: declared[k] for k in run.SET_KEYS}
    notes = ["load question: no, a new game", "game name: the default", "season list to " + d["season"],
             "season: " + d["season"], "players: ONE", "club browser to " + d["club"], "club: " + d["club"],
             "manager name: the default", "nationality list to " + d["nationality"], "nationality: " + d["nationality"]]
    keys = ["n", "Return", "Down", "Return", "Return", "Down", "Return", "Return", "Down", "Return"]
    stages = [{"key": k, "note": n, "screen_sha256": "0" * 64, "draws": 61495 if i > 3 else 0}
              for i, (k, n) in enumerate(zip(keys, notes))]
    w0 = {"image_sha256": "1" * 64, "size": run.IMAGE_SIZE, "week": 0, "watch_match": 1, "draws": 61495,
          "league_files": [d["league"]], "menu": {"team": d["club"], "manager": "X", "money": "1", "league_position": 3,
                                                  "season": "1994/95", "game_name": "SAVE1"},
          "menu_screen_sha256": "2" * 64, "unsupported": 0, "seconds": 1}
    setting = {"setting": "Watch match", "want": 0, "before": 1, "after": 0, "draws": 0,
               "before_sha256": "1" * 64, "after_sha256": "3" * 64}
    weeks = [{"week": n, "draws": 100 + n, "key_waits": 5, "actions": [], "result": None, "unsupported": 0,
              "image_sha256": f"{n:064x}", "seconds": 1, "team_selections": []} for n in range(1, run.WEEKS + 1)]
    return {"schema": run.SCHEMA, "code_commit": "a" * 40, "declared": d, "start_state_sha256": run.STATE,
            "start_state_drive": run.STATE_DRIVE, "stages": stages, "week0": w0, "setting": setting, "weeks": weeks,
            "final_sha256": weeks[-1]["image_sha256"]}


def fails(row, text=None):
    with unittest.TestCase().assertRaises(SystemExit) as cm:
        run.verify(row, run.SETS[0])
    if text:
        assert text in str(cm.exception), str(cm.exception)


class Readers(unittest.TestCase):
    def test_club_and_division(self):
        sc = FakeScreen(["                    ┌─Arsenal--------─────────────────┐", "", "│ DIVISION ONE    │ x"])
        self.assertEqual(run.club_of(sc), "Arsenal")
        self.assertEqual(run.division_of(sc), "DIVISION ONE")
        self.assertEqual(run.club_of(FakeScreen(["nothing"])), "")
        self.assertEqual(run.division_of(FakeScreen(["", "", "│ PREMIER LEAGUE  │"])), "PREMIER LEAGUE")
        self.assertEqual(run.division_of(FakeScreen([])), "")

    def test_menu_summary(self):
        text = "\n".join(["┌─────────────────┐ ┌─Arsenal-", "│ TEAM            │", "├ Arsenal-------- ┤",
                          "│ MANAGER         │", "├ Rioch           ┤", "│ MONEY           │", "├ 410,400         ┤", "│ MANAGER         │", "├ Galis           ┤",
                          "│ LEAGUE POS.  12 │", "│ SEASON  1994/95 │", "│ GAME NAME: SAVE1    │"])
        self.assertEqual(run.menu_summary(text), {"team": "Arsenal", "manager": "Rioch", "money": "410,400",
                                                  "league_position": 12, "season": "1994/95", "game_name": "SAVE1"})

    def test_norm(self):
        self.assertEqual(run.norm("ENGLAND  1994/95 "), "ENGLAND 1994/95")


class Verify(unittest.TestCase):
    def test_accepts(self):
        run.verify(row_for(run.SETS[0]), run.SETS[0])

    def test_each_set_plans_one_row(self):
        for s in run.SETS:
            run.verify(row_for(s), s)

    def test_refuses_mutations(self):
        base = row_for(run.SETS[0])

        def mutate(fn):
            r = copy.deepcopy(base)
            fn(r)
            return r
        cases = {
            "schema": lambda r: r.update(schema="x"),
            "league": lambda r: r["declared"].update(league="ENGL-94.DAT"),
            "players": lambda r: r["declared"].update(players="TWO"),
            "declared order": lambda r: r.update(declared=dict(reversed(list(r["declared"].items())))),
            "other club": lambda r: r["declared"].update(club="Everton"),
            "state": lambda r: r.update(start_state_sha256="0" * 64),
            "first key": lambda r: r["stages"][0].update(key="y", note="x"),
            "answer pressed": lambda r: r["stages"][6].update(note="club: Everton"),
            "draws decrease": lambda r: r["stages"][5].update(draws=1),
            "week0 size": lambda r: r["week0"].update(size=1),
            "week0 week": lambda r: r["week0"].update(week=1),
            "week0 league": lambda r: r["week0"].update(league_files=["ENGL-94.DAT"]),
            "week0 draws": lambda r: r["week0"].update(draws=5),
            "week0 unsupported": lambda r: r["week0"].update(unsupported=1),
            "menu team": lambda r: r["week0"]["menu"].update(team="Everton"),
            "menu season": lambda r: r["week0"]["menu"].update(season="1993/94"),
            "setting want": lambda r: r["setting"].update(want=1),
            "setting draws": lambda r: r["setting"].update(draws=3),
            "setting source": lambda r: r["setting"].update(before_sha256="9" * 64),
            "weeks": lambda r: r["weeks"].pop(),
            "week digest": lambda r: r["weeks"][1].update(image_sha256="x"),
            "final": lambda r: r.update(final_sha256="f" * 64),
        }
        for name, fn in cases.items():
            with self.subTest(name):
                fails(mutate(fn))

    def test_setting_already_off_needs_no_change(self):
        r = row_for(run.SETS[0])
        r["setting"].update(before=0, after_sha256=r["setting"]["before_sha256"])
        run.verify(r, run.SETS[0])


class Record(unittest.TestCase):
    def test_recorded_rows(self):
        rows = run.recorded()
        ids = [r["declared"]["id"] for r in rows]
        self.assertTrue(ids and len(set(ids)) == len(ids))
        plan = {s["id"]: s for s in run.SETS}
        for r in rows:
            run.verify(r, plan[r["declared"]["id"]])

    def test_check_without_originals_skips_replay(self):
        run.check(replay=False)


if __name__ == "__main__":
    unittest.main()
