#!/usr/bin/env python3
"""T416: where the league file's records R01-R20 start, per file (corrects F03's R20 offset 59,084 for ENGL-95.DAT)

    python3 runs/T416/run.py --run        append the record (refuses to overwrite: rule 13)
    python3 runs/T416/run.py --check      the record's consistency (public)

For each of the four league files of the 96 edition the new game is started in the Unicorn machine of runtime/emul (T323's harness: the title state, `n`, Return on the
game name, Down to the season row, Return): the season row loads the file through the loader `1B55:0730`. Every DOS read of the file (`int 21h` AH 3Fh: the file position,
the count, the destination) is recorded. The loader's reads after the season is chosen are the records R01 ... R19 (F03; F351) in order and, last, the 7,840 one-byte reads of R20. A record's offset is the file position
of its first read; the record's size is the count. The file's own N (R04, the pool size less one) is read from the file (decoded value). The offsets of F03 are those of ENGL-94
(N + 1 = 26,043): R12 is N + 1 bytes long, so from R13 on every offset moves with the file's N. The record holds positions, counts, decoded N and digests, never the file's bytes.
Captures take .cache/capture.lock.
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
RECORD = HERE / "offsets-r0001.json"
LOCK = CACHE / "capture.lock"
SCHEMA = "league-offsets/1"
FILES = [("ENGL-94.DAT", 0), ("ENGL-95.DAT", 1), ("ITAL-94.DAT", 2), ("SCOT-94.DAT", 3)]    # the season list's rows: ENGLAND 1993/94, ENGLAND 1994/95, ITALY 1993/94, SCOTLAND 1993/94
SIZES = [1, 2, 1, 2, 112, 2816, 176, 176, 1001, 11011, 1001, None, None, 3921, 3921, 176, 176, 528, 176, 7840]       # F03's sizes: R12 (N + 1) and R13 (2 (N' + ...)) read from the file
PAIRS = 3920
F03 = {"R01": 0, "R02": 1, "R03": 3, "R04": 4, "R05": 6, "R06": 118, "R07": 2934, "R08": 3110, "R09": 3286, "R10": 4287, "R11": 15298, "R12": 16299,
       "R13": 42342, "R14": 50186, "R15": 54107, "R16": 58028, "R17": 58204, "R18": 58380, "R19": 58908, "R20": 59084}     # F03's table (ENGL-94)
F03_N1 = 26043      # N + 1 of ENGL-94 (F351: R12's size)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def load_t323():
    sys.path.insert(0, str(ROOT / "runs" / "T323"))
    spec = importlib.util.spec_from_file_location("t323_run", ROOT / "runs/T323/run.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules["t323_run"] = mod
    spec.loader.exec_module(mod)
    return mod


def reads_of(t323, row):
    ng = t323.NewGame(t323.SETS[0])
    g = ng.g
    reads = []
    orig = g._int21

    def wrapped(ah):
        if ah == 0x3F:
            name, pos = g.handles[g.reg("bx")][0], g.handles[g.reg("bx")][1]
            count = g.reg("cx")
            orig(ah)
            if name.endswith(".DAT"):
                reads.append((name, pos, count))
            return None
        return orig(ah)
    g._int21 = wrapped
    if not g.run(max_steps=400_000_000):
        raise SystemExit("the title state does not reach a key wait")
    ng.press("n", "no load")
    ng.press("Return", "game name")
    for _ in range(row):
        ng.press("Down", "season row")
    mark = len(reads)
    ng.press("Return", "season")
    return reads[mark:], g


def summarise(reads):
    """The header reads R01 ... R19 (in order) and the run of one-byte reads that is R20 (the last 7,840 reads)."""
    head = [(p, c) for _, p, c in reads[:-2 * PAIRS]]
    singles = [p for _, p, c in reads[-2 * PAIRS:]]
    return head, singles


def run():
    if RECORD.exists():
        raise SystemExit(f"{RECORD.name} exists: records are never overwritten (rule 13)")
    t323 = load_t323()
    rows = []
    LOCK.parent.mkdir(exist_ok=True)
    with open(LOCK, "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        for name, row in FILES:
            reads, g = reads_of(t323, row)
            raw = (CACHE / "One-Nil96" / name).read_bytes()
            files = sorted({r[0] for r in reads})
            bulk, singles = summarise(reads)
            rows.append({"file": name, "season_row": row, "size": len(raw), "sha256": sha(raw), "files_read": files,
                         "n_decoded": int.from_bytes(raw[4:6], "little"), "header_reads": [list(b) for b in bulk],
                         "pair_reads": {"count": len(singles), "first": singles[0], "last": singles[-1], "consecutive": singles == list(range(singles[0], singles[0] + len(singles)))}})
            print(f"  {name}: {len(bulk)} header reads, {len(singles)} pair bytes, N {rows[-1]['n_decoded']}", flush=True)
    rec = {"schema": SCHEMA, "code_commit": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(), "files": rows}
    RECORD.write_text(json.dumps(rec, indent=1) + "\n")
    print("wrote", RECORD.name)
    verify(rec)


def table(row):
    """The offsets of R01 ... R20 the record gives for one file: the bulk reads' positions, then the first single byte."""
    starts = [p for p, _ in row["header_reads"]]
    return starts + [row["pair_reads"]["first"]]


def predicted(n_decoded):
    """F03's offsets moved by the file's N: R13 to R20 shift by (N + 1) - 26,043."""
    shift = n_decoded + 1 - F03_N1
    return {r: o + (shift if int(r[1:]) >= 13 else 0) for r, o in F03.items()}


def verify(rec):
    where = "T416 FAILED: "
    if rec.get("schema") != SCHEMA or [f["file"] for f in rec["files"]] != [f[0] for f in FILES]:
        raise SystemExit(where + "schema or files differ")
    for row in rec["files"]:
        if row["files_read"] != [row["file"]]:
            raise SystemExit(where + f"{row['file']}: the loader read {row['files_read']}")
        s = row["pair_reads"]
        if len(row["header_reads"]) != 19:
            raise SystemExit(where + f"{row['file']}: {len(row['header_reads'])} header reads, not 19")
        if s["count"] != 2 * PAIRS or not s["consecutive"]:
            raise SystemExit(where + f"{row['file']}: R20 is not {2 * PAIRS} consecutive one-byte reads")
        starts = table(row)
        want = predicted(row["n_decoded"])
        got = dict(zip([f"R{i:02d}" for i in range(1, 21)], starts))
        if got != want:
            bad = {r: (got.get(r), want[r]) for r in want if got.get(r) != want[r]}
            raise SystemExit(where + f"{row['file']}: the loader's offsets differ from F03 moved by N: {bad}")
        sizes = [c for _, c in row["header_reads"]]
        fixed = [1, 2, 1, 2, 112, 2816, 176, 176, 1001, 11011, 1001, row["n_decoded"] + 1, 7844, 3921, 3921, 176, 176, 528, 176]
        if sizes != fixed:
            raise SystemExit(where + f"{row['file']}: the loader's read sizes {sizes} are not F03's with R12 = N + 1")
        if want["R20"] + 2 * PAIRS > row["size"]:
            raise SystemExit(where + f"{row['file']}: R20 runs past the file")


def check():
    rec = json.loads(RECORD.read_text())
    verify(rec)
    print("T416 ok:", {f["file"]: (f["n_decoded"], table(f)[-1]) for f in rec["files"]})


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--run", action="store_true")
    p.add_argument("--check", action="store_true")
    a = p.parse_args()
    run() if a.run else check()


if __name__ == "__main__":
    main()
