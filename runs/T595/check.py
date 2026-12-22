#!/usr/bin/env python3
"""T595: the rating moves of a result, the gate, a cup round's winner and the staff raise, run as machine code against plain models (F590)."""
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
    spec = importlib.util.spec_from_file_location(f't595_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
CODE = ROOT / 'static/1-0-exe/code'
RECORD = HERE / 'routines-r0001.json'
ROUTINES = ['1998:1126', '1B55:284E', '1B55:72D6', '1B55:4A8F', '1998:1B99', '1998:10CA', '1998:0F06', '1998:0F7E', '1998:0E25', '1998:0DD5', '1998:0DAE',
            '1B55:265B', '1B55:2735', '1B55:2700', '1B55:1735', '1B55:0E7A', '232A:076D', '232A:01E3', '24BC:0259', '24BC:04FA', '24BC:0D01', '24BC:0CDC',
            '26C9:0A2A', '26C9:0A67']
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

ENTRY = {'1126': (0x1998, 0x1126, True, 8), '284E': (0x1B55, 0x284E, True, 4), '72D6': (0x1B55, 0x72D6, False, 10), '4A8F': (0x1B55, 0x4A8F, True, 8)}
RUNS = {'1126': 1200, '284E': 1500, '72D6': 700, '4A8F': 500}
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


def case(routine, words, ds=(), patches=(), ss=(), answers=()):
    return (routine, tuple(w & 0xFFFF for w in words), tuple(ds), tuple(patches), tuple(ss), tuple(answers))


def two_clubs(rng):
    """two different clubs of 1 .. 176 with their records, squads and staff"""
    first, second = rng.sample(range(1, 177), 2)
    pids = rng.sample(range(1, 900), 44)
    patches = []
    for k, club in enumerate((first, second)):
        rec = 62 * (club - 1)
        squad = [p if rng.random() < 0.9 else 0 for p in pids[22 * k:22 * k + 20]]
        patches.append(('clubs', rec, b''.join(w16(p) for p in squad)))
        entries = [rng.choice([0, 1, rng.randrange(1, 900)]) for _ in range(2)]
        patches += [('clubs', rec + 0x28, w16(entries[0]) + w16(entries[1])), ('clubs', rec + 0x33, bytes([rng.choice([0, 80, 0xB1, 255, rng.randrange(256)])])),
                    ('clubs', rec + 0x36, bytes([rng.choice([0, 0, 1, 2, 8, 16, 31, 32, 255])])), ('clubs', rec + 0x37, bytes([rng.choice([0, 1, 2, 3, 4, 5, 6, 0x80, 0xFF])])),
                    ('clubs', rec + 0x3A, bytes([rng.choice([0, 0, 0, 1, 255])]))]
        patches += [('staff', 4 * e + 2, bytes([rng.choice([0, 1, 2, 100, 175, 176, 177, 255, rng.randrange(256)])])) for e in entries]
        for p in squad + [0]:
            row = bytearray(rng.randbytes(15))
            row[6] = rng.choice([0, 1, 2, 7, 8, 9, 15, 16, 17, 23, 24, 25, 31, 32, 33, 100, 127, 128, 255, rng.randrange(256)])
            patches.append(('p15', 15 * p, bytes(row)))
            eight = bytearray(rng.randbytes(8))
            eight[0] = rng.choice([first, second, first, rng.randrange(256)])
            eight[7] = rng.choice([0, 0, 1, 2, 3])
            patches.append(('p8', 8 * p, bytes(eight)))
    return first, second, patches


def cases_of(runs=RUNS, seed=SEED):
    rng = random.Random(seed + 1)
    out = []
    for _ in range(runs.get('1126', 0)):
        home, away, patches = two_clubs(rng)
        goals = [rng.choice([0, 0, 1, 2, 3, 9, 100, 200, 255]) for _ in range(2)]
        if rng.random() < 0.3:
            goals[1] = goals[0]
        ds = [(0xD086, bytes(goals)), (0xD6E4, w16(rng.choice([home, away, 7]))), (0xD6E6, w16(rng.choice([away, home, 9]))), (0xD6DD, bytes([rng.choice([0, 1, 1])])),
              (0xD075, bytes([rng.choice([0, 0, 1])])), (0xD0C4, bytes([rng.choice([0, 0, 1]), rng.choice([0, 0, 1])]))]
        marks = [rng.choice([0x37 - 50, 0x37 - 51, 0x37 - 1, 0x37, 0x37 + 19, 0x37 + 20, 0x37 + 39, 0x37 + 40, 0x37 + 79, 0x37 + 80, 0x37 + 149, 0x37 + 150, 0x37 + 299,
                             0x37 + 300, 0x37 + 5000, 0x37 + 5001, 0x37 + 10000, 0x37 + 9960, rng.randrange(65536)]) for _ in range(40)]
        ds.append((0xD146, b''.join(w16(v) for v in marks)))
        patches.append(('seed', 0, rng.randbytes(2)))
        out.append(case('1126', [home, away], ds, patches))
    for _ in range(runs.get('284E', 0)):
        first, second, patches = two_clubs(rng)
        week = rng.randrange(1, 60)
        patches += [('game', 0, bytes([week])), ('seed', 0, rng.randbytes(2))]
        ds = [(0xD6E4, w16(first)), (0xD6E6, w16(second)), (0xD6DD, bytes([rng.choice([0, 1, 1])])),
              (0xDCBA, bytes([rng.choice([first, second, 200]), rng.choice([second, first, 201, 202])]))]
        for club in (first, second):
            kind = rng.choice([0, 0, 1, 2, 3, 4, 5, 8, 9, 0xFF])
            patches.append(('schedule', 0xAE * club + 3 * week - 0xB1, bytes([kind, rng.randrange(256), rng.choice([0, 1, 1, 0x10, 0x11, 5, rng.randrange(256)])])))
            ds += [(0xD935 + club, bytes([rng.choice([0, 18, 100, 197, 198, 255, rng.randrange(256)])])),
                   (0xD9E5 + club, bytes([rng.choice([0, 1, 5, 40, 75, 110, 255, rng.randrange(256)])]))]
        out.append(case('284E', [], ds, patches))
    for _ in range(runs.get('72D6', 0)):
        first, second, patches = two_clubs(rng)
        week = rng.randrange(1, 60)
        kind = rng.choice([8, 8, 0, 1, 5, 7, 9, 0x108, 0xFF08])
        frame = 0x8000
        ss = [(frame + 6, w16(week) + w16(first))]
        patches += [('schedule', 0xAE * first + 3 * week - 0xB1, bytes([rng.randrange(256), second, rng.choice([0x80, 0x8F, 0, rng.randrange(256)])])),
                    ('results', 0x3A * first + week - 0x3B, bytes([rng.choice([0x12, 0x21, 0x11, 0x00, rng.randrange(256)])]))]
        ds = [(0xDCBA, bytes([rng.choice([first, second, 200]), rng.choice([second, first, 201])]))]
        out.append(case('72D6', [kind, rng.randrange(65536), rng.randrange(65536), frame], ds, patches, ss, (rng.choice([0, 1, 0x100, 0x101]),)))
    for _ in range(runs.get('4A8F', 0)):
        club, _, patches = two_clubs(rng)
        out.append(case('4A8F', [club, rng.choice([0, 1, -1, 4, -4, 100, -100, 176, -176, 0x7FFF, -0x8000, rng.randrange(65536)])], [], patches))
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


def run_case(c):
    if c not in _OUT:
        ds, ss, regions = state_of(c)
        seg, off, far, _ = ENTRY[c[0]]
        out = machine_of().run(seg, off, far, list(c[1]), ds, ss, regions, c[5])
        out['ds'] = changes(ds, out['ds'])
        for name in ORACLE.REGIONS:
            out[name] = changes(regions[name], out[name])
        _OUT[c] = out
    return _OUT[c]


def run_model(model, w, c):
    routine, words = c[0], c[1]
    if routine == '1126':
        model.result_1126(w, words[0], words[1])
    elif routine == '284E':
        model.gate_284e(w)
    elif routine == '72D6':
        model.round_winner_72d6(w, words[0], words[1], words[2], words[3])
    else:
        model.raise_4a8f(w, words[0], model.signed16(words[1]))


def compare(c, model=MODEL):
    out = run_case(c)
    if not out['returned']:
        return ['did not return']
    ds, ss, regions = state_of(c)
    w = model.World(ORACLE, ds, ss, regions, c[5])
    try:
        run_model(model, w, c)
    except Exception as e:
        return [f'the model fails: {e!r}']
    bad = []
    for name, before, after in (('ds', ds, w.ds), *((n, regions[n], w.r[n]) for n in ORACLE.REGIONS)):
        got = changes(before, bytes(after))
        if got != out[name]:
            bad.append(f'{name}: machine {out[name][:6]} model {got[:6]}')
    if out['calls'] != w.calls:
        bad.append(f"calls {out['calls']} != {w.calls}")
    if out['popped'] != ENTRY[c[0]][3]:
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

HOME, AWAY = 3, 4


def plain(club, rank_byte=0, players=()):
    """a club whose rank is 0xB1 - 0xB1 + 0x10 - 8 = 8 less `rank_byte`, with the squad given and no staff"""
    r = 62 * (club - 1)
    return [('clubs', r, b''.join(w16(p) for p in players) + bytes(40 - 2 * len(players))), ('clubs', r + 0x28, bytes(4)), ('clubs', r + 0x33, bytes([0xB1 + rank_byte & 0xFF])),
            ('clubs', r + 0x36, b'\x08'), ('clubs', r + 0x37, b'\x01'), ('clubs', r + 0x3A, b'\x00')]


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

    for rating, delta, want in ((100, 4, 104), (175, 4, 176), (2, -4, 1), (100, -100, 1), (100, 0, 100), (1, 0x7FFF, 1)):
        c = case('4A8F', [HOME, delta], [], [('clubs', 62 * (HOME - 1) + 0x28, w16(5) + w16(0)), ('staff', 22, bytes([rating])), ('staff', 2, b'\x33')])
        got = after(c, 'staff', 22, 1)[0]
        need(got == want and after(c, 'staff', 2, 1) == b'\x33', f'the raise of {rating} by {delta}: {got}')

    def match(goals, staff=(100, 100), friendly=False, rank=(0, 0)):
        patches = plain(HOME, rank[0]) + plain(AWAY, rank[1]) + [('clubs', 62 * (HOME - 1) + 0x28, w16(5) + w16(0)), ('clubs', 62 * (AWAY - 1) + 0x28, w16(6) + w16(0)),
                                                                  ('staff', 22, bytes([staff[0]])), ('staff', 26, bytes([staff[1]])), ('p15', 6, b'\x10'), ('seed', 0, bytes(2))]
        return case('1126', [HOME, AWAY], [(0xD086, bytes(goals)), (0xD6DD, bytes([not friendly])), (0xD075, b'\0')], patches)

    for goals, home, away in (((3, 0), 103, 97), ((0, 3), 94, 106), ((1, 1), 100, 100), ((2, 1), 101, 99)):
        c = match(goals)
        got = after(c, 'staff', 22, 1)[0], after(c, 'staff', 26, 1)[0]
        need(got == (home, away), f'the move for {goals}: {got}')
    need(after(match((3, 0), friendly=True), 'staff', 22, 1) == b'\x64', 'a friendly moves no staff')
    got = after(match((0, 0), rank=(64, 0)), 'staff', 22, 1)[0]                # rank of home 8 - 64, of away 8: (8 + 56) / 32 = 2
    need(got == 102, f'the move by the ranks: {got}')

    for mark, step in ((-51, -4), (-50, -3), (-1, -3), (0, -2), (19, -2), (20, -1), (39, -1), (40, 0), (79, 0), (80, 1), (149, 1), (150, 2), (299, 2), (300, 3)):
        patches = plain(HOME, players=(10,)) + plain(AWAY) + [('clubs', 62 * (HOME - 1) + 0x3A, b'\x01'), ('p15', 156, b'\x10'), ('p8', 80, bytes([HOME]) + bytes(6) + b'\x01')]
        c = case('1126', [HOME, AWAY], [(0xD086, b'\0\0'), (0xD6E4, w16(HOME)), (0xD6E6, w16(AWAY)), (0xD075, b'\0'), (0xD6DD, b'\0'),
                                         (0xD146 + 2, w16(mark + 0x37))], patches)
        got = after(c, 'p15', 156, 1)[0]
        need(got == 16 + step, f'the form after a number of {mark}: {got}')

    def attendance(kind, third, limit_room, seed=b'\0\0', crowd_table=200, limit=()):
        week = 10
        patches = plain(HOME) + plain(AWAY) + [('game', 0, bytes([week])), ('seed', 0, seed), ('schedule', 0xAE * HOME + 3 * week - 0xB1, bytes([0, 0, 0])),
                                               ('schedule', 0xAE * AWAY + 3 * week - 0xB1, bytes([kind, 0, third]))]
        ds = [(0xD6E4, w16(HOME)), (0xD6E6, w16(AWAY)), (0xD6DD, b'\x01'), (0xDCBA, bytes([AWAY, 99])), (0xD935 + HOME, b'\xc6'), (0xD935 + AWAY, b'\xc6'),
              (0x1022, bytes([crowd_table] * 24)), (0xD9E5 + AWAY, bytes([limit_room])), *limit]
        return case('284E', [], ds, patches)

    def crowd_of(c):
        return int.from_bytes(after(c, 'ds', 0xD6E8, 4), 'little')

    full = crowd_of(attendance(0, 0, 0))
    need(full % 1000 and 109000 < full <= 110000, f'a league match stops under 110 thousand: {full}')
    cup = crowd_of(attendance(3, 0, 0))
    need(74000 < cup <= 75000, f'a cup match stops under 75 thousand: {cup}')
    # the two limits are strict: a crowd of exactly the limit's thousands stays, as does one that exactly fills the ground
    free = crowd_of(attendance(0, 0, 0, crowd_table=60, limit=((0x1086, b'\xff'),)))
    again = crowd_of(attendance(0, 0, 0, crowd_table=60, limit=((0x1086, bytes([free // 1000])),)))
    need(free < 250000 and again == free, f'a crowd in the limit\'s own thousand is not cut: {free} {again}')

    def fills(seed, third=1):
        ds, ss, regions = state_of(attendance(0, third, 255, seed=seed.to_bytes(2, 'little'), crowd_table=40,
                                              limit=((0x1086, b'\xff'),) if not third else ()))
        w = MODEL.World(ORACLE, ds, ss, regions, ())
        MODEL.gate_284e(w)
        return int.from_bytes(w.ds[0xD6E8:0xD6EC], 'little')

    seed = next(s for s in range(65536) if fills(s) % 1000 == 0)
    exact = fills(seed)
    got = crowd_of(attendance(0, 1, exact // 1000, seed=seed.to_bytes(2, 'little'), crowd_table=40))
    need(got == exact, f'a ground exactly filled: {got} for {exact}')
    seed = next(s for s in range(65536) if fills(s, 0) % 1000 < fills(s, 0) // 1000)        # just past a whole thousand
    free = fills(seed, 0)
    got = crowd_of(attendance(0, 0, 0, seed=seed.to_bytes(2, 'little'), crowd_table=40, limit=((0x1086, bytes([free // 1000 - 1])),)))
    need((free // 1000 - 1) * 1000 - 500 <= got < (free // 1000 - 1) * 1000, f'one thousand over the limit is cut: {free} to {got}')
    room = crowd_of(attendance(0, 1, 40))
    need(39950 < room <= 40000, f'a ground of 40 thousand: {room}')
    c = attendance(0, 0, 0)
    money = int.from_bytes(after(c, 'money', 0x1A, 4), 'little')
    need(money == full * 4 // 2 or money == full * 3 // 2, f'the receipts: {money} of {full}')
    log = after(c, 'log', 0x24, 4)
    need(log[0] == full // 1000 and log[1] + 256 * log[2] == full % 1000 and log[3] == AWAY, f'the log of the week: {log}')

    def tie(kind, won, result=0x12, third=0, humans=(99, 98)):
        week = 7
        ss = [(0x8006, w16(week) + w16(HOME))]
        patches = plain(HOME) + plain(AWAY) + [('schedule', 0xAE * HOME + 3 * week - 0xB1, bytes([0, AWAY, third])), ('results', 0x3A * HOME + week - 0x3B, bytes([result]))]
        return case('72D6', [kind, 0x55, 0x66, 0x8000], [(0xDCBA, bytes(humans))], patches, ss, (won,))

    out = run(tie(8, 1))
    need(out['calls'] == [['1ADA', HOME, 0x30, 0x35], ['4B1C', HOME, 0x66]], f'the two legs won: {out["calls"]}')
    need(after(tie(8, 0x100), 'clubs', 62 * (AWAY - 1) + 0x38, 1) == b'\x55', 'the other club takes the code')
    for result, third, winner in ((0x12, 0, HOME), (0x21, 0, AWAY), (0x22, 0, AWAY), (0x21, 0x80, HOME)):
        out = run(tie(1, 0, result, third))
        need(out['calls'][0] == ['4B1C', winner, 0x66], f'the result {result:02X}, status {third:02X}: {out["calls"]}')
    out = run(tie(1, 0, humans=(HOME, 99)))
    need(out['calls'][1:] == [['6F7F', 1, 1], ['34B1', 1, 7, 1]], f'the first manager is congratulated: {out["calls"]}')
    out = run(tie(1, 0, humans=(99, HOME)))
    need(out['calls'][1:] == [['6F7F', 2, 1], ['34B1', 2, 7, 1]], f'the second manager: {out["calls"]}')
    return bad


def record_now():
    rows = []
    for c in cases_of():
        out = run_case(c)
        rows.append([c[0], list(c[1]), out['ds'], *(out[n] for n in ORACLE.REGIONS), out['calls'], out['popped']])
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
