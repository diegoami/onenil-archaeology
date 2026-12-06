"""T167: the Watch match input's route, label and image guards, and its record; no originals needed."""
import copy
import importlib.util
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "runtime" / "emul"))
import configuration as cfg  # noqa: E402

SPEC = importlib.util.spec_from_file_location("t167watch", ROOT / "runs/T167/watch.py")
watch = importlib.util.module_from_spec(SPEC)
# As in test_declared_targets: T159's loader binds its own league.py; keep the process's binding.
previous_league = sys.modules.pop("league", None)
try:
    SPEC.loader.exec_module(watch)
finally:
    sys.modules.pop("league", None)
    if previous_league is not None:
        sys.modules["league"] = previous_league

SIZE = cfg.WATCH + 100
MAIN = ["PLAY NEXT GAME", "", "Players", "Next opponents", "Transfer market", "Use scout", "New staff",
        "League tables", "League results", "Cup results", "Weekly fixtures", "Fixture list",
        "Statistics", "Player/team history", "Seasonal history", "Other teams", "Game configuration",
        "Cashflow"]
BOX = ["Watch match", "Sacking", "Auto save game", "Friendlies", "Auto player select", "Continue"]


class Screen:
    def __init__(self, text):
        self._text = text

    def text(self):
        return self._text

    def digest(self):
        return cfg.sha(self._text.encode())


class FakeMenu:
    """The original's two menus as T167's probe saw them: rows, wrap, the skipped separator."""

    def __init__(self, image, main_row=17, wrong_key=None, extra_byte=None):
        self.image, self.files, self.unsupported = image, {}, []
        self.main_row, self.config_row, self.in_box = main_row, 6, False
        self.pending, self.wrong_key, self.extra_byte = [], wrong_key, extra_byte
        self.DS = 0

    def press(self, *keys):
        self.pending += keys

    def run(self, max_steps=0):
        key = self.pending.pop(0)
        if key == self.wrong_key:
            return True                                    # the key is swallowed: the row stays
        if self.in_box:
            if key in ("Down", "Up"):
                self.config_row = cfg.after(cfg.CONFIG_ROWS, self.config_row, key)
            elif self.config_row == cfg.CONTINUE:
                self.in_box = False
            elif self.config_row == cfg.WATCH_MATCH:
                self.image[cfg.WATCH] ^= 1
                if self.extra_byte is not None:
                    self.image[self.extra_byte] ^= 1
        elif key in ("Down", "Up"):
            self.main_row = cfg.after(cfg.MAIN_ROWS, self.main_row, key)
        elif self.main_row == cfg.GAME_CONFIGURATION:
            self.in_box, self.config_row = True, 6
        return True

    def rd(self, off, n=1):
        return self.config_row if off == cfg.CONFIG_ROW else self.main_row

    def screen(self):
        lines = [""] * 25
        for row, label in enumerate(MAIN, 1):
            lines[3 + row] = f"{' ' * 55}║ {label:<19}║"
        if self.in_box:
            marks = {"Watch match": self.image[cfg.WATCH]}
            for row, label in enumerate(BOX, 1):
                mark = "√" if marks.get(label, 1) else "x"
                lines[5 + 2 * row] = f"{' ' * 55}║ {label:<19}║{mark}│"
        return Screen("\n".join(lines))


class Week:
    draws = 0


class FakeOracle:
    def __init__(self, guest):
        self.g, self.w, self.draws_before = guest, Week(), 0

    def image(self):
        return bytes(self.g.image)


def source():
    image = bytearray(SIZE)
    image[cfg.WATCH] = 1
    return image


class RouteTests(unittest.TestCase):
    def test_route_both_directions_with_wrap_and_the_skipped_separator(self):
        self.assertEqual(cfg.route(cfg.MAIN_ROWS, 17, 17), [])
        self.assertEqual(cfg.route(cfg.MAIN_ROWS, 15, 17), ["Down"] * 2)
        self.assertEqual(cfg.route(cfg.MAIN_ROWS, 3, 17), ["Up"] * 3)      # 3 -> 1 -> 18 -> 17
        self.assertEqual(cfg.route(cfg.MAIN_ROWS, 1, 17), ["Up"] * 2)
        self.assertEqual(cfg.route(cfg.CONFIG_ROWS, 6, 1), ["Down"])
        self.assertEqual(cfg.route(cfg.CONFIG_ROWS, 1, 6), ["Up"])
        self.assertEqual(cfg.after(cfg.MAIN_ROWS, 1, "Down"), 3)
        self.assertEqual(cfg.after(cfg.MAIN_ROWS, 1, "Up"), 18)
        with self.assertRaises(cfg.ConfigError):
            cfg.route(cfg.MAIN_ROWS, 2, 17)                                  # the separator

    def test_set_watch_from_any_main_row(self):
        for row in cfg.MAIN_ROWS:
            oracle = FakeOracle(FakeMenu(source(), main_row=row))
            receipt = cfg.set_watch(oracle, 0)
            self.assertEqual((receipt["before"], receipt["after"], receipt["draws"]), (1, 0, 0))
            self.assertEqual(oracle.g.main_row, cfg.GAME_CONFIGURATION)
            self.assertFalse(oracle.g.in_box)

    def test_the_declared_route_from_the_oracle_start(self):
        receipt = cfg.set_watch(FakeOracle(FakeMenu(source())), 0)
        self.assertEqual([(k["key"], k["row"]) for k in receipt["keys"]], watch.ROUTE)

    def test_already_set_opens_and_leaves_without_toggling(self):
        image = source()
        image[cfg.WATCH] = 0
        receipt = cfg.set_watch(FakeOracle(FakeMenu(image)), 0)
        self.assertEqual([k["key"] for k in receipt["keys"]], ["Return", "Return"])

    def test_a_key_the_menu_does_not_follow_is_refused(self):
        with self.assertRaises(cfg.ConfigError):
            cfg.set_watch(FakeOracle(FakeMenu(source(), main_row=15, wrong_key="Down")), 0)


class LabelAndImageTests(unittest.TestCase):
    def test_mark_reads_tick_cross_and_refuses_a_wrong_label(self):
        self.assertEqual(cfg.mark(" ║ Watch match        ║√│", "Watch match"), 1)
        self.assertEqual(cfg.mark(" ║ Watch match        ║x│", "Watch match"), 0)
        with self.assertRaises(cfg.ConfigError):
            cfg.mark(" ║ Sacking            ║x│", "Watch match")
        with self.assertRaises(cfg.ConfigError):
            cfg.mark(" ║ Watch match        ║ │", "Watch match")

    def test_wrong_main_label_is_refused(self):
        guest = FakeMenu(source())
        MAIN[16], saved = "Other teams", MAIN[16]
        try:
            with self.assertRaises(cfg.ConfigError):
                cfg.set_watch(FakeOracle(guest), 0)
        finally:
            MAIN[16] = saved

    def test_only_the_watch_byte_may_change(self):
        before = bytes(source())
        after = bytearray(before)
        after[cfg.WATCH] = 0
        cfg.verify_images(before, bytes(after), 0)
        with self.assertRaises(cfg.ConfigError):
            cfg.verify_images(before, bytes(after), 1)                       # not the declared value
        after[cfg.GAME_STATE] ^= 1
        with self.assertRaises(cfg.ConfigError):
            cfg.verify_images(before, bytes(after), 0)                       # another byte too
        with self.assertRaises(cfg.ConfigError):
            cfg.set_watch(FakeOracle(FakeMenu(source(), extra_byte=cfg.GAME_STATE)), 0)


class RecordTests(unittest.TestCase):
    def setUp(self):
        self.old = {"from": "src", "from_sha256": "a" * 64, "to": "dst", "to_sha256": "d" * 64,
                    "verdict": "differs"}
        weeks = [{"week": n, "image_sha256": f"{n}" * 64, "rules": {"errors": []}} for n in range(1, 5)]
        self.row = {
            "schema": watch.SCHEMA, "from": "src", "from_sha256": "a" * 64, "to": "dst",
            "to_sha256": "d" * 64, "t160_record_sha256": cfg.sha(watch.encoded(self.old)),
            "setting": {"setting": "Watch match", "want": 0, "before": 1, "after": 0, "draws": 0,
                        "before_sha256": "a" * 64, "after_sha256": "b" * 64, "main_row_before": 17,
                        "keys": [{"key": k, "row": r} for k, r in watch.ROUTE]},
            "weeks": weeks, "final_sha256": "d" * 64, "verdict": "identical", "differing_blocks": [],
        }
        self.row["weeks"][-1]["image_sha256"] = "d" * 64

    def test_a_valid_row(self):
        watch.verify(self.old, self.row, 4)

    def test_mutations_are_refused(self):
        def bad(change):
            row = copy.deepcopy(self.row)
            change(row)
            with self.assertRaises(SystemExit):
                watch.verify(self.old, row, 4)
        bad(lambda r: r.__setitem__("verdict", "differs"))                  # contradicts its digests
        bad(lambda r: r.__setitem__("final_sha256", "e" * 64))              # not the last week's
        bad(lambda r: r.__setitem__("from_sha256", "f" * 64))               # not T160's source
        bad(lambda r: r.__setitem__("t160_record_sha256", "0" * 64))        # unbound from T160
        bad(lambda r: r["setting"].__setitem__("draws", 3))                 # the setting drew
        bad(lambda r: r["setting"].__setitem__("after", 1))                 # not set to the target's
        bad(lambda r: r["setting"]["keys"].pop(1))                          # not the menu's route
        bad(lambda r: r["weeks"].pop(0))                                    # weeks not 1 to 4
        bad(lambda r: r["weeks"][1]["rules"].__setitem__("errors", ["x"]))  # a rule error
        with self.assertRaises(SystemExit):
            watch.verify(self.old, self.row, 5)                             # not the target week


if __name__ == "__main__":
    unittest.main()
