#!/usr/bin/env python3
"""T424: the full boot and save-load diff: which routine writes which byte of the data segment and the heap (Gates A and B, A20)

    python3 runs/T424/run.py --run        append the record (refuses to overwrite: rule 13)
    python3 runs/T424/run.py --check      the record's consistency (public)

The exhaustive form of T408 (F403). The cold start of the original in the Unicorn machine of runtime/emul (runs/T408's `cold_guest`: the unpacked `1-0.EXE`, the title
state's BIOS and interrupt table, the DOS memory zeroed) is run in the phases of T408 - **boot** (the entry to the first key wait), **question** (Return) and **load**
(Y: SAVE1 is read, the main menu comes up) - once for each save of the declared set (the default `SAVE1.1-0` of One-Nil 96 and the saves under `.cache/saves`, the
games of T43-T61). A memory-write hook sees every guest write above the data segment's start (the data segment and the heap; the stack segment is left out) and the
reads of `int 21h` AH 3Fh (the only DOS service that writes guest memory here) are logged with the file, the length, the destination and the asking routine. Each write
is attributed to the listing's routine that holds the writing instruction and to the array it hits: the heap block of a far pointer of the data segment (the pointers
as the phase ends: the arrays are allocated by the load), the data segment, or the heap outside the named blocks. The net change of a phase (a full diff of the first
640 KiB before and after) is attributed to the last toucher of each byte: a routine or a DOS read. The record holds counts, offsets (merged runs), decoded writer values
and digests of the runs and of the changed addresses, never the bytes of the data (rule 14). Captures take .cache/capture.lock.
"""
import argparse
import bisect
import fcntl
import hashlib
import importlib.util
import json
import os
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CACHE = ROOT / ".cache"
sys.path[:0] = [str(ROOT / "runtime" / "emul"), str(ROOT / "runtime" / "driver"), str(ROOT / "tools" / "static"), str(ROOT / "tools" / "data")]
RECORD = HERE / "saveload-r0002.json"
LOCK = CACHE / "capture.lock"
SCHEMA = "save-load-diff/1"
DEFAULT = "One-Nil96"
PHASES = [("boot", None), ("question", "Return"), ("load", "y")]
STEPS = 400_000_000
MEM = 0xA0000
STACK_TOP = 0x4000        # the initial SP of the cold start (SS = 403F)
BLOCKS = [              # (DS offset of the far pointer, name, count): the heap blocks the allocator wrapper `24BC:14DB` fills with `24BC:0222` at the boot (the call arguments: F419); a block is [start, start + count)
    (0xD08E, "screen_D08E", 4000), (0xD096, "screen_D096", 4000), (0xD7A6, "player_name_offsets", 7844), (0xD7AA, "player_block_a", 3921), (0xD7AE, "player_block_b", 3921),
    (0xD7B2, "club_names", 2816), (0xD7B6, "club_block_a", 176), (0xD7BA, "p8_player_records", 31368), (0xD7BE, "p15_player_records", 58815), (0xD7C2, "club_records", 10912),
    (0xD7C6, "block_D7C6", 2112), (0xD7CA, "calendar", 30624), (0xD7CE, "block_D7CE", 10208), (0xD7D2, "game_record", 247), (0xDCB6, "block_DCB6", 96), (0xDCBC, "block_DCBC", 1770),
    (0xDCC0, "block_DCC0", 8096), (0xDCC4, "block_DCC4", 188), (0xDCC8, "staff", 4004), (0xDCCC, "names_1001", 11011), (0xDCD0, "block_1001_b", 1001), (0xDCD4, "block_1001_a", 1001),
    (0xDCDC, "block_DCDC", 464), (0xDCE2, "ptr_DCE2", 18036), (0xD092, "screen_D092", 4000), (0xD7A2, "player_name_pool", 26073)]
MAX_RUNS = 12
ALL_RUNS = 64            # a row with up to this many runs lists them all; a longer one lists the first 12 and the digest of all


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def load_t408():
    spec = importlib.util.spec_from_file_location("t408_run", ROOT / "runs/T408/run.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules["t408_run"] = mod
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


def run_runs(runs):
    return {"runs": len(runs), "bytes": sum(b - a + 1 for a, b in runs), "first_runs": [[f"{a:X}", f"{b:X}"] for a, b in runs[:(ALL_RUNS if len(runs) <= ALL_RUNS else MAX_RUNS)]], "runs_sha256": sha(json.dumps(runs).encode())}


def saves():
    out = {DEFAULT: (CACHE / DEFAULT / "SAVE1.1-0")}
    for d in sorted(os.listdir(CACHE / "saves")):
        p = CACHE / "saves" / d / "SAVE1.1-0"
        if p.exists():
            out[d] = p
    return out


def capture(t408, name, savepath):
    """One cold start with `savepath` as SAVE1.1-0: the per-phase touches."""
    import listing
    from unicorn import UC_HOOK_MEM_WRITE
    from unicorn import x86_const as X
    files = {n.upper(): (CACHE / DEFAULT / n).read_bytes() for n in os.listdir(CACHE / DEFAULT)}
    files["SAVE1.1-0"] = savepath.read_bytes()
    g, unpacked = t408.cold_guest(files)
    ds = g.DS * 16
    ss = g.reg("ss") * 16
    stack_top = g.reg("sp")
    assert stack_top == STACK_TOP, hex(stack_top)
    # the stack proper is SS:0 to the initial SP (F419: the heap starts above it, inside the same 64 KiB window)
    asked = {"who": None}
    cs_r, ip_r = X.UC_X86_REG_CS, X.UC_X86_REG_IP
    st = {"writes": defaultdict(lambda: [0, set(), None, None]), "last": {}, "reads": []}

    def hook(uc, access, address, size, value, user):
        if ss <= address < ss + stack_top:
            return
        key = (uc.reg_read(cs_r), uc.reg_read(ip_r))
        e = st["writes"][key]
        e[0] += 1
        e[1].update(range(address, address + size))
        v = value & ((1 << 8 * size) - 1)
        if e[2] is None:
            e[2] = (address - ds, size, v)
        e[3] = (address - ds, size, v)
        for k in range(size):
            st["last"][address + k] = key
    g.mu.hook_add(UC_HOOK_MEM_WRITE, hook, None, ds, MEM)

    def intr(guest_):
        asked["who"] = guest_.image_address(guest_.stack_word(2), guest_.stack_word(0))
    g.code_hook("26B8:00B2", intr)
    inner = g._int21

    def int21(ah):
        if ah == 0x3F:
            hd = g.handles.get(g.reg("bx"))
            dest = g.reg("ds") * 16 + g.reg("dx")
            r = inner(ah)
            if hd is not None and not (g.reg("eflags") & 1):
                n = g.reg("ax")
                st["reads"].append({"file": hd[0], "bytes": n, "dest": dest, "asker": asked["who"]})
                for k in range(n):
                    st["last"][dest + k] = ("dos", len(st["reads"]) - 1)
            return r
        return inner(ah)
    g._int21 = int21

    before = bytes(g.mem(0, MEM))
    out = []
    for phase, key in PHASES:
        st["writes"].clear()
        st["last"].clear()
        st["reads"].clear()
        if key:
            g.press(key)
        ok = g.run(max_steps=STEPS)
        after = bytes(g.mem(0, MEM))
        pointers = {n: g.far(o) for o, n, c in BLOCKS}
        text = g.screen().text()
        out.append({"phase": phase, "key": key, "ok": bool(ok), "stopped_at": g.where(), "writes": {k: (v[0], v[1], v[2], v[3]) for k, v in st["writes"].items()},
                    "last": dict(st["last"]), "reads": list(st["reads"]), "before": before, "after": after, "pointers": pointers, "text": text})
        before = after
    return g, unpacked, out


def analyse(g, phase_data, name):
    import listing
    import numpy as np
    ds = g.DS * 16
    ss = g.reg("ss") * 16
    stack_top = STACK_TOP
    routine = {}

    def routine_of(cs, ip):
        k = (cs, ip)
        if k not in routine:
            start = listing.routine_of((cs - g.load) & 0xFFFF, ip)
            routine[k] = "%04X:%04X" % start if start else "?"
        return routine[k]
    res = []
    for p in phase_data:
        extents = sorted((p["pointers"][n], p["pointers"][n] + c, n) for o, n, c in BLOCKS if p["pointers"][n])
        starts = [e[0] for e in extents]

        def area_of(a):
            if ds <= a < ds + 0x10000:
                return "DS", ds
            i = bisect.bisect_right(starts, a) - 1
            if i >= 0 and a < extents[i][1]:
                return extents[i][2], extents[i][0]
            return "heap_other", ds + 0x10000
        rows = defaultdict(lambda: {"writes": 0, "bytes": set(), "first": None, "last": None})
        for (cs, ip), (n, addrs, first, last) in p["writes"].items():
            r = routine_of(cs, ip)
            by_area = defaultdict(set)
            for a in addrs:
                nm, base = area_of(a)
                by_area[(nm, base)].add(a - base)
            total = sum(len(v) for v in by_area.values())
            for (nm, base), offs in by_area.items():
                e = rows[(r, nm)]
                e["writes"] += round(n * len(offs) / total) if total else 0
                e["bytes"] |= offs
                if first and area_of(ds + first[0])[0] == nm and e["first"] is None:
                    e["first"] = [f"{first[0]:04X}", first[1], first[2]]
                if last and area_of(ds + last[0])[0] == nm:
                    e["last"] = [f"{last[0]:04X}", last[1], last[2]]
        writers = [{"routine": r, "array": nm, "writes": e["writes"], **run_runs(runs_of(e["bytes"])), "first": e["first"], "last": e["last"]} for (r, nm), e in sorted(rows.items())]
        a = np.frombuffer(p["before"], dtype=np.uint8)
        b = np.frombuffer(p["after"], dtype=np.uint8)
        changed = np.nonzero(a != b)[0]
        changed = [int(x) for x in changed if not (ss <= x < ss + stack_top)]
        by = defaultdict(lambda: defaultdict(set))
        outside = defaultdict(int)
        for addr in changed:
            if not (ds <= addr < MEM):
                outside["ivt" if addr < 0x400 else "bios_data" if addr < 0x600 else "below_data_segment"] += 1
                continue
            t = p["last"].get(addr)
            who = "?" if t is None else ("dos_read" if t[0] == "dos" else routine_of(*t))
            nm, base = area_of(addr)
            by[(who, nm)][0].add(addr - base)
        net = [{"routine": who, "array": nm, **run_runs(runs_of(v[0]))} for (who, nm), v in sorted(by.items())]
        reads = defaultdict(lambda: {"reads": 0, "bytes": 0, "addresses": set()})
        for rd in p["reads"]:
            seg, off = (int(x, 16) for x in rd["asker"].split(":")) if rd["asker"] else (0, 0)
            start = listing.routine_of(seg, off) if rd["asker"] else None
            nm, base = area_of(rd["dest"])
            e = reads[(rd["file"], "%04X:%04X" % start if start else "?", nm)]
            e["reads"] += 1
            e["bytes"] += rd["bytes"]
            e["addresses"].update(range(rd["dest"] - base, rd["dest"] - base + rd["bytes"]))
        rd_rows = [{"file": f, "asker": who, "array": nm, "reads": e["reads"], "bytes": e["bytes"], **run_runs(runs_of(e["addresses"]))} for (f, who, nm), e in sorted(reads.items())]
        unattributed = sum(1 for x in changed if ds <= x < MEM and p["last"].get(x) is None)
        res.append({"phase": p["phase"], "key": p["key"], "ok": p["ok"], "stopped_at": p["stopped_at"], "changed_bytes": len(changed), "unattributed_changed_bytes": unattributed,
                    "changed_outside_hook": dict(sorted(outside.items())), "changed_sha256": sha(json.dumps(changed).encode()),
                    "pointers": {n: (f"{v:X}" if v else None) for n, v in p["pointers"].items()}, "writers": writers, "net": net, "dos_reads": rd_rows,
                    "main_menu": "GAME NAME" in p["text"] and "PLAY NEXT GAME" in p["text"]})
    return res


def run():
    if RECORD.exists():
        raise SystemExit(f"{RECORD.name} exists: records are never overwritten (rule 13)")
    t408 = load_t408()
    LOCK.parent.mkdir(exist_ok=True)
    runs = {}
    unpacked = None
    with open(LOCK, "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        for name, path in saves().items():
            g, unpacked, data = capture(t408, name, path)
            runs[name] = {"save_sha256": sha(path.read_bytes()), "save_bytes": path.stat().st_size, "phases": analyse(g, data, name)}
            ld = runs[name]["phases"][2]
            print(f"  {name}: load ok={ld['ok']} menu={ld['main_menu']} changed={ld['changed_bytes']} writers={len(ld['writers'])}", flush=True)
    rec = {"schema": SCHEMA, "code_commit": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(), "unpacked_sha256": unpacked,
           "default": DEFAULT, "saves": runs}
    RECORD.write_text(json.dumps(rec, indent=1) + "\n")
    print("wrote", RECORD.name)
    verify(rec)


def verify(rec):
    where = "T424 FAILED: "
    if rec.get("schema") != SCHEMA or rec["default"] not in rec["saves"]:
        raise SystemExit(where + "schema or default save differ")
    for name, s in rec["saves"].items():
        if [p["phase"] for p in s["phases"]] != [p[0] for p in PHASES]:
            raise SystemExit(where + f"{name}: the phases differ")
        for p in s["phases"]:
            if p["unattributed_changed_bytes"] != 0:
                raise SystemExit(where + f"{name} {p['phase']}: changed bytes without a toucher")
            if sum(r["bytes"] for r in p["net"]) + sum(p["changed_outside_hook"].values()) != p["changed_bytes"]:
                raise SystemExit(where + f"{name} {p['phase']}: the net rows do not add up to the changed bytes")
            for r in p["writers"] + p["net"] + p["dos_reads"]:
                if r["runs"] <= 0 or len(r["first_runs"]) != (r["runs"] if r["runs"] <= ALL_RUNS else MAX_RUNS) or r["bytes"] <= 0:
                    raise SystemExit(where + f"{name} {p['phase']}: a bad row {r}")
    counts = {n: c for o, n, c in BLOCKS}
    for name, s in rec["saves"].items():            # the boot's fill of each block is its whole extent: the count of the allocator's FillChar call
        fills = {r["array"]: r["bytes"] for r in s["phases"][0]["writers"] if r["routine"] == "24BC:0222" and r["array"] != "DS"}
        if fills != {n: c for n, c in counts.items() if n != "player_name_pool"}:
            raise SystemExit(where + f"{name}: the boot's fills are not the blocks' extents")
    a = rec["saves"][rec["default"]]["phases"][:2]
    for name, s in rec["saves"].items():            # the boot and the question do not depend on the save
        if [p["changed_sha256"] for p in s["phases"][:2]] != [p["changed_sha256"] for p in a]:
            raise SystemExit(where + f"{name}: the boot or the question differs from the default's")
    if not rec["saves"][rec["default"]]["phases"][2]["main_menu"]:
        raise SystemExit(where + "the default save did not reach the main menu")


def check():
    rec = json.loads(RECORD.read_text())
    verify(rec)
    print(f"T424 ok: {len(rec['saves'])} saves")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--run", action="store_true")
    p.add_argument("--check", action="store_true")
    a = p.parse_args()
    run() if a.run else check()


if __name__ == "__main__":
    main()
