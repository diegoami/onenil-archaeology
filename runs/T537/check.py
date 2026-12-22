#!/usr/bin/env python3
"""T537: ten routines of segment 1B55 run as machine code against plain models (F532)."""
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
    spec = importlib.util.spec_from_file_location(f't537_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
CODE = ROOT / 'static/1-0-exe/code'
RECORD = HERE / 'routines-r0001.json'
ROUTINES = ['1B55:1D7E', '1B55:1E90', '1B55:1F46', '1B55:2700', '1B55:2EFA', '1B55:311E', '1B55:321F', '1B55:3323', '1B55:35F5', '1B55:38CA',
            '1B55:0F3B', '1B55:10AF', '1B55:265B', '1B55:357B', '1B55:364E', '232A:07C9', '1B55:4E0C', '1B55:0EE3', '1B55:0EA2', '1B55:0E7A', '1B55:4F89', '24BC:0259', '24BC:04C0',
            '24BC:04FA', '26C9:0A67', '26C9:0B6D', '26C9:0C6F', '26C9:1986']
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

ENTRY = {'1D7E': (0x1D7E, True, 10), '1E90': (0x1E90, True, 10), '1F46': (0x1F46, True, 6), '311E': (0x311E, True, 6),
         '2700': (0x2700, True, 6), '2EFA': (0x2EFA, True, 8), '321F': (0x321F, True, 6), '3323': (0x3323, True, 6), '35F5': (0x35F5, True, 6),
         '38CA': (0x38CA, True, 6)}
RETURNING = ('2700', '35F5', '38CA')
RUNS = {'1D7E': 900, '1E90': 300, '1F46': 600, '311E': 600, '2700': 200, '2EFA': 800, '321F': 500, '3323': 500, '35F5': 500, '38CA': 400}
_BASE = []
_IMAGE = {}


def base_state():
    if not _BASE:
        rng = random.Random(SEED)
        ds = bytearray(ORACLE.LISTING.data_bytes(0, 0x10000))
        for name, (at, seg) in ORACLE.REGIONS.items():
            ds[at:at + 4] = bytes(2) + seg.to_bytes(2, 'little')
        _BASE.append((bytes(ds), rng.randbytes(0x10000), {name: rng.randbytes(ORACLE.SIZE) for name in ORACLE.REGIONS}))
    return _BASE[0]


def cs_text(at):
    """the Pascal string of the code segment 1B55 at `at`"""
    if not _IMAGE:
        _IMAGE.update(ORACLE.image())
    base = 0x1B55 * 16 + at
    return bytes(_IMAGE[base + 1 + i] for i in range(_IMAGE[base]))


def w16(v):
    return (v & 0xFFFF).to_bytes(2, 'little')


def pascal(text):
    return bytes([len(text)]) + text


def case(routine, words, ds=(), patches=()):
    return (routine, tuple(w & 0xFFFF for w in words), tuple(ds), tuple(patches))


def word_text(rng, most):
    return bytes(rng.choice(b'abcDEf .') for _ in range(rng.randrange(1, most + 1)))


def staff_entry(rng, entry):
    """one staff entry: rating and role, surname, initial and nationality"""
    role = rng.choice([0, 1, 1, 2, 3, 4, 5, rng.randrange(256)])
    rating = rng.choice([0, 1, 8, 9, 16, 17, 175, 176, 177, 255, rng.randrange(256)])
    return [('staff', 4 * entry + 2, bytes([rating, role])), ('people', 11 * entry, pascal(word_text(rng, 9))),
            ('initials', entry, bytes([rng.choice(b'ABCDEFG')])), ('home', entry, bytes([rng.randrange(40)]))]


def quality_tables(rng):
    """the words of quality and the table of which word each step takes"""
    patches = [(0x0FE0, rng.randbytes(1) + bytes(rng.randrange(1, 60) for _ in range(120)))]
    for i in range(60):
        patches.append((0x8A0C + 16 * i, pascal(word_text(rng, 15 if rng.random() < 0.2 else 8))))
    return patches


def squad(rng, club):
    ids = [rng.choice([0, rng.randrange(1, 900), rng.randrange(1, 900), rng.randrange(1, 900)]) for _ in range(11)]
    patches = [('clubs', 62 * (club - 1), b''.join(w16(p) for p in ids))]
    for p in ids + [0]:
        row = bytearray(rng.randbytes(15))
        row[6] = rng.choice([0, 1, 31, 32, 33, 127, 128, 200, rng.randrange(256)])
        row[7] = rng.choice([0, 1, 100, 127, 128, 255, rng.randrange(256)])
        row[8] = rng.choice([0, 1, 100, 127, 128, 100, 100, 100])
        row[0x0B] = rng.choice([0, 0, 0, 1, 2, 4, 0x20, 0x40, 0x80, rng.randrange(256)])
        eight = bytearray(rng.randbytes(8))
        eight[1] = rng.choice([14, 16, 17, 18, 19, 25, rng.randrange(256)])
        eight[5] = rng.choice([0, 1, 4, 7, 50, rng.randrange(256)])
        patches += [('p15', 15 * p, bytes(row)), ('p8', 8 * p, bytes(eight))]
    return patches


def club_patches(rng, club):
    """a club's record bytes, its chairman, nation and name"""
    chairman = rng.randrange(1, 900)
    record = 62 * (club - 1)
    return [('clubs', record, w16(rng.randrange(1, 900))), ('clubs', record + 0x30, w16(chairman)), ('clubs', record + 0x32, bytes([rng.randrange(256)])),
            ('clubs', record + 0x33, bytes([rng.choice([0, 1, 60, 200, 255, rng.randrange(256)])])),
            ('clubs', record + 0x36, bytes([rng.choice([0, 0, 1, 40, 193, 255, rng.randrange(256)])])),
            ('clubs', record + 0x37, bytes([rng.choice([0, 1, 4, 0xFF])])), ('clubs', record + 0x39, bytes([rng.randrange(256)])),
            ('staff', 4 * chairman + 2, bytes([rng.choice([0, 1, 100, 255, rng.randrange(256)])])),
            ('nation', club - 1, bytes([rng.randrange(128)])), ('names', 16 * club - 0x10, pascal(word_text(rng, 14)))]


def view_tables(rng):
    """the strings and tables the two panels read"""
    patches = [(0x0F22, bytes(rng.randrange(4) for _ in range(16))), (0x108C, rng.randbytes(3))]
    patches += [(0x85E8 + 16 * i, pascal(word_text(rng, 12))) for i in range(2, 18)]
    patches += [(at, bytes(rng.randrange(60) for _ in range(length))) for at, length in ((0x935B, 0x21), (0x937C, 0x24), (0x93A0, 0x22), (0x93C2, 0x22), (0x93EC, 12))]
    patches += [(0x9A2C + 16 * i, pascal(word_text(rng, 9))) for i in range(128)]
    patches += [(0xDCE6 + 16 * i, pascal(word_text(rng, 14))) for i in range(5)]
    patches += [(0xA23B, rng.randbytes(7))]                   # the colour of each league, and the bytes beside them
    return patches


def team(rng, club):
    """a squad whose players also have a position and an age"""
    patches = squad(rng, club)
    ids = patches[0][2]
    for k in range(11):
        p = ids[2 * k] | ids[2 * k + 1] << 8
        patches += [('p8', 8 * p + 6, bytes([rng.randrange(16)]))]
    return patches


def view_cases(runs, seed):
    rng = random.Random(seed + 2)
    out = []
    tables = [tuple(quality_tables(rng) + view_tables(rng)) for _ in range(8)]

    def humans(club):
        return (0xDCBA, bytes([rng.choice([club, 200, 200]), rng.choice([club, 201, 201])]))

    def club_of():
        return rng.choice([1, 2, 176, rng.randrange(1, 177)])

    for _ in range(runs.get('2700', 0)):
        club = club_of()
        out.append(case('2700', [club], [(0xD9E5 + club, bytes([rng.choice([0, 1, 255, rng.randrange(256)])]))]))
    for _ in range(runs.get('2EFA', 0)):
        club = club_of()
        ds = list(rng.choice(tables)) + [(0xD9E5 + club, rng.randbytes(1)), (0xD935 + club, bytes([rng.choice([0, 17, 18, 197, 198, 255, rng.randrange(256)])])),
                                         (0xDA92 + 3 * club + 1, rng.randbytes(3)), humans(club)]
        patches = club_patches(rng, club) + [('game', 0x19, bytes([rng.choice([club, 200, 200]), rng.choice([club, 201, 201])])),
                                              ('managers', 0x52, rng.randbytes(4)), ('managers', 0x5E + 0x52, rng.randbytes(4))]
        out.append(case('2EFA', [club, rng.choice([0, 0, 0, 1])], ds, patches))
    for routine in ('321F', '3323'):
        for _ in range(runs.get(routine, 0)):
            club = club_of()
            ratings = [(0xD676 + 4 * i, w16(rng.choice([0, 3, 4, 255, 256, 257, 1023, 1024, 1025, rng.randrange(65536)]))) for i in range(4)]
            ds = list(rng.choice(tables)) + ratings + [(0xD1D4, rng.randbytes(8)), humans(club)]
            out.append(case(routine, [club], ds, club_patches(rng, club) + team(rng, club)))
    for routine in ('35F5', '38CA'):
        for _ in range(runs.get(routine, 0)):
            club = club_of()
            patches = club_patches(rng, club) + [('clubs', 62 * (club - 1), w16(5)), ('p8', 45, rng.randbytes(1))]
            out.append(case(routine, [club], [], patches))
    return out


def cases_of(runs=RUNS, seed=SEED):
    rng = random.Random(seed + 1)
    out = []
    tables = [tuple(quality_tables(rng)) for _ in range(8)]
    for routine in ('1D7E', '1E90'):
        for _ in range(runs.get(routine, 0)):
            entry = rng.choice([1, 2, 0x3BE, 500, rng.randrange(1, 900)])
            ds = list(rng.choice(tables)) + [(0xDCD8, bytes([rng.choice([9, 9, 0, 1])]))]
            out.append(case(routine, [entry, rng.choice([3, 10, 24, 0x105]), rng.choice([2, 0x35, 0x50])], ds, staff_entry(rng, entry)))
    for _ in range(runs.get('1F46', 0)):
        club = rng.randrange(1, 177)
        entries = [rng.choice([0, rng.randrange(1, 900), rng.randrange(1, 900), 0x3BE]) for _ in range(5)]
        patches = [('clubs', 62 * (club - 1) + 0x28, b''.join(w16(e) for e in entries)), ('clubs', 62 * (club - 1) + 0x37, bytes([rng.choice([0, 1, 4, 0xFF])])),
                   ('names', 16 * club - 0x10, pascal(word_text(rng, 14)))]
        for e in entries:
            if e:
                patches += staff_entry(rng, e)
        ds = list(rng.choice(tables)) + [(0xDCD8, bytes([rng.choice([9, 0])])), (0xDCBA, bytes([rng.choice([club, 200]), rng.choice([club, 201])]))]
        out.append(case('1F46', [club], ds, patches))
    for _ in range(runs.get('311E', 0)):
        club = rng.randrange(1, 177)
        out.append(case('311E', [club], [(0xD1D4, rng.randbytes(8))], squad(rng, club)))
    return out + view_cases(runs, seed)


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


def run_case(c):
    if c not in _OUT:
        ds, ss, regions = state_of(c)
        off, far, _ = ENTRY[c[0]]
        out = machine_of().run(off, far, list(c[1]), ds, ss, regions)
        out['ds'] = changes(ds, out['ds'])
        del out['ss']
        for name in ORACLE.REGIONS:
            out[name] = changes(regions[name], out[name])
        _OUT[c] = out
    return _OUT[c]


def run_model(model, w, c):
    routine, words = c[0], c[1]
    if routine == '1D7E':
        model.quality_1d7e(w, words[0], words[1], words[2])
    elif routine == '1E90':
        model.name_1e90(w, words[0], words[1], words[2])
    elif routine == '1F46':
        model.staff_1f46(w, words[0])
    elif routine == '311E':
        model.averages_311e(w, words[0])
    elif routine == '2700':
        return model.thousands_2700(w, words[0])
    elif routine == '2EFA':
        model.club_view_2efa(w, words[0], words[1])
    elif routine == '321F':
        model.ratings_321f(w, words[0])
    elif routine == '3323':
        model.team_view_3323(w, words[0])
    elif routine == '35F5':
        return model.chairman_35f5(w, words[0])
    else:
        return model.quarter_38ca(w, words[0])


def compare(c, model=MODEL):
    out = run_case(c)
    if not out['returned']:
        return ['did not return']
    ds, _, regions = state_of(c)
    w = model.World(ORACLE, ds, regions, cs_text)
    try:
        answer = run_model(model, w, c)
    except Exception as e:
        return [f'the model fails: {e!r}']
    bad = []
    for name, before, after in (('ds', ds, w.ds), *((n, regions[n], w.r[n]) for n in ORACLE.REGIONS)):
        got = changes(before, bytes(after))
        if got != out[name]:
            bad.append(f'{name}: machine {out[name][:6]} model {got[:6]}')
    if json.loads(json.dumps(out['calls'])) != json.loads(json.dumps(w.calls)):
        first = next((i for i, (a, b) in enumerate(zip(out['calls'], w.calls)) if a != b), min(len(out['calls']), len(w.calls)))
        bad.append(f"calls differ at {first} of {len(out['calls'])}/{len(w.calls)}: {out['calls'][first:first + 2]} != {w.calls[first:first + 2]}")
    if c[0] in RETURNING and answer != out['ret']:
        bad.append(f"returns {out['ret']} model {answer}")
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


# ---- the named claims ------------------------------------------------------------------------------------------------------------------------------------------------

def claim_tables():
    """the word of step i is at index i of the table, and word i reads `w<i>`"""
    return [(0x0FE0, bytes(range(121)))] + [(0x8A0C + 16 * i, pascal(f'w{i}'.encode())) for i in range(72)]


def claim_problems(model=MODEL):
    bad = []

    def need(ok, text):
        if not ok:
            bad.append(text)

    def run(c):
        bad.extend(compare(c, model))
        return run_case(c)

    def shown(out):
        return [(bytes.fromhex(x[1]).decode('latin-1'), x[2], x[3]) for x in out['calls'] if x[0] == '232A:0283']

    def quality(entry, rating, role, country=0):
        patches = [('staff', 4 * entry + 2, bytes([rating, role]))]
        return shown(run(case('1D7E', [entry, 6, 0x35], claim_tables() + [(0xDCD8, bytes([country]))], patches)))

    for rating, role, index in ((0, 1, 2), (1, 1, 2), (8, 1, 2), (9, 1, 3), (176, 1, 23), (255, 1, 23), (9, 0, 3), (1, 2, 25), (16, 2, 25), (17, 2, 26),
                                (255, 2, 35), (33, 5, 63)):
        got = quality(7, rating, role)
        need(got == [(f'W{index}', 6, 0x35)], f'the quality of rating {rating} and role {role}: {got}')
    chin = quality(0x3BE, 9, 1, 9)
    need(chin == [('Large chin', 6, 0x35)], f'the entry 0x3BE in country 9: {chin}')
    need(quality(0x3BE, 9, 1, 0) == [('W3', 6, 0x35)], 'the entry 0x3BE elsewhere')
    need(quality(0x3BD, 9, 1, 9) == [('W3', 6, 0x35)], 'another entry in country 9')

    patches = [('people', 11 * 7, pascal(b'Smith')), ('initials', 7, b'K')]
    got = shown(run(case('1E90', [7, 6, 0x35], [], patches)))
    need(got == [('Smith', 6, 0x35), ('K', 6, 0x35 - 6)], f'the name: {got}')

    club = 3
    entries = [11, 0, 13, 0, 15]
    patches = [('clubs', 62 * (club - 1) + 0x28, b''.join(w16(e) for e in entries)), ('names', 16 * club - 0x10, pascal(b'Town'))]
    for e in (11, 13, 15):
        patches += [('staff', 4 * e + 2, bytes([1, 1])), ('people', 11 * e, pascal(f'n{e}'.encode())), ('initials', e, b'A'), ('home', e, bytes([e]))]
    countries = [(0x9A2C + 16 * e, pascal(f'c{e}'.encode())) for e in (11, 13, 15)]
    out = run(case('1F46', [club], claim_tables() + countries + [(0xDCD8, b'\0')], patches))
    got = [(text, row) for text, row, _ in shown(out)]
    want = [x for e, row in ((11, 4), (13, 12), (15, 20)) for x in ((f'n{e}', row), ('A', row), (f'c{e}', row + 1), ('W2', row + 2))]
    need(got == want, f'the staff screen: {got}')
    need(len(shown(run(case('1F46', [club], claim_tables(), [('clubs', 62 * (club - 1) + 0x28, bytes(10))])))) == 0, 'no staff, no lines')

    def averages(players):
        """players: (confidence, fitness, energy, status, age, value, byte 3)"""
        patches = [('clubs', 62 * (club - 1), b''.join(w16(i + 1) for i in range(11)))]
        for i, (confidence, fitness, energy, status, age, value, low) in enumerate(players):
            row = bytearray(15)
            row[6], row[7], row[8], row[0x0B] = confidence, fitness, energy, status
            eight = bytearray(8)
            eight[1], eight[3], eight[5] = age, low, value
            patches += [('p15', 15 * (i + 1), bytes(row)), ('p8', 8 * (i + 1), bytes(eight))]
        c = case('311E', [club], [(0xD1D4, bytes(8))], patches)
        out = run(c)
        ds = bytearray(state_of(c)[0])
        for i, value in out['ds']:
            ds[i] = value
        return [int.from_bytes(ds[at:at + 2], 'little') for at in (0xD1D4, 0xD1D6, 0xD1DA, 0xD1D8)]

    plain = (22, 33, 99, 0, 25, 44, 0)
    got = averages([plain] * 11)
    need(got == [22, 33, 44, 99], f'eleven equal players: {got}')
    got = averages([(200 - 128, 33, 99, 0, 25, 44, 1)] * 11)
    need(got == [32, 33, 43, 99], f'confidence capped at 32, an odd byte 3 takes 1: {got}')
    got = averages([(22, 33, 99, 0, 17, 44, 0)] * 11)
    need(got == [22, 33, 40, 99], f'17 years: {got}')
    got = averages([(22, 33, 99, 0, 14, 5, 0)] * 11)
    need(got == [22, 33, 0, 99], f'the age value is at least 0: {got}')
    got = averages([(22, 33, 99, 0, 18, 44, 0)] * 11)
    need(got == [22, 33, 44, 99], f'18 years: {got}')
    for name, away in (('status 2', (22, 33, 99, 2, 25, 44, 0)), ('energy 0', (22, 33, 0, 0, 25, 44, 0)), ('energy 128', (22, 33, 128, 0, 25, 44, 0))):
        got = averages([plain] * 10 + [away])
        need(got == [20, 30, 40, 90], f'one with {name} is left out and the sum is still over 11: {got}')
    got = averages([(22, 33, 0, 0, 25, 44, 0)] * 11)
    need(got == [1, 0, 0, 0], f'nobody: {got}')
    view_claims(model, need, run, shown)
    return bad


def view_claims(model, need, run, shown):
    club = 9
    record = 62 * (club - 1)

    def money(out):
        return [(x[1] << 16 | x[2], x[3], x[4]) for x in out['calls'] if x[0] == '1B55:101E']

    def bars(out):
        return [tuple(x[1:]) for x in out['calls'] if x[0] == '232A:0203']

    out = run(case('2700', [club], [(0xD9E5 + club, b'\x2a')]))
    need(out['ret'] == 42000, f"2700: {out['ret']}")

    def chairman(routine, rating, own, taken, first=0):
        patches = [('clubs', record, w16(5)), ('clubs', record + 0x30, w16(7)), ('clubs', record + 0x33, bytes([own])),
                   ('clubs', record + 0x36, bytes([taken])), ('staff', 30, bytes([rating])), ('p8', 45, bytes([first]))]
        return run(case(routine, [club], [], patches))['ret']

    for rating, own, taken, first, want in ((100, 50, 40, 0, 1010000), (101, 50, 40, 0, 1020000), (100, 50, 0, 40, 1010000), (0, 255, 255, 0, -1580000)):
        got = chairman('35F5', rating, own, taken, first)
        need(got == want & 0xFFFFFFFF, f'35F5({rating}, {own}, {taken}, {first}): {got}')
    need(chairman('38CA', 100, 50, 40) == 252500, '38CA is a quarter')
    need(chairman('38CA', 0, 255, 255) == -395000 & 0xFFFFFFFF, '38CA of a negative sum')

    facts = [('nation', club - 1, b'\x03'), ('names', 16 * club - 0x10, pascal(b'Town')), ('clubs', record + 0x30, w16(7)),
             ('clubs', record + 0x32, b'\x0c'), ('clubs', record + 0x33, b'\x32'), ('clubs', record + 0x36, b'\x28'), ('clubs', record + 0x37, b'\x02'),
             ('staff', 30, b'\x64'), ('managers', 0x52, (111).to_bytes(4, 'little')), ('managers', 0x5E + 0x52, (222).to_bytes(4, 'little'))]
    words = claim_tables() + [(0x9A2C + 16 * 3, pascal(b'Wales')), (0xDCE6 + 32, pascal(b'Second')), (0x93EC, bytes(range(40, 52)))]

    def view(always, humans=(200, 201), game=(202, 203), skill=40):
        ds = words + [(0xDCBA, bytes(humans)), (0xD9E5 + club, b'\x19'), (0xD935 + club, bytes([skill]))]
        return run(case('2EFA', [club, always], ds, facts + [('game', 0x19, bytes(game))]))

    out = view(0)
    got = [(text, row) for text, row, _ in shown(out)]
    want = [('Town', 4), ('Wales', 8), ('Second', 10), ('40', 12), ('25000', 14), ('w42', 16), ('12', 18)]
    need(got == want and money(out) == [], f'the facts of another club: {got} {money(out)}')
    need([t for t, row, _ in shown(view(0, skill=255)) if row == 16] == ['w51'], 'the quality step is at most 11')
    sums = [((100 * 2 + 0xC1 - 50 - 40 + 40) * 800, 0x14, 0x36), (2 * 1010000, 0x16, 0x36)]
    need(money(view(1)) == sums, f'the money when asked: {money(view(1))}')
    need(money(view(0, game=(club, 203))) == sums and money(view(0, game=(202, club))) == sums, 'the money for a club of the game record')
    need(money(view(0, humans=(club, 201)))[0][0] == 111, "the first manager's money")
    need(money(view(0, humans=(200, club)))[0][0] == 222, "the second manager's money")

    def panel(routine, ratings, ages, tactics=0, kinds=(1,) * 4 + (2,) * 4 + (3,) * 3):
        patches = [('clubs', record, b''.join(w16(i + 1) for i in range(11))), ('clubs', record + 0x39, bytes([tactics]))]
        for i, (age, kind) in enumerate(zip(ages, kinds)):
            row = bytearray(15)
            row[8] = 20
            eight = bytearray(8)
            eight[1], eight[6] = age, kind
            patches += [('p15', 15 * (i + 1), bytes(row)), ('p8', 8 * (i + 1), bytes(eight))]
        ds = claim_tables() + [(0x0F22, bytes(range(16))), (0xD676, b''.join(w16(v) + bytes(2) for v in ratings))]
        ds += [(0x85E8 + 16 * i, pascal(f't{i}'.encode())) for i in range(2, 18)]
        ds += [(0x935B, bytes([10]) * 0x21), (0x937C, bytes([11]) * 0x24), (0x93A0, bytes([12]) * 0x22), (0x93C2, bytes([13]) * 0x22)]
        return run(case(routine, [club], ds, patches))

    out = panel('321F', (300, 400, 3, 2000), [17] * 2 + [18] * 9)
    need(bars(out) == [(9, 39, 16), (10, 39, 6), (11, 39, 0), (12, 39, 16)], f'the bars: {bars(out)}')
    total = sum(pid * 100003 for pid in range(3, 12))
    need(money(out) == [(total, 14, 0x36)], f'the value of the players over 17: {money(out)}')
    out = panel('3323', (0, 0, 0, 0), [25] * 11, tactics=0x81)
    got = [(text, row) for text, row, column in shown(out)]
    want = [(f't{2 * i + (0x81 >> (i - 1) & 1)}', i + 15) for i in range(1, 9)]
    want += [('4-4-3', 2), ('w10', 4), ('w12', 5), ('w13', 6), ('w11', 7)]
    need(got == want, f'the team panel: {got}')


def record_now():
    rows = []
    for c in cases_of():
        out = run_case(c)
        rows.append([c[0], list(c[1]), out['ds'], *(out[n] for n in ORACLE.REGIONS), out['calls'], out['popped'], out['ret'] if c[0] in RETURNING else 0])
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
