#!/usr/bin/env python3
"""T428: the mode byte of `0AB9:0207` (DS:D0C0 points at block_DCC0[0x17]): who writes it and what `020F` reads over a whole week, for each save (F423; lane M of onenil's Gate B)

    python3 runs/T428/run.py --run [--jobs 3]   one record per save not yet recorded, three at a time (resumable: a save with a record is skipped; records are never overwritten, rule 13)
    python3 runs/T428/run.py --check               the records' consistency (public: no originals)

`0AB9:86E9` sets the far pointer DS:D0C0 := the word DCC0 + 0x17 (F321 item 3) and `0AB9:0207` reads the byte it points at (`les di, [D0C0]; mov al, es:[di]` at `020F`) to choose a
rule; the byte is block_DCC0[0x17] (F419: the block at DCC0 = linear 6E728, 8,096 bytes, so the byte is at 6E73F). For each save of the corpus (the shipped `SAVE1.1-0` of
One-Nil 96 and the 15 of `.cache/saves`, T43-T61) the differential oracle (runtime/emul/oracle.py: the pinned post-load state with the save injected, F160) plays the week from PLAY NEXT GAME
to the main menu after it, with four things recorded over the whole week: every guest write that touches the byte (writer routine, value); every execution of `020F` (the value read and the
pointer's linear address); every DOS read or other host write (`Guest.put`: the `int 21h` AH 3Fh read) that lands on the byte; and the entries of `86E9` and `03BB`. A week the oracle cannot finish (a screen
that needs an input it does not give, `oracle.NeedsInput`) is recorded as it stands, with the reason. The records hold counts, addresses and decoded values, never the bytes of a save or a block (rule 14).
Captures take .cache/capture.lock (rule 18).
"""
import argparse
import fcntl
import hashlib
import json
import os
import subprocess
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CACHE = ROOT / ".cache"
sys.path[:0] = [str(ROOT / "runtime" / "emul"), str(ROOT / "runtime" / "driver"), str(ROOT / "tools" / "static"), str(ROOT / "tools" / "data")]
LOCK = CACHE / "capture.lock"
SCHEMA = "d0c0-mode-byte/1"
SAVES = ["One-Nil96", "cup-winner", "interrupted-week-file", "league-four-reloaded", "league-one-verified", "league10", "league12-cup-qf", "league16", "league24", "league8",
         "new-season", "post-league30", "post-league30-t115", "post-league30-t116", "post-purchase-t126", "pre-league28"]
BLOCK_POINTER = 0xDCC0          # DS:DCC0, the far pointer of block_DCC0
BYTE_OFFSET = 0x17
WATCH = 144042 + 0xF2           # the save's byte R32 +0xF2: Watch match
READ_AT, ENTRY_86E9, ENTRY_03BB = "0AB9:020F", "0AB9:86E9", "0AB9:03BB"


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def path_of(name):
    return CACHE / "One-Nil96" / "SAVE1.1-0" if name == "One-Nil96" else CACHE / "saves" / name / "SAVE1.1-0"


def record_path(name):
    return HERE / f"week-{name}-r0001.json"


def capture(name):
    import listing
    import oracle
    from unicorn import UC_HOOK_MEM_WRITE
    from unicorn import x86_const as X
    raw = path_of(name).read_bytes()
    o = oracle.Oracle(raw)
    g = o.g
    target = g.far(BLOCK_POINTER) + BYTE_OFFSET
    initial = g.mem(target, 1)[0]
    cs_r, ip_r = X.UC_X86_REG_CS, X.UC_X86_REG_IP
    writes, reads, pointers = Counter(), Counter(), Counter()
    order = []                                        # the first 40 events in order: ["w"|"r"|"p", detail]
    counts = Counter()
    state = {"in_03bb": False, "first_after_03bb": None}

    def routine(cs, ip):
        start = listing.routine_of((cs - g.load) & 0xFFFF, ip)
        return "%04X:%04X" % start if start else "?"

    def on_write(uc, access, address, size, value, user):
        if address <= target < address + size:
            who = routine(uc.reg_read(cs_r), uc.reg_read(ip_r))
            v = (value >> (8 * (target - address))) & 0xFF
            writes[(who, v)] += 1
            if len(order) < 40:
                order.append(["w", who, v])
    g.mu.hook_add(UC_HOOK_MEM_WRITE, on_write, None, target - 3, target + 1)

    def on_read(gu):
        p = g.far(0xD0C0)
        v = g.mem(p, 1)[0] if p else None
        counts["reads"] += 1
        reads[v] += 1
        pointers[p] += 1
        if state["in_03bb"] and state["first_after_03bb"] is None:
            state["first_after_03bb"] = {"value": v, "pointer": p, "draws": o.w.draws}
        if len(order) < 40:
            order.append(["r", v, p])
    g.code_hook(READ_AT, on_read)

    def on_03bb(gu):
        counts["03bb"] += 1
        state["in_03bb"] = True
    g.code_hook(ENTRY_03BB, on_03bb)
    beat = {"t": time.time(), "n": 0}

    def on_tick(gu):                    # a heartbeat: the match tick `7A02` (F391), every 60 s of wall time
        beat["n"] += 1
        if time.time() - beat["t"] > 60:
            beat["t"] = time.time()
            print(f"    ... {name}: {beat['n']} ticks, {counts['reads']} reads of 020F, draws {o.w.draws}", flush=True)
    g.code_hook("0AB9:7A02", on_tick)

    def on_86e9(gu):
        counts["86e9"] += 1
        if len(order) < 40:
            order.append(["e86", o.w.draws])
    g.code_hook(ENTRY_86E9, on_86e9)
    puts = []
    put = g.put

    def watched_put(address, data):
        data = bytes(data)
        if address <= target < address + len(data):
            puts.append({"at": f"{address:X}", "length": len(data), "caller": str(g.where()), "asked": None})
            if len(order) < 40:
                order.append(["p", len(data)])
        return put(address, data)
    g.put = watched_put
    week_before = o.image()[oracle.WEEK]
    started = time.time()
    ended, error = "main menu", None
    info = None
    try:
        _, info = o.week()
    except oracle.NeedsInput as e:
        ended, error = "needs input", str(e)
    except Exception as e:  # noqa: BLE001
        ended, error = "error", f"{type(e).__name__}: {e}"[:200]
    final = g.mem(target, 1)[0]
    return {
        "save": name, "save_sha256": sha(raw), "save_bytes": len(raw), "watch_match": raw[WATCH], "week_before": week_before, "week_after": o.image()[oracle.WEEK],
        "ended": ended, "stopped_on": error, "draws": o.w.draws, "key_waits": info["key_waits"] if info else None, "seconds": round(time.time() - started),
        "byte": {"address": f"{target:X}", "block_start": f"{g.far(BLOCK_POINTER):X}", "offset": BYTE_OFFSET, "after_the_load": initial, "at_the_end": final},
        "writes": {"count": sum(writes.values()), "by_writer_and_value": [{"routine": r, "value": v, "writes": n} for (r, v), n in sorted(writes.items())]},
        "reads_020F": {"count": counts["reads"], "values": {str(k): n for k, n in sorted(reads.items(), key=lambda kv: str(kv[0]))},
                       "pointers": {(f"{k:X}" if k else "0"): n for k, n in sorted(pointers.items(), key=lambda kv: kv[0] or 0)}, "first_after_03bb": state["first_after_03bb"]},
        "host_writes_on_the_byte": {"count": len(puts), "first": puts[:5]},
        "entries": {"86E9": counts["86e9"], "03BB": counts["03bb"]},
        "first_events": order,
    }


def record_one(name):
    rec = capture(name)
    rec = {"schema": SCHEMA, "code_commit": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(), **rec}
    verify_one(rec)
    record_path(name).write_text(json.dumps(rec, indent=1) + "\n")
    print(f"  {name}: {rec['ended']} week {rec['week_before']}->{rec['week_after']} reads {rec['reads_020F']['count']} writes {rec['writes']['count']} puts {rec['host_writes_on_the_byte']['count']} ({rec['seconds']} s)", flush=True)


def run(only, jobs):
    """The parent holds the capture lock for the whole run; its `jobs` workers (one process per save: a week is hours of CPU in the Unicorn machine) run inside it and take none."""
    LOCK.parent.mkdir(exist_ok=True)
    with open(LOCK, "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        todo = [n for n in SAVES if (not only or n == only) and not record_path(n).exists()]
        running = []
        while todo or running:
            while todo and len(running) < jobs:
                n = todo.pop(0)
                running.append((n, subprocess.Popen([sys.executable, "-u", str(HERE / "run.py"), "--worker", n])))
            time.sleep(5)
            running = [(n, p) for n, p in running if p.poll() is None]


def verify_one(rec):
    where = f"T428 FAILED ({rec.get('save')}): "
    if rec.get("schema") != SCHEMA or rec["ended"] not in ("main menu", "needs input", "error"):
        raise SystemExit(where + "schema or end differ")
    if rec["byte"]["address"] != f"{int(rec['byte']['block_start'], 16) + BYTE_OFFSET:X}":
        raise SystemExit(where + "the byte is not the block's 0x17")
    r = rec["reads_020F"]
    if sum(r["values"].values()) != r["count"] or sum(r["pointers"].values()) != r["count"]:
        raise SystemExit(where + "the reads are not the values' and pointers' sums")
    if sum(w["writes"] for w in rec["writes"]["by_writer_and_value"]) != rec["writes"]["count"]:
        raise SystemExit(where + "the writes are not the rows' sum")
    if rec["ended"] == "main menu" and (rec["week_after"] != rec["week_before"] + 1 or rec["stopped_on"]):
        raise SystemExit(where + "a finished week must advance the week and not stop")
    if rec["ended"] != "main menu" and not rec["stopped_on"]:
        raise SystemExit(where + "an unfinished week must say why")
    if rec["entries"]["86E9"] < 0 or rec["host_writes_on_the_byte"]["count"] < len(rec["host_writes_on_the_byte"]["first"]):
        raise SystemExit(where + "bad counts")


def check():
    recs = []
    for name in SAVES:
        p = record_path(name)
        if not p.exists():
            raise SystemExit(f"T428 FAILED: no record for {name}")
        rec = json.loads(p.read_text())
        if rec["save"] != name:
            raise SystemExit(f"T428 FAILED: {p.name} is not {name}")
        verify_one(rec)
        recs.append(rec)
    print(f"T428 ok: {len(recs)} saves, {sum(r['ended'] == 'main menu' for r in recs)} finished weeks")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--run", action="store_true")
    p.add_argument("--only")
    p.add_argument("--jobs", type=int, default=3)
    p.add_argument("--worker")
    p.add_argument("--check", action="store_true")
    a = p.parse_args()
    if a.worker:
        record_one(a.worker)
    elif a.run:
        run(a.only, a.jobs)
    else:
        check()


if __name__ == "__main__":
    main()
