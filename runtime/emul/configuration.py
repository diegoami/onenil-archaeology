"""T167: the Watch match setting as a declared oracle input, through the original's own menu.

The original, not this module, changes the setting: keys enter through Guest.press/run, and the
module only reads the original's menu rows to decide the next key. [confirmed: a T167 probe of the
oracle's start state, F167] the main menu's one-based row is DS:00E0 (1, then 3-18: the separator
under PLAY NEXT GAME is row 2 and is never selected; 17 is Game configuration; row r is screen line
3 + r); the configuration box's row is DS:0020 (1-6, wrapping; 1 Watch match, 6 Continue; row k is
screen line 5 + 2k); Return toggles the selected setting, Return on Continue leaves the box.
[confirmed: F05] game-state byte +0xF2 is Watch match. The menu rows are remembered state, so the
route is read from them, never a fixed key count (F125's Up x5 from a fresh boot lands on Fixture
list from the oracle's start).
"""
import hashlib

MAIN_ROW = 0x00E0
CONFIG_ROW = 0x0020
MAIN_ROWS = (1,) + tuple(range(3, 19))      # DS:00E0's positions, in Down order
CONFIG_ROWS = tuple(range(1, 7))            # DS:0020's positions, in Down order
GAME_CONFIGURATION = 17
WATCH_MATCH = 1
CONTINUE = 6
GAME_STATE = 144042                         # R32: the game state's save offset (tools/data/save.py)
WATCH = GAME_STATE + 0xF2                   # F05: Watch match
MARK = {"√": 1, "x": 0}                # the box's tick and cross


class ConfigError(ValueError):
    """The original's menu did not follow the declared route, or changed more than the setting."""


def sha(data):
    return hashlib.sha256(data).hexdigest()


def route(rows, current, target):
    """The shortest key sequence from current to target on a wrapping menu (ties go Down)."""
    if current not in rows or target not in rows:
        raise ConfigError(f"row {current} or {target} is not one of the menu's rows {rows}")
    down = (rows.index(target) - rows.index(current)) % len(rows)
    up = (rows.index(current) - rows.index(target)) % len(rows)
    return ["Down"] * down if down <= up else ["Up"] * up


def after(rows, current, key):
    """The row the menu should show after one key."""
    step = 1 if key == "Down" else -1
    return rows[(rows.index(current) + step) % len(rows)]


def main_label(text, row):
    lines = text.splitlines()
    return lines[3 + row] if 3 + row < len(lines) else ""


def config_line(text, row):
    lines = text.splitlines()
    return lines[5 + 2 * row] if 5 + 2 * row < len(lines) else ""


def mark(line, label):
    """The setting's value as the box shows it: 1 for the tick, 0 for the cross."""
    if label not in line:
        raise ConfigError(f"the configuration row does not read {label!r}: {line.strip()!r}")
    cells = line.rstrip().rstrip("│║").rsplit("║", 1)
    value = cells[-1].strip() if len(cells) == 2 else ""
    if value not in MARK:
        raise ConfigError(f"no tick or cross on the {label!r} row: {line.strip()!r}")
    return MARK[value]


def verify_images(before, after_image, want):
    """Only Watch match may change, and to the declared value."""
    changed = [i for i, (a, b) in enumerate(zip(before, after_image)) if a != b]
    if len(before) != len(after_image):
        raise ConfigError("the configuration changed the image's size")
    expected = [] if before[WATCH] == want else [WATCH]
    if changed != expected or after_image[WATCH] != want:
        raise ConfigError(f"the configuration changed save offsets {changed[:20]}, "
                          f"not only Watch match (+0xF2) to {want}")


def set_watch(oracle, want):
    """Set Watch match to want (0 or 1) from the main menu, through the original's own keys."""
    if want not in (0, 1):
        raise ConfigError(f"Watch match is 0 or 1, not {want}")
    g = oracle.g
    before = oracle.image()
    receipt = {"setting": "Watch match", "want": want, "before": before[WATCH],
               "before_sha256": sha(before), "draws_before": oracle.w.draws, "keys": [],
               "files_before": {name: sha(data) for name, data in g.files.items()},
               "unsupported_before": len(g.unsupported)}

    def run(key, note, rows_at):
        g.press(key)
        if not g.run(max_steps=400_000_000):
            raise ConfigError(f"no key wait after {key} ({note})")
        screen = g.screen()
        row = g.rd(rows_at, 1)
        receipt["keys"].append({"key": key, "note": note, "row": row, "screen_sha256": screen.digest()})
        return row, screen.text()

    text = g.screen().text()
    row = g.rd(MAIN_ROW, 1)
    if "PLAY NEXT GAME" not in text or "Game configuration" not in text:
        raise ConfigError("the oracle is not at the main menu")
    if "Game configuration" not in main_label(text, GAME_CONFIGURATION):
        raise ConfigError("main-menu row 17 is not Game configuration")
    receipt["main_row_before"] = row
    for key in route(MAIN_ROWS, row, GAME_CONFIGURATION):
        expected = after(MAIN_ROWS, row, key)
        row, text = run(key, "main menu to Game configuration", MAIN_ROW)
        if row != expected:
            raise ConfigError(f"{key} moved the main menu to row {row}, not {expected}")
    row, text = run("Return", "open Game configuration", CONFIG_ROW)
    shown = mark(config_line(text, WATCH_MATCH), "Watch match")
    mark(config_line(text, CONTINUE), "Continue")
    if shown != before[WATCH]:
        raise ConfigError(f"the box shows Watch match {shown}, the state holds {before[WATCH]}")
    receipt["config_row_on_entry"] = row
    if shown != want:
        for key in route(CONFIG_ROWS, row, WATCH_MATCH):
            expected = after(CONFIG_ROWS, row, key)
            row, text = run(key, "configuration to Watch match", CONFIG_ROW)
            if row != expected:
                raise ConfigError(f"{key} moved the box to row {row}, not {expected}")
        row, text = run("Return", "toggle Watch match", CONFIG_ROW)
        if mark(config_line(text, WATCH_MATCH), "Watch match") != want or row != WATCH_MATCH:
            raise ConfigError("Return did not toggle Watch match to the declared value")
    for key in route(CONFIG_ROWS, row, CONTINUE):
        expected = after(CONFIG_ROWS, row, key)
        row, text = run(key, "configuration to Continue", CONFIG_ROW)
        if row != expected:
            raise ConfigError(f"{key} moved the box to row {row}, not {expected}")
    row, text = run("Return", "Continue: back to the main menu", MAIN_ROW)
    if "PLAY NEXT GAME" not in text or row != GAME_CONFIGURATION:
        raise ConfigError("Continue did not return to the main menu at Game configuration")
    image = oracle.image()
    verify_images(before, image, want)
    files = {name: sha(data) for name, data in g.files.items()}
    if files != receipt["files_before"]:
        raise ConfigError("the configuration wrote a file")
    if len(g.unsupported) != receipt["unsupported_before"]:
        raise ConfigError("the configuration reached an unsupported service")
    receipt.update({"after": image[WATCH], "after_sha256": sha(image),
                    "draws": oracle.w.draws - receipt["draws_before"]})
    del receipt["files_before"]
    oracle.draws_before = oracle.w.draws
    return receipt
