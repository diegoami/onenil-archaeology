"""T169: a visit to the Players screen and back, as a declared oracle input through the original's keys.

The original, not this module, changes the squad: keys enter through Guest.press/run, and the module
only reads the original's rows and screen to decide and check the next key. Two routes reach the
screen from the main menu: main-menu row 3, Players (DS:00E0, label on screen line 3 + row;
F167), then Return; or the spacebar ("SPACEBAR-Squad"). Escape leaves it.

[confirmed: `seg_0AB9_19.asm` 0AB9:CC34, `seg_1B55_11.asm` 1B55:7777; the T169 probe's write
trace] on entry the screen calls 1B55:7777 on the human club's record, which reorders the first
eleven (through 1B55:7541 or 1B55:7688 and the two-byte swap 24BC:0203). [confirmed:
`seg_0AB9_19.asm` 0AB9:D14C-D177] on exit, byte +0x32 is zeroed and incremented once for each
nonzero word of the twenty-slot list. The image guard is T163's (team_selection.verify_images):
only that club's twenty words and +0x32 (and the id-0 sentinel) may change.
"""
import configuration as cfg
import team_selection as ts

PLAYERS = 3                     # main-menu row: Players (F167's row numbering)
ROUTES = ("menu", "space")
COUNT = 0x32


class VisitError(ValueError):
    """The original's screens did not follow the declared visit, or it changed more than the squad."""


def human_club(g):
    manager = g.mem(g.far(0xD7D2) + 4, 1)[0]
    if manager not in (1, 2):
        raise VisitError(f"no active human manager: {manager}")
    club = g.rd(0xDCBA + manager - 1, 1)
    if not club:
        raise VisitError("the active manager has no club")
    return manager, club


def count(g, club):
    return g.mem(g.far(0xD7C2) + (club - 1) * 62 + COUNT, 1)[0]


def squad_screen(text):
    return "FIRST TEAM" in text and "SUBS" in text and "Esc-exit" in text


def main_menu(text):
    return "PLAY NEXT GAME" in text and "SPACEBAR-Squad" in text


def visit(oracle, route):
    """Open Players by the declared route and leave it with Escape; return the receipt."""
    if route not in ROUTES:
        raise VisitError(f"unknown route {route!r}: {ROUTES}")
    g = oracle.g
    manager, club = human_club(g)
    before = oracle.image()
    text = g.screen().text()
    if not main_menu(text):
        raise VisitError("the oracle is not at the main menu")
    row = g.rd(cfg.MAIN_ROW, 1)
    if "Players" not in cfg.main_label(text, PLAYERS):
        raise VisitError("main-menu row 3 is not Players")
    receipt = {"route": route, "manager": manager, "club": club, "main_row_before": row,
               "before_sha256": ts.sha(before), "roster_before": ts.roster(g, club),
               "count_before": count(g, club), "draws_before": oracle.w.draws, "keys": [],
               "files_before": {name: ts.sha(data) for name, data in g.files.items()},
               "unsupported_before": len(g.unsupported)}

    def run(key, note):
        g.press(key)
        if not g.run(max_steps=400_000_000):
            raise VisitError(f"no key wait after {key} ({note})")
        screen = g.screen()
        receipt["keys"].append({"key": key, "note": note, "row": g.rd(cfg.MAIN_ROW, 1),
                                "screen_sha256": screen.digest()})
        return screen.text()

    if route == "menu":
        for key in cfg.route(cfg.MAIN_ROWS, row, PLAYERS):
            expected = cfg.after(cfg.MAIN_ROWS, row, key)
            run(key, "main menu to Players")
            row = g.rd(cfg.MAIN_ROW, 1)
            if row != expected:
                raise VisitError(f"{key} moved the main menu to row {row}, not {expected}")
        text = run("Return", "open Players")
    else:
        text = run("space", "open the squad")
    if not squad_screen(text):
        raise VisitError("the key did not open the Players screen")
    receipt["roster_on_screen"] = ts.roster(g, club)
    text = run("Escape", "leave Players")
    if not main_menu(text):
        raise VisitError("Escape did not return to the main menu")
    after = oracle.image()
    roster_after = ts.roster(g, club)
    try:
        ts.verify_images(before, after, club, receipt["roster_before"], roster_after)
    except ts.ChoiceError as error:
        raise VisitError(str(error)) from error
    files = {name: ts.sha(data) for name, data in g.files.items()}
    if files != receipt.pop("files_before"):
        raise VisitError("the visit wrote a file")
    if len(g.unsupported) != receipt.pop("unsupported_before"):
        raise VisitError("the visit reached an unsupported service")
    receipt.update({"roster_after": roster_after, "count_after": count(g, club),
                    "after_sha256": ts.sha(after), "differing_blocks": ts.differing_blocks(before, after),
                    "draws": oracle.w.draws - receipt["draws_before"]})
    if receipt["draws"]:
        raise VisitError("the visit drew random numbers")
    if receipt["count_after"] != sum(1 for pid in roster_after if pid):
        raise VisitError("+0x32 is not the number of occupied slots after the visit")
    oracle.draws_before = oracle.w.draws
    return receipt
