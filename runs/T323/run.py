#!/usr/bin/env python3
"""T323: an oracle record of new games - the original builds a game from declared answers, and plays weeks 1-4.

    python3 runs/T323/run.py --plan
    python3 runs/T323/run.py --run [--set ID ...] [--commit]   append one row per answer set not yet recorded
    python3 runs/T323/run.py --check                           the record's consistency (public); with the
                                                               originals, the first row repeated byte for byte

The harness (runtime/emul: match.Week over guest.Guest, T160/T167) starts from a DOSBox-X savestate of the
original's title screen (STATE: made by `runtime/driver/driver.py make-state title` with a 10 s wait before
its first savestate, which crashes DOSBox-X while the game starts; stored on the owner's Drive as
states/T323/T323-title-r0001.sav). From it the guest runs the original's own new-game prompts, keys only:
`n` to the load question, Return on the game name, the declared season (ENGLAND 1994/95 is ENGL-95.DAT),
ONE player, the declared club, the default manager name, the declared nationality. It stops at the first
main menu (week 0), reads the game as a save image (the 28 blocks, tools/data/save.py), turns Watch match
off through the original's Game configuration (runtime/emul/configuration.py, T167) and plays weeks 1-4.

A row holds: the declared answers, every key with the screen digest and the cumulative RNG draw count
after it, the week-0 image's digest and size, the setting's receipt and each week's image digest, draws,
key waits and decoded result. Images stay under .cache/oracle/T323 (rule 14), digests only here.
Captures take .cache/capture.lock (rule 18).
"""
import argparse
from collections import Counter
import fcntl
import hashlib
import json
import re
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CACHE = ROOT / ".cache"
sys.path.insert(0, str(ROOT / "runtime" / "emul"))
sys.path.insert(0, str(ROOT / "runtime" / "driver"))
sys.path.insert(0, str(ROOT / "tools" / "data"))

RECORD = HERE / "newgame-r0001.jsonl"
BLOCKS = HERE / "blocks-r0001.jsonl"        # derived from the private images: each block's digest
IMAGES = CACHE / "oracle" / "T323"
LOCK = CACHE / "capture.lock"
SCHEMA = "newgame-oracle/1"
STATE = "bb28736b1ff8ab053834c4fa6f3deefb9ef3e2815867cddc2f7efbed48d576e9"
STATE_DRIVE = "states/T323/T323-title-r0001.sav"
IMAGE_SIZE = 194426                   # tools/data/save.py SIZE
WEEK = 144042                         # R32 +0: the week
WATCH = WEEK + 0xF2                   # R32 +0xF2: Watch match
LEAGUE_HEADER = 3
WEEKS = 4
MAX_PRESSES = 80

# The declared answer sets. The first is the record's replay row.
SETS = [
    {"id": "A", "league": "ENGL-95.DAT", "season": "ENGLAND 1994/95", "players": "ONE",
     "division": "PREMIER LEAGUE", "club": "Arsenal", "manager": "default", "nationality": "ENGLAND"},
    {"id": "B", "league": "ENGL-95.DAT", "season": "ENGLAND 1994/95", "players": "ONE",
     "division": "PREMIER LEAGUE", "club": "Blackburn R", "manager": "default", "nationality": "FRANCE"},
    {"id": "C", "league": "ENGL-95.DAT", "season": "ENGLAND 1994/95", "players": "ONE",
     "division": "DIVISION ONE", "club": "Manchester City", "manager": "default", "nationality": "SCOTLAND"},
]
SET_KEYS = ("id", "league", "season", "players", "division", "club", "manager", "nationality")


class RunError(Exception):
    pass


def sha(b):
    return hashlib.sha256(b).hexdigest()


def norm(text):
    return " ".join(text.split())


def locked():
    LOCK.parent.mkdir(exist_ok=True)
    f = open(LOCK, "w")
    fcntl.flock(f, fcntl.LOCK_EX)
    return f


def recorded(path=RECORD):
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def club_of(screen):
    """The club the browser shows: the title of the middle box, the first row (`┌─Arsenal--------─...`)."""
    m = re.search(r"┌─([^─]*?)-*─", screen.lines()[0][20:])
    return m.group(1).strip() if m else ""


def division_of(screen):
    for line in screen.lines()[2:3]:
        for name in ("PREMIER LEAGUE", "DIVISION ONE", "DIVISION TWO", "DIVISION THREE"):
            if name in line:
                return name
    return ""


def menu_summary(text):
    """The main menu's decoded left panel: team, manager, money, position, season, game name."""
    out = {}
    lines = text.splitlines()
    for i, line in enumerate(lines):
        for label in ("TEAM", "MANAGER", "MONEY"):
            if line[:20].strip("│ ").startswith(label) and i + 1 < len(lines) and label.lower() not in out:
                out[label.lower()] = lines[i + 1][1:18].strip("├┤ -")
    m = re.search(r"LEAGUE POS\.\s+(\d+)", text)
    out["league_position"] = int(m.group(1)) if m else None
    m = re.search(r"SEASON\s+(\d+/\d+)", text)
    out["season"] = m.group(1) if m else None
    m = re.search(r"GAME NAME: (\S+)", text)
    out["game_name"] = m.group(1) if m else None
    return out


class NewGame:
    """Drive match.Week's guest through the new-game prompts by reading each screen."""

    def __init__(self, declared):
        import match
        import screens
        self.screens = screens
        self.declared = declared
        path, data = match.find_state(STATE)
        if sha(data) != STATE:
            raise RunError(f"{path} is not the pinned title state")
        self.w = match.Week(data)
        self.g = self.w.g
        self.stages = []
        self.seen = 0
        self.files_before = {n: sha(b) for n, b in self.g.files.items()}

    def press(self, key, note):
        g = self.g
        g.press(key)
        if not g.run(max_steps=400_000_000):
            raise RunError(f"no key wait after {key} ({note})")
        sc = g.screen()
        stage = {"key": key, "note": note, "screen_sha256": sc.digest(), "draws": self.w.draws}
        made = draw_summary(self.w.events[self.seen:])
        self.seen = len(self.w.events)
        if made["made"]:
            stage["made"] = made
        self.stages.append(stage)
        return sc

    def expect(self, sc, text, what):
        if text not in sc.text():
            raise RunError(f"{what}: the screen does not read {text!r}")

    def until(self, sc, test, key, note):
        for _ in range(MAX_PRESSES):
            if test(sc):
                return sc
            sc = self.press(key, note)
        raise RunError(f"{note}: not reached in {MAX_PRESSES} presses")

    def highlighted_is(self, label):
        def test(sc):
            # the run of 0x70 cells can include bar cells to its left: the label is what follows the last border
            return any(norm(t.split('│')[-1]).startswith(norm(label)) for _, t in self.screens.highlighted(sc))
        return test

    def play(self):
        d, g = self.declared, self.g
        if not g.run(max_steps=400_000_000):
            raise RunError("the title state does not reach a key wait")
        sc = g.screen()
        self.expect(sc, "Do you want to load a saved game", "title")
        sc = self.press("n", "load question: no, a new game")
        self.expect(sc, "Please enter name of new game", "game name")
        sc = self.press("Return", "game name: the default")
        self.expect(sc, "starting season", "season list")
        sc = self.until(sc, self.highlighted_is(d["season"]), "Down", "season list to " + d["season"])
        sc = self.press("Return", "season: " + d["season"])
        self.expect(sc, "PLEASE SELECT NUMBER OF PLAYERS", "players box")
        if d["players"] != "ONE":
            raise RunError("only ONE player is declared")
        self.expect(sc, "ONE    player game", "players box")
        sc = self.press("Return", "players: ONE")
        self.expect(sc, "Select your team, player 1", "club browser")
        want = d["division"]
        sc = self.until(sc, lambda s: division_of(s) == want, "Right", "club browser to " + want)
        sc = self.until(sc, lambda s: club_of(s) == d["club"], "Down", "club browser to " + d["club"])
        sc = self.press("Return", "club: " + d["club"])
        self.expect(sc, "Type in an initial followed by your surname", "manager name")
        sc = self.press("Return", "manager name: the default")
        self.expect(sc, "NATIONALITY", "nationality list")
        sc = self.until(sc, self.highlighted_is(d["nationality"]), "Down", "nationality list to " + d["nationality"])
        sc = self.press("Return", "nationality: " + d["nationality"])
        text = sc.text()
        if "GAME NAME" not in text or "PLAY NEXT GAME" not in text:
            raise RunError("the new game did not end at the main menu")
        return sc


def draw_summary(events):
    """The RNG draws (24BC:0CDC) of a stretch of events: how many, a digest of their (n, seed, value)
    sequence, and who called: the return address of each call, the first caller outside the runtime's segments (`sites`) and the four-deep chains (the 60 most frequent)."""
    draws = [e for e in events if e["kind"] == "draw"]
    out = {"made": len(draws)}
    if draws:
        out["sequence_sha256"] = sha(";".join(f"{e['n']}:{e['seed_before']}:{e['value']}" for e in draws).encode())
        out["n_histogram"] = {str(n): c for n, c in sorted(Counter(e["n"] for e in draws).items())}
        out["callers"] = dict(sorted(Counter(e["callers"][0] for e in draws).items()))
        # the first caller outside the runtime's own segments (24BC the RTL, 232A the screen layer)
        def site(e):
            return next((c for c in e["callers"] if c.split(":")[0] not in ("24BC", "232A", "26B8")), "?")
        out["sites"] = dict(sorted(Counter(site(e) for e in draws).items()))
        chains = Counter(" < ".join(e["callers"][:4]) for e in draws)
        out["chains_distinct"] = len(chains)
        out["chains"] = dict(chains.most_common(60))
    return out


def league_file(image, files):
    heads = [n for n, b in sorted(files.items()) if n.endswith(".DAT") and b[:LEAGUE_HEADER] == image[:LEAGUE_HEADER]]
    return heads


def run_set(declared, write=True):
    import oracle
    import configuration as cfg
    import match
    started = time.monotonic()
    ng = NewGame(declared)
    sc = ng.play()
    w, g = ng.w, ng.g
    o = oracle.Oracle.__new__(oracle.Oracle)
    o.team_policy, o.w, o.g, o.draws_before = None, w, g, w.draws
    image = o.image()
    if len(image) != IMAGE_SIZE:
        raise RunError(f"the image is {len(image)} bytes")
    if declared["league"] not in league_file(image, ng.w.files_at_start):
        raise RunError(f"the new game's league header names {league_file(image, ng.w.files_at_start)}, "
                       f"not {declared['league']}")
    outdir = IMAGES / declared["id"]
    if write:
        outdir.mkdir(parents=True, exist_ok=True)
        (outdir / f"week-00-{image[WEEK]:02d}.1-0").write_bytes(image)
    if {n: sha(b) for n, b in g.files.items()} != ng.files_before:
        raise RunError("the new game wrote a file")
    week0 = {"image_sha256": sha(image), "size": len(image), "week": image[WEEK], "watch_match": image[WATCH],
             "draws": w.draws, "league_files": league_file(image, w.files_at_start),
             "menu": menu_summary(sc.text()), "menu_screen_sha256": sc.digest(),
             "unsupported": len(g.unsupported), "seconds": round(time.monotonic() - started)}
    setting = cfg.set_watch(o, 0)
    weeks = []
    for number in range(1, WEEKS + 1):
        t = time.monotonic()
        img, info = o.week()
        info["seconds"] = round(time.monotonic() - t)
        if write:
            (outdir / f"week-{number:02d}-{img[WEEK]:02d}.1-0").write_bytes(img)
        weeks.append(info)
        print(f"  set {declared['id']}: week {img[WEEK]} in {info['seconds']} s, {info['draws']} draws", flush=True)
        if img[WEEK] != number:
            raise RunError(f"after week {number} the week byte is {img[WEEK]}")
    return {
        "schema": SCHEMA,
        "code_commit": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
        "declared": {k: declared[k] for k in SET_KEYS},
        "start_state_sha256": STATE, "start_state_drive": STATE_DRIVE,
        "stages": ng.stages, "week0": week0, "setting": setting, "weeks": weeks,
        "final_sha256": weeks[-1]["image_sha256"],
    }


def verify(row, declared=None):
    where = f"T323 FAILED: set {row.get('declared', {}).get('id')}: "
    if row.get("schema") != SCHEMA:
        raise SystemExit(where + "schema differs")
    d = row["declared"]
    if list(d) != list(SET_KEYS) or d["league"] != "ENGL-95.DAT" or d["players"] != "ONE":
        raise SystemExit(where + "the declared answers are not the declared keys, ENGL-95.DAT and ONE player")
    if declared is not None and d != {k: declared[k] for k in SET_KEYS}:
        raise SystemExit(where + "the declared answers differ from the plan")
    if row["start_state_sha256"] != STATE or row["start_state_drive"] != STATE_DRIVE:
        raise SystemExit(where + "the start state is not the pinned title state")
    keys = [s["key"] for s in row["stages"]]
    notes = [s["note"] for s in row["stages"]]
    if keys[:2] != ["n", "Return"] or notes[0] != "load question: no, a new game" or \
            notes[1] != "game name: the default":
        raise SystemExit(where + "the route does not begin with n and Return on the default name")
    tail = ["season: " + d["season"], "players: ONE", "club: " + d["club"], "manager name: the default",
            "nationality: " + d["nationality"]]
    picked = [n for n in notes if n.split(":")[0] in ("season", "players", "club", "manager name", "nationality")]
    if picked != tail:
        raise SystemExit(where + f"the answers pressed {picked} are not the declared {tail}")
    draws = [s["draws"] for s in row["stages"]]
    if draws != sorted(draws) or any(not isinstance(x, int) for x in draws):
        raise SystemExit(where + "the cumulative draw counts decrease")
    w0 = row["week0"]
    if w0["size"] != IMAGE_SIZE or w0["week"] != 0 or d["league"] not in w0["league_files"] or w0["unsupported"] \
            or w0["draws"] != draws[-1] or len(w0["image_sha256"]) != 64:
        raise SystemExit(where + "the week-0 record is wrong (size, week byte, league file, draws, services)")
    menu = w0["menu"]
    if menu["team"] != d["club"] or menu["season"] != "1994/95" or menu["game_name"] != "SAVE1":
        raise SystemExit(where + f"the main menu shows {menu}, not the declared club in 1994/95 as SAVE1")
    s = row["setting"]
    if s["setting"] != "Watch match" or s["want"] != 0 or s["after"] != 0 or s["draws"] != 0 or \
            s["before_sha256"] != w0["image_sha256"] or s["after_sha256"] == s["before_sha256"] and s["before"] != 0:
        raise SystemExit(where + "the setting receipt is not Watch match off on the week-0 image, without draws")
    weeks = [x["week"] for x in row["weeks"]]
    if weeks != list(range(1, WEEKS + 1)):
        raise SystemExit(where + f"the weeks {weeks} are not 1 to {WEEKS}")
    if any(len(x["image_sha256"]) != 64 or x["draws"] < 0 or x["unsupported"] for x in row["weeks"]):
        raise SystemExit(where + "a week has a bad digest or an unsupported service")
    if row["final_sha256"] != row["weeks"][-1]["image_sha256"]:
        raise SystemExit(where + "the final image is not the last week's")


def image_files(set_id, weeks):
    """The private images of a set, week 0 to `weeks`, under .cache/oracle/T323/<set>."""
    return [next((IMAGES / set_id).glob(f"week-{n:02d}-*.1-0"), None) for n in range(weeks + 1)]


def block_row(row):
    """The per-block digests of a set's images, derived from the private files; None when one is missing."""
    import save
    paths = image_files(row["declared"]["id"], WEEKS)
    if any(p is None for p in paths):
        return None
    want = [row["week0"]["image_sha256"]] + [w["image_sha256"] for w in row["weeks"]]
    out = []
    for n, (path, digest) in enumerate(zip(paths, want)):
        raw = path.read_bytes()
        if sha(raw) != digest:
            raise SystemExit(f"T323 FAILED: {path} is not the recorded week-{n} image")
        o, blocks = 0, []
        for dest, size in save.BLOCKS:
            blocks.append({"dest": dest, "size": size, "sha256": sha(raw[o:o + size])})
            o += size
        out.append({"week": n, "image_sha256": digest, "blocks": blocks})
    return {"schema": "newgame-blocks/1", "set": row["declared"]["id"], "images": out}


def verify_blocks(rec, row):
    import save
    where = f"T323 FAILED: blocks of set {rec.get('set')}: "
    want = [row["week0"]["image_sha256"]] + [w["image_sha256"] for w in row["weeks"]]
    if rec.get("schema") != "newgame-blocks/1" or rec["set"] != row["declared"]["id"] or \
            [i["image_sha256"] for i in rec["images"]] != want or [i["week"] for i in rec["images"]] != list(range(WEEKS + 1)):
        raise SystemExit(where + "the images are not the row's week 0 to " + str(WEEKS))
    for image in rec["images"]:
        if [(b["dest"], b["size"]) for b in image["blocks"]] != list(save.BLOCKS) or \
                sum(b["size"] for b in image["blocks"]) != IMAGE_SIZE or any(len(b["sha256"]) != 64 for b in image["blocks"]):
            raise SystemExit(where + "a block list is not the save's 28 blocks")


SAME = ("declared", "start_state_sha256", "stages", "final_sha256")


def check(replay=True):
    lines = recorded()
    if not lines:
        raise SystemExit("T323 FAILED: the record is empty")
    ids = [r["declared"]["id"] for r in lines]
    if len(set(ids)) != len(ids) or any(i not in {s["id"] for s in SETS} for i in ids):
        raise SystemExit(f"T323 FAILED: the record's sets {ids} repeat or are not declared")
    plan = {s["id"]: s for s in SETS}
    for row in lines:
        verify(row, plan[row["declared"]["id"]])
    print(f"T323 record ok: {len(lines)} answer sets ({', '.join(ids)}); week-0 images "
          + "; ".join(f"{r['declared']['id']} {r['week0']['draws']} draws" for r in lines))
    rows = {r["declared"]["id"]: r for r in lines}
    blocks = recorded(BLOCKS)
    for rec in blocks:
        verify_blocks(rec, rows[rec["set"]])
    print(f"T323 blocks ok: {len(blocks)} sets of per-block digests (weeks 0-{WEEKS}, 28 blocks each)")
    if replay:
        for rec in blocks:
            again = block_row(rows[rec["set"]])
            if again is not None and again != rec:
                raise SystemExit(f"T323 FAILED: set {rec['set']}: the private images' block digests differ")
    try:
        import match
        match.find_state(STATE)
        available = (CACHE / "One-Nil96" / "1-0.EXE").exists()
    except (SystemExit, ImportError):
        available = False
    if not (replay and available):
        print("T323 skipped original replay: no title state or game files under .cache")
        return
    row = lines[0]
    with locked():
        again = run_set(next(s for s in SETS if s["id"] == row["declared"]["id"]), write=False)
    if any(again[k] != row[k] for k in SAME) or again["week0"]["image_sha256"] != row["week0"]["image_sha256"] \
            or [(w["image_sha256"], w["draws"]) for w in again["weeks"]] != \
            [(w["image_sha256"], w["draws"]) for w in row["weeks"]]:
        raise SystemExit("T323 FAILED: the first row did not repeat byte for byte")
    print(f"T323 original check ok: set {row['declared']['id']} repeated byte for byte "
          f"(week 0 and weeks 1-{WEEKS}, {row['week0']['draws']} draws to the first menu)")


def commit(count, label):
    subprocess.run(["git", "add", str(RECORD.relative_to(ROOT))], cwd=ROOT, check=True)
    subprocess.run(["git", "commit", "-q", "-m", f"T323: {count} new-game answer sets recorded ({label}, append-only)\n\n"
                    "Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>\n"
                    "Claude-Session: https://claude.ai/code/session_01DzM9LMc4Zj5Fr1odGcbuzL"], cwd=ROOT, check=True)
    subprocess.run(["git", "push", "-q"], cwd=ROOT, check=True)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--plan", action="store_true")
    p.add_argument("--run", action="store_true")
    p.add_argument("--check", action="store_true")
    p.add_argument("--commit", action="store_true")
    p.add_argument("--blocks", action="store_true", help="derive the per-block digests of recorded sets")
    p.add_argument("--set", action="append")
    a = p.parse_args()
    if a.plan:
        for s in SETS:
            print(json.dumps(s))
    if a.run:
        done = {r["declared"]["id"] for r in recorded()}
        for s in SETS:
            if s["id"] in done or (a.set and s["id"] not in a.set):
                continue
            with locked():
                row = run_set(s)
            with RECORD.open("a") as out:
                out.write(json.dumps(row, ensure_ascii=False) + "\n")
            print(f"set {s['id']} recorded: week 0 {row['week0']['image_sha256'][:16]}, "
                  f"{row['week0']['draws']} draws; final {row['final_sha256'][:16]}")
            if a.commit:
                commit(len(recorded()), s["id"])
    if a.blocks:
        have = {r["set"] for r in recorded(BLOCKS)}
        for row in recorded():
            if row["declared"]["id"] in have:
                continue
            rec = block_row(row)
            if rec is None:
                raise SystemExit(f"T323: set {row['declared']['id']}: the private images are not under {IMAGES}")
            with BLOCKS.open("a") as out:
                out.write(json.dumps(rec) + "\n")
            print(f"blocks of set {rec['set']} recorded")
    if a.check:
        check()


if __name__ == "__main__":
    main()
