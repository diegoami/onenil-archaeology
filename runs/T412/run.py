#!/usr/bin/env python3
"""T412: the Gould purchase run: the price and the bid at 01EF:0841 (F355 C10, F208 item 2)

    python3 runs/T412/run.py --run        append the record (refuses to overwrite: rule 13)
    python3 runs/T412/run.py --check      the record's consistency (public, against runs/T50's committed step records)

The T50 session (docs/manual/transfers.md: the supplied SAVE1, J Gould of Coventry City offered at 370,000, 70,000 refused, 370,000 accepted) is replayed
key for key in the Unicorn machine of runtime/emul from a cold start (the unpacked `1-0.EXE` loaded with its relocations; T408's start) with the same
keys; after each step the machine's screen text is compared with the original's recorded one (`text_sha256` of runs/T50/session-r0001/step-*.json): all
fifteen are equal, so the machine reaches the witnessed state. Code hooks read the routine's own variables where they are computed and tested:
`01EF:0B7F` (after the draw `49D7`: the price, `485D(pid)` in DX:AX), `01EF:0BAA` (the club formula `070C`), `01EF:0BBD` (after the scaling `342F`: the price `[bp-4..-2]`),
`01EF:0BC5` (the default bid, `485D(pid)` unscaled) and `01EF:0844` (the comparison of the parent frame's bid `[-8..-6]` with its price `[-4..-2]`).
The record holds numbers; the captures took .cache/capture.lock.
"""
import argparse
import fcntl
import glob
import hashlib
import json
import os
import struct
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CACHE = ROOT / ".cache"
sys.path[:0] = [str(ROOT / "runtime" / "emul"), str(ROOT / "runtime" / "driver"), str(ROOT / "tools" / "static"), str(ROOT / "tools" / "data")]
RECORD = HERE / "gould-r0001.json"
LOCK = CACHE / "capture.lock"
SCHEMA = "gould-purchase/1"
STATE = "bb28736b1ff8ab053834c4fa6f3deefb9ef3e2815867cddc2f7efbed48d576e9"      # runs/T323's title state (its interrupt table, BIOS data and ROM)
PACKED = "89ff9c5f238f24e81a0c2440a46cdd8997280a65fc3cc3d97cb9"      # prefix of the packed 1-0.EXE's sha256
BIOS_ENTRIES = (0x00, 0x09, 0x1B, 0x23, 0x24, 0x3F)
STEPS = 400_000_000
SESSION = ROOT / "runs" / "T50" / "session-r0001"
LAST = 15                    # S074: the offer of 370,000 is submitted and accepted (the contract screen follows)
KEYS = {"Home": 0x47, "End": 0x4F}      # the scancodes the machine's key table does not hold (the numeric pad's)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def steps():
    return [json.loads(Path(f).read_text()) for f in sorted(glob.glob(str(SESSION / "step-*.json")))][:LAST + 1]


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


def run():
    if RECORD.exists():
        raise SystemExit(f"{RECORD.name} exists: records are never overwritten (rule 13)")
    import guest
    guest.SCAN.update(KEYS)
    files = {n.upper(): (CACHE / "One-Nil96" / n).read_bytes() for n in os.listdir(CACHE / "One-Nil96")}
    LOCK.parent.mkdir(exist_ok=True)
    with open(LOCK, "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        g, unpacked = cold_guest(files)
        events = []

        def frame(g_):
            ss = g_.reg("ss") * 16
            return ss, g_.reg("bp")

        def long_at(g_, base):
            return g_.word_at(base + 2) << 16 | g_.word_at(base)

        def at_b7f(name):
            def hook(g_):
                ss, bp = frame(g_)
                events.append({"at": name, "pid": g_.word_at(ss + bp + 4), "value": g_.reg("dx") << 16 | g_.reg("ax")})
            return hook

        def at_scaled(g_):
            ss, bp = frame(g_)
            events.append({"at": "01EF:0BBD", "pid": g_.word_at(ss + bp + 4), "price": long_at(g_, ss + bp - 4)})

        def at_compare(g_):
            ss, bp = frame(g_)
            parent = g_.word_at(ss + bp + 4)
            events.append({"at": "01EF:0844", "bid": long_at(g_, ss + parent - 8), "price": long_at(g_, ss + parent - 4)})

        for address, name in (("01EF:0B7F", "485D after 49D7 (the price)"), ("01EF:0BAA", "070C (the club formula)"), ("01EF:0BC5", "485D (the default bid)")):
            g.code_hook(address, at_b7f(address + " " + name))
        g.code_hook("01EF:0BBD", at_scaled)
        g.code_hook("01EF:0844", at_compare)
        if not g.run(max_steps=STEPS):
            raise SystemExit("the cold start does not reach a key wait")
        rows = []
        for s in steps()[1:]:
            events.clear()
            for key in s["keys"]:
                g.press(key)
            if not g.run(max_steps=STEPS):
                raise SystemExit(f"step {s['number']}: no key wait")
            text = g.screen().text()
            rows.append({"number": s["number"], "id": s["id"], "keys": s["keys"], "screen_text_sha256": sha(text.encode()),
                         "original_text_sha256": s["text_sha256"], "equal": sha(text.encode()) == s["text_sha256"], "events": list(events)})
            print(f"  {s['number']:2d} {s['id']}: {'equal' if rows[-1]['equal'] else 'DIFFERENT'} {len(events)} events", flush=True)
    rec = {"schema": SCHEMA, "code_commit": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
           "unpacked_sha256": unpacked, "title_state_sha256": STATE, "session": "runs/T50/session-r0001", "steps": rows}
    RECORD.write_text(json.dumps(rec, indent=1) + "\n")
    print("wrote", RECORD.name)
    verify(rec)


def verify(rec):
    where = "T412 FAILED: "
    if rec.get("schema") != SCHEMA:
        raise SystemExit(where + "schema differs")
    recorded = steps()[1:]
    if [r["number"] for r in rec["steps"]] != [s["number"] for s in recorded] or [r["keys"] for r in rec["steps"]] != [s["keys"] for s in recorded]:
        raise SystemExit(where + "the keys are not the T50 session's")
    for r, s in zip(rec["steps"], recorded):
        if r["original_text_sha256"] != s["text_sha256"] or not r["equal"] or r["screen_text_sha256"] != s["text_sha256"]:
            raise SystemExit(where + f"step {r['number']}: the machine's screen is not the original's recorded one")
    compares = [e for r in rec["steps"] for e in r["events"] if e["at"] == "01EF:0844"]
    if [(c["bid"], c["price"]) for c in compares] != [(70000, 350000), (370000, 350000)]:
        raise SystemExit(where + "the comparisons are not (bid 70,000, price 350,000) then (370,000, 350,000)")
    by = {r["number"]: r for r in rec["steps"]}
    if [e["at"] for e in by[13]["events"]] != ["01EF:0844"] or [e["at"] for e in by[15]["events"]] != ["01EF:0844"]:
        raise SystemExit(where + "the comparisons are not made at the two submissions")
    for number in (9, 11):
        prices = [e for e in by[number]["events"] if e["at"].startswith("01EF:0B7F")]
        bids = [e for e in by[number]["events"] if e["at"].startswith("01EF:0BC5")]
        if len(prices) != 1 or len(bids) != 1 or bids[0]["value"] != 370000:
            raise SystemExit(where + f"step {number}: the offer screen's price and default bid are not as recorded")


def check():
    rec = json.loads(RECORD.read_text())
    verify(rec)
    print(f"T412 ok: {len(rec['steps'])} steps equal to the original's screens")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--run", action="store_true")
    p.add_argument("--check", action="store_true")
    a = p.parse_args()
    run() if a.run else check()


if __name__ == "__main__":
    main()
