#!/usr/bin/env python3
"""T579: the weekly finance and its steps run as machine code against plain models (F574)."""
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
    spec = importlib.util.spec_from_file_location(f't579_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
CODE = ROOT / 'static/1-0-exe/code'
RECORD = HERE / 'routines-r0001.json'
ROUTINES = ['06E8:067E', '06E8:0030', '06E8:021A', '06E8:01DF', '06E8:0278', '06E8:0380', '06E8:04DB', '06E8:051B', '06E8:0596', '06E8:0657', '1B55:1735', '232A:01E3',
            '1B55:483C', '1B55:2700', '1B55:364E', '1B55:38CA', '1B55:35F5', '1B55:265B', '24BC:0D1C', '24BC:0CDC', '24BC:04C0', '26C9:0A2A', '26C9:0A67']
RUNS = {'067E': 700, '0030': 500, '021A': 300, '0278': 500, '0380': 800, '04DB': 200, '051B': 400, '0596': 400}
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

_BASE = []


def base_state():
    """one random state: each case patches the bytes it is about"""
    if not _BASE:
        rng = random.Random(SEED)
        ds = bytes(ORACLE.LISTING.data_bytes(0, 0x10000))
        _BASE.append((ds, {name: rng.randbytes(0x10000) for name in ORACLE.REGIONS}))
    return _BASE[0]


def w16(v):
    return (v & 0xFFFF).to_bytes(2, 'little')


def l32(v):
    return (v & 0xFFFFFFFF).to_bytes(4, 'little')


def amount(rng):
    """a money amount: small, at the edges of the interest and the sundries rules, or large"""
    return rng.choice([0, 1, -1, 500, -659, -660, -661, -662, 100000000, 98999999, 99000000, 99000001, -100000, rng.randrange(-2000000, 2000000), rng.randrange(-2 ** 31, 2 ** 31)])


def manager_state(rng, m, club, week):
    """the patches that make one manager's week: (data segment, regions)"""
    ds = [(0xDCB9 + m, bytes([club]))]
    patches = []
    rec = 62 * (club - 1)
    pids = rng.sample(range(1, 900), 60)
    squad = [p if rng.random() < 0.7 else 0 for p in pids[:20]]
    listed = [p if rng.random() < 0.4 else 0 for p in pids[20:40]]
    patches.append(('clubs', rec, b''.join(w16(p) for p in squad)))
    patches.append(('game', 0x28 * m + 0x30, b''.join(w16(p) for p in listed)))
    for p in squad + listed:
        patches.append(('p15', 15 * p + 9, bytes([rng.choice([0, 1, 100, 255, rng.randrange(256)])])))
    staff = [rng.randrange(1, 900) for _ in range(4)]
    patches.append(('clubs', rec + 0x2A, b''.join(w16(s) for s in staff)))
    main = rng.choice([0, staff[0], rng.randrange(1, 900)])
    patches.append(('clubs', rec + 0x30, w16(main)))
    for s in staff + [main]:
        patches.append(('staff', 4 * s + 2, bytes([rng.choice([0, 1, 100, 176, 208, 255, rng.randrange(256)]), rng.choice([0, 1, 2, 3, 4, 5, 0x80, 0xFF])])))
    patches += [('clubs', rec + 0x33, bytes([rng.choice([0, 1, 100, 0xB1, 255])])), ('clubs', rec + 0x36, bytes([rng.choice([0, 1, 2, 3, 4, 16, 17, 18, 255])])),
                ('clubs', rec + 0x37, bytes([rng.choice([0, 1, 2, 3, 4, 5, 6, 0x80, 0xFF])]))]
    kind = rng.choice([0, 0, 1, 2, 3, 8, 9, 0x80, rng.randrange(256)])
    third = rng.choice([0x80, 0x8F, 0x00, 0x70, rng.randrange(256)])
    patches.append(('schedule', (0xAE * club + 3 * week - 0xB1) & 0xFFFF, bytes([kind, rng.choice([0, 1, 1, 5]), third])))
    patches.append(('results', (0x3A * club + week - 0x3B) & 0xFFFF, bytes([rng.choice([0x12, 0x21, 0x11, 0x00, 0x0F, 0xF0, rng.randrange(256)])])))
    at = 0x5E * (m - 1)
    for off in (6, 0x0A, 0x0E, 0x12, 0x16, 0x1A, 0x22, 0x2A, 0x32, 0x3A, 0x46, 0x4A, 0x4E):
        patches.append(('money', at + off, l32(rng.choice([0, 1, 1000, rng.randrange(2000000), rng.randrange(2 ** 32)]))))
    patches.append(('money', at + 0x52, l32(amount(rng))))
    ds.append((0xD9E5 + club, bytes([rng.choice([0, 1, 100, 255, rng.randrange(256)])])))
    return ds, patches


def case(routine, words, ds=(), patches=()):
    return (routine, tuple(w & 0xFFFF for w in words), tuple(ds), tuple(patches))


def cases_of(runs=RUNS, seed=SEED):
    rng = random.Random(seed + 1)
    out = []
    for routine, count in runs.items():
        for _ in range(count):
            week = rng.choice([0, 6, 12, 58, 0x3A, 5, rng.randrange(60)])
            cpu = rng.choice([0, 0, 3])
            ds = [(0xA52A, bytes([cpu]))]
            patches = [('seed', 0, rng.randbytes(2))]
            managers = rng.choice([0, 1, 1, 2, 3]) if routine == '067E' else 2
            current = rng.randrange(1, 3)
            patches.append(('game', 0, bytes([week, 0, 0, managers, current])))
            clubs = rng.sample(range(1, 177), 3)
            for m in range(1, 4):
                club = clubs[m - 1] if not (routine == '067E' and rng.random() < 0.15) else 0
                more_ds, more = manager_state(rng, m, club or clubs[m - 1], week)
                ds += more_ds[1:] + [(0xDCB9 + m, bytes([club]))]
                patches += more
            words = [] if routine in ('067E', '0030', '021A', '0278') else [current]
            out.append(case(routine, words, ds, patches))
    return out


def state_of(c):
    ds, regions = base_state()
    ds = bytearray(ds)
    regions = {name: bytearray(data) for name, data in regions.items()}
    for at, raw in c[2]:
        ds[at:at + len(raw)] = raw
    for region, at, raw in c[3]:
        regions[region][at:at + len(raw)] = raw
    return bytes(ds), {name: bytes(data) for name, data in regions.items()}


POPPED = {'067E': 4, '0030': 2, '021A': 2, '0278': 2, '0380': 4, '04DB': 4, '051B': 4, '0596': 4}
_OUT = {}
_MACHINE = []


def machine_of():
    """one emulator for the whole process: each holds about 1 GiB of address space"""
    if not _MACHINE:
        _MACHINE.append(ORACLE.Machine())
    return _MACHINE[0]


def changes(before, after):
    out = []
    if len(before) != len(after):
        out.append((-1, len(after)))
    if before != after:
        for at in range(0, len(before), 256):
            if before[at:at + 256] != after[at:at + 256]:
                out += [(i, after[i]) for i in range(at, min(at + 256, len(before))) if before[i] != after[i]]
    return out


def run_case(c):
    if c not in _OUT:
        ds, regions = state_of(c)
        out = machine_of().run(c[0], ds, regions, list(c[1]))
        out['ds'] = changes(out['pointers'], out['ds'])
        del out['pointers']
        for name in ORACLE.REGIONS:
            out[name] = changes(regions[name], out[name])
        _OUT[c] = out
    return _OUT[c]


def run_model(model, w, c):
    routine, words = c[0], c[1]
    if routine == '067E':
        model.weekly_067e(w)
    elif routine == '0030':
        value = model.wages_0030(w)
        w.ax, w.dx = value & 0xFFFF, value >> 16
    elif routine == '021A':
        w.ax = model.staff_wages_021a(w)
    elif routine == '0278':
        model.broadcast_0278(w)
    elif routine == '0380':
        model.directors_0380(w, words[0])
    elif routine == '04DB':
        model.ground_04db(w, words[0])
    elif routine == '051B':
        model.season_end_051b(w, words[0])
    else:
        model.sponsorship_0596(w, words[0])


def compare(c, model=MODEL):
    out = run_case(c)
    if not out['returned']:
        return ['did not return']
    ds, regions = state_of(c)
    pointed = bytearray(ds)
    for at, name in ORACLE.POINTERS.items():
        pointed[at:at + 4] = w16(0) + w16(ORACLE.REGIONS[name])
    w = model.World(bytes(pointed), regions)
    try:
        run_model(model, w, c)
    except Exception as e:
        return [f'the model fails: {e!r}']
    bad = []
    for name, before, after in (('ds', bytes(pointed), w.ds), *((n, regions[n], w.r[n]) for n in ORACLE.REGIONS)):
        got = changes(before, bytes(after))
        if got != out[name]:
            bad.append(f'{name}: machine {out[name][:6]} model {got[:6]}')
    if out['calls'] != w.calls:
        bad.append(f"calls {out['calls']} != {w.calls}")
    if w.ax is not None and (out['ax'] != w.ax or (w.dx is not None and out['dx'] != w.dx)):
        bad.append(f"DX:AX {out['dx']:04X}:{out['ax']:04X} != {w.dx}:{w.ax:04X}")
    if out['popped'] != POPPED[c[0]]:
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

def one(routine, game=(), money=(), club=(), words=(), extra=()):
    """manager 1 of club 1 in week 12, no squad, no list, no staff, a week without a match, all money zero, then the patches"""
    patches = [('game', 0, bytes([12, 0, 0, 1, 1])), ('game', 0x58, bytes(40)), ('clubs', 0, bytes(62)), ('money', 0, bytes(0x5E)), ('schedule', 0, bytes(0x400)),
               ('results', 0, bytes(0x80)), ('clubs', 0x37, bytes([2])), ('clubs', 0x36, bytes([5])), ('staff', 0, bytes(4))]
    patches += [('game', at, raw) for at, raw in game] + [('money', at, raw) for at, raw in money] + [('clubs', at, raw) for at, raw in club] + list(extra)
    return case(routine, words, [(0xDCBA, b'\x01'), (0xA52A, b'\x00'), (0xD9E6, b'\x64')], patches)


def match(kind, week=12, club=1):
    """the schedule's three bytes of the club's week: a match of that kind"""
    return ('schedule', (0xAE * club + 3 * week - 0xB1) & 0xFFFF, bytes([kind, 1, 0x80]))


def claim_problems(model=MODEL):
    bad = []

    def need(ok, text):
        if not ok:
            bad.append(text)

    def money_after(c, *offsets):
        bad.extend(compare(c, model))
        out = run_case(c)
        data = bytearray(state_of(c)[1]['money'])
        for at, value in out['money']:
            data[at] = value
        got = [int.from_bytes(data[o:o + 4], 'little') for o in offsets]
        return got

    got = money_after(one('0596', words=(1,)), 0x0E)
    need(got == [44000], f'sponsorship of a sixth week: {got}')
    got = money_after(one('0596', game=[(0, b'\x07')], money=[(0x0E, l32(5))], words=(1,)), 0x0E)
    need(got == [0], f'sponsorship of another week: {got}')
    got = money_after(one('0278', extra=[match(3)]), 6, 0x0A)
    need(got == [10000, 1000], f'a cup match: {got}')
    for kind in (1, 2):
        got = money_after(one('0278', money=[(6, l32(5))], extra=[match(kind)]), 6, 0x0A)
        need(got == [0, 0], f'kind {kind}: {got}')
    got = money_after(one('04DB', words=(1,), extra=[]), 0x46)
    need(got == [25000], f'the ground: {got}')
    for place, want in ((1, 70000), (3, 30000), (4, 7)):
        got = money_after(one('051B', money=[(0x22, l32(7 if place == 4 else 0))], club=[(0x36, bytes([place])), (0x37, b'\x01')], words=(1,)), 0x22)
        need(got == [want], f'the prize of place {place}: {got}')
    got = money_after(one('0380', money=[(0x12, l32(9)), (0x52, l32(100000000))], club=[(0x30, w16(5))], words=(1,)), 0x12, 0x16)
    need(got == [0, 1000000], f'funds above 99,000,000: {got}')
    got = money_after(one('0380', money=[(0x52, l32(100000000))], words=(1,)), 0x16)
    need(got == [0], f'no directors, no sundries from funds: {got}')
    got = money_after(one('067E', money=[(0x52, l32(-6600)), (0x1A, l32(11)), (0x22, l32(22)), (0x2A, l32(33)), (0x3A, l32(44)), (0x32, l32(55))],
                          game=[(0, b'\x07')], club=[(0x30, w16(0))]), 0x42, 0x56, 0x1E, 0x1A, 0x26, 0x2E, 0x3E, 0x36, 0x32, 0x46, 0x5A, 0x52)
    ground = 25000
    spent = 10 + 55 + 44 + ground
    need(got == [10, 66, 11, 0, 22, 33, 44, 55, 0, ground, spent, (-6600 + 66 - spent) & 0xFFFFFFFF], f'a week in debt: {got}')
    c = one('067E', game=[(3, b'\x02')], extra=[])
    out = run_case(c)
    need(out['calls'] == [['38EF', 1], ['38EF', 2]], f"the statement: {out['calls']}")
    ds_patched = (0xDCBA, b'\x01')
    return bad


def record_now():
    rows = []
    for c in cases_of():
        out = run_case(c)
        rows.append([c[0], list(c[1]), out['ds'], *(out[n] for n in ORACLE.REGIONS), out['calls'], out['popped']])
    text = json.dumps(rows)
    rows = json.loads(text)
    return {'pins': pins_now(), 'cases': len(rows), 'digest': hashlib.sha256(text.encode()).hexdigest(), 'sample': [rows[600], rows[-1]]}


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
