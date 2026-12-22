#!/usr/bin/env python3
"""T528: eight routines of segment `01EF` read as machine code: `2142` (the new season's levels and places), `22CE` (the ranks), `232F` (the supporters' blend), `3524` (the staff browser loop), `3B5C` and `3CB1` (the new game's
staff table), `4A8F` (the European ties' draws) and `4D08` (the week advance): the listing they are run from, the rule the finding states (`model.py`) and the routines' machine code (every callee a stub with scripted answers).

    python3 runs/T528/check.py --check       the listing (digests of the routines, every instruction of them, the returns of the stubbed callees), the rule against the machine code on the named calls, on seeded random
                                             states and on the boundary calls (the calls and their arguments, every compared segment, the stack balance), the instructions the cases execute and the record
    python3 runs/T528/check.py --record      write season8-r0001.json (append-only: refuses to overwrite)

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
    spec = importlib.util.spec_from_file_location(f't528_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
PINS_MODULE = _load('pins')
PINS, CITED, CALLEES = PINS_MODULE.PINS, PINS_MODULE.CITED, PINS_MODULE.CALLEES
RECORD = HERE / 'season8-r0001.json'          # the newest record (a changed record is a new -r000N file: rule 13)
CODE = ROOT / 'static/1-0-exe/code'
NAMES = list(ORACLE.ENTRIES)
SPACES, START = ORACLE.SPACES, ORACLE.START
DS, SS_SEG, SEGMENTS = ORACLE.DS_SEG, ORACLE.SS_SEG, ORACLE.SEGMENTS
STUB_BY_NAME = {name: (seg, off, words, far) for (seg, off), (name, words, far) in ORACLE.STUBS.items()}


def read_listing(name):
    return (CODE / name).read_text()


def routine_lines(text, address):
    lines = text.splitlines()
    heads = [i for i, line in enumerate(lines) if line.startswith('; ---- routine')]
    for k, i in enumerate(heads):
        if re.match(rf'; ---- routine \w+:{address}\b', lines[i]):
            end = heads[k + 1] if k + 1 < len(heads) else len(lines)
            return [line for line in lines[i + 1:end] if line.strip() and not line.startswith(';')]
    return None


def instruction_text(line):
    return re.sub(r'^[0-9A-F]{4}  (?:[0-9A-F]{2} )+\s*', '', line).strip()


def listing_problems(pins=None, cited=None, callees=None, read=read_listing):
    """The listing's problems: a routine whose lines changed, an instruction whose text changed, a stubbed callee whose return is not what the stub pops."""
    problems = []
    for (seg, address), (name, sha, count) in (PINS if pins is None else pins).items():
        body = routine_lines(read(name), address)
        if body is None:
            problems.append(f'{seg}:{address} is not in {name}')
        elif len(body) != count or hashlib.sha256('\n'.join(body).encode()).hexdigest() != sha:
            problems.append(f'{seg}:{address} in {name} changed')
    lines = {}
    for name, address, text in (CITED if cited is None else cited):
        if name not in lines:
            lines[name] = {}
            for line in read(name).splitlines():
                m = re.match(r'^([0-9A-F]{4})  (?:[0-9A-F]{2} )+', line)
                if m:
                    lines[name].setdefault(m.group(1), []).append(instruction_text(line))
        if lines[name].get(address) != [text]:
            problems.append(f'{name} {address}: {lines[name].get(address)} is not {text!r}')
    for name, seg, address, at, text in (CALLEES if callees is None else callees):
        body = routine_lines(read(name), address)
        found = [instruction_text(line) for line in (body or []) if line.startswith(at + '  ')]
        if found != [text]:
            problems.append(f'{seg}:{address} in {name}: the return {at} is {found}, not {text!r}')
        stub = STUB_BY_NAME.get(f'{seg}:{address}')
        m = re.match(r'(retf?)(?: (0x[0-9a-f]+|\d+))?$', text)
        pops = int(m.group(2), 0) if m and m.group(2) else 0
        if stub is None or m is None or 2 * stub[2] != pops or stub[3] != (m.group(1) == 'retf'):
            problems.append(f'{seg}:{address}: the stub {stub} does not pop what {text!r} pops')
    return problems


# ---------------------------------------------------------------- the cases: a call is (routine, the words pushed, a spec of the memory and the callees' answers)

BASE = {}


def base_memory(seed):
    """The flat image before a case: the initialised data segment, junk in the stack and the tables' segments (the fixture segment holds kinds 0..7), all from the seed. A fresh copy each time."""
    if seed not in BASE:
        rng = random.Random(1000 + seed)
        memory = bytearray(ORACLE.SIZE)
        for name, base in SPACES.items():
            memory[base:base + 0x10000] = bytes(ORACLE.data_image()) if name == 'ds' else rng.randbytes(0x10000)
        base = SPACES['sched']
        memory[base:base + 0x10000] = bytes(v & 7 for v in memory[base:base + 0x10000])
        BASE[seed] = bytes(memory)
    return bytearray(BASE[seed])


def place_args(memory, args):
    """Push the words `args` (in the order pushed) into the stack image from START down (the probe memoizes the oracle's own functions, which would then not write into a copy)."""
    sp = START
    for word in args:
        sp -= 2
        at = SPACES['ss'] + sp
        memory[at:at + 2] = (word & 0xFFFF).to_bytes(2, 'little')


def build_memory(args, spec):
    memory = base_memory(spec['seed'])
    for at, data in spec['patch']:
        memory[at:at + len(data)] = data
    place_args(memory, args)
    return memory


class World:
    """The memory and the callees as the rule sees them."""

    def __init__(self, name, args, spec, memory):
        self.mem = memory
        self.SS, self.DS = SS_SEG, DS
        kind, nargs = ORACLE.ENTRIES[name][1:3]
        self.bp = START - 2 * nargs - (6 if kind == 'far' else 4)
        self.entry_ax = spec['ax']
        self.ceiling = [0] * 600
        self.script = {k: list(v) for k, v in spec['script'].items()}
        self.watch = ORACLE.watched(name, memory)
        self.calls = []

    def far(self, at):
        return self.ds_word(at + 2), self.ds_word(at)

    def _linear(self, pointer, k):
        seg, off = pointer
        return seg * 16 + ((off + k) & 0xFFFF)

    def byte(self, pointer, k):
        return self.mem[self._linear(pointer, k)]

    def set_byte(self, pointer, k, value):
        self.mem[self._linear(pointer, k)] = value & 0xFF

    def set_word(self, pointer, k, value):
        self.set_byte(pointer, k, value)
        self.set_byte(pointer, k + 1, value >> 8)

    def ds(self, at):
        return self.byte((DS, 0), at)

    def set_ds(self, at, value):
        self.set_byte((DS, 0), at, value)

    def ds_word(self, at):
        return self.ds(at) | self.ds(at + 1) << 8

    def local(self, at):
        """The word of the stack segment at `at`."""
        return self.byte((SS_SEG, 0), at) | self.byte((SS_SEG, 0), at + 1) << 8

    def call(self, name, *words):
        self.calls.append([name, [w & 0xFFFF for w in words], [self.mem[a] for a in self.watch]])
        queue = self.script.get(name, [])
        answer = queue.pop(0) if queue else 0
        if isinstance(answer, (tuple, list)):
            answer, writes = answer
            for at, data in writes:
                self.mem[at:at + len(data)] = bytes(data)
        return answer & 0xFFFF


MACHINE = ORACLE.Machine()


def machine(name, args, spec):
    """The routine's machine code on the case (the model's probe caches this by its arguments)."""
    return MACHINE.run(name, args, build_memory(args, spec), spec['script'], spec['ax'])


def compare(name, args, spec, model=None):
    """A problem string, or None, for one case: the machine code against the rule."""
    got = machine(name, args, spec)
    if 'error' in got:
        return f'{name}{args}: the routine: {got["error"]}'
    if not got['balanced'] or got['ds_reg'] != DS or got['bp'] != ORACLE.INIT['bp']:
        return f'{name}{args}: the routine leaves the stack, DS or BP changed'
    world = World(name, args, spec, build_memory(args, spec))
    try:
        (model or MODEL).RULES[name](world, list(args))
    except Exception as e:          # a wrong rule may raise: that is a difference
        return f'{name}{args}: the rule raises {type(e).__name__}: {e}'
    if world.calls != got['calls']:
        k = next((i for i, (a, b) in enumerate(zip(world.calls, got['calls'])) if a != b), min(len(world.calls), len(got['calls'])))
        return f'{name}{args}: call {k} of {len(got["calls"])}: the routine {got["calls"][k:k + 2]}, the rule {world.calls[k:k + 2]} ({len(world.calls)} calls)'
    for space in ORACLE.COMPARED:
        base = SPACES[space]
        ours = world.mem[base:base + 0x10000]
        if bytes(ours) != got['final'][space]:
            at = next(i for i in range(0x10000) if ours[i] != got['final'][space][i])
            return f'{name}{args}: {space}:{at:04X}: the routine {got["final"][space][at]}, the rule {ours[at]}'
    return None


def comparison_problems(model=MODEL, cases=None):
    """The rule (`model`) against the machine code on random calls and on the named and boundary calls."""
    if cases is None:
        cases = [n[1:4] for n in NAMED] + boundary_cases() + random_cases()
    problems = []
    for case in cases:
        p = compare(*case, model=model)
        if p:
            problems.append(p)
            if len(problems) >= 5:
                break
    return problems


# ---------------------------------------------------------------- the generators

CLUB, STAFF, REC, SCHED = (SEGMENTS[k] for k in ('club', 'staff', 'rec', 'sched'))


def word(at, value):
    """A patch: the word `value` at the data segment's offset `at`."""
    return (SPACES['ds'] + at, (value & 0xFFFF).to_bytes(2, 'little'))


def ds_bytes(at, *values):
    return (SPACES['ds'] + at, bytes(v & 0xFF for v in values))


def far(at, segment, offset):
    return (SPACES['ds'] + at, (offset & 0xFFFF).to_bytes(2, 'little') + segment.to_bytes(2, 'little'))


def at(segment, offset, *values):
    """A patch: bytes at `segment:offset` (the offset wraps)."""
    return (segment * 16 + (offset & 0xFFFF), bytes(v & 0xFF for v in values))


def lin(segment, offset):
    return segment * 16 + (offset & 0xFFFF)


def case(name, args=(), patch=(), script=None, ax=0xBEEF, seed=0):
    return name, tuple(args), {'patch': [list(p) for p in patch], 'script': script or {}, 'ax': ax, 'seed': seed}


REC_AT, CLUB_AT, STAFF_AT, SCHED_AT = 0x100, 0x200, 0x300, 0x400


def pointers(rec=REC_AT, club=CLUB_AT, staff=STAFF_AT, sched=SCHED_AT):
    return [far(0xD7D2, REC, rec), far(0xD7C2, CLUB, club), far(0xDCC8, STAFF, staff), far(0xD7CA, SCHED, sched), far(0xDD58, 0x1111, 0x2222), far(0xDD5C, 0x3333, 0x4444)]


def club_list(rng, permutation=True):
    if permutation:
        clubs = list(range(1, 177))
        rng.shuffle(clubs)
    else:
        clubs = [rng.choice([0, 1, 176, 200, 255]) if rng.random() < 0.3 else rng.randrange(256) for _ in range(176)]
    return ds_bytes(0xD7D6, *clubs)


EDGE = [0, 1, 2, 7, 0x7F, 0x80, 0xFE, 0xFF]


def random_2142(rng, seed):
    offsets = rng.choice([0x100, 0xFFFF])
    state = rng.choice([1, 0, 2, 255, 3])
    script = {}
    if rng.random() < 0.4:          # the seventh call changes the season counter or moves the record
        effect = rng.choice([[[lin(REC, offsets + 1), [rng.choice([1, 2])]]], [[SPACES['ds'] + 0xD7D2, [0, 2]]]])
        script['01EF:1EAA'] = [0] * 6 + [[0, effect]]
    return case('2142', (), pointers(rec=offsets) + [at(REC, offsets + 1, state)], script, seed=seed)


def random_22CE(rng, seed):
    club = rng.choice([0x200, 0x0010, 0xFFF0])
    script = {}
    if rng.random() < 0.6:          # the sort (and sometimes the copy) rewrites the list and may move the club table
        clubs = list(range(1, 177))
        rng.shuffle(clubs)
        effect = [[SPACES['ds'] + 0xD7D6, clubs]]
        if rng.random() < 0.4:
            effect.append([SPACES['ds'] + 0xD7C2, [0x00, 0x08]])
        script['01EF:21F0'] = [[0, effect]]
    return case('22CE', (), pointers(club=club) + [club_list(rng, rng.random() < 0.7)], script, seed=seed)


def random_232F(rng, seed):
    club = rng.choice([0x200, 0x0008, 0xFF00])
    counter = rng.choice([0, 2, 3, 255, 1, 2])
    patches = pointers(club=club) + [club_list(rng, rng.random() < 0.7), at(REC, REC_AT + 1, counter)]
    for c in range(1, 177):
        base = club + 0x3E * c - 0x3E
        patches.append(at(CLUB, base + 0x33, rng.choice(EDGE + [rng.randrange(256)])))
        patches.append(at(CLUB, base + 0x37, rng.choice([0, 1, 2, 3, 4, 5, 6, 0x7F, 0x80, 0xFF, rng.randrange(256)])))
    patches.append(ds_bytes(0xD936, *[rng.choice(EDGE + [rng.randrange(256)]) for _ in range(176)]))
    return case('232F', (), patches, seed=seed)


KEYS = [0, 2, 5, 6, 7, 8, 9, 13, 14, 15, 16, 3, 0x1B]


def browser_script(keys, rng, local, effects=True):
    """The key reader's answers (the last is the Escape, code 1) and the two screen routines that set the selection `[bp-2]` of the browser's frame."""
    ds = SPACES['ds']
    def index():
        return rng.choice([0, 1, 2, 5, 19, rng.randrange(40)])
    select = [[0, [[local, list(index().to_bytes(2, 'little'))]]] for _ in range(2 * len(keys) + 2)]
    script = {'232A:099B': [[0, [[ds + 0xDE88, [k]]]] for k in keys], '01EF:2EFA': select[:len(keys) + 1]}
    if effects and rng.random() < 0.5:
        script['01EF:3377'] = select[len(keys) + 1:]
    return script


def random_3524(rng, seed):
    keys = [rng.choice([2, 2, 2] + KEYS) for _ in range(rng.randrange(0, 7))] + [1]
    local = SPACES['ss'] + START - 6 - 2
    staff_off = rng.choice([STAFF_AT, 0xFFF0])
    rec_off = rng.choice([REC_AT, 0xFFFD])
    manager = rng.choice([1, 2, 0, 3, 255])
    patches = pointers(rec=rec_off, staff=staff_off) + [at(REC, rec_off + 4, manager), ds_bytes(0x27F, rng.randrange(4))]
    ids = [rng.choice([0, 1, 2, 3, 0x3BE, 0x3FFF, 0x4000, 0xFFFF, rng.randrange(1000)]) for _ in range(41)]
    patches.append(ds_bytes(0xD1DA, *b''.join(i.to_bytes(2, 'little') for i in ids)))
    club = rng.randrange(1, 177)
    patches.append(ds_bytes(0xDCB9 + manager, club))
    for i in ids:
        patches.append(at(STAFF, staff_off + 4 * i, rng.choice([club, club, 0, (club + 1) & 0xFF])))
    script = browser_script(keys, rng, local)
    return case('3524', (), patches, script, seed=seed)


def random_words(rng, count):
    return [rng.choice([0, 1, 2, 31, 32, 0x2C, 0x7F, 0x80, 0xB0, 0xB1, 0xFF, 0x100, 0x7FFF, 0x8000, 0xFFFF, rng.randrange(65536), rng.randrange(1, 45)]) for _ in range(count)]


def random_3B5C(rng, seed):
    start = rng.choice([1, 201, 401, 601, 801, rng.randrange(1, 65000), 0xFF38, 0xFF39, 0xFFFF])
    kind = rng.choice([0, 1, 2, 3, 4, 1, 1, 0x7F, 0x80, 0xFF, 0x101, 0x1201])
    staff = rng.choice([STAFF_AT, 0xFFF0])
    club = rng.choice([CLUB_AT, 0xFF00])
    patches = pointers(club=club, staff=staff)
    for c in range(1, 177):
        patches.append(at(CLUB, club + 0x3E * c - 0xB, rng.choice(EDGE + [rng.randrange(256), rng.randrange(1, 177)])))
    script = {'232A:076D': random_words(rng, 400), '24BC:04C0': random_words(rng, 200)}
    return case('3B5C', (start, kind, rng.randrange(65536)), patches, script, seed=seed)


def random_3CB1(rng, seed):
    return case('3CB1', (), pointers(), {'01EF:3B5C': random_words(rng, 5)}, ax=rng.randrange(65536), seed=seed)


def random_4A8F(rng, seed):
    week = rng.choice([9, 10, 11, 0x14, 0x15, 0x16, 0x17, 0x1B, 0x27, 0x30, 0, 0xFF, 0x10A, 0x1116, rng.randrange(65536), rng.randrange(40)])
    flag = rng.choice([0, 1, 1, 0x100, 0x101, 0xFF, 0xFF00, rng.randrange(65536)])
    return case('4A8F', (week, flag, rng.randrange(65536)), pointers(), seed=seed)


WEEKS = [8, 9, 10, 11, 12, 13, 17, 18, 21, 22, 24, 25, 30, 31, 32, 33, 36, 37, 38, 42, 43, 47, 48, 50, 51, 52, 53, 56, 57, 58, 59, 60]


def week_patches(rng, week, rec, sched):
    """The patches of a week advance from `week`: the pointers, the record, the kinds of the calendar, the human clubs, the fixtures' kinds of the next week."""
    before = (week - 1) & 0xFF
    humans = [rng.choice([0, 1, 130, 176, 177, rng.randrange(256)]) for _ in range(2)]
    patches = pointers(rec=rec, sched=sched) + [at(REC, rec, before), at(REC, rec + 4, rng.randrange(256)), ds_bytes(0xDCBA, *humans)]
    if rng.random() < 0.8:
        patches.append(ds_bytes(0xA26A + week, rng.choice([0, 0, 1, 2, 3, 3, 4, 4, 5, 6])))
    return patches


def week_script(rng, rec, week):
    """The callees' answers of a week advance, some of which change what the routine reads afterwards: the week, the calendar's kind, the pointers."""
    ds = SPACES['ds']
    def week_set(value):
        return [[lin(REC, rec), [value]]]
    def pick():
        return rng.choice(WEEKS + [rng.randrange(256)])
    script = {'06E8:106A': random_words(rng, 1), '1B55:36B5': random_words(rng, 2), '232A:06E5': [rng.choice([0, 1, 0x100, 0xFF00, 0x0201])]}
    if rng.random() < 0.3:
        stub = rng.choice(['232A:0085', '24BC:0222', '0AB9:EAB6', '01EF:4ACD', '06E8:106A', '06E8:067E', '1998:15FA', '06E8:3A1D', '1B55:378A', '1B55:6E74', '1B55:7991', '01EF:29CE', '01EF:2CD1', '01EF:3A66', '1B55:7164'])
        effect = rng.choice([week_set(pick()), week_set(pick()), [[ds + 0xA26A + week, [rng.choice([0, 3, 4, 5])]]], [[ds + 0xD7D2, [0, 9, 0, 0x50]]], [[ds + 0xD7CA, [0, 9]]], [[ds + 0xD7C2, [0, 9]]], [[ds + 0xDCBA, [3, 4]]]])
        script[stub] = [[rng.randrange(65536), effect]]
    return script


def random_4D08(rng, seed):
    week = rng.choice(WEEKS + [rng.randrange(256)])
    rec = rng.choice([REC_AT, 0xFFE0, 0xFFFC])
    sched = rng.choice([SCHED_AT, 0xF000])
    return case('4D08', (), week_patches(rng, week, rec, sched), week_script(rng, rec, week), ax=rng.randrange(65536), seed=seed)


GENERATORS = {'2142': random_2142, '22CE': random_22CE, '232F': random_232F, '3524': random_3524, '3B5C': random_3B5C, '3CB1': random_3CB1, '4A8F': random_4A8F, '4D08': random_4D08}
FUZZ = {'2142': 40, '22CE': 40, '232F': 40, '3524': 150, '3B5C': 30, '3CB1': 40, '4A8F': 120, '4D08': 250}          # random calls per routine


def random_cases(name=None):
    cases = []
    for routine, count in FUZZ.items():
        if name in (None, routine):
            rng = random.Random(f'T528 {routine}')
            cases += [GENERATORS[routine](rng, i % 3) for i in range(count)]
    return cases


def boundary_cases():
    """Every value on either side of each limit the rules test."""
    cases = []
    rng = random.Random('T528 boundary')
    for counter in (0, 1, 2):
        cases.append(case('2142', (), pointers() + [at(REC, REC_AT + 1, counter)]))
        cases.append(case('232F', (), pointers() + [club_list(rng), at(REC, REC_AT + 1, counter)]))
    for level in (0, 6, 0x7F, 0x80, 0xFF):          # every club at the level: the table byte is at DS:021A + level, the level signed
        patches = pointers() + [club_list(rng), at(REC, REC_AT + 1, 2)] + [at(CLUB, CLUB_AT + 0x3E * c - 0x3E + 0x37, level) for c in range(1, 177)]
        cases.append(case('232F', (), patches, seed=1))
    for key in (0, 1, 2, 3, 6, 7, 8, 9, 12, 13, 14, 15, 16):
        local = SPACES['ss'] + START - 8
        script = browser_script([key, 1], random.Random(key), local)
        cases.append(case('3524', (), pointers() + [at(REC, REC_AT + 4, 1), ds_bytes(0xDCBA, 7), ds_bytes(0xD1DA, 5, 0), at(STAFF, STAFF_AT + 20, 7)], script))
    for start in (1, 801, 0xFF38, 0xFF39, 0xFF3A, 0xFFFF):
        cases.append(case('3B5C', (start, 1, 0), pointers(), {'232A:076D': [32, 1] * 200, '24BC:04C0': [200] * 200}))
    for kind in (0, 1, 2, 0x7F, 0x80, 0xFF):
        cases.append(case('3B5C', (1, kind, 0), pointers(), {'232A:076D': [5, 9] * 200, '24BC:04C0': [0xB0, 0xB1, 0xAF, 0xFF, 0x100] * 40}, seed=2))
    for rank, first, second, kind in ((0xB1, 1, 0, 0), (0, 0, 0x7FFF - 0xB1, 0), (0, 0, 0x8000 - 0xB1, 0), (0, 0, 0x7FFF - 0x91, 1), (0xFF, 32, 1, 1)):          # the value at the sign's edge
        patches = pointers() + [at(CLUB, CLUB_AT + 0x3E * c - 0xB, rank) for c in range(1, 177)]
        cases.append(case('3B5C', (1, kind, 0), patches, {'232A:076D': [first, second] * 200, '24BC:04C0': [7] * 200}))
    cases.append(case('3CB1', (), pointers(), {'01EF:3B5C': [0x1201, 0x3401, 0x5601, 0x7801, 0x9A01]}, ax=0x55FF))
    for week in (0, 8, 9, 10, 11, 0x15, 0x16, 0x17, 0xFF, 0x10A):
        for flag in (0, 1, 0x100, 0x1FF):
            cases.append(case('4A8F', (week, flag, 0), pointers()))
    for week in range(256):
        rng = random.Random(f'T528 week {week}')
        kind = [3, 4, 2, 5, 0, 1][week % 6]
        cases.append(case('4D08', (), week_patches(rng, week, REC_AT, SCHED_AT) + [ds_bytes(0xA26A + week, kind)], seed=week % 3))
    for kind in range(8):          # the kinds of the next week's fixtures, at the weeks before the cup weeks and others
        for week in (0x24, 0x32, 0x38, 0x23, 0x25, 0x39, 0xFF):
            fixtures = [at(SCHED, SCHED_AT + 0xAE * c + 3 * (week + 1) - 0xB1, kind) for c in range(1, 177)]
            cases.append(case('4D08', (), week_patches(random.Random(kind * 97 + week), week, REC_AT, SCHED_AT) + fixtures, seed=1))
    for week in (9, 18, 25, 31, 37, 43, 48, 53, 57):
        for changed in (8, 9, 10, 0x2F, 0x30, 0x31):          # the award changes the week the exchange's guard reads
            cases.append(case('4D08', (), week_patches(random.Random(week * 7 + changed), week, REC_AT, SCHED_AT), {'1B55:7164': [[0, [[lin(REC, REC_AT), [changed]]]]]}))
    return cases


# ---------------------------------------------------------------- the named calls: (name, routine, args, spec), each a rule seen on its own

def named(label, *a, **k):
    name, args, spec = case(*a, **k)
    return label, name, args, spec


def _named():
    rng = random.Random('T528 named')
    local = SPACES['ss'] + START - 8
    ds = SPACES['ds']
    keep = pointers() + [at(REC, REC_AT + 1, 2)]
    out = [
        named('2142: a later season shows the two movement lists', '2142', (), keep),
        named('2142: the first season (counter 1) does not', '2142', (), pointers() + [at(REC, REC_AT + 1, 1)]),
        named('2142: the counter is read after the seven calls', '2142', (), pointers() + [at(REC, REC_AT + 1, 2)], {'01EF:1EAA': [0] * 6 + [[0, [[lin(REC, REC_AT + 1), [1]]]]]}),
        named('22CE: the rank of each place of the list', '22CE', (), pointers() + [club_list(rng)]),
        named('22CE: the list the sort leaves, not the one it found', '22CE', (), pointers() + [club_list(rng)], {'01EF:21F0': [[0, [[ds + 0xD7D6, list(range(176, 0, -1))]]]]}),
        named('232F: the supporters after a later season', '232F', (), keep + [club_list(rng)]),
        named('232F: the first season changes nothing', '232F', (), pointers() + [club_list(rng), at(REC, REC_AT + 1, 1)]),
    ]
    for label, team in (('the own club: sacked', 7), ('another club: hired', 8)):
        patches = pointers() + [at(REC, REC_AT + 4, 1), ds_bytes(0xDCBA, 7), ds_bytes(0xD1DA, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 5, 0), at(STAFF, STAFF_AT + 20, team)]
        out.append(named(f'3524: Return on a staff of {label}', '3524', (), patches, {'232A:099B': [[0, [[ds + 0xDE88, [2]]]], [0, [[ds + 0xDE88, [1]]]]], '01EF:2EFA': [[0, [[local, [5, 0]]]]]}))
    out += [
        named('3524: Escape at once draws, reads, moves the cursor and leaves', '3524', (), pointers(), {'232A:099B': [[0, [[ds + 0xDE88, [1]]]]]}),
        named('3524: the two role keys and a cursor key', '3524', (), pointers(), browser_script([8, 13, 7, 14, 15, 5, 1], random.Random(4), local, False)),
        named('3B5C: a group of assistants (kind 0)', '3B5C', (1, 0, 0), pointers(), {'232A:076D': [3, 30] * 200, '24BC:04C0': [100] * 200}),
        named('3B5C: a group of physios (kind 1): 32 lower', '3B5C', (201, 1, 0), pointers(), {'232A:076D': [30, 3] * 200, '24BC:04C0': [255] * 200}),
        named('3B5C: a kind above 127 indexes the club record backwards', '3B5C', (1, 0x80, 0), pointers(), {'232A:076D': [1, 1] * 200}),
        named('3CB1: five groups of 200', '3CB1', (), pointers(), {'01EF:3B5C': [0, 0, 0, 0, 0]}, ax=0),
        named('4A8F: the European Cup round of week 20', '4A8F', (0x14, 1, 0), pointers()),
        named('4A8F: week 27: no European Cup draw, no news screen', '4A8F', (0x1B, 0, 0), pointers()),
    ]
    for label, week, kind in (('a league week', 4, 1), ('a cup week of kind 3 (group/replay)', 6, 3), ('week 37 with kind 3', 0x25, 3), ('week 51 with kind 4', 0x33, 4), ('week 12: the ties of 20', 12, 0), ('week 22: the ties of 27', 22, 0),
                              ('week 33: the ties of 39', 33, 0), ('week 43: the ties of 48', 43, 0), ('week 53: the final', 53, 0), ('week 58: the season ends', 58, 0), ('week 36: a cup week next', 36, 0), ('week 0', 0, 0)):
        patches = week_patches(random.Random(week), week, REC_AT, SCHED_AT) + [ds_bytes(0xA26A + week, kind), ds_bytes(0xDCBA, 130, 0)]
        out.append(named(f'4D08: {label}', '4D08', (), patches, {'232A:06E5': [1], '1B55:36B5': [1, 0]}))
    out.append(named('4D08: the season ends and the new season starts at week 0', '4D08', (), week_patches(random.Random(1), 58, REC_AT, SCHED_AT), {'232A:06E5': [0], '01EF:2CD1': [[0, [[lin(REC, REC_AT), [0]]]]]}))
    out.append(named('4D08: the record pointer is kept from the entry', '4D08', (), week_patches(random.Random(2), 12, REC_AT, SCHED_AT), {'232A:0085': [[0, [[ds + 0xD7D2, [0, 9]]]]]}))
    out.append(named('4D08: the calendar kind is read after the matchday', '4D08', (), week_patches(random.Random(3), 5, REC_AT, SCHED_AT) + [ds_bytes(0xA26A + 5, 1)], {'01EF:4ACD': [[0, [[ds + 0xA26A + 5, [4]]]]], '06E8:106A': [[0x4321, [[ds + 0xA26A + 5, [3]]]]]}))
    return out


NAMED = _named()


# ---------------------------------------------------------------- the record

def digest(name, args, spec):
    got = machine(name, args, spec)
    memory = build_memory(args, spec)
    changed = []
    for space in ORACLE.COMPARED:
        before = memory[SPACES[space]:SPACES[space] + 0x10000]
        changed += [[space, i, v] for i, (b, v) in enumerate(zip(before, got['final'][space])) if b != v]
    body = json.dumps({'calls': got['calls'], 'changed': changed}, sort_keys=True)
    return {'routine': name, 'args': list(args), 'calls': len(got['calls']), 'changed': len(changed), 'balanced': got['balanced'], 'sha256': hashlib.sha256(body.encode()).hexdigest()}


def coverage(cases=None):
    """The instructions of each routine that the named, boundary and random cases execute: {routine: (executed, listed, the addresses never executed)}."""
    machine_ = ORACLE.Machine()
    for name, args, spec in cases if cases is not None else [n[1:4] for n in NAMED] + boundary_cases() + random_cases():
        machine_.run(name, args, build_memory(args, spec), spec['script'], spec['ax'])
    out = {}
    for name in NAMES:
        seg = '01EF'
        body = routine_lines(read_listing(PINS[(seg, name)][0]), name)
        listed = {int(line[:4], 16) for line in body if re.match(r'^[0-9A-F]{4}  (?:[0-9A-F]{2} )+', line)}
        done = machine_.covered[name] & listed
        out[name] = (len(done), len(listed), sorted(listed - done))
    return out


def record_cases():
    return {label: digest(name, args, spec) for label, name, args, spec in NAMED}


def record_problems(record=None):
    if record is None:
        if not RECORD.exists():
            return [f'{RECORD.name} is missing']
        record = json.loads(RECORD.read_text())
    want = record_cases()
    if list(record['cases']) != list(want):
        return ['the record and the named cases differ']
    return [f'{label}: the record differs' for label in want if record['cases'][label] != want[label]]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--check', action='store_true')
    parser.add_argument('--record', action='store_true')
    opts = parser.parse_args()
    if opts.record:
        if RECORD.exists():
            print(f'{RECORD.name} exists: a record is never overwritten')
            return 1
        RECORD.write_text(json.dumps({'task': 'T528', 'cases': record_cases()}, indent=1) + '\n')
        print('written', RECORD)
        return 0
    problems = listing_problems()
    cases = [n[1:4] for n in NAMED] + boundary_cases() + random_cases()
    problems += comparison_problems(cases=cases)
    cov = coverage(cases)
    problems += [f'{name}: not executed: {[f"{a:04X}" for a in missed]}' for name, (_, _, missed) in cov.items() if missed]
    problems += record_problems()
    for p in problems:
        print('PROBLEM', p)
    print(f'{len(NAMED)} named, {len(boundary_cases())} boundary, {len(random_cases())} random calls;',
          ', '.join(f'{name} {done}/{listed}' for name, (done, listed, _) in cov.items()), f'; {len(problems)} problems')
    return 1 if problems else 0


if __name__ == '__main__':
    sys.exit(main())
