#!/usr/bin/env python3
"""T404 (F399 item 4, corrected): week 0's player pairs against the league file, by the loader's own reads and by the right offset

    python3 runs/T404/pairs.py --run        append the record (refuses to overwrite: rule 13)
    python3 runs/T404/pairs.py --check      the record's consistency (public)

The first record (seed-r0001.json) compared the 8-byte records' bytes +1 and +3 with the league file at F03's R20 offset 59,084 and found 3,484 of 3,920
players different. That offset is wrong for `ENGL-95.DAT`: the loader (`1B55:0730`) reads the pairs from **59,114**. This run (T323's set A, the same new game)
catches every DOS read into the table `[DS:D7BA]` (the loader's one-byte reads: the file position and the destination) and every guest write to the bytes +1 and +3 of
records 1 ... 3920, and compares the week-0 table with the file at the offset the loader read from. The table equals the file in all 7,840 bytes and no guest
instruction writes them: the loader's values are the ones at week 0. Captures take .cache/capture.lock.
"""
import argparse
import fcntl
import hashlib
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CACHE = ROOT / ".cache"
sys.path[:0] = [str(ROOT / "runtime" / "emul"), str(ROOT / "runtime" / "driver"), str(ROOT / "tools" / "static"), str(ROOT / "tools" / "data")]
RECORD = HERE / "pairs-r0001.json"
LOCK = CACHE / "capture.lock"
SCHEMA = "start-pairs/1"
PLAYERS = 3920
RECORDS_AT = 0xD7BA
R20_95 = 59114      # where the loader reads the pairs of ENGL-95.DAT
R20_F03 = 59084     # F03's offset (the first record's, wrong for this file)


def load_t323():
    sys.path.insert(0, str(ROOT / "runs" / "T323"))
    spec = importlib.util.spec_from_file_location("t323_run", ROOT / "runs/T323/run.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules["t323_run"] = mod
    spec.loader.exec_module(mod)
    return mod


def run():
    if RECORD.exists():
        raise SystemExit(f"{RECORD.name} exists: records are never overwritten (rule 13)")
    from unicorn import UC_HOOK_MEM_WRITE
    t323 = load_t323()
    LOCK.parent.mkdir(exist_ok=True)
    with open(LOCK, "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        ng = t323.NewGame(t323.SETS[0])
        g = ng.g
        base = g.far(RECORDS_AT)
        top = base + 8 * (PLAYERS + 1)
        writes = []

        def hook(mu, access, address, size, value, user):
            for k in range(size):
                off = address - base + k
                if off % 8 in (1, 3) and 8 <= off < 8 * (PLAYERS + 1):
                    writes.append((off // 8, off % 8, g.where()))
        g.mu.hook_add(UC_HOOK_MEM_WRITE, hook, None, base + 8, top)
        reads = []
        orig = g._int21

        def wrapped(ah):
            if ah == 0x3F:
                name, pos = g.handles[g.reg("bx")][0], g.handles[g.reg("bx")][1]
                dest, count = g.reg("ds") * 16 + g.reg("dx"), g.reg("cx")
                orig(ah)
                if dest + count > base + 8 and dest < top:
                    reads.append((name, pos, count, dest - base))
                return None
            return orig(ah)
        g._int21 = wrapped
        ng.play()
        table = g.mem(base, 8 * (PLAYERS + 1))
    league = (CACHE / "One-Nil96" / "ENGL-95.DAT").read_bytes()
    differ_at = lambda start: sum(1 for k in range(1, PLAYERS + 1) if (league[start + 2 * (k - 1)], league[start + 2 * (k - 1) + 1]) != (table[8 * k + 1], table[8 * k + 3]))
    rec = {
        "schema": SCHEMA, "code_commit": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
        "league_file": "ENGL-95.DAT", "players": PLAYERS,
        "loader_reads": {"count": len(reads), "bytes_each": sorted({r[2] for r in reads}), "files": sorted({r[0] for r in reads}),
                         "first_position": min(r[1] for r in reads), "last_position": max(r[1] for r in reads),
                         "first": [[r[1], r[3]] for r in reads[:6]],
                         "equal_bytes": sum(1 for r in reads if league[r[1]] == table[r[3]])},
        "guest_writes_to_plus1_and_plus3": len(writes),
        "players_differing": {"at_the_loaders_offset_59114": differ_at(R20_95), "at_f03_offset_59084": differ_at(R20_F03)},
        "week0_table_sha256": hashlib.sha256(table).hexdigest(),
    }
    RECORD.write_text(json.dumps(rec, indent=1) + "\n")
    print("wrote", RECORD.name)
    verify(rec)


def verify(rec):
    where = "T404 pairs FAILED: "
    if rec.get("schema") != SCHEMA or rec["players"] != PLAYERS:
        raise SystemExit(where + "schema or player count differ")
    r = rec["loader_reads"]
    if r["count"] != 2 * PLAYERS or r["bytes_each"] != [1] or r["files"] != ["ENGL-95.DAT"] or r["first_position"] != R20_95 or r["last_position"] != R20_95 + 2 * PLAYERS - 1:
        raise SystemExit(where + "the loader's reads are not the 7,840 one-byte reads of ENGL-95.DAT from 59,114")
    if r["equal_bytes"] != r["count"] or rec["players_differing"]["at_the_loaders_offset_59114"] != 0:
        raise SystemExit(where + "the week-0 table is not the file's bytes")
    if rec["guest_writes_to_plus1_and_plus3"] != 0:
        raise SystemExit(where + "a guest instruction writes the pairs after the loader")
    if rec["players_differing"]["at_f03_offset_59084"] <= 0:
        raise SystemExit(where + "the wrong offset must show differences")


def check():
    rec = json.loads(RECORD.read_text())
    verify(rec)
    print("T404 pairs ok:", rec["players_differing"])


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--run", action="store_true")
    p.add_argument("--check", action="store_true")
    a = p.parse_args()
    run() if a.run else check()


if __name__ == "__main__":
    main()
