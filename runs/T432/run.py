#!/usr/bin/env python3
"""T432: the clock beyond the seed: who reads the DOS date and time, and does the date reach a new game? (A11 of onenil's Gate N)

    python3 runs/T432/run.py --run        append the record (refuses to overwrite: rule 13)
    python3 runs/T432/run.py --check      the record's consistency (public); with the originals, the static scan repeated

Static (from the unpacked `1-0.EXE`, F399's finding that the seed is `26C9:181A`'s CX): every `mov ah, imm; int 21h` and every `mov ax, imm` with an AH of
0x2A (date) or 0x2C (time), and the number of `int 21h` sites by their function. Dynamic: T323's new game (set A: ENGL-95.DAT, ONE player, Arsenal, ENGLAND)
in the Unicorn machine of runtime/emul run once for each declared DOS date with the same time (T404's base 10:00:00.00): the draws (count, sequence digest),
the digest of the data segment and the heap above it at week 0 (the stack, `SS:0` to the initial `SP`, left out), and every `int 21h` call of the run by
function (a census), with the caller of each AH 0x2A or 0x2C. The record holds counts, addresses and digests, never the bytes (rule 14). Captures take .cache/capture.lock.
"""
import argparse
import fcntl
import hashlib
import importlib.util
import json
import re
import struct
import subprocess
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CACHE = ROOT / ".cache"
sys.path[:0] = [str(ROOT / "runtime" / "emul"), str(ROOT / "runtime" / "driver"), str(ROOT / "tools" / "static"), str(ROOT / "tools" / "data")]
RECORD = HERE / "clock-r0001.json"
LOCK = CACHE / "capture.lock"
SCHEMA = "clock-readers/1"
TIME = (10, 0, 0, 0)
DATES = [      # (id, why, (year, month, day, weekday))
    ("d1", "the base date (T404)", (1995, 8, 1, 2)),
    ("d2", "the next day", (1995, 8, 2, 3)),
    ("d3", "a leap day", (1996, 2, 29, 4)),
    ("d4", "the last day of 1999", (1999, 12, 31, 5)),
    ("d5", "the first day of 2000", (2000, 1, 1, 6)),
    ("d6", "the base date with an inconsistent weekday", (1995, 8, 1, 5)),
]
STACK_TOP = 0x4000
MEM = 0xA0000


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def load_t323():
    sys.path.insert(0, str(ROOT / "runs" / "T323"))
    spec = importlib.util.spec_from_file_location("t323_run", ROOT / "runs/T323/run.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules["t323_run"] = mod
    spec.loader.exec_module(mod)
    return mod


def listing_census():
    """The `int 21h` sites of the committed listings by the function the listing's own comment gives, and the sites it cannot give (data lines holding `B4 xx CD 21`)."""
    code = ROOT / "static" / "1-0-exe" / "code"
    by_ah, unknown, blobs = Counter(), [], []
    for path in sorted(code.glob("seg_*.asm")):
        seg = path.name.split("_")[1]
        for line in path.read_text().splitlines():
            m = re.match(r"([0-9A-F]{4})\s+CD 21\s+int 0x21\s*; (.*)", line)
            if m:
                ah = re.search(r"AH=([0-9A-F]{2})", m.group(2))
                if ah:
                    by_ah[ah.group(1)] += 1
                else:
                    unknown.append(f"{seg}:{m.group(1)}")
                continue
            m = re.match(r"([0-9A-F]{4})\s+db ((?:[0-9A-F]{2} ?)+)", line)
            if m:
                data = bytes.fromhex(m.group(2).replace(" ", ""))
                for k in re.finditer(rb"\xcd\x21", data):
                    blobs.append({"at": f"{seg}:{m.group(1)}+{k.start():X}", "ah_before": f"{data[k.start() - 1]:02X}" if k.start() else None})
    return {"sites_by_ah": dict(sorted(by_ah.items())), "sites_without_ah": unknown, "sites_in_data_lines": blobs}


def image_scan():
    import unlzexe
    raw = (CACHE / "One-Nil96" / "1-0.EXE").read_bytes()
    un = unlzexe.unpack(raw)
    w = struct.unpack("<14H", un[:0x1C])
    mod = un[w[4] * 16:]
    find = lambda pat: [f"{m.start():X}" for m in re.finditer(pat, mod, re.S)]
    return {"unpacked_sha256": sha(un), "module_bytes": len(mod),
            "mov_ah_2A": find(rb"\xb4\x2a|\xc6\xc4\x2a"), "mov_ah_2C": find(rb"\xb4\x2c|\xc6\xc4\x2c"), "mov_ax_xx2A": find(rb"\xb8.\x2a"), "mov_ax_xx2C": find(rb"\xb8.\x2c"),
            "int_21": len(re.findall(rb"\xcd\x21", mod)), "int_1A": find(rb"\xcd\x1a")}


def one_run(t323, did, why, date):
    from unicorn import UC_HOOK_MEM_WRITE  # noqa: F401
    ng = t323.NewGame(t323.SETS[0])
    g, w = ng.g, ng.w
    g.clock = {"date": date, "time": TIME}
    ng.play()
    draws = [e for e in w.events if e["kind"] == "draw"]
    sequence = ";".join(f"{e['n']}:{e['seed_before']}:{e['value']}" for e in draws)
    ds, ss = g.DS * 16, g.reg("ss") * 16
    mem = bytes(g.mem(ds, MEM - ds))
    mem = mem[:ss - ds] + mem[ss - ds + STACK_TOP:] if ds <= ss < MEM else mem
    census = Counter()
    clock_calls = []
    for c in g.dos_calls:
        census[c["ah"]] += 1
        if c["ah"] in ("2A", "2C", 0x2A, 0x2C):
            clock_calls.append({"ah": c["ah"], "at": c.get("at")})
    return {"id": did, "why": why, "date": list(date), "time": list(TIME),
            "draws": {"count": len(draws), "sequence_sha256": sha(sequence.encode())},
            "memory_sha256": sha(mem), "memory_bytes": len(mem),
            "dos_calls": {str(k): v for k, v in sorted(census.items(), key=lambda kv: str(kv[0]))}, "clock_calls": clock_calls}


def run():
    if RECORD.exists():
        raise SystemExit(f"{RECORD.name} exists: records are never overwritten (rule 13)")
    t323 = load_t323()
    LOCK.parent.mkdir(exist_ok=True)
    with open(LOCK, "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        scan = image_scan()
        rows = []
        for did, why, date in DATES:
            print(f"  {did}: {date}", flush=True)
            rows.append(one_run(t323, did, why, date))
    rec = {"schema": SCHEMA, "code_commit": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(), "answers": "set A of runs/T323",
           "image_scan": scan, "listing_census": listing_census(), "rows": rows, "verdict": verdict(rows)}
    RECORD.write_text(json.dumps(rec, indent=1) + "\n")
    print("wrote", RECORD.name)
    verify(rec)


def verdict(rows):
    first = rows[0]
    return {"draws_equal": all(r["draws"] == first["draws"] for r in rows), "memory_equal": all(r["memory_sha256"] == first["memory_sha256"] for r in rows),
            "dos_calls_equal": all(r["dos_calls"] == first["dos_calls"] for r in rows), "date_calls": sum(1 for r in rows for c in r["clock_calls"] if str(c["ah"]).upper() == "2A"),
            "time_calls_per_run": sorted({sum(1 for c in r["clock_calls"] if str(c["ah"]).upper() == "2C") for r in rows})}


def verify(rec):
    where = "T432 FAILED: "
    if rec.get("schema") != SCHEMA or [r["id"] for r in rec["rows"]] != [d[0] for d in DATES]:
        raise SystemExit(where + "schema or dates differ")
    for r, (did, _, date) in zip(rec["rows"], DATES):
        if r["date"] != list(date) or r["time"] != list(TIME) or r["draws"]["count"] <= 0 or len(r["memory_sha256"]) != 64:
            raise SystemExit(where + f"{did}: a bad row")
    if rec["verdict"] != verdict(rec["rows"]):
        raise SystemExit(where + "the verdict is not the rows'")
    s, c = rec["image_scan"], rec["listing_census"]
    if s["mov_ah_2A"] or s["mov_ax_xx2A"] or s["int_1A"]:
        raise SystemExit(where + "a date reader or an int 1Ah appeared in the scan")
    if len(s["mov_ah_2C"]) != 1 or c["sites_by_ah"].get("2C") != 1 or c["sites_by_ah"].get("2A"):
        raise SystemExit(where + "the time is not read at exactly one site, or the date is read")
    if sum(c["sites_by_ah"].values()) + len(c["sites_without_ah"]) + len(c["sites_in_data_lines"]) < s["int_21"] - 2:
        raise SystemExit(where + "the listing census misses int 21h sites")


def check():
    rec = json.loads(RECORD.read_text())
    verify(rec)
    print(f"T432 ok: {len(rec['rows'])} dates, verdict {rec['verdict']}")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--run", action="store_true")
    p.add_argument("--check", action="store_true")
    a = p.parse_args()
    run() if a.run else check()


if __name__ == "__main__":
    main()
