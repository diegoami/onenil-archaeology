#!/usr/bin/env python3
"""T583: the save, load and start routines run as machine code against plain models (F578)."""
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
    spec = importlib.util.spec_from_file_location(f't583_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
CODE = ROOT / 'static/1-0-exe/code'
RECORD = HERE / 'routines-r0001.json'
ROUTINES = ['1B55:00C1', '1B55:030C', '1B55:03A5', '1B55:02A9', '1B55:0258', '1B55:04BB', '1B55:050B', '1B55:0541', '1B55:08D9', '1B55:091D', '1B55:0BA1', '1B55:0C3A',
            '232A:07C9', '26C9:190A', '26C9:0A12', '26C9:0B53', '26C9:0B6D', '26C9:0BD2', '26C9:0BFE', '26C9:0B91']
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

FRAME = 0x8000               # the frame of the routine's caller, for the routines that reach into it
FAR = ('00C1', '0C3A')
POPPED = {'02A9': 8, '00C1': 6, '030C': 6, '03A5': 2, '04BB': 4, '050B': 4, '0541': 8, '08D9': 10, '091D': 4, '0BA1': 2, '0C3A': 8}
RUNS = {'02A9': 300, '00C1': 300, '030C': 200, '03A5': 400, '04BB': 200, '050B': 300, '0541': 250, '08D9': 200, '091D': 400, '0BA1': 250, '0C3A': 500}
NAMES = [b'', b'A.1-0', b'SEASON.1-0', b'TWELVE_CHARS.1-0', b'NODOT', b'X.Y.1-0', b'.1-0', b'ABCDEFGHIJKL', b'ENGL.DAT', b'THIRTEENCHARS.1-0']
_BASE = []


def base_state():
    if not _BASE:
        rng = random.Random(SEED)
        ds = bytearray(ORACLE.LISTING.data_bytes(0, 0x10000))
        for at, seg in ORACLE.POINTERS.items():
            ds[at:at + 4] = bytes(2) + seg.to_bytes(2, 'little')
        _BASE.append((bytes(ds), rng.randbytes(0x10000), {name: rng.randbytes(0x1000) for name in ORACLE.REGIONS}))
    return _BASE[0]


def w16(v):
    return (v & 0xFFFF).to_bytes(2, 'little')


def pascal(text):
    return bytes([len(text)]) + text


def case(routine, words, ds=(), ss=(), script=()):
    return (routine, tuple(w & 0xFFFF for w in words), tuple(ds), tuple(ss), tuple(sorted(dict(script).items())))


def word_text(rng):
    return bytes(rng.choice(b'ABCDEFGH 1234.\\:') for _ in range(rng.choice([0, 1, 5, 12, 13, 30, 80, 200])))


def names_found(rng):
    """what find-first and find-next give: names with or without a dot until an error, sometimes more than forty"""
    n = rng.choice([0, 0, 1, 1, 2, 3, 9, 10, 17, 39, 40, 41, 45])
    out = [(0, rng.choice(NAMES)) for _ in range(n)]
    out.append((rng.choice([18, 1, 0x100, 0xFFFF]), b''))
    return tuple(out)


def selector(rng, count):
    """what the list selector leaves: the line, the first line and the code, ending with code 2 on a line of a found name"""
    out = []
    for _ in range(rng.choice([0, 0, 1, 2])):
        out.append((rng.randrange(0, 10), rng.choice([1, 2, 5, 9, 33, 41, 0xFFF8, 0xFFFF]), rng.choice([0, 1, 3])))
    chosen = rng.randrange(1, max(count, 1) + 1)
    row = rng.randrange(0, min(chosen, 9) + 1)
    out.append((row, chosen + 1 - row, 2))
    return tuple(out)


def script_of(rng):
    found = names_found(rng)
    return {'find': found, '0FD7': selector(rng, min(len(found) - 1, 40)), '14EE': (word_text(rng)[:80],), '121C': (rng.choice([0, 1, 1, 2]),),
            '1250': tuple(rng.choice([0, 1, 1]) for _ in range(45)), '11E3': tuple(rng.choice([1, 1, 1, 1, 1, 0]) for _ in range(30)),
            '1208': tuple(rng.randbytes(2) for _ in range(90)),
            '0F8B': tuple((rng.choice([0, 1, 2, 3]), rng.choice([0, 0, 2, 2, 3, 1])) for _ in range(rng.choice([1, 2, 4])))}


def ds_of(rng):
    out = [(0xF924, w16(rng.choice([0, 1, 18]))), (0x0EA6, bytes([rng.randrange(0, 10)])), (0x0EA8, w16(rng.choice([1, 2, 3, 9, 30, 41, 0xFFF9, 0xFFFF]))),
           (0x0EAA, bytes([rng.randrange(0, 10)])), (0x0EAC, w16(rng.choice([1, 2, 9, 33]))), (0x0EC4, bytes([rng.choice([0, 0, 1])])),
           (0x0F04, bytes([rng.choice([0, 1, 2, 3])])), (0xDE88, bytes([rng.choice([0, 1, 2, 3, 13])])), (0xDE8A, bytes([rng.choice([0, 0, 1, 2])])),
           (0xD731, pascal(word_text(rng)[:12])), (0xD6EC, pascal(word_text(rng)[:60])), (0xD73E, pascal(word_text(rng)[:80])),
           (0x3703 + 0 * 16, b''), (0xD936, rng.randbytes(8))]
    out += [(0x0EAE + 11 * i, pascal(word_text(rng)[:10])) for i in (-1, 0, 1)]
    return [p for p in out if p[1]]


def cases_of(runs=RUNS, seed=SEED):
    rng = random.Random(seed + 1)
    out = []
    for routine, count in runs.items():
        for _ in range(count):
            ds, script = ds_of(rng), script_of(rng)
            frame_count = rng.choice([0, 1, 2, 5, 39, 40, 41, 200, 0xFFFF])
            ss = [(FRAME - 2, w16(frame_count if routine != '08D9' else rng.choice([0, 1, 2]))), (FRAME + 4, bytes([rng.choice([0, 0, 1, 2])])),
                  (FRAME - 0x24, pascal(rng.choice(NAMES + [word_text(rng)[:12]])))]
            if routine == '00C1':
                year = rng.choice([0, 1, 9, 10, 99, 100, 101, 105, 110, 1994, 1995, 1996, 1997, 2000, 2009, 2010, 65535, rng.randrange(65536)])
                words = [ORACLE.DS_SEG, 0xDD70, year]
            elif routine == '030C':
                words = [rng.choice([0, 1, 2, 9, 40, 0xFFFF, 500]), FRAME]
            elif routine in ('03A5', '0BA1'):
                words = []
            elif routine in ('04BB', '050B'):
                words = [FRAME]
            elif routine == '02A9':
                ds.append((0x9000, pascal(word_text(rng)[:14])))
                words = [ORACLE.DS_SEG, 0x9000, FRAME]
            elif routine == '0541':
                ds.append((0x9000, pascal(word_text(rng)[:14])))
                words = [ORACLE.DS_SEG, 0x9000, FRAME]
            elif routine == '08D9':
                words = [ORACLE.DS_SEG, 0x9100 + rng.randrange(16), rng.choice([0, 1, 2, 0xB0, 0xE5BF]), FRAME]
            elif routine == '091D':
                words = [rng.choice([0, 1, 1, 0xFF, 0x80])]
            else:
                words = [rng.choice([0, 1]), rng.choice([0, 0, 1])]
            if routine == '0BA1':
                ds.append((0x0F08, pascal(b'YES') + pascal(b'NO')[:4]))
            if routine == '030C' and rng.random() < 0.25:                   # a name of 250 and more bytes: the joined name is cut at 255
                ss.append((name_of_claim(words[0]) & 0xFFFF, pascal(rng.randbytes(rng.randrange(250, 256)))))
            if routine in ('050B', '0C3A'):                                 # the bytes beside the words written are not zero
                ds += [(0xDCDC, rng.randbytes(1)), (0xDF04, rng.randbytes(1))]
            out.append(case(routine, words, ds, ss, script))
    return out


def name_of_claim(i):
    return FRAME - 0x257 + 13 * i


def state_of(c):
    ds, ss, regions = base_state()
    ds, ss = bytearray(ds), bytearray(ss)
    for at, raw in c[2]:
        ds[at:at + len(raw)] = raw
    for at, raw in c[3]:
        ss[at:at + len(raw)] = raw
    regions = {name: bytearray(data) for name, data in regions.items()}
    regions['game'][3] = 0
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


def window_of(c):
    """the stack bytes compared: the caller's frame, or the list's own frame below its saved BP"""
    if c[0] == '03A5':                       # from the first name; the word at BP-24Ch is the loop's last line
        return ORACLE.SP0 - 4 - 0x24A, ORACLE.SP0 - 4 - 6           # BP-6 and BP-4 are the loop's row and line
    return FRAME - 0x300, FRAME + 0x10


def run_case(c):
    if c not in _OUT:
        ds, ss, regions = state_of(c)
        routine = c[0]
        out = machine_of().run(int(routine, 16), routine in FAR, list(c[1]), ds, ss, regions, dict(c[4]))
        out['ds'] = changes(ds, out['ds'])
        lo, hi = window_of(c)
        out['ss'] = changes(ss[lo:hi], out['ss'][lo:hi])
        for name in ORACLE.REGIONS:
            out[name] = changes(regions[name], out[name])
        _OUT[c] = out
    return _OUT[c]


def run_model(model, w, c):
    routine, words = c[0], c[1]
    if routine == '00C1':
        model.season_00c1(w, words[2], (words[0], words[1]))
    elif routine == '030C':
        model.path_030c(w, words[0], words[1])
    elif routine == '03A5':
        model.saved_games_03a5(w, ORACLE.SP0 - 4)
    elif routine == '04BB':
        model.data_file_04bb(w, words[0])
    elif routine == '050B':
        model.chosen_050b(w, words[0])
    elif routine == '02A9':
        model.search(w, words[2], w.text(words[1], words[0]), model.stem_0258)
    elif routine == '0541':
        model.data_files_0541(w, w.text(words[1], words[0]), words[2])
    elif routine == '08D9':
        model.block_08d9(w, (words[0], words[1]), words[2], words[3])
    elif routine == '091D':
        model.transfer_091d(w, words[0] & 0xFF)
    elif routine == '0BA1':
        model.ask_0ba1(w)
    else:
        model.open_0c3a(w, words[1], words[0], ORACLE.SP0 - 16)


def compare(c, model=MODEL):
    out = run_case(c)
    if not out['returned']:
        return ['did not return']
    ds, ss, regions = state_of(c)
    w = model.World(ORACLE, ds, ss, regions, dict(c[4]))
    halted = False
    try:
        run_model(model, w, c)
    except ORACLE.Halt:
        halted = True
    except Exception as e:
        return [f'the model fails: {e!r}']
    bad = []
    if halted != out['halted']:
        bad.append(f"halted {out['halted']} != {halted}")
    checks = [('ds', ds, w.m[ORACLE.DS_SEG])] + [(n, regions[n], w.m[seg]) for n, seg in ORACLE.REGIONS.items()]
    if c[0] not in ('00C1', '0BA1', '091D', '0C3A'):
        lo, hi = window_of(c)
        checks.append(('ss', ss[lo:hi], w.m[ORACLE.SS_SEG][lo:hi]))
    for name, before, after in checks:
        got = changes(before, bytes(after))
        if got != out[name]:
            bad.append(f'{name}: machine {out[name][:6]} model {got[:6]}')
    if json.loads(json.dumps(out['calls'])) != json.loads(json.dumps(w.env.calls)):
        first = next((i for i, (a, b) in enumerate(zip(out['calls'], w.env.calls)) if a != b), min(len(out['calls']), len(w.env.calls)))
        bad.append(f"calls differ at {first} of {len(out['calls'])}/{len(w.env.calls)}: {out['calls'][first:first + 2]} != {w.env.calls[first:first + 2]}")
    if not halted:
        if c[0] in ('091D', '0C3A') and out['al'] != w.al:
            bad.append(f"AL {out['al']} != {w.al}")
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

GAME = ORACLE.POINTERS[0xD7D2]
ZERO = ((0x0EC4, b'\0'), (0x0EAA, b'\0'), (0x0EAC, b'\0\0'), (0xDE88, b'\0'), (0xDE8A, b'\0'), (0xF924, b'\0\0'))


def claim_problems(model=MODEL):
    bad = []

    def need(ok, text):
        if not ok:
            bad.append(text)

    def run(c):
        bad.extend(compare(c, model))
        return run_case(c)

    def after(c, name, at, n):
        ds, ss, regions = state_of(c)
        out = run(c)
        data = bytearray({'ds': ds, **regions}[name])
        for i, value in out[name]:
            data[i] = value
        return bytes(data[at:at + n])

    for year, want in ((1996, b'96'), (2009, b'09'), (1, b'01'), (2000, b'00'), (100, b'00')):
        got = after(case('00C1', [ORACLE.DS_SEG, 0xDD70, year], ZERO), 'ds', 0xDD70, 3)
        need(got == b'\x02' + want, f'the season digits of {year}: {got}')
    season = [(name_of_claim(1), pascal(b'SEASON'))]
    c = case('030C', [1, FRAME], list(ZERO) + [(0xD731, pascal(b'Q'))], season, {'14EE': (b'C:\\G\\',)})
    got = after(c, 'ds', 0xD73E, 7)
    need(got == pascal(b'C:\\G\\Q'), f'the path: {got}')
    need(run_case(c)['calls'] == [['24BC:14EE', b'SEASON.1-0'.hex(), [ORACLE.DS_SEG, 0xD6EC]]], 'the splitter is given the name with .1-0')
    out = run(case('03A5', [], ZERO, script={'find': ((18, b''),)}))
    need(out['halted'] and [c[0] for c in out['calls']][-2:] == ['24BC:0702', '26C9:0116'], f"no saved game: {out['calls'][-2:]}")
    out = run(case('03A5', [], ZERO, script={'find': ((0, b'ONE.1-0'), (18, b'')), '14EE': (b'ONE',)}))
    need(not out['halted'] and out['calls'][-1][:2] == ['24BC:14EE', b'ONE.1-0'.hex()], f"one saved game is taken: {out['calls'][-1]}")
    out = run(case('03A5', [], list(ZERO) + [(0x0EA8, w16(1))], script={'find': ((0, b'A.1-0'), (0, b'B.1-0'), (18, b'')), '0FD7': ((2, 1, 2),),
                                                                       '14EE': (b'B',)}))
    names = [bytes.fromhex(c[2]) for c in out['calls'] if c[0] == '232A:041B']
    need(names == [b'A', b'B'] and out['calls'][-1][:2] == ['24BC:14EE', b'B.1-0'.hex()], f'the second saved game is chosen: {names} {out["calls"][-1]}')
    got = after(case('050B', [FRAME], list(ZERO) + [(0x0EAA, b'\2'), (0x0EAC, w16(2))], [(FRAME - 0xBC + 6, w16(1996)), (FRAME - 0x6B + 3, b'\1')]), 'ds', 0xDCD8, 4)
    need(got == b'\1' + got[1:2] + w16(1996), f'the chosen line: {got}')
    out = run(case('0541', [ORACLE.DS_SEG, 0x9000, FRAME], list(ZERO) + [(0x9000, pascal(b'*.DAT'))], [(FRAME - 2, w16(0))],
                   script={'find': ((0, b'E.DAT'), (18, b'')), '1250': (1,), '1208': (b'\1', w16(1995))}))
    need([c[0] for c in out['calls']] == ['26B8:0000', '232A:1250', '232A:1208', '232A:1208', '24BC:1054', '26B8:003E'], f"a data file: {out['calls']}")
    save = run(case('091D', [0], ZERO))
    sizes = [c[2] for c in save['calls'] if c[0] == '232A:11E3']
    need(len(sizes) == 28 and sizes[:4] == [1, 2, 0x7A88, 0xE5BF] and sizes[-1] == 0x4674 and sum(sizes) == 194426 and save['al'] == 1, f'a save: {len(sizes)} {sum(sizes)}')
    out = run(case('091D', [0], ZERO, script={'11E3': (1, 1, 0)}))
    need(len([c for c in out['calls'] if c[0] == '232A:11E3']) == 3 and out['al'] == 0, 'a failed write ends the writing and answers 0')
    out = run(case('091D', [1], list(ZERO) + [(0x0EC4, b'\1')]))
    need(len([c for c in out['calls'] if c[0] == '232A:1208']) == 2 and out['al'] == 1, 'the first pass of a load stops after two blocks')
    out = run(case('091D', [1], ZERO))
    need([c[2] for c in out['calls'] if c[0] == '232A:1208'] == sizes, 'a load reads the blocks a save writes')
    c = case('0BA1', [], list(ZERO) + [(0x0F04, b'\1')], script={'0F8B': ((2, 0), (1, 2))})
    need(after(c, 'game', 3, 1) == b'\1', 'the answer is stored in game[3]')
    need([x[0] for x in run_case(c)['calls']].count('232A:0F8B') == 2, 'asked again while nothing is stored')
    c = case('0C3A', [0, 0], list(ZERO) + [(0xDE8A, b'\1')])
    need(after(c, 'ds', 0xDF02, 2) == w16(0xFF) and run_case(c)['calls'] == [] and run_case(c)['al'] == 0, 'DE8A: no file is opened')
    c = case('0C3A', [0, 0], ZERO, script={'121C': (1,)})
    out = run(c)
    need(out['calls'][0][0] == '232A:121C' and out['al'] == 1, 'a new save creates the file and writes')
    return bad


def record_now():
    rows = []
    for c in cases_of():
        out = run_case(c)
        rows.append([c[0], list(c[1]), out['ds'], out['ss'], *(out[n] for n in ORACLE.REGIONS), out['calls'], out['halted'], out['popped'], out['al']])
    text = json.dumps(rows)
    rows = json.loads(text)
    return {'pins': pins_now(), 'cases': len(rows), 'digest': hashlib.sha256(text.encode()).hexdigest(), 'sample': [rows[300], rows[-1]]}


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
