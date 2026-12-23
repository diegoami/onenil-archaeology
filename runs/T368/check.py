#!/usr/bin/env python3
"""T368: the runtime's VGA routines (`24BC:1B83`, `1B97`, `1BE8`) and the speaker routines (`232A:022E`, `0240`, `0256`): the listing they are run from, the rule the finding states (`model.py`) and the routines' machine code.

    python3 runs/T368/check.py --check       the listing (digests of the six routines and the runtime's byte fill, every instruction of the six), the rule against the machine code on the named calls, on seeded random
                                             states and on the boundary calls (the value, the calls to the stubs, the data segment, the regions)
    python3 runs/T368/check.py --record      write vga-sound-r0001.json (append-only: refuses to overwrite)

Nothing of the executable is read: the bytes come from the committed listings (static/1-0-exe/code, data/), as rule 14 allows (the loader is T256's).
"""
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
    spec = importlib.util.spec_from_file_location(f't352_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
PINS_MODULE = _load('pins')
PINS, CITED = PINS_MODULE.PINS, PINS_MODULE.CITED
RECORD = HERE / 'vga-sound-r0001.json'
CODE = ROOT / 'static/1-0-exe/code'
FUZZ = [(1, 150), (2, 150)]       # (seed, calls of each routine)
NAMES = list(ORACLE.ENTRIES)
WORD_VALUE = ()
BYTE_VALUE = ()
DS_SEG = ORACLE.DS_SEG


def read_listing(name):
    return (CODE / name).read_text()


def routine_lines(text, address):
    lines = text.splitlines()
    heads = [i for i, line in enumerate(lines) if line.startswith('; ---- routine')]
    for k, i in enumerate(heads):
        if re.match(rf'; ---- routine \w+:{address}\b', lines[i]):
            end = heads[k + 1] if k + 1 < len(heads) else len(lines)
            return [line for line in lines[i + 1:end] if line.strip()]
    return None


def listing_problems(pins=None, cited=None, read=read_listing):
    """The listing's problems: a routine whose lines changed, a cited instruction whose text changed."""
    problems = []
    for (seg, address), (name, sha, count) in (PINS if pins is None else pins).items():
        body = routine_lines(read(name), address)
        if body is None:
            problems.append(f'{seg}:{address} is not in {name}')
        elif len(body) != count or hashlib.sha256('\n'.join(body).encode()).hexdigest() != sha:
            problems.append(f'{seg}:{address} in {name} changed')
    for name, address, text in (CITED if cited is None else cited):
        found = [re.sub(r'^[0-9A-F]{4}  (?:[0-9A-F]{2} )+\s*', '', line).strip()
                 for line in read(name).splitlines() if line.startswith(address + '  ')]
        if found != [text]:
            problems.append(f'{name} {address}: {found} is not {text!r}')
    return problems


# ---------------------------------------------------------------- the cases: a call is (routine, the words pushed, a spec of the bytes it changes from the initial data and from zero)

REGION_KEYS = list(ORACLE.REGIONS)
BASE = []
FRAME = ORACLE.FRAME_SIZE


def base_ds():
    if not BASE:
        BASE.append(ORACLE.with_pointers(ORACLE.initial_data()))
    return bytearray(BASE[0])


def off(key):
    return ORACLE.REGIONS[key][2]


def put_word(table, at, value):
    table[at], table[at + 1] = value & 0xFF, value >> 8


def fword(k, value):
    """The two bytes of the word at bp + k of the caller's frame."""
    return {k: value & 0xFF, k + 1: (value >> 8) & 0xFF}


def call(name, args=(), ds=None, frame=None, ax=0xBEEF, script=None, **regions):
    """A call: `ds` {address: byte} (whole addresses), `frame` {k: byte} (the byte at bp + k of the caller's frame), regions by name {index: byte}, `ax` the value of AX at the entry."""
    spec = {'ds': dict(ds or {}), 'frame': dict(frame or {}), 'ax': ax, 'script': {k: list(v) for k, v in (script or {}).items()}}
    spec.update({k: dict(v) for k, v in regions.items()})
    return name, tuple(args), spec


def build_state(spec):
    ds = base_ds()
    for at, v in spec['ds'].items():
        ds[at] = v
    regions = {}
    for key in REGION_KEYS:
        b = bytearray(ORACLE.REGIONS[key][1])
        for i, v in spec.get(key, {}).items():
            b[i] = v
        regions[key] = bytes(b)
    frame = bytearray(FRAME)
    for k, v in spec['frame'].items():
        frame[32 + k] = v
    return {'ds': bytes(ORACLE.with_pointers(ds)), 'regions': regions, 'frame': bytes(frame), 'ax': spec['ax']}      # the harness writes the far pointers last


def diff_state(old, new):
    out = {}
    pairs = [('ds', old['ds'], new['ds']), ('frame', old['frame'], new['frame'])] + [(k, old['regions'][k], new['regions'][k]) for k in REGION_KEYS]
    for key, a, b in pairs:
        if len(a) != len(b):
            out[key] = ['length', len(b)]
            continue
        x = (int.from_bytes(a, 'little') ^ int.from_bytes(b, 'little')).to_bytes(len(a), 'little')
        d = [(m.start(), b[m.start()]) for m in re.finditer(rb'[^\x00]', x)]
        if d:
            out[key] = d
    return out


HELPERS = []
CACHE = {}


def machine(name, args, spec):
    """The routine run by Unicorn on the state the spec builds: {'value', 'calls', 'balanced', 'diff'}; the value is 'loops' when it does not return."""
    key = repr((name, args, sorted(spec.items(), key=repr)))
    if key in CACHE:
        return CACHE[key]
    if not HELPERS:
        HELPERS.append(ORACLE.Helpers())
    st = build_state(spec)
    got = HELPERS[0].run(name, list(args), st['ds'], st['regions'], spec['script'], st['frame'], st['ax'])
    if got.get('error') == 'did not return':
        CACHE[key] = {'value': 'loops', 'calls': None, 'balanced': None, 'diff': None}
    elif 'error' in got:
        CACHE[key] = got
    else:
        new = {'ds': bytes(got['ds']), 'regions': got['regions'], 'frame': got['frame']}
        CACHE[key] = {'value': got['ax'] & 0xFFFF if name in WORD_VALUE else got['ax'] & 0xFF if name in BYTE_VALUE else None, 'calls': got['calls'], 'balanced': got['balanced'], 'diff': diff_state(st, new)}
    return CACHE[key]


def rule(name, args, spec, model):
    st = build_state(spec)
    value, calls, out = model.rule(name, list(args), st, spec['script'])
    new = {'ds': bytes(out['ds']), 'regions': {k: bytes(v) for k, v in out['regions'].items()}, 'frame': bytes(out['frame'])}
    return {'value': value, 'calls': calls, 'balanced': True, 'diff': diff_state(st, new)}


def compare(name, args, spec, model=MODEL):
    """The problem the rule has on a call, or None."""
    want = machine(name, args, spec)
    try:
        got = rule(name, args, spec, model)
    except Exception as e:            # a model that fails is a problem found
        return f'{name}{args}: the rule fails with {e!r}'
    if 'error' in want:
        return f'{name}{args}: the routine fails with {want["error"]}'
    if got != want:
        return f'{name}{args}: the routine gives {want["value"]} calls {want["calls"]} changed {want["diff"]}, the rule {got["value"]} calls {got["calls"]} changed {got["diff"]}'
    return None


def comparison_problems(model=MODEL, cases=None):
    """The rule (`model`) against the machine code on random calls and on the named and boundary calls."""
    if cases is None:
        cases = []
        for seed, count in FUZZ:
            rng = random.Random(seed)
            cases += [random_case(rng, name) for name in NAMES for _ in range(count)]
        cases += [n[1:4] for n in NAMED] + boundary_cases()
    problems = []
    for case in cases:
        p = compare(*case, model=model)
        if p:
            problems.append(p)
            if len(problems) >= 5:
                break
    return problems


# ---------------------------------------------------------------- the generators

DS_SEG = ORACLE.DS_SEG


def random_case(rng, name):
    ax = rng.choice([0xBEEF, 0, 0x1234])
    mute = rng.choice([0, 0, 1, 0xFF])
    ds = {0xA2EC: mute}
    script = {'in61': [rng.randrange(256) for _ in range(2)]}
    if name == 'SET5':
        return call(name, (rng.choice([0, 0x40, 0x1234, 0xFF05, rng.randrange(0x10000)]),), ax=ax)
    if name in ('SOFF', 'SON', 'SMUTE'):
        return call(name, (), ax=ax, ds=ds, script=script)
    if name == 'DRAW':
        return draw_case(rng, ax)
    return glyph_case(rng, ax)


def draw_case(rng, ax, columns=None, bl=None, voff=None, step=None, doff=None, toff=None):
    """A column drawing: `columns` indexes (the data), a table of `bl` bytes per index."""
    columns = rng.choice([0, 1, 2, 3, 5, 9]) if columns is None else columns
    bl = rng.choice([1, 2, 3, 8, 16, 0x1205]) if bl is None else bl
    height = bl & 0xFF
    step = rng.choice([0x50, 0x140, 1, 0, 0xFFB0, 0x28]) if step is None else step
    idx = [rng.randrange(0, 6) for _ in range(columns)]
    doff = rng.choice([0, 0x10, 0x200, 0xF00]) if doff is None else doff
    toff = rng.choice([0, 0x100, 0x7000, 0xFF00, 0xFFF0]) if toff is None else toff
    voff = rng.choice([0, 0x10, 0x1000, 0x8000, 0xF000, 0xFF00, 0xFFF0]) if voff is None else voff
    data = {doff + k: v for k, v in enumerate([columns] + idx)}
    table = {}
    for i in range(6):
        for r in range(height):
            table[(toff + i * height + r) & 0xFFFF] = rng.randrange(256)
    video = {rng.randrange(0x10000): rng.randrange(256) for _ in range(30)}
    for k in range(columns):
        video[(voff + k) & 0xFFFF] = 0xEE
    return call('DRAW', ((0xC000, doff), (0xB000, toff), (0xA000, voff), step, bl, rng.choice([0, 0x0F, 0x1207, 0xFFAA]), rng.choice([0, 0x21, 0x13FF])), ax=ax, data=data, table=table, video=video)


def glyph_case(rng, ax, glyphs=None, voff=None, limit=None, widths=None, doff=None, toff=None):
    glyphs = rng.choice([0, 1, 2, 3, 4]) if glyphs is None else glyphs
    idx = [rng.randrange(0, 5) for _ in range(glyphs)]
    doff = rng.choice([0, 0x20, 0x300, 0xF00]) if doff is None else doff
    toff = rng.choice([0, 0x1000, 0xFF00, 0xFFF0, 0x8000]) if toff is None else toff
    voff = rng.choice([0, 0x140, 0x1000, 0x2000, 0x8000]) if voff is None else voff
    widths = [rng.choice([1, 3, 5, 8, 9, 12]) for _ in range(5)] if widths is None else widths
    data = {doff + k: v for k, v in enumerate([glyphs] + idx)}
    table = {}
    for i in range(5):
        base = (toff + i * 9) & 0xFFFF
        table[base] = widths[i]
        for r in range(8):
            table[(base + 1 + r) & 0xFFFF] = rng.randrange(256)
    total = sum(widths[i] for i in idx)
    limit = rng.choice([0, total, total + 1, total + 2, total + 7, total + 20, max(total - 1, 0), 0x40, 0xFFFF & (total + 300)]) if limit is None else limit
    video = {rng.randrange(0x10000): rng.randrange(256) for _ in range(40)}
    fg, bg = rng.choice([(0x0F, 0x01), (0x12, 0x34), (0x1207, 0xFF05), (0, 0xFF), (0xFF, 0)]), None
    return call('GLYPH', ((0xB000, toff), (0xC000, doff), fg[0], fg[1], limit, (0xA000, voff)), ax=ax, data=data, table=table, video=video)


NAMED = []          # (claim, routine, args, spec)


def named(claim, *c):
    NAMED.append((claim, *c))


def nm(claim, name, args=(), **kw):
    named(claim, *call(name, args, **kw))


VID, TAB, DAT = 0xA000, 0xB000, 0xC000
nm('SET5: the graphics controller\'s mode register: index 5 on port 0x3CE, then the low byte of the argument on 0x3CF', 'SET5', (0x1240,))
nm('SOFF: with DS:A2EC 0 the speaker gate (port 0x61 bits 0 and 1) is cleared: in 0x61, out 0x61 with the low two bits 0', 'SOFF', ds={0xA2EC: 0}, script={'in61': [0xFF]})
nm('SOFF: with DS:A2EC not 0 nothing is read or written', 'SOFF', ds={0xA2EC: 1}, script={'in61': [0xFF]})
nm('SON: with DS:A2EC 0 the timer channel 2 gets the mode 0xB6 on port 0x43 and the speaker gate is set: in 0x61, out 0x61 with the low two bits 1', 'SON', ds={0xA2EC: 0}, script={'in61': [0x10]})
nm('SON: with DS:A2EC not 0 nothing is read or written', 'SON', ds={0xA2EC: 0x80}, script={'in61': [0x10]})
nm('SMUTE: with DS:A2EC 0 the speaker is switched off (as SOFF) and DS:A2EC becomes 1', 'SMUTE', ds={0xA2EC: 0}, script={'in61': [0x07]})
nm('SMUTE: with DS:A2EC 0xFF the byte becomes 0 and the speaker is not touched', 'SMUTE', ds={0xA2EC: 0xFF}, script={'in61': [0x07]})
nm('DRAW: two columns of three rows: port 0x3CE index 8, 0x3CF 0xFF, then per row the table byte on 0x3CF and the colour byte written in the video segment, the row step added; the latch byte is written at 0xFFFF',
   'DRAW', ((DAT, 0x10), (TAB, 0x100), (VID, 0x1000), 0x50, 3, 0x0F, 0x21), data={0x10: 2, 0x11: 1, 0x12: 0}, table={0x100: 0xA1, 0x101: 0xA2, 0x102: 0xA3, 0x103: 0xB1, 0x104: 0xB2, 0x105: 0xB3})
nm('DRAW: no column: only the two port writes and the latch byte', 'DRAW', ((DAT, 0), (TAB, 0), (VID, 0x1000), 0x50, 3, 0x0F, 0x21), data={0: 0})
nm('GLYPH: one glyph of width 8 (the table\'s byte 0 is the width, then 8 rows of bits, set bits take the first colour): the 8 rows at 0x140 apart; the line to the limit is filled with the second colour for 9 lines',
   'GLYPH', ((TAB, 0), (DAT, 0), 0x0F, 0x01, 12, (VID, 0x140)), data={0: 1, 1: 0}, table={0: 8, 1: 0xAA, 2: 0x55, 3: 0xFF, 4: 0, 5: 0x80, 6: 1, 7: 0x81, 8: 0x7E})
nm('GLYPH: two glyphs side by side, the second drawn after the width of the first; no fill when the widths reach the limit', 'GLYPH',
   ((TAB, 0), (DAT, 0), 0x0F, 0x01, 8, (VID, 0)), data={0: 2, 1: 0, 2: 1}, table={0: 3, 1: 0xE0, 2: 0xA0, 3: 0xE0, 4: 0, 5: 0, 6: 0, 7: 0, 8: 0, 9: 5, 10: 0xF8, 11: 0xF8, 12: 0xF8, 13: 0xF8, 14: 0xF8, 15: 0xF8, 16: 0xF8, 17: 0xF8})
nm('GLYPH: no glyph: only the fill of the limit (an odd count: words then a byte)', 'GLYPH', ((TAB, 0), (DAT, 0), 0x0F, 0x07, 5, (VID, 0x200)), data={0: 0})


def boundary_cases():
    """Structured calls: every limit around the total width, the byte counts, the wrap of the offsets."""
    cases = []
    rng = random.Random(99)
    for _ in range(60):
        cases.append(draw_case(rng, 0xBEEF))
        cases.append(glyph_case(rng, 0xBEEF))
    for limit in range(0, 14):
        cases.append(glyph_case(random.Random(limit), 0xBEEF, glyphs=2, limit=limit, widths=[3, 4, 1, 2, 5], voff=0x300))
    for glyphs in range(0, 6):
        cases.append(glyph_case(random.Random(glyphs), 0xBEEF, glyphs=glyphs, limit=40, voff=0x400))
    for width in (1, 2, 7, 8, 9, 10, 16):
        cases.append(glyph_case(random.Random(width), 0xBEEF, glyphs=1, widths=[width] * 5, limit=width + 1, voff=0x500))
    for columns in range(0, 7):
        cases.append(draw_case(random.Random(columns), 0xBEEF, columns=columns, bl=2))
    for bl in (1, 2, 5, 0x100 + 4, 0xFF05):
        cases.append(draw_case(random.Random(bl), 0xBEEF, columns=2, bl=bl))
    for voff in (0xFFFF, 0xFFFE, 0xFFF0, 0xFF00):
        cases.append(draw_case(random.Random(voff), 0xBEEF, columns=3, bl=2, voff=voff, step=0x140))
    for toff in (0xFFFF, 0xFFFE, 0xFFF8, 0xFFF0):
        cases.append(draw_case(random.Random(toff), 0xBEEF, columns=3, bl=4, toff=toff, voff=0x100))
    for voff, limit in ((0xFFF0, 0x20), (0xFFFE, 3), (0xFFFE, 2), (0xFFFC, 7), (0xFFF8, 0x10), (0xFFFE, 0x20)):
        cases.append(glyph_case(random.Random(voff + limit), 0xBEEF, glyphs=0, limit=limit, voff=voff))
    for mute in (0, 1, 2, 0x80, 0xFF):
        for name in ('SOFF', 'SON', 'SMUTE'):
            for r in (0, 0x03, 0xFC, 0xFF, 0x57):
                cases.append(call(name, (), ds={0xA2EC: mute}, script={'in61': [r]}))
    for v in (0, 1, 0xFF, 0x100, 0x1234, 0xFFFF):
        cases.append(call('SET5', (v,)))
    return cases


def named_problems(named_=None, model=MODEL):
    problems = []
    for claim, routine, args, spec in (NAMED if named_ is None else named_):
        p = compare(routine, args, spec, model=model)
        if p:
            problems.append(f'{claim}: {p}')
    return problems


def build_record():
    out = []
    for claim, routine, args, spec in NAMED:
        want = machine(routine, args, spec)
        out.append({'claim': claim, 'routine': routine, 'args': [list(a) if isinstance(a, tuple) else a for a in args], 'value': want['value'], 'calls': want['calls'], 'balanced': want['balanced'], 'changed': want['diff']})
    return {'task': 'T368', 'what': 'the port reads and writes and the bytes written to the video, table and data regions by 24BC:1B83, 1B97, 1BE8 and 232A:022E, 0240, 0256 run as machine code from the listing bytes', 'cases': out}


def record_problems(record=None):
    record = json.loads(RECORD.read_text()) if record is None else record
    want = json.loads(json.dumps(build_record()))
    problems = []
    for old, new in zip(record.get('cases', []), want['cases']):
        if old != new:
            problems.append(f'the record holds {old["claim"]}: {old["calls"]} {old["changed"]}, the routine gives {new["calls"]} {new["changed"]}')
    if len(record.get('cases', [])) != len(want['cases']):
        problems.append('the record and the cases differ in number')
    return problems


def check():
    problems = listing_problems() + named_problems() + comparison_problems() + record_problems()
    for p in problems[:30]:
        print('FAIL', p)
    if problems:
        return 1
    print(f'T368 ok: {len(PINS)} routines pinned, {len(CITED)} instructions, {len(NAMED)} named calls, {sum(c for _, c in FUZZ) * len(NAMES)} random calls, {len(boundary_cases())} boundary calls, '
          f'{len(json.loads(RECORD.read_text())["cases"])} recorded cases')
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--record', action='store_true')
    args = ap.parse_args()
    if args.record:
        if RECORD.exists():
            print(f'{RECORD.name} exists: records are never overwritten (rule 13)')
            return 1
        RECORD.write_text(json.dumps(build_record(), indent=1) + '\n')
        print('wrote', RECORD.name)
        return 0
    return check()


if __name__ == '__main__':
    sys.exit(main())
