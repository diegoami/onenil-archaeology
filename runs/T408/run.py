#!/usr/bin/env python3
"""T408: which routine writes the DS regions A4E8-A52B, D08D-D09E, D0D0-D0D2, D1D4-D1DB, DD5B-DD65, DE06-DE45 and E0DA-E0E4 during boot and load (A20)

    python3 runs/T408/run.py --run        append the record (refuses to overwrite: rule 13)
    python3 runs/T408/run.py --check      the record's consistency (public)

A cold start of the original in the Unicorn machine of runtime/emul: the unpacked `1-0.EXE` is loaded with its relocations at the title
state's load segment (the DOS memory is zeroed; the BIOS data and interrupt table are the title state's, the entries the game owns are
reset to the BIOS's), its entry run from the MZ header's CS:IP. Three phases: **boot** (the entry to the first key wait, the logo), **question**
(Return: the load question) and **load** (Y: the game `SAVE1` is loaded from the declared files and the main menu comes up). Every write of the
guest to the seven regions is caught by a Unicorn memory hook and attributed to the routine of the committed listing that holds the writing
instruction; the bytes that change without a guest write (the machine's own DOS services, `int 21h` AH 3Fh) are reported as service changes.
The record holds counts, offsets, decoded writer values and digests, never the bytes of the regions (rule 14). Captures take .cache/capture.lock.
"""
import argparse
import fcntl
import hashlib
import json
import os
import struct
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CACHE = ROOT / ".cache"
sys.path[:0] = [str(ROOT / "runtime" / "emul"), str(ROOT / "runtime" / "driver"), str(ROOT / "tools" / "static"), str(ROOT / "tools" / "data")]
RECORD = HERE / "regions-r0001.json"
LOCK = CACHE / "capture.lock"
SCHEMA = "boot-regions/1"
STATE = "bb28736b1ff8ab053834c4fa6f3deefb9ef3e2815867cddc2f7efbed48d576e9"      # runs/T323's title state (its interrupt table, BIOS data and ROM)
PACKED = "89ff9c5f238f24e81a0c2440a46cdd8997280a65fc3cc3d97cb9"      # prefix of the packed 1-0.EXE's sha256 (CLAUDE.md, listings)
REGIONS = [(0xA4E8, 0xA52B), (0xD08D, 0xD09E), (0xD0D0, 0xD0D2), (0xD1D4, 0xD1DB), (0xDD5B, 0xDD65), (0xDE06, 0xDE45), (0xE0DA, 0xE0E4)]
PHASES = [("boot", None), ("question", "Return"), ("load", "y")]
BIOS_ENTRIES = (0x00, 0x09, 0x1B, 0x23, 0x24, 0x3F)       # the vectors the runtime installs: reset to the BIOS's iret
STEPS = 400_000_000


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def name_of(a, b):
    return f"{a:04X}-{b:04X}"


def region_of(off, size=1):
    """The region a write of `size` bytes at `off` touches (the first of them), or None."""
    for a, b in REGIONS:
        if off <= b and off + size - 1 >= a:
            return name_of(a, b)
    return None


def cold_guest(files):
    import guest
    import savestate
    import unlzexe

    class ColdGuest(guest.Guest):
        def _int21(self, ah):
            if ah == 0x19:                      # the current drive: C (the guest does not model it)
                self.set_reg("ax", (self.reg("ax") & 0xFF00) | 2)
                return None
            return super()._int21(ah)

    raw = (CACHE / "One-Nil96" / "1-0.EXE").read_bytes()
    if not sha(raw).startswith(PACKED):
        raise SystemExit("the packed executable differs")
    un = unlzexe.unpack(raw)
    w = struct.unpack("<14H", un[:0x1C])
    module = bytearray(un[w[4] * 16:])
    path = next(p for p in sorted((CACHE / "states").rglob("*.sav")) if sha(p.read_bytes()) == STATE)
    st = savestate.Savestate(path.read_bytes())
    base = savestate.MEM_BASE
    load = st.program().load
    for i in range(w[3]):
        o, s = struct.unpack("<HH", un[w[12] + 4 * i:w[12] + 4 * i + 4])
        a = s * 16 + o
        module[a:a + 2] = struct.pack("<H", (struct.unpack("<H", module[a:a + 2])[0] + load) & 0xFFFF)
    mem = bytearray(st.mem[base:base + 0x110000])
    for i in BIOS_ENTRIES:
        mem[i * 4:i * 4 + 4] = struct.pack("<HH", 0xFF53, 0xF000)
    mem[0x600:0xA0000] = bytes(0xA0000 - 0x600)
    psp = (load - 0x10) * 16
    mem[psp:psp + 2] = b"\xcd\x20"
    mem[psp + 2:psp + 4] = struct.pack("<H", 0x9FFF)
    mem[psp + 0x80], mem[psp + 0x81] = 0, 0x0D
    mem[load * 16:load * 16 + len(module)] = module
    regs = dict(CS=load + w[11], IP=w[10], SS=load + w[7], SP=w[8], DS=load - 0x10, ES=load - 0x10, EFLAGS=0x202)
    return ColdGuest(memory=bytes(mem), load=load, regs=regs, files=files), sha(un)


def intr_callers(g):
    """The routine that called the interrupt thunk `26B8:00B2` (`Intr`, F367), by the number of DOS calls made before it: who asked for each DOS call."""
    asked = {}

    def hook(guest_):
        asked[len(guest_.dos_calls)] = guest_.image_address(guest_.stack_word(2), guest_.stack_word(0))
    g.code_hook("26B8:00B2", hook)
    return asked


def watch(g):
    from unicorn import UC_HOOK_MEM_WRITE
    import listing
    log = []
    base = g.DS * 16

    def hook(mu, access, address, size, value, user):
        off = address - base
        if region_of(off, size) is None:
            return
        where = g.where()
        seg, ip = (int(x, 16) for x in where.split(":"))
        start = listing.routine_of(seg, ip)
        log.append((off, size, value & ((1 << 8 * size) - 1), where, start))
    g.mu.hook_add(UC_HOOK_MEM_WRITE, hook, None, base + REGIONS[0][0] - 4, base + REGIONS[-1][1] + 2)
    return log


def snapshot(g):
    base = g.DS * 16
    return {name_of(a, b): bytes(g.mem(base + a, b - a + 1)) for a, b in REGIONS}


def service_changes(g, offsets, reads, asked):
    """The bytes that changed without a guest write: the DOS read (`int 21h` AH 3Fh) whose buffer holds them, with the routine that asked for it."""
    import listing
    out = defaultdict(list)
    base = g.DS * 16
    for off in offsets:
        for call in reads:
            lo = call["in"]["ds"] * 16 + call["in"]["dx"] - base
            n = call["result"]["ax"] if not call["result"]["carry"] else 0
            if lo <= off < lo + n:
                where = asked.get(call["index"], call["at"])
                seg, ip = (int(x, 16) for x in where.split(":"))
                start = listing.routine_of(seg, ip)
                out[("%04X:%04X" % start if start else "?")].append(off)
                break
        else:
            out["?"].append(off)
    return {r: [f"{o:04X}" for o in v] for r, v in sorted(out.items())}


def phase_record(name, key, g, log, before, after, calls, reads, asked):
    writers = defaultdict(lambda: defaultdict(lambda: {"writes": 0, "width": set(), "offsets": [0xFFFF, 0], "first": None, "last": None, "wrote_over": 0}))
    last_writer = {}
    for off, size, value, where, start in log:
        region = region_of(off, size)
        routine = "%04X:%04X" % start if start else "?"
        e = writers[region][routine]
        e["writes"] += 1
        e["width"].add(size)
        e["offsets"] = [min(e["offsets"][0], off), max(e["offsets"][1], off + size - 1)]
        if e["first"] is None:
            e["first"] = [off, value]
        e["last"] = [off, value]
        for k in range(size):
            last_writer[off + k] = routine
    regions = {}
    for a, b in REGIONS:
        region = name_of(a, b)
        changed = [a + i for i in range(b - a + 1) if before[region][i] != after[region][i]]
        by_writer = defaultdict(int)
        for off in changed:
            by_writer[last_writer.get(off, "service")] += 1
        regions[region] = {
            "writers": {r: {"writes": e["writes"], "widths": sorted(e["width"]), "offsets": [f"{e['offsets'][0]:04X}", f"{e['offsets'][1]:04X}"],
                            "first": [f"{e['first'][0]:04X}", e["first"][1]], "last": [f"{e['last'][0]:04X}", e["last"][1]]}
                        for r, e in sorted(writers.get(region, {}).items())},
            "changed_bytes": len(changed), "changed_by_last_writer": dict(sorted(by_writer.items())),
            "service_changes": service_changes(g, [off for off in changed if off not in last_writer], reads, asked),
            "sha256_before": sha(before[region]), "sha256_after": sha(after[region]),
        }
    return {"phase": name, "key": key, "stopped_at": g.where(), "writes_logged": len(log), "dos_calls": dict(sorted(calls.items())), "regions": regions}


def run():
    if RECORD.exists():
        raise SystemExit(f"{RECORD.name} exists: records are never overwritten (rule 13)")
    files = {n.upper(): (CACHE / "One-Nil96" / n).read_bytes() for n in os.listdir(CACHE / "One-Nil96")}
    LOCK.parent.mkdir(exist_ok=True)
    with open(LOCK, "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        g, unpacked = cold_guest(files)
        log = watch(g)
        asked = intr_callers(g)
        phases = []
        before = snapshot(g)
        for name, key in PHASES:
            log.clear()
            calls_before = len(g.dos_calls)
            
            if key:
                g.press(key)
            if not g.run(max_steps=STEPS):
                raise SystemExit(f"{name}: no key wait")
            after = snapshot(g)
            calls = defaultdict(int)
            for c in g.dos_calls[calls_before:]:
                calls[str(c.get("function", c.get("ah", "?")) if isinstance(c, dict) else c[0] if isinstance(c, (list, tuple)) else c)] += 1
            reads = [{**c, "index": i} for i, c in enumerate(g.dos_calls) if i >= calls_before and c["ah"] == "3F"]
            phases.append(phase_record(name, key, g, log, before, after, calls, reads, asked))
            print(f"  {name}: {len(log)} writes, stopped at {g.where()}", flush=True)
            before = after
        text = g.screen().text()
    rec = {"schema": SCHEMA, "code_commit": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
           "unpacked_sha256": unpacked, "title_state_sha256": STATE, "regions": [name_of(a, b) for a, b in REGIONS],
           "main_menu": "GAME NAME: SAVE1" in text and "PLAY NEXT GAME" in text, "phases": phases}
    RECORD.write_text(json.dumps(rec, indent=1) + "\n")
    print("wrote", RECORD.name)
    verify(rec)


def verify(rec):
    where = "T408 FAILED: "
    if rec.get("schema") != SCHEMA or rec["regions"] != [name_of(a, b) for a, b in REGIONS]:
        raise SystemExit(where + "schema or regions differ")
    if [p["phase"] for p in rec["phases"]] != [p[0] for p in PHASES] or not rec["main_menu"]:
        raise SystemExit(where + "the phases are not boot, question, load, or the load did not reach the main menu")
    for p in rec["phases"]:
        if set(p["regions"]) != set(rec["regions"]):
            raise SystemExit(where + f"{p['phase']}: the regions differ")
        for name, r in p["regions"].items():
            if sum(r["changed_by_last_writer"].values()) != r["changed_bytes"]:
                raise SystemExit(where + f"{p['phase']} {name}: the changed bytes are not all attributed")
            if sum(len(v) for v in r["service_changes"].values()) != r["changed_by_last_writer"].get("service", 0) + sum(v for k, v in r["changed_by_last_writer"].items() if k == "service") * 0:
                raise SystemExit(where + f"{p['phase']} {name}: the service changes are not the 'service' bytes")
            if (r["sha256_before"] == r["sha256_after"]) != (r["changed_bytes"] == 0):
                raise SystemExit(where + f"{p['phase']} {name}: the digests and the changed count disagree")
            for routine, w in r["writers"].items():
                if w["writes"] <= 0 or int(w["offsets"][0], 16) > int(w["offsets"][1], 16):
                    raise SystemExit(where + f"{p['phase']} {name} {routine}: a bad writer")


def check():
    rec = json.loads(RECORD.read_text())
    verify(rec)
    print(f"T408 ok: {len(rec['phases'])} phases, {len(rec['regions'])} regions")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--run", action="store_true")
    p.add_argument("--check", action="store_true")
    a = p.parse_args()
    run() if a.run else check()


if __name__ == "__main__":
    main()
