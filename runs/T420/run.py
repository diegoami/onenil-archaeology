#!/usr/bin/env python3
"""T420: the new game's build: which routine writes which array, and which routine makes which draws (Gate N, A11)

    python3 runs/T420/run.py --run        append the record (refuses to overwrite: rule 13)
    python3 runs/T420/run.py --check      the record's consistency (public)

T323's set A (ENGL-95.DAT, ONE player, Arsenal, ENGLAND) in the Unicorn machine of runtime/emul from the pinned title state, with the DOS clock declared (1995-08-01
10:00:00.00; F399: the minute seeds the generator from draw 1977 on). A memory-write hook sees every guest write above the data segment's start (the data segment
itself and the heap; the stack segment is left out) from the key that answers the players box to week 0 (the main menu). The build is that key: the 61,495 draws are
made inside it (F318). A write is attributed to the listing's routine that holds the writing instruction, to the array it hits (the heap block of a far pointer of the
data segment, or the data segment) and to its phase: before the draw 1,977 (the clock does not seed them) or after. The draws are counted by the routine that called the
generator (the first caller outside the runtime). The record holds counts, offsets (merged runs) and digests of the runs, never the bytes written (rule 14).
Captures take .cache/capture.lock.
"""
import argparse
import bisect
import fcntl
import hashlib
import importlib.util
import json
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CACHE = ROOT / ".cache"
sys.path[:0] = [str(ROOT / "runtime" / "emul"), str(ROOT / "runtime" / "driver"), str(ROOT / "tools" / "static"), str(ROOT / "tools" / "data")]
RECORD = HERE / "build-r0001.json"
LOCK = CACHE / "capture.lock"
SCHEMA = "build-writers/1"
CLOCK = {"date": (1995, 8, 1, 2), "time": (10, 0, 0, 0)}
SEEDED = 1977           # F399: the first draw seeded by the clock
DRAWS = 61495           # F318
BUILD_STAGE = 4         # the key that answers the players box (stage index 4 of T323's route)
POINTERS = [            # (DS offset of the far pointer, the array's name)
    (0xD7A2, "player_name_pool"), (0xD7A6, "player_name_offsets"), (0xD7AA, "player_block_a"), (0xD7AE, "player_block_b"), (0xD7B2, "club_names"), (0xD7B6, "club_block_a"),
    (0xD7BA, "p8_player_records"), (0xD7BE, "p15_player_records"), (0xD7C2, "club_records"), (0xD7CA, "calendar"), (0xD7D2, "game_record"), (0xDCC8, "staff"),
    (0xDCCC, "names_1001"), (0xDCD0, "block_1001_b"), (0xDCD4, "block_1001_a"), (0xDCE2, "ptr_DCE2"), (0xDE84, "ptr_DE84"), (0xD08E, "screen_D08E"), (0xD092, "screen_D092"),
    (0xD096, "screen_D096"), (0xDD5C, "screen_DD5C")]
RUNTIME = ("24BC", "232A", "26B8")
MAX_RUNS = 12           # the runs listed in full per writer and area; the rest by count and digest


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def load_t323():
    sys.path.insert(0, str(ROOT / "runs" / "T323"))
    spec = importlib.util.spec_from_file_location("t323_run", ROOT / "runs/T323/run.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules["t323_run"] = mod
    spec.loader.exec_module(mod)
    return mod


def runs_of(addresses):
    out = []
    for a in sorted(addresses):
        if out and a == out[-1][1] + 1:
            out[-1][1] = a
        else:
            out.append([a, a])
    return out


def capture(t323):
    from unicorn import UC_HOOK_MEM_WRITE
    from unicorn import x86_const as X
    ng = t323.NewGame(t323.SETS[0])
    g, w = ng.g, ng.w
    g.clock = dict(CLOCK)
    seen = defaultdict(lambda: [0, set()])      # (window, phase, cs, ip) -> [writes, addresses]
    state = {"on": False, "ss": 0}
    cs_r, ip_r = X.UC_X86_REG_CS, X.UC_X86_REG_IP

    def hook(uc, access, address, size, value, user):
        if not state["on"] or state["ss"] <= address < state["ss"] + 0x10000:
            return
        key = ("build" if len(ng.stages) == BUILD_STAGE else "tail", 0 if w.draws < SEEDED else 1, uc.reg_read(cs_r), uc.reg_read(ip_r))
        e = seen[key]
        e[0] += 1
        e[1].update(range(address, address + size))
    g.mu.hook_add(UC_HOOK_MEM_WRITE, hook, None, g.DS * 16, 0xA0000)
    press = ng.press

    def counted(key, note):
        state["ss"] = g.reg("ss") * 16
        state["on"] = len(ng.stages) >= BUILD_STAGE
        return press(key, note)
    ng.press = counted
    sc = ng.play()
    state["on"] = False
    return ng, g, w, seen, sc


def analyse(ng, g, w, seen):
    import listing
    ds = g.DS * 16
    starts = sorted({g.far(o) for o, _ in POINTERS})
    names = {g.far(o): n for o, n in POINTERS}
    extents = {s: (starts[i + 1] if i + 1 < len(starts) else None) for i, s in enumerate(starts)}
    routine = {}

    def routine_of(cs, ip):
        k = (cs, ip)
        if k not in routine:
            start = listing.routine_of((cs - g.load) & 0xFFFF, ip)
            routine[k] = "%04X:%04X" % start if start else "?"
        return routine[k]

    def area_of(address):
        if ds <= address < ds + 0x10000:
            return "DS", ds
        i = bisect.bisect_right(starts, address) - 1
        return (names[starts[i]], starts[i]) if i >= 0 else ("?", 0)

    table = defaultdict(lambda: {"writes": 0, "bytes": set()})
    for (window, phase, cs, ip), (n, addresses) in seen.items():
        r = routine_of(cs, ip)
        by_area = defaultdict(set)
        for a in addresses:
            name, base = area_of(a)
            by_area[(name, base)].add(a - base)
        total = sum(len(v) for v in by_area.values())
        for (name, base), offs in by_area.items():
            e = table[(window, phase, r, name)]
            e["writes"] += round(n * len(offs) / total) if total else 0       # the writes of a writer are split over its areas by bytes (a writer that writes two areas is rare)
            e["bytes"] |= offs
    rows = []
    for (window, phase, r, name), e in sorted(table.items()):
        runs = runs_of(e["bytes"])
        rows.append({"window": window, "phase": "before-1977" if phase == 0 else "from-1977", "routine": r, "array": name, "writes": e["writes"],
                     "distinct_bytes": len(e["bytes"]), "runs": len(runs), "first_runs": [[f"{a:X}", f"{b:X}"] for a, b in runs[:MAX_RUNS]],
                     "runs_sha256": sha(json.dumps(runs).encode())})
    blocks = {names[s]: {"start_linear": f"{s:X}", "next_block_linear": None if extents[s] is None else f"{extents[s]:X}"} for s in starts}
    draws = [e for e in w.events if e["kind"] == "draw"]

    def site(e):
        return next((c for c in e["callers"] if c.split(":")[0] not in RUNTIME), "?")

    def by_routine(items):
        out = Counter()
        for e in items:
            seg, off = (int(x, 16) for x in site(e).split(":"))
            start = listing.routine_of(seg, off)
            out["%04X:%04X" % start if start else "?"] += 1
        return dict(sorted(out.items()))
    return rows, blocks, {"total": len(draws), "before_1977": by_routine(draws[:SEEDED]), "from_1977": by_routine(draws[SEEDED:])}


def run():
    if RECORD.exists():
        raise SystemExit(f"{RECORD.name} exists: records are never overwritten (rule 13)")
    t323 = load_t323()
    LOCK.parent.mkdir(exist_ok=True)
    with open(LOCK, "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        ng, g, w, seen, sc = capture(t323)
        text = sc.text()
        rows, blocks, draws = analyse(ng, g, w, seen)
    rec = {"schema": SCHEMA, "code_commit": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
           "declared": {"set": "A of runs/T323", "clock": {k: list(v) for k, v in CLOCK.items()}}, "main_menu": "GAME NAME" in text and "PLAY NEXT GAME" in text,
           "seeded_from_draw": SEEDED, "blocks": blocks, "draws": draws, "writers": rows}
    RECORD.write_text(json.dumps(rec, indent=1) + "\n")
    print("wrote", RECORD.name, len(rows), "writer rows")
    verify(rec)


def verify(rec):
    where = "T420 FAILED: "
    if rec.get("schema") != SCHEMA or not rec["main_menu"] or rec["seeded_from_draw"] != SEEDED:
        raise SystemExit(where + "schema, main menu or seed point differ")
    d = rec["draws"]
    if d["total"] != DRAWS or sum(d["before_1977"].values()) != SEEDED or sum(d["before_1977"].values()) + sum(d["from_1977"].values()) != DRAWS:
        raise SystemExit(where + "the draws are not 61,495, 1,977 before the clock seed")
    for r in rec["writers"]:
        if r["window"] not in ("build", "tail") or r["phase"] not in ("before-1977", "from-1977") or r["writes"] < 0 or r["distinct_bytes"] <= 0 or r["runs"] <= 0:
            raise SystemExit(where + f"a bad writer row: {r['routine']} {r['array']}")
        if len(r["first_runs"]) != min(r["runs"], 12) or any(int(a, 16) > int(b, 16) for a, b in r["first_runs"]):
            raise SystemExit(where + f"the runs of {r['routine']} {r['array']} are not ordered")
        if r["phase"] == "before-1977" and r["window"] != "build":
            raise SystemExit(where + "draws before 1,977 are in the build")
    if not any(r["array"] == "p8_player_records" and r["window"] == "build" for r in rec["writers"]):
        raise SystemExit(where + "no writer of the player records in the build")


def check():
    rec = json.loads(RECORD.read_text())
    verify(rec)
    print(f"T420 ok: {len(rec['writers'])} writer rows, {rec['draws']['total']} draws")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--run", action="store_true")
    p.add_argument("--check", action="store_true")
    a = p.parse_args()
    run() if a.run else check()


if __name__ == "__main__":
    main()
