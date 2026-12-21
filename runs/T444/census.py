#!/usr/bin/env python3
"""T444: what the stubbed callees really do: a census of the real callees of the stub-based models T352-T456, run in place in the Unicorn machine (Gate B, A12)

    python3 runs/T444/census.py --run [--scenario NAME]   append one record per scenario not yet recorded (resumable; records are never overwritten, rule 13)
    python3 runs/T444/census.py --check                   the records' consistency (public: no originals)
    python3 runs/T444/census.py --list                    the scenarios

The machine-code tasks T352-T456 run a routine as machine code with its callees replaced by stubs (`ret n` at the entry, the words read recorded, AX answered from a script). Each stub
assumes four things about the real callee: (1) it pops `n` bytes, (2) the answer is AX, (3) it changes no memory the model does not name, (4) nothing else of it matters. Here the callees run
for real, in whole weeks, new games and loads of the original's own program; for each stubbed routine (`STUBBED`: the `STUBS` tables of the oracles of those tasks, 107 addresses) the census
sees, with code hooks at its entry and at the return address of each call to it (all `call` instructions of the committed listings) and a memory-write hook over the data segment and the heap
(the stack, `SS:0` to the initial `SP`, left out): the number of calls, the bytes the stack pops at the return (the stub's `n`), AX and DX at the return (the answer, and whether its AH is
dirty: a caller that pushes AX then pushes a stale AH), and the bytes written (by the callee and the routines it calls, innermost stubbed frame) by array: changed and unchanged bytes, runs and a digest.
Scenarios: `load-<save>` (cold start to the main menu, T408's machine: 16 saves), `week-<save>` (the differential oracle's first week from the save, Watch match off, T160),
`newgame` (T323's set A to week 0) and, last, `week-watch-on` (the shipped save with Watch match on: the whole shown match, hours). The record holds counts, addresses and digests, never bytes (rule 14).
Runs take .cache/capture.lock (rule 18).
"""
import argparse
import bisect
import fcntl
import hashlib
import importlib.util
import json
import os
import re
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CACHE = ROOT / ".cache"
sys.path[:0] = [str(ROOT / "runtime" / "emul"), str(ROOT / "runtime" / "driver"), str(ROOT / "tools" / "static"), str(ROOT / "tools" / "data")]
LOCK = CACHE / "capture.lock"
SCHEMA = "stub-census/1"
CODE = ROOT / "static" / "1-0-exe" / "code"
SAVES = ["One-Nil96", "cup-winner", "interrupted-week-file", "league-four-reloaded", "league-one-verified", "league10", "league12-cup-qf", "league16", "league24", "league8",
         "new-season", "post-league30", "post-league30-t115", "post-league30-t116", "post-purchase-t126", "pre-league28"]
STACK_TOP = 0x4000          # SS:0 to the initial SP is the stack; the heap starts above it (F419)
MEM = 0xA0000
MAX_RUNS = 12
BLOCKS = [      # (DS offset of the far pointer, name, length): the 26 heap blocks of F419
    (0xD08E, "screen_D08E", 4000), (0xD096, "screen_D096", 4000), (0xD7A6, "player_name_offsets", 7844), (0xD7AA, "player_block_a", 3921), (0xD7AE, "player_block_b", 3921),
    (0xD7B2, "club_names", 2816), (0xD7B6, "club_block_a", 176), (0xD7BA, "p8_player_records", 31368), (0xD7BE, "p15_player_records", 58815), (0xD7C2, "club_records", 10912),
    (0xD7C6, "block_D7C6", 2112), (0xD7CA, "calendar", 30624), (0xD7CE, "block_D7CE", 10208), (0xD7D2, "game_record", 247), (0xDCB6, "block_DCB6", 96), (0xDCBC, "block_DCBC", 1770),
    (0xDCC0, "block_DCC0", 8096), (0xDCC4, "block_DCC4", 188), (0xDCC8, "staff", 4004), (0xDCCC, "names_1001", 11011), (0xDCD0, "block_1001_b", 1001), (0xDCD4, "block_1001_a", 1001),
    (0xDCDC, "block_DCDC", 464), (0xDCE2, "ptr_DCE2", 18036), (0xD092, "screen_D092", 4000), (0xD7A2, "player_name_pool", 26073)]
STUBBED = {     # routine: {task: [name, the bytes the stub pops, the words it records, far]} (the STUBS tables of the oracles of T356, T364, T380 ... T456, as they stand on their branches)
    "06E8:2B23": {"T456": ["2B23", 4, 2, False]},
    "06E8:2FB1": {"T392": ["2FB1", 10, 5, False]},
    "0AB9:03BB": {"T452": ["03BB", 0, 0, False]},
    "0AB9:0B53": {"T452": ["0B53", 0, 0, False]},
    "0AB9:1CA1": {"T396": ["1CA1", 4, 2, True], "T400": ["1CA1", 4, 2, True]},
    "0AB9:1CBB": {"T400": ["1CBB", 4, 2, True]},
    "0AB9:1CD6": {"T396": ["1CD6", 0, 0, False]},
    "0AB9:1DB7": {"T400": ["1DB7", 2, 1, False]},
    "0AB9:1DE2": {"T400": ["1DE2", 2, 1, False]},
    "0AB9:1E28": {"T400": ["1E28", 6, 3, True]},
    "0AB9:1ECC": {"T396": ["1ECC", 4, 2, True]},
    "0AB9:1FB6": {"T396": ["1FB6", 4, 2, True]},
    "0AB9:207F": {"T396": ["207F", 6, 3, True]},
    "0AB9:20F5": {"T400": ["20F5", 6, 3, True]},
    "0AB9:21D7": {"T396": ["21D7", 0, 0, False]},
    "0AB9:46D4": {"T396": ["46D4", 0, 0, False]},
    "0AB9:4DFF": {"T396": ["4DFF", 4, 2, True]},
    "0AB9:5A56": {"T400": ["5A56", 0, 0, False]},
    "0AB9:5B21": {"T400": ["5B21", 0, 0, False]},
    "0AB9:6305": {"T400": ["6305", 2, 1, False]},
    "0AB9:6489": {"T400": ["6489", 2, 1, False]},
    "0AB9:67D0": {"T400": ["67D0", 8, 4, True]},
    "0AB9:6935": {"T400": ["6935", 2, 1, False]},
    "0AB9:69B8": {"T400": ["69B8", 0, 0, False]},
    "0AB9:72BB": {"T396": ["72BB", 4, 2, True]},
    "0AB9:7423": {"T396": ["7423", 4, 2, True]},
    "0AB9:78B7": {"T396": ["78B7", 0, 0, False]},
    "0AB9:79ED": {"T396": ["79ED", 0, 0, False]},
    "0AB9:95B3": {"T440": ["95B3", 2, 1, True]},
    "0AB9:9882": {"T448": ["9882", 6, 3, True]},
    "0AB9:99C4": {"T380": ["99C4", 4, 2, False]},
    "0AB9:9A67": {"T448": ["9A67", 4, 2, False]},
    "0AB9:9B42": {"T380": ["9B42", 2, 1, False]},
    "0AB9:A94B": {"T400": ["A94B", 10, 5, False]},
    "0AB9:D5D6": {"T452": ["D5D6", 2, 1, False]},
    "0AB9:DB68": {"T452": ["DB68", 0, 0, False]},
    "1998:00AB": {"T452": ["00AB", 0, 0, True]},
    "1998:0273": {"T388": ["0273", 4, 2, True]},
    "1998:02DF": {"T388": ["02DF", 4, 2, True]},
    "1998:0338": {"T388": ["0338", 0, 0, False]},
    "1998:039A": {"T388": ["039A", 0, 0, False]},
    "1998:03DB": {"T388": ["03DB", 8, 4, False]},
    "1998:0A16": {"T396": ["0A16", 4, 2, True]},
    "1998:12BE": {"T364": ["1998:12BE", 2, 1, True]},
    "1998:1394": {"T400": ["1394", 2, 1, True]},
    "1998:14A5": {"T364": ["1998:14A5", 4, 2, False]},
    "1998:154E": {"T364": ["1998:154E", 4, 2, False]},
    "1B55:0055": {"T356": ["1B55:0055", 4, 2, False]},
    "1B55:013C": {"T356": ["1B55:013C", 0, 0, False]},
    "1B55:05D8": {"T356": ["1B55:05D8", 2, 1, False]},
    "1B55:0E7A": {"T384": ["0E7A", 2, 1, True], "T392": ["0E7A", 2, 1, True], "T400": ["0E7A", 2, 1, True], "T456": ["0E7A", 2, 1, True]},
    "1B55:0EE3": {"T440": ["0EE3", 6, 3, True]},
    "1B55:0F3B": {"T440": ["0F3B", 6, 3, True]},
    "1B55:3B02": {"T440": ["3B02", 6, 3, True]},
    "1B55:3B99": {"T392": ["3B99", 10, 5, True]},
    "1B55:3C82": {"T392": ["3C82", 0, 0, False]},
    "1B55:3CE5": {"T392": ["3CE5", 6, 3, False]},
    "1B55:44DC": {"T388": ["44DC", 2, 3, True], "T440": ["44DC", 2, 3, True]},
    "1B55:4B4A": {"T380": ["4B4A", 4, 2, True], "T448": ["4B4A", 4, 2, True]},
    "1B55:4E0C": {"T440": ["4E0C", 2, 1, True]},
    "1B55:4F05": {"T448": ["4F05", 2, 1, True]},
    "1B55:4F89": {"T380": ["4F89", 2, 1, True], "T448": ["4F89", 2, 1, True]},
    "1B55:500B": {"T448": ["500B", 8, 4, True]},
    "1B55:5284": {"T456": ["5284", 2, 1, True]},
    "1B55:535B": {"T456": ["535B", 2, 1, True]},
    "1B55:53C6": {"T400": ["53C6", 2, 1, True], "T440": ["53C6", 2, 1, True]},
    "1B55:53FB": {"T380": ["53FB", 2, 1, True], "T384": ["53FB", 2, 1, True], "T456": ["53FB", 2, 1, True]},
    "1B55:5B7E": {"T456": ["5B7E", 2, 1, False]},
    "1B55:5C2F": {"T456": ["5C2F", 2, 1, False]},
    "1B55:5C6E": {"T388": ["5C6E", 6, 3, True]},
    "1B55:5E5C": {"T456": ["5E5C", 0, 0, False]},
    "1B55:6557": {"T456": ["6557", 2, 1, True]},
    "1B55:724A": {"T388": ["724A", 4, 2, True], "T440": ["724A", 4, 2, True]},
    "1B55:7777": {"T384": ["7777", 6, 3, True]},
    "232A:00D5": {"T440": ["00D5", 6, 3, True]},
    "232A:022E": {"T452": ["022E", 0, 0, True]},
    "232A:0256": {"T452": ["0256", 0, 0, True]},
    "232A:0283": {"T388": ["0283", 12, 6, True]},
    "232A:030C": {"T388": ["030C", 14, 7, True]},
    "232A:039D": {"T388": ["039D", 12, 6, True], "T440": ["039D", 12, 6, True]},
    "232A:041B": {"T388": ["041B", 14, 7, True], "T440": ["041B", 14, 7, True], "T452": ["041B", 14, 7, True]},
    "232A:0507": {"T356": ["232A:0507", 14, 7, True]},
    "232A:052F": {"T388": ["052F", 8, 4, True], "T440": ["052F", 8, 4, True]},
    "232A:076D": {"T364": ["232A:076D", 2, 1, True], "T392": ["076D", 2, 1, True], "T440": ["076D", 2, 1, True], "T456": ["076D", 2, 1, True]},
    "232A:0795": {"T440": ["0795", 4, 2, True]},
    "232A:07C9": {"T388": ["07C9", 4, 4, True], "T452": ["07C9", 4, 5, True]},
    "232A:099B": {"T388": ["099B", 0, 0, True], "T440": ["099B", 0, 0, True], "T452": ["099B", 0, 0, True]},
    "232A:1208": {"T356": ["232A:1208", 6, 3, True]},
    "24BC:01C2": {"T440": ["01C2", 10, 5, True]},
    "24BC:0222": {"T456": ["0222", 8, 4, True]},
    "24BC:0259": {"T440": ["0259", 4, 2, True]},
    "24BC:048C": {"T452": ["048C", 10, 5, True]},
    "24BC:0568": {"T440": ["0568", 0, 0, True]},
    "24BC:0598": {"T440": ["0598", 0, 0, True]},
    "24BC:0C58": {"T452": ["0C58", 0, 0, True]},
    "24BC:0CDC": {"T440": ["0CDC", 6, 3, True]},
    "24BC:0D1C": {"T456": ["0D1C", 2, 1, True]},
    "24BC:0D3F": {"T400": ["0D3F", 0, 0, True]},
    "24BC:1054": {"T356": ["24BC:1054", 0, 0, True]},
    "24BC:1485": {"T356": ["24BC:1485", 6, 3, True]},
    "26C9:0116": {"T452": ["0116", 0, 0, True]},
    "26C9:0A12": {"T388": ["0A12", 10, 5, True], "T440": ["0A12", 10, 5, True]},
    "26C9:0BD2": {"T388": ["0BD2", 4, 2, True], "T452": ["0BD2", 4, 5, True]},
    "26C9:0BFE": {"T396": ["0BFE", 8, 4, True], "T456": ["0BFE", 8, 4, True]},
    "26C9:0C6F": {"T388": ["0C6F", 2, 4, True], "T396": ["0C6F", 2, 3, True], "T440": ["0C6F", 2, 4, True], "T456": ["0C6F", 2, 3, True]},
    "26C9:0D94": {"T440": ["0D94", 2, 3, True]},
    "26C9:1986": {"T452": ["1986", 2, 1, True]},
}


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def runs_of(addresses):
    out = []
    for a in sorted(addresses):
        if out and a == out[-1][1] + 1:
            out[-1][1] = a
        else:
            out.append([a, a])
    return out


def call_sites():
    """{callee 'SEG:OFF': [(return address 'SEG:OFF', call 'SEG:OFF')]}: every call instruction of the listings that targets a stubbed routine (far `9A`, near `E8` in the same segment)."""
    targets = {tuple(r.split(":")): r for r in STUBBED}
    sites = defaultdict(list)
    for path in sorted(CODE.glob("seg_*.asm")):
        seg = path.name.split("_")[1]
        for line in path.read_text().splitlines():
            m = re.match(r"([0-9A-F]{4})  ((?:[0-9A-F]{2} )+)\s*call (far )?(?:([0-9A-F]{4}):)?(0x[0-9a-f]+|[0-9A-F]{4})\s*$", line)
            if not m:
                continue
            at, raw, far, tseg, toff = int(m.group(1), 16), m.group(2).split(), m.group(3), m.group(4), int(m.group(5), 16 if not m.group(5).startswith("0x") else 16)
            key = (tseg if far else seg, f"{toff:04X}")
            if key in targets:
                sites[targets[key]].append((f"{seg}:{at + len(raw):04X}", f"{seg}:{at:04X}"))
    return dict(sites)


class Census:
    def __init__(self, g, label):
        import listing
        from unicorn import UC_HOOK_MEM_WRITE
        self.g, self.label = g, label
        self.listing = listing
        self.ds = g.DS * 16
        self.ss = g.reg("ss") * 16
        self.frames = []
        self.stat = {r: {"calls": 0, "unmatched_exits": 0, "unwound": 0, "pruned": 0, "pops": Counter(), "ax": Counter(), "ah_dirty": 0, "dx": Counter(), "changed": defaultdict(set),
                         "same": Counter(), "writes": 0, "nested_max": 0} for r in STUBBED}
        self.ptr = {}
        starts = []
        for o, n, c in BLOCKS:
            p = g.far(o)
            if p:
                starts.append((p, p + c, n))
        self.extents = sorted(starts)
        self.starts = [e[0] for e in self.extents]
        sites = call_sites()
        for r, entries in STUBBED.items():
            far = any(v[3] for v in entries.values())
            g.code_hook(r, lambda gu, r=r, far=far: self.enter(r, far))
        seen = set()
        for r, rows in sites.items():
            for ret, call in rows:
                if (r, ret) not in seen:
                    seen.add((r, ret))
                    g.code_hook(ret, lambda gu, r=r, ret=ret: self.leave(r, ret))
        g.mu.hook_add(UC_HOOK_MEM_WRITE, self.on_write, None, self.ds, MEM)
        self.sites = sites

    def prune(self, sp):
        """A frame is over once SP is above the slot it was entered at (a `ret` popped it): a routine entered by a jump or a fall-through has no call site, so its return is never seen."""
        while self.frames and sp > self.frames[-1]["sp"]:
            self.stat[self.frames.pop()["r"]]["pruned"] += 1

    def enter(self, r, far):
        g = self.g
        sp = g.reg("sp")
        self.prune(sp)
        self.frames.append({"r": r, "sp": sp, "far": far, "ret_ip": g.stack_word(0)})
        st = self.stat[r]
        st["calls"] += 1
        st["nested_max"] = max(st["nested_max"], len(self.frames))

    def leave(self, r, ret):
        g = self.g
        off = int(ret.split(":")[1], 16)
        for depth in range(len(self.frames) - 1, -1, -1):
            f = self.frames[depth]
            if f["r"] == r and f["ret_ip"] == off:
                break
        else:
            self.stat[r]["unmatched_exits"] += 1
            return
        for _ in self.frames[depth + 1:]:
            self.stat[r]["unwound"] += 1
        del self.frames[depth + 1:]
        self.frames.pop()
        st = self.stat[r]
        pops = g.reg("sp") - f["sp"] - (4 if f["far"] else 2)
        st["pops"][pops & 0xFFFF] += 1
        ax, dx = g.reg("ax") & 0xFFFF, g.reg("dx") & 0xFFFF
        st["ax"][ax] += 1
        st["dx"][dx] += 1
        if ax >> 8:
            st["ah_dirty"] += 1

    def area(self, address):
        if self.ds <= address < self.ds + 0x10000:
            return "DS", self.ds
        i = bisect.bisect_right(self.starts, address) - 1
        if i >= 0 and address < self.extents[i][1]:
            return self.extents[i][2], self.extents[i][0]
        return "heap_other", self.ds + 0x10000

    def on_write(self, uc, access, address, size, value, user):
        if not self.frames or self.ss <= address < self.ss + STACK_TOP:
            return
        self.prune(self.g.reg("sp"))
        if not self.frames:
            return
        f = self.frames[-1]
        st = self.stat[f["r"]]
        st["writes"] += 1
        old = int.from_bytes(uc.mem_read(address, size), "little")
        new = value & ((1 << 8 * size) - 1)
        for k in range(size):
            area, base = self.area(address + k)
            b = (new >> 8 * k) & 0xFF
            if ((old >> 8 * k) & 0xFF) != b:
                st["changed"][area].add(address + k - base)
            else:
                st["same"][area] += 1

    def rows(self):
        domains = load_domains()
        out = {}
        for r, st in self.stat.items():
            if not st["calls"]:
                continue
            ax = st["ax"].most_common(MAX_RUNS)
            out[r] = {"calls": st["calls"], "unmatched_exits": st["unmatched_exits"], "unwound": st["unwound"], "pruned": st["pruned"],
                      "pops": {str(k): v for k, v in sorted(st["pops"].items())},
                      "ax_top": [[f"{k:04X}", v] for k, v in ax], "ax_distinct": len(st["ax"]), "ah_dirty": st["ah_dirty"], "dx_distinct": len(st["dx"]),
                      "writes": st["writes"],
                      "changed": {a: {"bytes": len(s), "runs": len(runs_of(s)), "first_runs": [[f"{x:X}", f"{y:X}"] for x, y in runs_of(s)[:MAX_RUNS]],
                                      "runs_sha256": sha(json.dumps(runs_of(s)).encode()), "unchanged_writes": st["same"][a]} for a, s in sorted(st["changed"].items())},
                      "unchanged_only": {a: n for a, n in sorted(st["same"].items()) if a not in st["changed"]},
                      "domain": {task: domain_check(domains, task, v[0], st["ax"]) for task, v in sorted(STUBBED[r].items()) if domains.get(task, {}).get("stubs", {}).get(v[0])}}
        return out


def load_domains():
    spec = importlib.util.spec_from_file_location("t444_domains", HERE / "domains.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.domains()["tasks"]


def domain_check(domains, task, name, answers):
    """The real answers (AX) against the values the task's own cases scripted for the stub: the calls and the distinct answers outside it, as the whole word and as AL only."""
    d = domains[task]["stubs"][name]
    values = set()
    for a, b in d["first_runs"]:
        values.update(range(int(a, 16), int(b, 16) + 1))
    if d["runs"] > len(d["first_runs"]):
        return {"domain_truncated": True}
    low = {v & 0xFF for v in values}
    out_word = {v: n for v, n in answers.items() if v not in values}
    out_low = {v: n for v, n in answers.items() if (v & 0xFF) not in low}
    return {"distinct_scripted": d["distinct"], "outside_word": {"calls": sum(out_word.values()), "distinct": len(out_word), "first": [f"{v:04X}" for v in sorted(out_word)[:MAX_RUNS]]},
            "outside_al": {"calls": sum(out_low.values()), "distinct": len(out_low), "first": [f"{v:04X}" for v in sorted(out_low)[:MAX_RUNS]]}}


# ---------------------------------------------------------------- the scenarios

def t408():
    spec = importlib.util.spec_from_file_location("t408_run", ROOT / "runs/T408/run.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules["t408_run"] = mod
    spec.loader.exec_module(mod)
    return mod


def path_of(name):
    return CACHE / "One-Nil96" / "SAVE1.1-0" if name == "One-Nil96" else CACHE / "saves" / name / "SAVE1.1-0"


def scenario_load(name):
    t = t408()
    files = {n.upper(): (CACHE / "One-Nil96" / n).read_bytes() for n in os.listdir(CACHE / "One-Nil96")}
    files["SAVE1.1-0"] = path_of(name).read_bytes()
    g, _ = t.cold_guest(files)
    c = Census(g, name)
    for key in (None, "Return", "y"):
        if key:
            g.press(key)
        g.run(max_steps=400_000_000)
    return c, {"ended": "main menu" if "PLAY NEXT GAME" in g.screen().text() else "?"}


def scenario_week(name, watch=False):
    import oracle
    o = oracle.Oracle(path_of(name).read_bytes())
    c = Census(o.g, name)
    ended = "main menu"
    try:
        o.week()
    except oracle.NeedsInput as e:
        ended = "needs input: " + str(e)
    return c, {"ended": ended, "draws": o.w.draws}


def scenario_newgame():
    sys.path.insert(0, str(ROOT / "runs" / "T323"))
    spec = importlib.util.spec_from_file_location("t323_run", ROOT / "runs/T323/run.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules["t323_run"] = mod
    spec.loader.exec_module(mod)
    ng = mod.NewGame(mod.SETS[0])
    ng.g.clock = {"date": (1995, 8, 1, 2), "time": (10, 0, 0, 0)}
    c = Census(ng.g, "newgame")
    ng.play()
    return c, {"ended": "week 0", "draws": ng.w.draws}


def scenarios():
    out = {f"load-{s}": (lambda s=s: scenario_load(s)) for s in SAVES}
    out.update({f"week-{s}": (lambda s=s: scenario_week(s)) for s in SAVES if s != "One-Nil96" and s != "post-purchase-t126"})
    out["newgame"] = scenario_newgame
    out["week-watch-on"] = lambda: scenario_week("One-Nil96")
    return out


def record_path(name):
    return HERE / f"census-{name}-r0001.json"


def run(only):
    LOCK.parent.mkdir(exist_ok=True)
    with open(LOCK, "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        for name, fn in scenarios().items():
            if (only and name != only) or (not only and name == "week-watch-on") or record_path(name).exists():
                continue
            c, info = fn()
            rec = {"schema": SCHEMA, "code_commit": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(), "scenario": name, **info, "routines": c.rows()}
            verify_one(rec)
            record_path(name).write_text(json.dumps(rec, indent=1) + "\n")
            print(f"  {name}: {info['ended']}, {len(rec['routines'])} stubbed routines called, {sum(r['calls'] for r in rec['routines'].values())} calls", flush=True)


def verify_one(rec):
    where = f"T444 FAILED ({rec.get('scenario')}): "
    if rec.get("schema") != SCHEMA:
        raise SystemExit(where + "schema")
    for r, row in rec["routines"].items():
        if r not in STUBBED or row["calls"] <= 0 or sum(row["pops"].values()) + row["unmatched_exits"] + row["unwound"] < 0:
            raise SystemExit(where + f"{r}: a bad row")
        if sum(v for v in row["pops"].values()) > row["calls"]:
            raise SystemExit(where + f"{r}: more returns than calls")
        for a, c in row["changed"].items():
            if c["bytes"] <= 0 or len(c["first_runs"]) != min(c["runs"], MAX_RUNS):
                raise SystemExit(where + f"{r} {a}: a bad run list")


def check():
    got = [n for n in scenarios() if n != "week-watch-on" and record_path(n).exists()]
    if len(got) != len(scenarios()) - 1:
        raise SystemExit("T444 FAILED: scenarios missing: " + ", ".join(n for n in scenarios() if n != "week-watch-on" and not record_path(n).exists()))
    recs = [json.loads(record_path(n).read_text()) for n in got]
    for rec in recs:
        verify_one(rec)
    print(f"T444 ok: {len(recs)} scenarios, {len({r for rec in recs for r in rec['routines']})} of {len(STUBBED)} stubbed routines called")


# ---------------------------------------------------------------- the summary of the records (F439)

def load_records():
    return [json.loads(record_path(n).read_text()) for n in scenarios() if n != "week-watch-on" and record_path(n).exists()]


def summarize(recs):
    """Per routine over all scenarios: calls, returns seen (by popped bytes), AH-dirty returns, whether it wrote, and per task the answers outside the scripted domain."""
    agg = {}
    for rec in recs:
        for r, v in rec["routines"].items():
            a = agg.setdefault(r, {"calls": 0, "scenarios": 0, "pops": Counter(), "ah_dirty": 0, "writes": 0, "areas": set(), "tasks": {}})
            a["calls"] += v["calls"]
            a["scenarios"] += 1
            a["ah_dirty"] += v["ah_dirty"]
            a["writes"] += v["writes"]
            for p, n in v["pops"].items():
                a["pops"][int(p)] += n
            a["areas"].update(v["changed"])
            for t, d in v["domain"].items():
                e = a["tasks"].setdefault(t, {"checked": False, "word": 0, "al": 0, "values": set(), "unchecked": False})
                if "outside_word" in d:
                    e["checked"] = True
                    e["word"] += d["outside_word"]["calls"]
                    e["al"] += d["outside_al"]["calls"]
                    e["values"].update(d["outside_word"]["first"])
                else:
                    e["unchecked"] = True
    return agg


def findings(agg):
    """The contradicted assumptions: a pop count other than the stub's; a write by a callee; an answer outside the scripted domain (whole word; AL only)."""
    out = []
    for r in sorted(agg):
        a = agg[r]
        for t, (name, pops, words, far) in sorted(STUBBED[r].items()):
            e = a["tasks"].get(t)
            bad_pops = sum(n for p, n in a["pops"].items() if p != pops)
            out.append({"routine": r, "task": t, "calls": a["calls"], "returns_seen": sum(a["pops"].values()), "pops_other": bad_pops, "writes": a["writes"] > 0,
                        "ah_dirty": a["ah_dirty"], "word_outside": e["word"] if e and e["checked"] else None, "al_outside": e["al"] if e and e["checked"] else None,
                        "unchecked": (not e) or not e["checked"]})
    return out


def table(agg):
    rows = ["| Routine | Task | Calls | Returns seen | Pops differ | Writes memory | AH dirty | Answers outside the scripted domain (word / AL) |", "| --- | --- | --- | --- | --- | --- | --- | --- |"]
    for f in findings(agg):
        dom = "not checked (domain too large to list)" if f["unchecked"] else f"{f['word_outside']} / {f['al_outside']}"
        rows.append(f"| `{f['routine']}` | {f['task']} | {f['calls']} | {f['returns_seen']} | {f['pops_other']} | {'yes' if f['writes'] else 'no'} | {f['ah_dirty']} | {dom} |")
    return "\n".join(rows)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--run", action="store_true")
    p.add_argument("--scenario")
    p.add_argument("--check", action="store_true")
    p.add_argument("--list", action="store_true")
    p.add_argument("--table", action="store_true")
    a = p.parse_args()
    if a.table:
        print(table(summarize(load_records())))
    elif a.list:
        print("\n".join(scenarios()))
    elif a.run:
        run(a.scenario)
    else:
        check()


if __name__ == "__main__":
    main()
