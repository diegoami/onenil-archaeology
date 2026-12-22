#!/usr/bin/env python3
"""T499: the net writes of `0AB9:D5D6` and its callees, each write credited to every open frame (F494, onenil lane M, Gate B)

    python3 runs/T499/netwrites.py --run [--scenario NAME]   one record per scenario not yet recorded (resumable; records are never overwritten, rule 13)
    python3 runs/T499/netwrites.py --check                   the records' consistency (public: no originals) and one scenario replayed byte for byte when its save is in .cache
    python3 runs/T499/netwrites.py --list                    the scenarios

T444's census credits a write to the innermost *hooked* frame (`frames[-1]`), so a routine's row leaves out its hooked callees' writes and a callee's row mixes all its callers. Here the routine of interest is `0AB9:D5D6` (the screen routine of the
managed match, F285) and the frames are `D5D6` and every routine of the static call closure of its direct calls (`closure()`, 200-odd routines: entry hooks and a hook at the return address of every call site). While a `D5D6` call is open every
write (the data segment, the 26 heap blocks of F419, the rest of the heap and the text page; the stack is left out) is credited to **every open frame** from `D5D6` inward. At the return of `D5D6` the net change of the call is the difference of two snapshots (before
the call, after it) by area; each net-changed byte of a non-screen area is listed with its before and after values, the frame that wrote it last (innermost) and every frame that wrote it. Screens (`screen_D08E`, `screen_D092`, `screen_D096` and the text page) are digests.
Scenarios: `week-<save>` (T444's: the differential oracle's first week from the save, Watch match off). Runs take .cache/capture.lock (rule 18). Records hold addresses, counts and small values of the game's state, never an original file's bytes in bulk (rule 14).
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
SCHEMA = "net-writes/2"      # /2: each call also names the screen it shows and the keys pressed there (r0002 records)
CODE = ROOT / "static" / "1-0-exe" / "code"
ROOTR = "0AB9:D5D6"
SAVES = ["cup-winner", "interrupted-week-file", "league-four-reloaded", "league-one-verified", "league10", "league12-cup-qf", "league8", "new-season", "post-league30", "pre-league28",
         "post-league30-t115", "post-league30-t116"]
STACK_TOP = 0x4000
MEM = 0xA0000
TEXT = (0xB8000, 4000)
MAX_LIST = 1000
SCREENS = {"screen_D08E", "screen_D092", "screen_D096", "text_screen", "stack"}      # a digest each: screens, and the 16 KiB stack (SS:0.., inside the DS image from DS:FB80 on)
BLOCKS = [      # (DS offset of the far pointer, name, length): the 26 heap blocks of F419 (as T444's census)
    (0xD08E, "screen_D08E", 4000), (0xD096, "screen_D096", 4000), (0xD7A6, "player_name_offsets", 7844), (0xD7AA, "player_block_a", 3921), (0xD7AE, "player_block_b", 3921),
    (0xD7B2, "club_names", 2816), (0xD7B6, "club_block_a", 176), (0xD7BA, "p8_player_records", 31368), (0xD7BE, "p15_player_records", 58815), (0xD7C2, "club_records", 10912),
    (0xD7C6, "block_D7C6", 2112), (0xD7CA, "calendar", 30624), (0xD7CE, "block_D7CE", 10208), (0xD7D2, "game_record", 247), (0xDCB6, "block_DCB6", 96), (0xDCBC, "block_DCBC", 1770),
    (0xDCC0, "block_DCC0", 8096), (0xDCC4, "block_DCC4", 188), (0xDCC8, "staff", 4004), (0xDCCC, "names_1001", 11011), (0xDCD0, "block_1001_b", 1001), (0xDCD4, "block_1001_a", 1001),
    (0xDCDC, "block_DCDC", 464), (0xDCE2, "ptr_DCE2", 18036), (0xD092, "screen_D092", 4000), (0xD7A2, "player_name_pool", 26073)]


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


def listings():
    """{'SEG:OFF': [the routine's lines]} of the committed listings"""
    routines = {}
    for path in sorted(CODE.glob("seg_*.asm")):
        cur = None
        for line in path.read_text().splitlines():
            m = re.match(r"; ---- routine ([0-9A-F]{4}):([0-9A-F]{4})", line)
            if m:
                cur = f"{m.group(1)}:{m.group(2)}"
                routines[cur] = []
            elif cur:
                routines[cur].append(line)
    return routines


CALL = re.compile(r"^([0-9A-F]{4})  ((?:[0-9A-F]{2} )+)\s*call (far )?(?:([0-9A-F]{4}):)?(0x[0-9a-f]+|[0-9A-F]{4})\s*$")


def calls_of(routines):
    """{routine: {callee}} and {callee: [(return address, call address)]} of the direct calls in the listings"""
    out, sites = defaultdict(set), defaultdict(list)
    for r, lines in routines.items():
        seg = r[:4]
        for line in lines:
            m = CALL.match(line)
            if not m:
                continue
            at, raw, far, tseg, toff = int(m.group(1), 16), m.group(2).split(), m.group(3), m.group(4), int(m.group(5), 16) & 0xFFFF
            callee = f"{tseg if far else seg}:{toff:04X}"
            out[r].add(callee)
            sites[callee].append((f"{seg}:{at + len(raw):04X}", f"{seg}:{at:04X}", bool(far)))
    return out, sites


def closure(routines=None):
    """`D5D6` and every routine reachable from it by direct calls"""
    routines = routines or listings()
    out, _ = calls_of(routines)
    seen, todo = {ROOTR}, [ROOTR]
    while todo:
        for c in out.get(todo.pop(), ()):
            if c not in seen:
                seen.add(c)
                todo.append(c)
    return sorted(seen)


class Net:
    def __init__(self, g, label):
        from unicorn import UC_HOOK_MEM_WRITE
        self.g, self.label = g, label
        self.ds = g.DS * 16
        self.ss = g.reg("ss") * 16
        routines = listings()
        self.track = [r for r in closure(routines) if r in routines]
        _, sites = calls_of(routines)
        self.w = None                       # the week driver (match.py's), set by the scenario
        self.frames = []
        self.root = None                    # the open call of D5D6
        self.calls = []                     # the finished calls' records
        extents = []
        for o, n, c in BLOCKS:
            p = g.far(o)
            if p:
                extents.append((p, p + c, n))
        for off, n in ((0xDD58, "screen_DD58"), (0xDD60, "screen_DD60")):
            p = g.far(off)
            if p and not any(e[0] <= p < e[1] for e in extents):
                extents.append((p, p + 4000, n))
        self.extents = sorted(extents)
        self.starts = [e[0] for e in self.extents]
        far = {r: any(s[2] for s in sites.get(r, [])) for r in self.track}
        for r in self.track:
            g.code_hook(r, lambda gu, r=r: self.enter(r, far[r]))
        seen = set()
        for r in self.track:
            for ret, call, _ in sites.get(r, []):
                if (r, ret) not in seen:
                    seen.add((r, ret))
                    g.code_hook(ret, lambda gu, r=r, ret=ret: self.leave(r, ret))
        g.mu.hook_add(UC_HOOK_MEM_WRITE, self.on_write, None, self.ds, MEM)
        g.mu.hook_add(UC_HOOK_MEM_WRITE, self.on_write, None, TEXT[0], TEXT[0] + TEXT[1])

    # -- the frames ------------------------------------------------------------------------------
    def prune(self, sp):
        while self.frames and sp > self.frames[-1]["sp"]:
            self.finish(self.frames.pop())

    def enter(self, r, far):
        g = self.g
        sp = g.reg("sp")
        self.prune(sp)
        self.frames.append({"r": r, "sp": sp, "far": far, "ret_ip": g.stack_word(0)})
        if r == ROOTR and self.root is None:
            self.begin()
        elif self.root is not None:
            self.root["frame_calls"][r] += 1

    def leave(self, r, ret):
        off = int(ret.split(":")[1], 16)
        for depth in range(len(self.frames) - 1, -1, -1):
            f = self.frames[depth]
            if f["r"] == r and f["ret_ip"] == off:
                break
        else:
            return
        popped = self.frames[depth:]
        del self.frames[depth:]
        for f in reversed(popped):
            self.finish(f)

    def finish(self, f):
        if f["r"] == ROOTR and self.root is not None and f is self.root["frame"]:
            self.end(returned=True)

    # -- one call of D5D6 ------------------------------------------------------------------------
    def snapshot(self):
        return bytes(self.g.mu.mem_read(self.ds, MEM - self.ds)), bytes(self.g.mu.mem_read(TEXT[0], TEXT[1]))

    def begin(self):
        before, text = self.snapshot()
        self.root = {"frame": self.frames[-1], "base": len(self.frames) - 1, "before": before, "text_before": text, "frame_calls": Counter(), "writes": 0, "stack_first": self.g.stack_word(0),
                     "writers": defaultdict(set), "last": {}, "frame_changed": defaultdict(lambda: defaultdict(set)), "frame_writes": Counter(), "pushes_seen": 0}

    def area(self, address):
        if self.ss <= address < self.ss + STACK_TOP:
            return "stack", self.ss
        if self.ds <= address < self.ds + 0x10000:
            return "DS", self.ds
        if TEXT[0] <= address < TEXT[0] + TEXT[1]:
            return "text_screen", TEXT[0]
        i = bisect.bisect_right(self.starts, address) - 1
        if i >= 0 and address < self.extents[i][1]:
            return self.extents[i][2], self.extents[i][0]
        return "heap_other", self.ds + 0x10000

    def on_write(self, uc, access, address, size, value, user):
        if self.root is None or self.ss <= address < self.ss + STACK_TOP:
            return
        self.prune(self.g.reg("sp"))
        if self.root is None:
            return
        root = self.root
        open_frames = [f["r"] for f in self.frames[root["base"]:]]
        root["writes"] += 1
        old = int.from_bytes(uc.mem_read(address, size), "little")
        new = value & ((1 << 8 * size) - 1)
        names = set(open_frames)
        for r in names:
            root["frame_writes"][r] += 1
        for k in range(size):
            if ((old >> 8 * k) & 0xFF) == ((new >> 8 * k) & 0xFF):
                continue
            area, base = self.area(address + k)
            a = address + k - base
            for r in names:
                root["frame_changed"][r][area].add(a)
            if area not in SCREENS:
                root["writers"][address + k].update(names)
                root["last"][address + k] = open_frames[-1]

    def end(self, returned):
        root, self.root = self.root, None
        after, text_after = self.snapshot()
        before = root["before"]
        by_area = defaultdict(list)             # area -> [(offset in the area, before, after, address)]
        changed = [i for i in range(len(before)) if before[i] != after[i]] if before != after else []
        for i in changed:
            address = self.ds + i
            area, base = self.area(address)
            by_area[area].append((address - base, before[i], after[i], address))
        for i in range(TEXT[1]):
            if root["text_before"][i] != text_after[i]:
                by_area["text_screen"].append((i, root["text_before"][i], text_after[i], TEXT[0] + i))
        net = {}
        for area, items in sorted(by_area.items()):
            offs = [o for o, _, _, _ in items]
            row = {"bytes": len(items), "runs": len(runs_of(offs))}
            if area in SCREENS:
                row["digest_sha256"] = sha(json.dumps([[o, b, a] for o, b, a, _ in items]).encode())
            else:
                if len(items) > MAX_LIST:
                    raise SystemExit(f"{self.label}: {area} has {len(items)} net-changed bytes: more than the {MAX_LIST} the record lists")
                row["items"] = [[f"{o:X}", b, a, root["last"].get(addr, "unattributed"), sorted(root["writers"].get(addr, ()))] for o, b, a, addr in items]
            net[area] = row
        frames = {}
        for r, areas in sorted(root["frame_changed"].items()):
            frames[r] = {"writes": root["frame_writes"][r], "changed": {a: len(s) for a, s in sorted(areas.items())},
                         "net": {a: sum(1 for o, _, _, addr in by_area.get(a, []) if r in root["writers"].get(addr, ())) for a in sorted(by_area) if a not in SCREENS}}
        self.calls.append({"events_at_end": len(self.w.events), "returned": returned, "writes": root["writes"], "callees_called": dict(sorted(root["frame_calls"].items())), "net": net, "frames": frames})

    def finalize(self):
        if self.root is not None:
            self.end(returned=False)
        return self.calls


# ---------------------------------------------------------------- the scenarios

def path_of(name):
    return CACHE / "saves" / name / "SAVE1.1-0"


def scenario_week(name):
    import match
    import oracle
    o = oracle.Oracle(path_of(name).read_bytes())
    n = Net(o.g, name)
    n.w = o.w
    hl = {}                                 # index of the screen event about to be appended -> its highlighted texts
    orig = match.screens.highlighted

    def spy(sc):
        r = orig(sc)
        hl[len(o.w.events)] = [t for _, t in r]
        return r
    match.screens.highlighted = spy
    ended = "main menu"
    try:
        o.week()
    except oracle.NeedsInput as e:
        ended = "needs input: " + str(e)
    finally:
        match.screens.highlighted = orig
    calls = n.finalize()
    events = o.w.events
    for c in calls:
        at = c.pop("events_at_end")
        seq = []
        for i in range(at, len(events)):
            e = events[i]
            if e.get("kind") != "screen":
                continue
            seq.append({"screen_i": e["i"], "digest": e["digest"], "highlighted": hl.get(i, []), "keys": e.get("action")})
            if e.get("action") == "Return" or len(seq) == 8:
                break
        c["screen_after"] = seq               # the key waits after the call: the first is the screen it shows; keys as the harness pressed them, to the first Return
    return n, {"ended": ended, "draws": o.w.draws}


def scenarios():
    return {f"week-{s}": (lambda s=s: scenario_week(s)) for s in SAVES}


def record_path(name):
    return HERE / f"net-{name}-r0002.json"


def run(only):
    LOCK.parent.mkdir(exist_ok=True)
    with open(LOCK, "w") as lock:
        if not os.environ.get("T499_LOCK_HELD"):
            fcntl.flock(lock, fcntl.LOCK_EX)
        for name, fn in scenarios().items():
            sname = name[len("week-"):]
            if (only and name != only) or record_path(name).exists() or not path_of(sname).exists():
                continue
            n, info = fn()
            rec = {"schema": SCHEMA, "code_commit": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(), "scenario": name, **info, "tracked_routines": len(n.track),
                   "d5d6_calls": n.calls}
            try:
                verify_one(rec)
            except SystemExit:
                (CACHE / f"T499-failed-{name}.json").write_text(json.dumps(rec, indent=1) + "\n")
                raise
            record_path(name).write_text(json.dumps(rec, indent=1) + "\n")
            print(f"  {name}: {info['ended']}, {len(rec['d5d6_calls'])} D5D6 calls", flush=True)


def verify_one(rec):
    where = f"T499 FAILED ({rec.get('scenario')}): "
    if rec.get("schema") not in ("net-writes/1", SCHEMA):
        raise SystemExit(where + "schema")
    for c in rec["d5d6_calls"]:
        if rec["schema"] == SCHEMA:
            seq = c.get("screen_after")
            if not isinstance(seq, list) or (c["returned"] and not seq) or any(not x["digest"] or "highlighted" not in x for x in seq):
                raise SystemExit(where + "the screen after a call")
        for area, row in c["net"].items():
            if row["bytes"] <= 0 or row["runs"] <= 0:
                raise SystemExit(where + f"{area}: an empty row")
            if area in SCREENS:
                if "items" in row or "digest_sha256" not in row:
                    raise SystemExit(where + f"{area}: a screen is a digest")
            elif len(row["items"]) != row["bytes"] or any(it[1] == it[2] or (it[3] == "unattributed") != (not it[4]) or (it[4] and it[3] not in it[4]) for it in row["items"]):
                raise SystemExit(where + f"{area}: a bad item list")
        if ROOTR not in c["frames"] or c["frames"][ROOTR]["writes"] != c["writes"]:
            raise SystemExit(where + "D5D6's frame does not hold every write of the call")


def check():
    got = [n for n in scenarios() if record_path(n).exists()]
    if not got:
        raise SystemExit("T499 FAILED: no records")
    recs = [json.loads(record_path(n).read_text()) for n in got]
    for rec in recs:
        verify_one(rec)
    replayed = replay(recs)
    print(f"T499 ok: {len(recs)} scenarios, {sum(len(r['d5d6_calls']) for r in recs)} D5D6 calls, {replayed}")


def replay(recs):
    """One scenario again, byte for byte (the records without the cache are only validated)."""
    for rec in sorted(recs, key=lambda r: len(json.dumps(r))):
        name = rec["scenario"]
        if path_of(name[len("week-"):]).exists():
            LOCK.parent.mkdir(exist_ok=True)
            with open(LOCK, "w") as lock:
                if not os.environ.get("T499_LOCK_HELD"):
                    fcntl.flock(lock, fcntl.LOCK_EX)
                n, info = scenarios()[name]()
            fresh = {"scenario": name, **info, "tracked_routines": len(n.track), "d5d6_calls": n.calls}
            keep = {k: rec[k] for k in fresh}
            if json.dumps(fresh, sort_keys=True) != json.dumps(keep, sort_keys=True):
                raise SystemExit(f"T499 FAILED: {name} replayed differently")
            return f"{name} replayed byte for byte"
    return "no save in .cache: records validated only"


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--run", action="store_true")
    p.add_argument("--scenario")
    p.add_argument("--check", action="store_true")
    p.add_argument("--list", action="store_true")
    a = p.parse_args()
    if a.list:
        print("\n".join(scenarios()))
    elif a.run:
        run(a.scenario)
    else:
        check()


if __name__ == "__main__":
    main()
