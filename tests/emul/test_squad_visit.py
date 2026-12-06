"""T169: the Players visit's routes, screen checks, image guard and record; no originals needed."""
import copy
import importlib.util
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "runtime" / "emul"))
sys.path.insert(0, str(ROOT / "tools" / "data"))
import configuration as cfg  # noqa: E402
import save  # noqa: E402
import squad_visit as sv  # noqa: E402
import team_selection as ts  # noqa: E402

SPEC = importlib.util.spec_from_file_location("t169visit", ROOT / "runs/T169/visit.py")
visit = importlib.util.module_from_spec(SPEC)
# As in test_declared_targets: T159's loader binds its own league.py; keep the process's binding.
previous_league = sys.modules.pop("league", None)
try:
    SPEC.loader.exec_module(visit)
finally:
    sys.modules.pop("league", None)
    if previous_league is not None:
        sys.modules["league"] = previous_league

CLUB = 130
RECORD = ts.R28 + (CLUB - 1) * 62
MAIN = ["PLAY NEXT GAME", "", "Players", "Next opponents", "Transfer market", "Use scout", "New staff",
        "League tables", "League results", "Cup results", "Weekly fixtures", "Fixture list",
        "Statistics", "Player/team history", "Seasonal history", "Other teams", "Game configuration",
        "Cashflow"]
# The season end's hole: slot 2 empty, the count still 15 (F168's week 0).
ROSTER = [2581, 2582, 0, 2584, 2597, 2586, 2588, 2593, 2596, 2591, 2587, 0, 2589, 2585, 0, 0, 2583,
          2598, 0, 0]


class Screen:
    def __init__(self, text):
        self._text = text

    def text(self):
        return self._text

    def digest(self):
        return ts.sha(self._text.encode())


class FakeGame:
    """The original's main menu and Players screen as T169's probe saw them."""

    def __init__(self, main_row=1, label="Players", extra=None, draws=0, write=False, stay=False):
        self.image = bytearray(save.SIZE)
        self.image[ts.R32 + 4] = 1                      # manager 1
        for slot, pid in enumerate(ROSTER):
            self.image[RECORD + 2 * slot:RECORD + 2 * slot + 2] = pid.to_bytes(2, "little")
        self.image[RECORD + sv.COUNT] = 15
        self.vars = {cfg.MAIN_ROW: main_row, 0xDCBA: CLUB}
        self.screen_name, self.pending, self.files, self.unsupported = "menu", [], {}, []
        self.label, self.extra, self.extra_draws, self.write, self.stay = label, extra, draws, write, stay
        self.draws, self.DS = 0, 0

    # the guest's reads, over the image
    def far(self, off):
        return {0xD7C2: ts.R28, 0xD7D2: ts.R32}[off]

    def mem(self, linear, n):
        return bytes(self.image[linear:linear + n])

    def word_at(self, linear):
        return int.from_bytes(self.image[linear:linear + 2], "little")

    def rd(self, off, n=2):
        return self.vars[off]

    def press(self, *keys):
        self.pending += keys

    def run(self, max_steps=0):
        key = self.pending.pop(0)
        if self.screen_name == "menu":
            if key in ("Down", "Up"):
                self.vars[cfg.MAIN_ROW] = cfg.after(cfg.MAIN_ROWS, self.vars[cfg.MAIN_ROW], key)
            elif (key == "Return" and self.vars[cfg.MAIN_ROW] == sv.PLAYERS) or key == "space":
                self.screen_name = "squad"
                ids = [self.word_at(RECORD + 2 * s) for s in range(20)]
                first = [pid for pid in ids[:11] if pid] + [0] * 11     # 1B55:7777's reorder
                for slot, pid in enumerate(first[:11] + ids[11:]):
                    self.image[RECORD + 2 * slot:RECORD + 2 * slot + 2] = pid.to_bytes(2, "little")
                self.vars[cfg.MAIN_ROW] = sv.PLAYERS
        elif key == "Escape" and not self.stay:
            self.screen_name = "menu"
            ids = [self.word_at(RECORD + 2 * s) for s in range(20)]
            self.image[RECORD + sv.COUNT] = sum(1 for pid in ids if pid)   # 0AB9:D14C-D177
            if self.extra is not None:
                self.image[self.extra] ^= 1
            self.draws += self.extra_draws
            if self.write:
                self.files["SAVE1.1-0"] = b"x"
        return True

    def screen(self):
        if self.screen_name == "squad":
            return Screen("FIRST TEAM\nSUBS\nEsc-exit")
        lines = ["", "", "", ""] + MAIN
        lines[3 + sv.PLAYERS] = self.label
        return Screen("\n".join(lines) + "\nSPACEBAR-Squad")


class FakeOracle:
    def __init__(self, game):
        self.g = game
        self.w = self
        self.draws_before = 0

    @property
    def draws(self):
        return self.g.draws

    def image(self):
        return bytes(self.g.image)


class VisitTests(unittest.TestCase):
    def test_both_routes_compact_and_recount(self):
        for route, keys in (("menu", ["Down", "Return", "Escape"]), ("space", ["space", "Escape"])):
            oracle = FakeOracle(FakeGame())
            receipt = sv.visit(oracle, route)
            self.assertEqual([k["key"] for k in receipt["keys"]], keys)
            self.assertEqual((receipt["count_before"], receipt["count_after"]), (15, 14))
            self.assertEqual(receipt["roster_after"][:11], [2581, 2582, 2584, 2597, 2586, 2588, 2593,
                                                            2596, 2591, 2587, 0])
            self.assertEqual(receipt["differing_blocks"], [ts.BLOCK])
            self.assertEqual(receipt["draws"], 0)
            self.assertTrue(visit.route_keys(route, receipt["keys"]))

    def test_the_menu_route_is_read_from_the_row(self):
        receipt = sv.visit(FakeOracle(FakeGame(main_row=17)), "menu")
        self.assertEqual([k["key"] for k in receipt["keys"]], ["Down"] * 3 + ["Return", "Escape"])
        self.assertEqual(cfg.route(cfg.MAIN_ROWS, 5, sv.PLAYERS), ["Up", "Up"])

    def test_refusals(self):
        cases = [(dict(label="Next opponents"), "not Players"),
                 (dict(extra=ts.R32 + 9), "unrelated save blocks"),
                 (dict(extra=RECORD + 0x34), "outside roster"),
                 (dict(draws=3), "drew"),
                 (dict(write=True), "wrote a file"),
                 (dict(stay=True), "Escape did not return")]
        for kwargs, message in cases:
            with self.assertRaisesRegex(sv.VisitError, message):
                sv.visit(FakeOracle(FakeGame(**kwargs)), "menu")
        with self.assertRaisesRegex(sv.VisitError, "unknown route"):
            sv.visit(FakeOracle(FakeGame()), "tab")


class RecordTests(unittest.TestCase):
    def setUp(self):
        self.old = visit.t168_row()
        self.rows = visit.recorded()

    def test_the_committed_rows_verify(self):
        self.assertEqual(sorted(r["route"] for r in self.rows), sorted(sv.ROUTES))
        for row in self.rows:
            visit.verify(self.old, row)
            self.assertEqual(row["verdict"], "identical")

    def test_mutations_are_refused(self):
        def bad(change):
            row = copy.deepcopy(self.rows[0])
            change(row)
            with self.assertRaises(SystemExit):
                visit.verify(self.old, row)
        bad(lambda r: r.__setitem__("from_sha256", "e" * 64))                       # not T168's source
        bad(lambda r: r.__setitem__("t168_record_sha256", "0" * 64))                # unbound from T168
        bad(lambda r: r["weeks"][0].__setitem__("image_sha256", "3" * 64))          # not T168's weeks
        bad(lambda r: r["weeks"][1]["rules"].__setitem__("errors", ["x"]))          # a rule error
        bad(lambda r: r["visit"].__setitem__("draws", 1))                           # the visit drew
        bad(lambda r: r["visit"].__setitem__("before_sha256", "5" * 64))            # not after week 0
        bad(lambda r: r["visit"]["keys"].insert(0, {"key": "Up", "row": 18}))       # not one direction
        bad(lambda r: r["visit"].__setitem__("count_after", 15))                    # count not recounted
        bad(lambda r: r["visit"]["roster_after"].__setitem__(0, 9999))              # a player changed
        bad(lambda r: r["visit"].__setitem__("differing_blocks", ["[DS:D7BE]"]))    # more than the squad
        bad(lambda r: r.__setitem__("final_sha256", "4" * 64))                      # not the visit's image
        bad(lambda r: r.__setitem__("verdict", "differs"))                          # contradicts digests


if __name__ == "__main__":
    unittest.main()
