#!/usr/bin/env python3
"""T607: five list and drawing routines of segment 06E8 run as machine code against plain models (F602)."""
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
    spec = importlib.util.spec_from_file_location(f't607_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
CODE = ROOT / 'static/1-0-exe/code'
RECORD = HERE / 'routines-r0001.json'
ROUTINES = ['06E8:1D4F', '06E8:1D94', '06E8:1E05', '06E8:2CEA', '06E8:346F', '1B55:0EE3', '1B55:0EA2', '1B55:0E7A', '1B55:1542', '1B55:724A', '1B55:44DC',
            '232A:01E3', '232A:07C9', '24BC:0259', '24BC:01C2', '26C9:0B6D', '26C9:0BD2', '26C9:0B53', '26C9:0C6F', '26C9:190A']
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

ENTRY = {'1D4F': (0x1D4F, False, 8), '1D94': (0x1D94, False, 10), '1E05': (0x1E05, False, 10), '2CEA': (0x2CEA, True, 14), '346F': (0x346F, False, 6)}
RUNS = {'1D4F': 400, '1D94': 600, '1E05': 500, '2CEA': 500, '346F': 1200}
FRAME = ORACLE.FRAME
_BASE = []
_IMAGE = {}


def base_state():
    if not _BASE:
        rng = random.Random(SEED)
        ds = bytearray(ORACLE.LISTING.data_bytes(0, 0x10000))
        for name, (at, seg) in ORACLE.REGIONS.items():
            if at:
                ds[at:at + 4] = bytes(2) + seg.to_bytes(2, 'little')
        _BASE.append((bytes(ds), rng.randbytes(0x10000), {name: rng.randbytes(ORACLE.SIZE) for name in ORACLE.REGIONS}))
    return _BASE[0]


def cs_text(at):
    """the Pascal string of the code segment 06E8 at `at`"""
    if not _IMAGE:
        _IMAGE.update(ORACLE.image())
    base = 0x06E8 * 16 + at
    return bytes(_IMAGE[base + 1 + i] for i in range(_IMAGE[base]))


def w16(v):
    return (v & 0xFFFF).to_bytes(2, 'little')


def case(routine, words, ds=(), patches=(), ss=()):
    return (routine, tuple(w & 0xFFFF for w in words), tuple(ds), tuple(patches), tuple(ss))


def named_player(rng, pid):
    """the patches of one player's name (two offsets and the text between them) and of his rows"""
    name = bytes(rng.choice(b'ABCDEFGH .') for _ in range(rng.choice([0, 3, 7, 10, 11])))
    start = rng.randrange(0x100, 0x3000)
    row = bytearray(rng.randbytes(15))
    row[8] = rng.choice([0, 1, 100, 200, rng.randrange(256)])
    row[0x0B] = rng.choice([0, 0x80, 0x20, 0x02, 0x55, rng.randrange(256)])
    eight = bytearray(rng.randbytes(8))
    eight[7] = rng.choice([0, 1, 2, 3, 7, rng.randrange(256)])
    return [('offsets', 2 * pid, w16(start) + w16(start + len(name))), ('text', start, name), ('p15', 15 * pid, bytes(row)), ('p8', 8 * pid, bytes(eight))]


def club_patches(rng, club):
    r = 62 * (club - 1)
    return [('clubs', r + 0x37, bytes([rng.choice([0, 1, 2, 3, 4, 0xFF, 0x80, rng.randrange(256)])])),
            ('clubs', r + 0x32, bytes([rng.choice([0, 20, 39, 255])])),
            ('names', 16 * club - 0x10, bytes([8]) + bytes(rng.choice(b'IJKLMNOP') for _ in range(8)))]


def cases_of(runs=RUNS, seed=SEED):
    rng = random.Random(seed + 1)
    out = []
    listed = ORACLE.REGIONS['list'][1]
    record = ORACLE.REGIONS['record'][1]
    for _ in range(runs.get('1D4F', 0)):
        ids = [rng.choice([0, 0, rng.randrange(1, 900)]) for _ in range(20)]
        out.append(case('1D4F', [rng.randrange(1, 177), listed, 0x40], [], [('list', 0x40 + 2 * i, w16(p)) for i, p in enumerate(ids)]))
    for routine in ('1D94', '1E05'):
        for _ in range(runs.get(routine, 0)):
            club = rng.choice([0, 1, 2, 50, 176, rng.randrange(1, 177)]) if routine == '1D94' else rng.randrange(1, 177)
            pid = rng.randrange(1, 900)
            row = [club, rng.choice([0, 1, 2, 3, 4, 0x80, 0xFF, rng.randrange(256)]), rng.choice([0, 0x11, 0x12, 0x21, 0xF0, 0x0F, rng.randrange(256)]),
                   rng.randrange(256), rng.randrange(256), rng.choice([0, 1, 2, 3, rng.randrange(256)])]
            if routine == '1E05':
                row = list(w16(pid)) + list(w16(rng.choice([0, 1, 250, 1000, 65535, rng.randrange(65536)]))) + [rng.choice(b'GDMF*'), rng.choice([0, 1, 2, rng.randrange(256)])]
            ds = [(0xDCBA, bytes([rng.choice([club, 200]), rng.choice([club, 201])]))]
            patches = [('record', 0x20, bytes(row))] + club_patches(rng, max(club, 1)) + named_player(rng, pid)
            out.append(case(routine, [record, 0x20, rng.choice([3, 10, 24, 0x105, rng.randrange(65536)]), 0x1234], ds, patches))
    for _ in range(runs.get('2CEA', 0)):
        club, pid, slot = rng.randrange(1, 177), rng.randrange(1, 900), rng.randrange(1, 21)
        out.append(case('2CEA', [pid, club, slot, listed, 0x40], [], club_patches(rng, club)))
    for _ in range(runs.get('346F', 0)):
        pid = rng.randrange(1, 900)
        clubs = [rng.choice([0, 1, 2, 50, 176]) for _ in range(2)]
        ss = [(FRAME - 0x0E, w16(rng.choice([0, 0, 1, 5, 0xFFFF]))), (FRAME - 2, w16(rng.choice([2, 3, 12, 13, 14, 15, 30]))),
              (FRAME - 8, w16(clubs[0])), (FRAME - 6, w16(clubs[1]))]
        patches = named_player(rng, pid) + [('letters', pid, bytes([rng.choice(b'GDMF*')]))]
        for club in clubs:
            patches += club_patches(rng, max(club, 1))
        ds = [(0xDCBA, bytes([rng.choice([clubs[0], 200]), rng.choice([clubs[1], 201])]))]
        out.append(case('346F', [pid, FRAME], ds, patches, ss))
    return out


def state_of(c):
    ds, ss, regions = base_state()
    ds, ss = bytearray(ds), bytearray(ss)
    regions = {name: bytearray(data) for name, data in regions.items()}
    for at, raw in c[2]:
        ds[at:at + len(raw)] = raw
    for region, at, raw in c[3]:
        regions[region][at:at + len(raw)] = raw
    for at, raw in c[4]:
        ss[at:at + len(raw)] = raw
    return bytes(ds), bytes(ss), {name: bytes(data) for name, data in regions.items()}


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


def window(ss):
    return ss[FRAME - 0x20:FRAME + 0x20]


def run_case(c):
    if c not in _OUT:
        ds, ss, regions = state_of(c)
        off, far, _ = ENTRY[c[0]]
        out = machine_of().run(off, far, list(c[1]), ds, ss, regions)
        out['ds'] = changes(ds, out['ds'])
        out['ss'] = changes(window(ss), out['ss'])
        for name in ORACLE.REGIONS:
            out[name] = changes(regions[name], out[name])
        _OUT[c] = out
    return _OUT[c]


def run_model(model, w, c):
    routine, words = c[0], c[1]
    if routine == '1D4F':
        model.release_all_1d4f(w, words[0])
    elif routine == '1D94':
        model.result_line_1d94(w, words[2])
    elif routine == '1E05':
        model.player_line_1e05(w, words[2])
    elif routine == '2CEA':
        model.join_2cea(w, words[2], words[1], words[0])
    else:
        model.squad_line_346f(w, words[0], words[1])


def pointed(c, regions):
    """the regions as the model sees them: the record and the list at the offset the case passes, moved to the region's start"""
    regions = dict(regions)
    if c[0] in ('1D94', '1E05'):
        at = c[1][1]
        regions['record'] = regions['record'][at:] + regions['record'][:at]
    if c[0] in ('1D4F', '2CEA'):
        at = c[1][2] if c[0] == '1D4F' else c[1][4]
        regions['list'] = regions['list'][at:] + regions['list'][:at]
    return regions


def compare(c, model=MODEL):
    out = run_case(c)
    if not out['returned']:
        return ['did not return']
    ds, ss, plain = state_of(c)
    regions = pointed(c, plain)
    w = model.World(ORACLE, ds, ss, regions, cs_text)
    try:
        run_model(model, w, c)
    except Exception as e:
        return [f'the model fails: {e!r}']
    bad = []
    for name, before, after in (('ds', ds, w.ds), ('ss', window(ss), window(w.ss))):
        got = changes(before, bytes(after))
        if got != out[name]:
            bad.append(f'{name}: machine {out[name][:6]} model {got[:6]}')
    for name in ORACLE.REGIONS:
        got = changes(regions[name], bytes(w.r[name]))
        if name == 'list' and c[0] == '2CEA':
            got = [((i + c[1][4]) % ORACLE.SIZE, v) for i, v in got]
        if got != out[name]:
            bad.append(f'{name}: machine {out[name][:6]} model {got[:6]}')
    if out['calls'] != w.calls:
        first = next((i for i, (a, b) in enumerate(zip(out['calls'], w.calls)) if a != b), min(len(out['calls']), len(w.calls)))
        bad.append(f"calls differ at {first} of {len(out['calls'])}/{len(w.calls)}: {out['calls'][first:first + 2]} != {w.calls[first:first + 2]}")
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

def claim_problems(model=MODEL):
    bad = []

    def need(ok, text):
        if not ok:
            bad.append(text)

    def run(c):
        bad.extend(compare(c, model))
        return run_case(c)

    def named(out, name):
        return [x for x in out['calls'] if x[0] == name]

    listed, record = ORACLE.REGIONS['list'][1], ORACLE.REGIONS['record'][1]
    ids = [7, 0, 9] + [0] * 16 + [11]
    out = run(case('1D4F', [3, listed, 0x40], [], [('list', 0x40, b''.join(w16(p) for p in ids))]))
    need(out['calls'] == [['1B55:6447', p, 3, 0, 0, 0] for p in (7, 9, 11)], f'the release of the whole list: {out["calls"]}')

    club = [('names', 16 * 5 - 0x10, b'\x04CITY'), ('clubs', 62 * 4 + 0x37, b'\x01')]

    def line(routine, row_bytes, extra=(), ds=()):
        return case(routine, [record, 0, 12, 0x1234], ds, [('record', 0, bytes(row_bytes))] + club + list(extra))

    table = base_state()[0]
    out = run(line('1D94', [0, 1, 0x21, 0, 0, 0]))
    need(not out['calls'], 'the club 0 draws nothing')
    for score, home, away, mark in ((0x21, 1, 2, table[0x0FE0]), (0x12, 2, 1, table[0x0FE1]), (0x33, 3, 3, 6), (0xF0, 0, 15, table[0x0FE0])):
        c = line('1D94', [5, 1, score, 0, 0, 0])
        out = run(c)
        digits = [bytes.fromhex(x[1]) for x in out['calls'] if x[0] in ('232A:0283', '232A:039D')]
        need(digits == [str(home).encode(), str(away).encode()], f'the score {score:02X}: {digits}')
        data = dict(out['ds'])
        need(data.get(0xDD64, state_of(c)[0][0xDD64]) == mark, f'the mark of {score:02X}')
    out = run(line('1D94', [5, 1, 0x21, 0, 0, 0]))
    need(named(out, '232A:041B')[1][1:5] == [table[0xA23D], b'CITY'.hex(), 12, 0x3D], f'the club in its colour: {named(out, "232A:041B")[1]}')

    player = [('offsets', 2 * 40, w16(0x100) + w16(0x103)), ('text', 0x100, b'BOB'), ('letters', 40, b'M'), ('p15', 15 * 40 + 8, b'\x64'), ('p15', 15 * 40 + 0x0B, b'\x00'),
              ('p8', 8 * 40 + 7, b'\x02')]
    out = run(line('1E05', list(w16(40)) + list(w16(0)) + [ord('D'), 1], player))
    need(not out['calls'], 'no second word, no line')
    out = run(line('1E05', list(w16(40)) + list(w16(250)) + [ord('D'), 1], player))
    need(bytes.fromhex(out['calls'][0][2]) == b'D BOB' and out['calls'][0][1] == table[0x8709] and bytes.fromhex(out['calls'][1][1]) == b'250', f'the line: {out["calls"]}')

    squad = [('list', 0, bytes(40))]
    c = case('2CEA', [40, 5, 3, listed, 0], [], [('clubs', 62 * 4 + 0x32, b'\x13')] + squad)
    out = run(c)
    need(dict(out['list']) == {4: 40} and dict(out['clubs']) == {62 * 4 + 0x32: 0x14}, f'the player takes slot 3: {out["list"]} {out["clubs"]}')
    need(dict(out['p8']).get(8 * 40) == 5 or state_of(c)[2]['p8'][8 * 40] == 5, 'his club byte')

    def squad_line(count, row, status=0, energy=100, pos=2):
        ss = [(FRAME - 0x0E, w16(count)), (FRAME - 2, w16(row)), (FRAME - 8, w16(0)), (FRAME - 6, w16(0))]
        patches = player + [('p15', 15 * 40 + 8, bytes([energy])), ('p15', 15 * 40 + 0x0B, bytes([status])), ('p8', 8 * 40 + 7, bytes([pos]))]
        return case('346F', [40, FRAME], [], patches, ss)

    out = run(squad_line(0, 9))
    need([x[0] for x in out['calls'][:2]] == ['232A:052F'] * 2 and len(named(out, '232A:041B')) == 27 and dict(out['ss']).get(0x1E) == 3, f'the first line: {len(out["calls"])}')
    out = run(squad_line(1, 9))
    need(len(named(out, '232A:052F')) == 0 and named(out, '232A:041B')[0][1:4] == [table[0x870A], b'M'.hex(), 10], f'a later line: {out["calls"][:2]}')
    out = run(squad_line(1, 14))
    need(not out['calls'] and dict(out['ss']).get(0x1E) is None, 'a full page takes no more')
    for status, energy, want in ((0, 0, 6), (0x80, 100, 5), (0x20, 100, 5), (0x02, 100, 4), (0x40, 100, table[0x870A]), (0x80, 0, 6)):
        out = run(squad_line(1, 3, status, energy))
        need(named(out, '232A:041B')[0][1] == want, f'the colour of status {status:02X} energy {energy}')
    return bad


def record_now():
    rows = []
    for c in cases_of():
        out = run_case(c)
        rows.append([c[0], list(c[1]), out['ds'], out['ss'], *(out[n] for n in ORACLE.REGIONS), out['calls'], out['popped']])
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
