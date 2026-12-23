#!/usr/bin/env python3
"""T587: the contract dialog run as machine code against plain models (F582)."""
import argparse
import hashlib
import importlib.util
import json
import random
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.dont_write_bytecode = True


def _load(name):
    spec = importlib.util.spec_from_file_location(f't587_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
CODE = ROOT / 'static/1-0-exe/code'
RECORD = HERE / 'routines-r0001.json'
ROUTINES = ['0AB9:C0A3', '0AB9:BD5B', '0AB9:BEA4', '1998:0D79', '0AB9:BAF6', '1B55:7B19', '1B55:49D7', '1B55:483C', '1B55:6507', '1B55:3875', '1B55:364E',
            '1B55:35F5', '1B55:265B', '1B55:3673', '1B55:44DC', '232A:0098', '232A:076D', '232A:0EC4', '232A:0E60', '232A:00D5', '232A:00F8', '24BC:042B', '24BC:048C',
            '24BC:0259', '24BC:04C0', '24BC:0D01', '24BC:0CDC', '24BC:01C2', '26C9:0A12', '26C9:0A2A', '26C9:0A67', '26C9:0B53', '26C9:0B6D', '26C9:0BD2']
SEED = 1
DS = ORACLE.DS_SEG


# ---- the listing -----------------------------------------------------------------------------------------------------------------------------------------------------

def routine_lines(routine):
    seg = routine.split(':')[0]
    for path in sorted(CODE.glob(f'seg_{seg}_*.asm')):
        lines = path.read_text().splitlines()
        heads = [i for i, line in enumerate(lines) if line.startswith('; ---- routine')]
        for k, i in enumerate(heads):
            if re.match(rf'; ---- routine {routine}\b', lines[i]):
                end = heads[k + 1] if k + 1 < len(heads) else len(lines)
                body = []
                for line in lines[i + 1:end]:
                    if line.startswith('; data'):
                        break
                    if line.strip():
                        body.append(line)
                return path.name, body
    return None, None


def pins_now():
    out = {}
    for r in ROUTINES:
        name, body = routine_lines(r)
        out[r] = [len(body), hashlib.sha256('\n'.join(body).encode()).hexdigest()]
    return out


# ---- the cases -------------------------------------------------------------------------------------------------------------------------------------------------------

RUNS = {'C0A3': 2000, '0D79': 300}
_BASE = []


def base_state():
    if not _BASE:
        rng = random.Random(SEED)
        ds = bytearray(ORACLE.LISTING.data_bytes(0, 0x10000))
        for name, (at, seg) in ORACLE.REGIONS.items():
            ds[at:at + 4] = bytes(2) + seg.to_bytes(2, 'little')
        _BASE.append((bytes(ds), rng.randbytes(0x10000), {name: rng.randbytes(ORACLE.SIZE) for name in ORACLE.REGIONS}))
    return _BASE[0]


def w16(v):
    return (v & 0xFFFF).to_bytes(2, 'little')


def l32(v):
    return (v & 0xFFFFFFFF).to_bytes(4, 'little')


def pascal(text):
    return bytes([len(text)]) + text


def case(routine, words, ds=(), patches=(), keys=()):
    return (routine, tuple(w & 0xFFFF for w in words), tuple(ds), tuple(patches), tuple(keys))


def keys_of(rng):
    """the key codes: runs of forward keys and of the adjusting codes, back now and then; after them model and machine get 2 (forward)"""
    out = []
    for _ in range(rng.choice([0, 1, 2, 3, 6, 10])):
        out += [2] * rng.choice([0, 1, 1, 2, 3])
        out += [rng.choice([5, 6, 6, 7, 8, 9, 10, 10, 11, 12, 12]) for _ in range(rng.choice([0, 1, 2, 4, 9]))]
        if rng.random() < 0.2:
            out.append(rng.choice([1, 1, 3, 4, 0, 0x0D, 14]))
    return tuple(out)


def one_player(rng, pid, club, m):
    """the patches of the player, his club, the manager and the money for one dialog"""
    other = rng.randrange(1, 40)
    p8 = [rng.choice([club, other, other]), rng.choice([17, 18, 20, 25, 30, 40, rng.randrange(256)]), rng.choice([18, 25, 40, rng.randrange(256)]),
          rng.randrange(256), rng.choice([0, 1, 20, 60, 120, 150, 179, 180, 181, 200, 254, 255, rng.randrange(256)]), rng.choice([0, 1, 8, 9, rng.randrange(256)]),
          rng.randrange(256), rng.randrange(256)]
    p15 = bytearray(rng.randbytes(15))
    p15[9] = rng.choice([0, 10, 100, 215, 255, rng.randrange(256)])
    p15[0x0C] = rng.choice([0, 5, 10, 11, 0x39, 0x3A, 0x3B, 100, rng.randrange(256)])
    name = bytes(rng.choice(b'ABCDEFGHIJ .') for _ in range(rng.choice([0, 3, 6, 10, 11])))
    start = rng.randrange(0, 0x1000)
    rec = 62 * (club - 1)
    first = rng.randrange(1, 900)
    money = 0x5E * (m - 1)
    funds = rng.choice([0, -20000, -2000000, 1000, 100000, 3000000, 50000000, 50000000, 500000000, rng.randrange(-5000000, 5000000)])
    patches = [('p8', 8 * pid, bytes(p8)), ('p15', 15 * pid, bytes(p15)), ('offsets', 2 * pid, w16(start) + w16(start + len(name))),
               ('names', start, name), ('clubs', rec, w16(first)), ('clubs', rec + 0x30, w16(rng.randrange(1, 900))),
               ('clubs', rec + 0x33, bytes([rng.choice([0, 0x60, 0xB1, 255, rng.randrange(256)])])),
               ('clubs', rec + 0x36, bytes([rng.choice([0, 0, 1, 2, 8, 16, rng.randrange(256)])])),
               ('p8', 8 * first + 5, bytes([rng.randrange(256)])), ('money', money + 0x52, l32(funds)),
               ('money', money + 0x32, l32(rng.choice([0, 1000, rng.randrange(1000000)]))), ('money', money + 0x3A, l32(rng.choice([0, 500, rng.randrange(1000000)]))),
               ('money', money + 0x2A, l32(rng.choice([0, 700, rng.randrange(1000000)]))), ('seed', 0, rng.randbytes(2)), ('game', 4, bytes([m]))]
    return patches, p8


def cases_of(runs=RUNS, seed=SEED):
    rng = random.Random(seed + 1)
    out = []
    for _ in range(runs.get('C0A3', 0)):
        pid = rng.choice([0, 1, 2, 7, 100, 500, 899, rng.randrange(1, 900)]) if rng.random() < 0.95 else 0
        m = rng.randrange(1, 4)
        club = rng.randrange(1, 40)
        patches, p8 = one_player(rng, pid or 1, club, m)
        ds = [(0xA52A, bytes([rng.choice([0, 0, 3])])), (0xDCB9 + m, bytes([club])), (0xDE88, bytes(2)),
              (0x9A2A, bytes([rng.randrange(2)]))]
        bid = rng.choice([0, 0, 1, 100000, 1000000, 3000000, rng.randrange(20000000), rng.randrange(2 ** 32)])
        out.append(case('C0A3', [pid, bid >> 16, bid], ds, patches, keys_of(rng)))
    for _ in range(runs.get('0D79', 0)):
        out.append(case('0D79', [rng.choice([0, 1, 100, 255, rng.randrange(256)])], [(0xA52A, bytes([rng.choice([0, 3])]))]))
    return out


def state_of(c):
    ds, ss, regions = base_state()
    ds = bytearray(ds)
    regions = {name: bytearray(data) for name, data in regions.items()}
    for at, raw in c[2]:
        ds[at:at + len(raw)] = raw
    for region, at, raw in c[3]:
        regions[region][at:at + len(raw)] = raw
    return bytes(ds), ss, {name: bytes(data) for name, data in regions.items()}


_OUT = {}
_MACHINE = []


def machine_of():
    """one emulator for the whole process: each holds about 1 GiB of address space"""
    if not _MACHINE:
        _MACHINE.append(ORACLE.Machine())
    return _MACHINE[0]


def changes(before, after):
    out = []
    if before != after:
        for at in range(0, len(before), 256):
            if before[at:at + 256] != after[at:at + 256]:
                out += [(i, after[i]) for i in range(at, min(at + 256, len(before))) if before[i] != after[i]]
    return out


ENTRY = {'C0A3': (0x0AB9, 0xC0A3, 10), '0D79': (0x1998, 0x0D79, 6)}


def run_case(c):
    if c not in _OUT:
        ds, ss, regions = state_of(c)
        seg, off, _ = ENTRY[c[0]]
        out = machine_of().run(seg, off, list(c[1]), ds, ss, regions, c[4])
        out['ds'] = changes(ds, out['ds'])
        for name in ORACLE.REGIONS:
            out[name] = changes(regions[name], out[name])
        _OUT[c] = out
    return _OUT[c]


def run_model(model, w, c, ss):
    if c[0] == '0D79':
        value = model.wage_0d79(w, c[1][0])
        return value
    pid, high, low = c[1]
    model.dialog_c0a3(w, pid, low | high << 16, ss[ORACLE.SP0 - 13])
    return None


def compare(c, model=MODEL):
    out = run_case(c)
    if not out['returned']:
        return ['did not return']
    ds, ss, regions = state_of(c)
    w = model.World(ORACLE, ds, regions, c[4])
    try:
        value = run_model(model, w, c, ss)
    except Exception as e:
        return [f'the model fails: {e!r}']
    bad = []
    for name, before, after in (('ds', ds, w.ds), *((n, regions[n], w.r[n]) for n in ORACLE.REGIONS)):
        got = changes(before, bytes(after))
        if got != out[name]:
            bad.append(f'{name}: machine {out[name][:6]} model {got[:6]}')
    if out['calls'] != w.env.calls:
        first = next((i for i, (a, b) in enumerate(zip(out['calls'], w.env.calls)) if a != b), min(len(out['calls']), len(w.env.calls)))
        bad.append(f"calls differ at {first} of {len(out['calls'])}/{len(w.env.calls)}: {out['calls'][first:first + 2]} != {w.env.calls[first:first + 2]}")
    if c[0] == '0D79':
        if (out['dx'] << 16 | out['ax']) != value:
            bad.append(f"DX:AX {out['dx']:04X}:{out['ax']:04X} != {value}")
    elif out['al'] != w.al:
        bad.append(f"AL {out['al']} != {w.al}")
    if out['popped'] != ENTRY[c[0]][2]:
        bad.append(f"popped {out['popped']}")
    if (out['ds_reg'], out['bp']) != (ORACLE.DS_SEG, 0x1234):
        bad.append(f"DS {out['ds_reg']:04X} BP {out['bp']:04X}")
    return bad


def all_problems(model=MODEL, cases=None, first=False):
    bad = []
    for i, c in enumerate(cases if cases is not None else cases_of()):
        bad += [f'case {i} {c[0]} {c[1]}: {p}' for p in compare(c, model)]
        if bad and first:
            break
    return bad


def probe_problems(model=MODEL, cases=None):
    return all_problems(model, cases, first=True)


# ---- the claims ------------------------------------------------------------------------------------------------------------------------------------------------------

PID, CLUB, M = 5, 3, 1
OTHER = 9                    # a club that is not the manager's


def one(keys=(), bid=0, age=25, owner=OTHER, skill=100, lands=0, weeks=5, code=100, funds=50000000, ds=(), c33=0, place=8):
    """player 5 of club 9 to sign for manager 1's club 3, the club's place 8, a three-letter name; every byte a claim reads is set"""
    patches = [('p8', 8 * PID, bytes([owner, age, 40, 0, skill, lands, 0, 0])), ('p15', 15 * PID, bytes(15)), ('p15', 15 * PID + 9, bytes([code])),
               ('p15', 15 * PID + 0x0C, bytes([weeks])), ('offsets', 2 * PID, w16(0) + w16(3)), ('names', 0, b'BOB'),
               ('clubs', 62 * (CLUB - 1), bytes(62)), ('clubs', 62 * (CLUB - 1) + 0x36, bytes([place])), ('clubs', 62 * (CLUB - 1) + 0x33, bytes([c33])), ('clubs', 62 * (CLUB - 1) + 0x30, w16(2)),
               ('staff', 8, bytes([0, 0, 100, 0])), ('money', 0, bytes(0x5E)), ('money', 0x52, l32(funds)), ('seed', 0, bytes(2)), ('game', 4, bytes([M]))]
    sets = [(0xA52A, b'\x00'), (0xDCB9 + M, bytes([CLUB])), (0xDE88, b'\x00'), (0x9A2A, b'\x00'), *ds]
    return case('C0A3', [PID, bid >> 16, bid], sets, patches, keys)


def claim_problems(model=MODEL):
    bad = []

    def need(ok, text):
        if not ok:
            bad.append(text)

    def run(c):
        bad.extend(compare(c, model))
        return run_case(c)

    def after(c, name, at, n):
        ds, _, regions = state_of(c)
        out = run(c)
        data = bytearray({'ds': ds, **regions}[name])
        for i, value in out[name]:
            data[i] = value
        return bytes(data[at:at + n])

    def box(out):
        return [bytes.fromhex(x[1]) for x in out['calls'] if x[0] == '24BC:0702']

    table = base_state()[0]
    for v in (0, 100, 255):
        out = run(case('0D79', [v], [(0xA52A, b'\0')]))
        want = 100 * int.from_bytes(table[0x9828 + 2 * v:0x982A + 2 * v], 'little')
        need(out['dx'] << 16 | out['ax'] == want, f'the fee of code {v}: {out["dx"]:04X}{out["ax"]:04X} != {want}')
    out = run(one(age=17))
    need(out['al'] == 0 and box(out) == [b'BOB is not 18 yet'] and len(out['calls']) == 1, f'under 18: {out["calls"]}')
    need(not run(one(age=18))['calls'][0][0] == '24BC:0702', '18 is old enough')
    out = run(one(keys=(1,)))
    need(out['al'] == 0 and [x[0] for x in out['calls']] == ['0AB9:95B3', '0AB9:BBE2', '232A:099B'], f'Escape on the first field: {out["calls"]}')
    out = run(one(keys=(0x0D, 1)))
    need([x[0] for x in out['calls']].count('0AB9:95B3') == 2, 'Return shows the statistics and back')
    c = one(bid=1000)
    out = run(c)
    need(out['al'] == 1 and box(out) == [b'CONTRACT ACCEPTED'], f'an easy signing: {out["al"]} {box(out)}')
    drawn = [x for x in out['calls'] if x[0] == '0AB9:C056']
    need([x[1:3] for x in drawn] == [[ORACLE.DS_SEG, 0x16C0]], f'the acceptance text: {drawn}')
    flag, field, length, code, rnd, most, fee, wage = drawn[0][3:]
    need(after(c, 'p15', 15 * PID + 9, 5) == bytes([code, 0, flag, length * 58, 0]), 'the contract is written to the player')
    need(after(c, 'money', 0x3A, 4) == l32(fee), 'the signing fee is added to the pending row')
    out = run(one(funds=-5000000))
    need(out['al'] == 0 and b"Your chairman won't release the money" in box(out), f'no money: {box(out)}')
    need(len([x for x in out['calls'] if x[0] == '0AB9:C056']) == 1 and out['calls'][-1][1:3] == [ORACLE.DS_SEG, 0x1660], f'a refusal ends the dialog: {out["calls"][-2:]}')
    out = run(one(skill=200, lands=1))
    need(out['al'] == 0 and b'REJECTED: internationals demanded' in box(out), f'a skill above 180 wants internationals: {box(out)}')
    out = run(one(skill=200, lands=8))
    need(b'REJECTED: internationals demanded' not in box(out), 'a player of byte 5 = 8 does not ask for them')
    low = (2,) + (7,) * 90             # field 2: lower the offered code from 100 to 10
    out = run(one(keys=low))
    need(box(out)[0] == b'REJECTED: not enough money offered', f'a low offer: {box(out)[:1]}')
    out = run(one(owner=CLUB, skill=200, weeks=20, c33=0xB1))
    need(box(out)[0] == b'REJECTED: BOB wants to leave' and len([x for x in out['calls'] if x[0] == '0AB9:BBE2']) == 5, f'an own player who has outgrown: {box(out)[:1]}')
    c = one(owner=CLUB, weeks=0x3A, bid=5)
    out = run(c)
    drawn = [x for x in out['calls'] if x[0] == '0AB9:BBE2']
    need(drawn[0][-2:] == [0, 0], f'an own player late in his contract costs no signing fee: {drawn[0]}')
    def seen(out, index):
        return [x[index] for x in out['calls'] if x[0] == '0AB9:BBE2']

    out = run(one(age=41, keys=(5, 6, 7, 8, 10, 9, 12, 11, 6, 6, 6, 6, 6, 1)))
    need(seen(out, 3) == [1, 4, 1, 4, 1, 4, 1, 4, 1, 2, 3, 4, 1, 2], f'the length steps: {seen(out, 3)}')
    out = run(one(age=41, keys=(10, 5, 5, 5, 5, 5, 1)))
    need(seen(out, 3) == [1, 4, 3, 2, 1, 4, 3], f'the length steps down: {seen(out, 3)}')
    out = run(one(keys=(2, 5, 6, 7, 8, 9, 5, 6, 6, 5, 10, 5, 11, 1, 1)))
    want = [100, 100, 101, 100, 99, 100, 1, 2, 1, 255, 1, 255, 1, 1, 1]
    need(seen(out, 4) == want, f'the code steps: {seen(out, 4)}')
    keys = (2, 2, 2, 5, 7, 9, 11, 6, 8, 10, 12, 3, 4, 14, 6, 6, 1, 1, 1, 1)
    out = run(one(keys=keys, skill=1))                        # the fee starts at 100 (W[1] = 1); the key's word is added, never below 0
    want = [100] * 4 + [110, 120, 1120, 1220, 1210, 1200, 200, 100, 100, 100, 100, 90, 80, 80, 80, 80, 80]
    need(seen(out, 7) == want[:len(seen(out, 7))] and len(seen(out, 7)) == len(keys) , f'the fee steps: {seen(out, 7)}')
    out = run(one(keys=(2, 2, 6, 6, 2, 2, 1, 1, 1, 1, 1)))
    need(seen(out, 1) == [0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0] and seen(out, 2) == [1, 2, 3, 3, 3, 4, 5, 4, 3, 2, 1], f'the clause and the fields: {seen(out, 1)} {seen(out, 2)}')
    # an own player wants to leave when his byte 4 less 80 is above the club's rank (here 185 - 100)
    for skill, leaves in ((165, False), (166, True)):
        out = run(one(owner=CLUB, skill=skill, c33=100))
        need((b'REJECTED: BOB wants to leave' in box(out)) == leaves, f'the limit of wanting to leave, byte 4 = {skill}: {box(out)[:1]}')
    # the chairman: refused when funds less the cost fall below -(overdraft) - 20000, to the unit; a club of negative worth too
    for c33, place, value in ((0, 8, 1420000), (255, 255, -1080000)):
        def at(funds):
            return one(c33=c33, funds=funds, age=41, ds=(), place=place)

        probe = run(at(500000000))
        fee, code = seen(probe, 7)[0], seen(probe, 4)[0]
        cost = fee + 2 * int.from_bytes(table[0x9828 + 2 * code:0x982A + 2 * code], 'little') * 58
        limit = cost - 2 * value - 20000
        for funds, short in ((limit, False), (limit - 1, True)):
            out = run(at(funds))
            need((b"Your chairman won't release the money" in box(out)) == short, f'the chairman at {funds} (club worth {value}): {box(out)[:1]}')
    out = run(one(keys=(2, 2, 2) + (6,) * 200))
    need(all(x[-2] <= 1000000 for x in out['calls'] if x[0] == '0AB9:BBE2'), 'the fee is at most 1,000,000')
    return bad


def record_now():
    rows = []
    for c in cases_of():
        out = run_case(c)
        rows.append([c[0], list(c[1]), out['ds'], *(out[n] for n in ORACLE.REGIONS), out['calls'], out['popped'], out['al']])
    text = json.dumps(rows)
    rows = json.loads(text)
    return {'pins': pins_now(), 'cases': len(rows), 'digest': hashlib.sha256(text.encode()).hexdigest(), 'sample': [rows[0], rows[-1]]}


def listing_problems(record=None):
    record = json.loads(RECORD.read_text()) if record is None else record
    now = record_now()
    return [f'{key} differs from the record' for key in now if now[key] != record.get(key)]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--check', action='store_true')
    parser.add_argument('--record', action='store_true')
    args = parser.parse_args()
    if args.record:
        if RECORD.exists():
            sys.exit(f'{RECORD.name} exists: records are never overwritten')
        RECORD.write_text(json.dumps(record_now(), indent=1) + '\n')
    bad = all_problems() + claim_problems() + listing_problems()
    for p in bad[:20]:
        print(p)
    print(f'{len(cases_of())} cases, {len(bad)} problems')
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
