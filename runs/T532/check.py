#!/usr/bin/env python3
"""T532: nine routines of segment `06E8` read as machine code: `0C23` (a club enters a cup), `0E75` (the new season's cup entrants), `2207` (the record's cup clubs), `246E` (the champions), `24E9` (the best points and
goals), `25E7` (the managers' entries), `26C3` (the history record), `2B01` (the list reorder) and `32E3` (the ageing): the listing they are run from, the rule the finding states (`model.py`) and the routines' machine
code (the callees stubbed with scripted answers; the runtime's fill and move run for real and are recorded).

    python3 runs/T532/check.py --check       the listing (digests of the routines, every instruction of them, the returns of the callees), the rule against the machine code on the named calls, on seeded random
                                             states and on the boundary calls (the calls and their arguments, every compared segment and frame window, the stack balance), the instructions the cases execute
                                             and the record
    python3 runs/T532/check.py --record      write season9-r0001.json (append-only: refuses to overwrite)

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
    spec = importlib.util.spec_from_file_location(f't532_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
PINS_MODULE = _load('pins')
PINS, CITED, CALLEES = PINS_MODULE.PINS, PINS_MODULE.CITED, PINS_MODULE.CALLEES
RECORD = HERE / 'season9-r0001.json'          # the newest record (a changed record is a new -r000N file: rule 13)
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
    """The flat image before a case: the initialised data segment, junk in the stack and the tables' segments, all from the seed. A fresh copy each time."""
    if seed not in BASE:
        rng = random.Random(1000 + seed)
        memory = bytearray(ORACLE.SIZE)
        for name, base in SPACES.items():
            memory[base:base + 0x10000] = bytes(ORACLE.data_image()) if name == 'ds' else rng.randbytes(0x10000)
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

    def word(self, pointer, k):
        return self.byte(pointer, k) | self.byte(pointer, k + 1) << 8

    def set_word(self, pointer, k, value):
        self.set_byte(pointer, k, value)
        self.set_byte(pointer, k + 1, value >> 8)

    def ds(self, at):
        return self.byte((DS, 0), at)

    def set_ds(self, at, value):
        self.set_byte((DS, 0), at, value)

    def ds_word(self, at):
        return self.word((DS, 0), at)

    def local_byte(self, at):
        return self.byte((SS_SEG, 0), at)

    def set_local_byte(self, at, value):
        self.set_byte((SS_SEG, 0), at, value)

    def local(self, at):
        return self.word((SS_SEG, 0), at)

    def set_local_word(self, at, value):
        self.set_word((SS_SEG, 0), at, value)

    def fill(self, seg, off, count, value):
        """The runtime's fill `24BC:0222` (in the machine its own code runs)."""
        for k in range(count):
            self.set_byte((seg, off), k, value)

    def move(self, from_seg, from_off, to_seg, to_off, count):
        """The runtime's move `24BC:01C2`: the source as it was before the move (overlap-safe)."""
        data = [self.byte((from_seg, from_off), k) for k in range(count)]
        for k, value in enumerate(data):
            self.set_byte((to_seg, to_off), k, value)

    def call(self, name, *words):
        words = [w & 0xFFFF for w in words]
        self.calls.append([name, words, [self.mem[a] for a in self.watch]])
        if name == '24BC:0222':
            self.fill(*words)
        if name == '24BC:01C2':
            self.move(*words)
        if name in ORACLE.OBSERVED:
            return 0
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
        return f'{name}{args}: call {k} of {len(got["calls"])}: the routine {str(got["calls"][k:k + 1])[:300]}, the rule {str(world.calls[k:k + 1])[:300]} ({len(world.calls)} calls)'
    for space in ORACLE.COMPARED:
        base = SPACES[space]
        ours = world.mem[base:base + 0x10000]
        if bytes(ours) != got['final'][space]:
            at = next(i for i in range(0x10000) if ours[i] != got['final'][space][i])
            return f'{name}{args}: {space}:{at:04X}: the routine {got["final"][space][at]}, the rule {ours[at]}'
    lo, hi = ORACLE.WINDOWS.get(name, (0, 0))
    if bytes(world.mem[SPACES['ss'] + lo:SPACES['ss'] + hi]) != got['window']:
        return f'{name}{args}: the frame the routine writes into differs'
    return None


def comparison_problems(model=MODEL, cases=None):
    """The rule (`model`) against the machine code on random calls and on the named and boundary calls."""
    if cases is None:
        cases = all_cases()
    problems = []
    for case in cases:
        p = compare(*case, model=model)
        if p:
            problems.append(p)
            if len(problems) >= 5:
                break
    return problems


# ---------------------------------------------------------------- the generators

REC, CLUB, HIST, CAL, ALT = (SEGMENTS[k] for k in ('rec', 'club', 'hist', 'cal', 'alt'))
PARENT = ORACLE.PARENT
BP = START - 6          # the frame pointer of `0E75` and of `32E3`: far, no words
AT = {'rec': (0xD7D2, REC, 0x100), 'club': (0xD7C2, CLUB, 0x200), 'hist': (0xDCBC, HIST, 0x100), 'cal': (0xD7CA, CAL, 0x400), 'rec46': (0xDCC0, ALT, 0x100), 'league': (0xD7C6, ALT, 0x2800),
      'results': (0xD7CE, ALT, 0x3200), 'dcdc': (0xDCDC, ALT, 0x5C00), 'dcb6': (0xDCB6, ALT, 0x5F00), 'country': (0xD7B6, ALT, 0x6000)}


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


def offsets(**moved):
    """The offsets of the far pointers: the defaults, `moved` changing some."""
    return {k: moved.get(k, v[2]) for k, v in AT.items()}


def pointers(off):
    return [far(AT[k][0], AT[k][1], off[k]) for k in AT]


def club_list(rng, permutation=True):
    if permutation:
        clubs = list(range(1, 177))
        rng.shuffle(clubs)
    else:
        clubs = [rng.choice([0, 1, 176, 200, 255]) if rng.random() < 0.3 else rng.randrange(256) for _ in range(176)]
    return ds_bytes(0xD7D6, *clubs)


EDGE = [0, 1, 2, 7, 0x7F, 0x80, 0xFE, 0xFF]
ANSWERS = [0, 1, 1, 1, 0, 0, 0x100, 0x101, 0xFF, 0x80, 0x7F, 2, 0x1201]
WORDS = [0, 1, 2, 0x7F, 0xFF, 0x100, 0x7FFF, 0x8000, 0xFFFF]


def pick_off(rng, default, *others):
    return rng.choice([default, default] + list(others))


def random_0C23(rng, seed):
    off = offsets(country=rng.choice([0x6000, 0x6000, 0, 0xFFF0]))
    slot = rng.choice([0, 1, 5, 17, 31, 32, 0xFF, 0x100, 0x2BB, 0x2BC, 0xFFFF, rng.randrange(1, 40)])
    club = rng.choice([0, 1, 2, 176, 177, 255, rng.randrange(1, 177)])
    countries = [rng.choice([1, 2, 3, 127, 128, 129, 200, 255, rng.randrange(1, 129)]) for _ in range(256)]
    patches = pointers(off) + [at(ALT, off['country'] - 1, *countries)]
    patches.append((SPACES['ss'] + PARENT - 6, rng.choice([0, 1, 31, 0xFF, 0xFFFF, rng.randrange(65536)]).to_bytes(2, 'little')))
    return case('0C23', (slot, club, PARENT), patches, seed=seed)


def cup_script(rng):
    """The answers of the three cup routines of `0E75`: they enter clubs (set flags) and change the count, as `0DCC` does."""
    out = []
    for _ in range(3):
        writes = [[SPACES['ss'] + BP - 0xB9 + c, [1]] for c in rng.sample(range(1, 177), rng.choice([0, 1, 5, 40]))]
        if rng.random() < 0.5:
            writes.append([SPACES['ss'] + BP - 6, [rng.choice([0, 7, 32, 255]), rng.choice([0, 0, 1])]])
        if rng.random() < 0.3:
            writes.append([SPACES['ds'] + 0xD7D5 + rng.randrange(1, 19), [rng.randrange(1, 177)]])
        out.append([0, writes])
    return {'06E8:0DCC': out}


def random_0E75(rng, seed):
    off = offsets(cal=rng.choice([0x400, 0x1000]), country=rng.choice([0x6000, 0x6100]))
    clubs = list(range(1, 177))
    rng.shuffle(clubs)
    countries = [rng.choice([1, 2, 3, 128, rng.randrange(1, 129)]) for _ in range(176)]
    patches = pointers(off) + [ds_bytes(0xD7D6, *clubs), at(REC, off['rec'] + 1, rng.choice([0, 1, 2, 3, 255])), at(ALT, off['country'], *countries)]
    if rng.random() < 0.5:
        patches.append(ds_bytes(0xA26A + rng.randrange(1, 59), rng.randrange(256)))
    script = cup_script(rng)
    if rng.random() < 0.5:          # the qualification step moves the list
        script['1B55:74AF'] = [[0, [[SPACES['ds'] + 0xD7D5 + k, [rng.randrange(1, 177)]] for k in rng.sample(range(1, 19), 3)]]]
    return case('0E75', (), patches, script, seed=seed)


def cup_patches(rng, off):
    """The record's ten finalists (`+9` ... `+0x12`) and the club records' levels."""
    state = [rng.choice([0, 1, 2, 175, 176, 177, 255, rng.randrange(1, 177)]) for _ in range(10)]
    patches = [at(REC, off['rec'] + 9, *state)]
    for c in range(256):
        patches.append(at(CLUB, off['club'] + 0x3E * c - 7, rng.choice([0, 1, 2, 3, 4, 5, 6, 0x7F, 0x80, 0xFF, rng.randrange(256)])))
    return patches


def random_2207(rng, seed):
    off = offsets(rec=pick_off(rng, 0x100, 0xFFF0), hist=pick_off(rng, 0x100, 0xFFF4), rec46=pick_off(rng, 0x100, 0xF000), club=pick_off(rng, 0x200, 0xFF00))
    script = {'1B55:1735': [rng.choice(ANSWERS) for _ in range(8)], '1B55:1ADA': [rng.choice(ANSWERS) for _ in range(2)]}
    if rng.random() < 0.5:          # a test of the winner moves the record pointer or the history's, or changes a finalist
        effect = rng.choice([[[SPACES['ds'] + 0xD7D2, [0, 9]]], [[SPACES['ds'] + 0xDCBC, [0, 9]]], [[lin(REC, off['rec'] + rng.randrange(9, 19)), [rng.randrange(1, 177)]]], [[SPACES['ds'] + 0xD7C2, [0, 9]]], [[SPACES['ds'] + 0xDCC0, [0, 9]]]])
        name = rng.choice(['1B55:1735', '1B55:1ADA'])
        k = rng.randrange(len(script[name]))
        script[name][k] = [rng.choice(ANSWERS), effect]
    return case('2207', (rng.randrange(65536),), pointers(off) + cup_patches(rng, off), script, seed=seed)


def random_246E(rng, seed):
    off = offsets(hist=pick_off(rng, 0x100, 0xFFE8, 0xFFF4), rec46=pick_off(rng, 0x100, 0xF000))
    patches = pointers(off) + [club_list(rng, rng.random() < 0.7)]
    if rng.random() < 0.5:
        patches.append(ds_bytes(0x35A, *[rng.choice([0, 1, 17, 100, 174, 255, rng.randrange(200)]) for _ in range(5)]))
    return case('246E', (rng.randrange(65536),), patches, seed=seed)


def random_24E9(rng, seed):
    off = offsets(rec46=pick_off(rng, 0x100, 0xF000), league=pick_off(rng, 0x2800, 0x3000))
    patches = pointers(off) + [club_list(rng, rng.random() < 0.7)]
    for c in range(1, 177):
        record, row = off['rec46'] + 0x2E * (c - 1), off['league'] + 12 * (c - 1)
        patches.append(at(ALT, record + 9, rng.choice(EDGE), *rng.choice(WORDS).to_bytes(2, 'little')))
        patches.append(at(ALT, row + 1, rng.choice(EDGE)))
        patches.append(at(ALT, row + 8, *rng.choice(WORDS).to_bytes(2, 'little')))
    return case('24E9', (rng.randrange(65536),), patches, seed=seed)


def random_25E7(rng, seed):
    off = offsets(rec=pick_off(rng, 0x100, 0xFFFD), hist=pick_off(rng, 0x100, 0xFFE0), club=pick_off(rng, 0x200, 0xFF00))
    count = rng.choice([0, 1, 1, 2, 2, 2, 3, 255])
    humans = [rng.choice([0, 1, 2, 176, 177, 255, rng.randrange(1, 177)]) for _ in range(count)]
    patches = pointers(off) + [at(REC, off['rec'] + 3, count), ds_bytes(0xDCBA, *(humans + [0, 0])[:2])]
    for c in range(256):
        patches.append(at(CLUB, off['club'] + 0x3E * c - 8, rng.randrange(256), rng.randrange(256)))
    calls = [rng.choice([0, 1, 9, 30, 58, 0x100, rng.randrange(65536)]) for _ in range(12)]
    script = {'06E8:2593': calls}
    if rng.random() < 0.5:          # a tally moves a pointer, a manager's club or the entry's club
        effect = rng.choice([[[SPACES['ds'] + 0xD7C2, [0, 9]]], [[SPACES['ds'] + 0xDCBC, [0, 9]]], [[SPACES['ds'] + 0xDCBA, [rng.randrange(1, 177), rng.randrange(1, 177)]]],
                             [[lin(HIST, off['hist'] + 0x20 + 9 + 2), [rng.randrange(1, 177)]]], [[SPACES['ds'] + 0xD7D2, [0, 9]]], [[lin(REC, off['rec'] + 3), [rng.choice([0, 1, 3])]]]])
        k = rng.randrange(len(calls))
        calls[k] = [calls[k], effect]
    return case('25E7', (rng.randrange(65536),), patches, script, seed=seed)


def random_26C3(rng, seed):
    off = offsets(rec=pick_off(rng, 0x100, 0xFFFD), hist=pick_off(rng, 0x100, 0xF900), club=pick_off(rng, 0x200, 0xFF00))
    count = rng.choice([0, 1, 2, 2, 3])
    manager = rng.choice([0, 1, 2, 255])
    humans = [rng.choice([0, 1, 130, 176, 255, rng.randrange(1, 177)]) for _ in range(count)]
    patches = pointers(off) + [club_list(rng, rng.random() < 0.7), word(0xDCDA, rng.choice([1995, 0, 0xFFFF, 0xFF00, rng.randrange(65536)])), at(REC, off['rec'] + 1, rng.choice([0, 1, 2, 3, 255])),
                               at(REC, off['rec'] + 3, count, manager), ds_bytes(0xDCB9 + manager, rng.randrange(1, 177)), ds_bytes(0xDCBA, *(humans + [0, 0])[:2])]
    script = {}
    if rng.random() < 0.6:          # a step moves a pointer the routine reads again, or what it reads after the year is written
        index = rng.choice([0, 100, 175, 176, 177])
        effect = rng.choice([[[SPACES['ds'] + 0xD7D2, [0, 9]]], [[SPACES['ds'] + 0xD7C2, [0, 9]]], [[SPACES['ds'] + 0xDCBC, [0, 9]]], [[lin(REC, off['rec'] + 1), [9]]],
                             [[lin(REC, off['rec'] + 4), [rng.choice([1, 2, 3])]]], [[lin(REC, off['rec'] + 3), [rng.choice([0, 1, 2])]]], [[SPACES['ds'] + 0xDCBA, [3, 4, 5]]], [[SPACES['ds'] + 0xD7D5 + 50, [rng.randrange(1, 177)]]]])
        if rng.random() < 0.6:
            script['06E8:1D4F'] = [0] * index + [[0, effect]]
        else:
            script[rng.choice(['06E8:24E9', '06E8:2207', '06E8:246E', '06E8:25E7'])] = [[0, effect]]
    return case('26C3', (), patches, script, seed=seed)


def random_2B01(rng, seed):
    script = {}
    for name in ('06E8:1C86', '06E8:2836', '06E8:2A76'):
        if rng.random() < 0.6:
            clubs = list(range(1, 177))
            rng.shuffle(clubs)
            script[name] = [[0, [[SPACES['ds'] + 0xD7D6, clubs], [SPACES['ds'] + 0xD4FC, clubs[::-1]]]]]
    return case('2B01', (), pointers(offsets()) + [club_list(rng, rng.random() < 0.5)], script, seed=seed)


def random_32E3(rng, seed):
    off = offsets(rec=pick_off(rng, 0x100, 0xFFC0), club=pick_off(rng, 0x200, 0xFF00))
    clubs = [rng.randrange(1, 177) for _ in range(176)] if rng.random() < 0.3 else rng.sample(range(1, 177), 176)
    humans = rng.sample(sorted(set(clubs)), 2)
    patches = pointers(off) + [ds_bytes(0xD7D6, *clubs), ds_bytes(0xDCBA, *humans)]
    share = rng.choice([0.02, 0.1, 0.9])
    answers = [rng.choice([1, 0xFF, 2, 0x201]) if rng.random() < share else rng.choice([0, 0, 0x100]) for _ in range(176)]
    script = {'1B55:0E7A': answers}
    if rng.random() < 0.6:          # a callee moves what the routine reads after it
        effect = rng.choice([[[SPACES['ds'] + 0xD7D2, [0, 9]]], [[SPACES['ds'] + 0xD7C2, [0, 9]]], [[SPACES['ds'] + 0xDCBA, [rng.choice(clubs)]]], [[SPACES['ds'] + 0xD7D5 + rng.randrange(1, 177), [rng.choice(humans)]]],
                             [[SPACES['ss'] + BP - 3, [rng.choice([0, 1])]]]])
        k = rng.randrange(176)
        if rng.random() < 0.5:
            answers[k] = [rng.choice([0, 1]), effect]
        else:
            script['06E8:3123'] = [0] * k + [[0, effect]]
    return case('32E3', (), patches, script, seed=seed)


GENERATORS = {'0C23': random_0C23, '0E75': random_0E75, '2207': random_2207, '246E': random_246E, '24E9': random_24E9, '25E7': random_25E7, '26C3': random_26C3, '2B01': random_2B01, '32E3': random_32E3}
FUZZ = {'0C23': 250, '0E75': 8, '2207': 150, '246E': 60, '24E9': 30, '25E7': 200, '26C3': 60, '2B01': 20, '32E3': 60}          # random calls per routine


def random_cases(name=None):
    cases = []
    for routine, count in FUZZ.items():
        if name in (None, routine):
            rng = random.Random(f'T532 {routine}')
            cases += [GENERATORS[routine](rng, i % 3) for i in range(count)]
    return cases


def boundary_cases():
    """Every value on either side of each limit the rules test."""
    cases = []
    rng = random.Random('T532 boundary')
    off = offsets()
    for counter in (0, 1, 2):
        cases.append(case('0E75', (), pointers(off) + [club_list(rng), at(REC, off['rec'] + 1, counter)]))
    for level in (0, 6, 0x7F, 0x80, 0xFF):          # every finalist at the level: the code is at DS:A23C + level, the level signed
        patches = pointers(off) + [at(REC, off['rec'] + 9, *range(1, 11))] + [at(CLUB, off['club'] + 0x3E * c - 7, level) for c in range(1, 11)]
        cases.append(case('2207', (0,), patches, {'1B55:1735': [1, 0] * 4, '1B55:1ADA': [1, 0]}, seed=1))
    for answer in (0, 1, 0x7F, 0x80, 0xFF, 0x100):
        cases.append(case('2207', (0,), pointers(off) + [at(REC, off['rec'] + 9, *range(1, 11))], {'1B55:1735': [answer] * 8, '1B55:1ADA': [answer] * 2}, seed=2))
    for club in (0, 1, 176, 255):
        cases.append(case('246E', (0,), pointers(off) + [ds_bytes(0xD7D6, *([club] * 176))]))
    for have, new in ((5, 4), (5, 5), (5, 6), (0x7F, 0x80), (0x80, 0x7F), (0, 0xFF)):
        patches = pointers(off) + [club_list(rng)]
        for c in range(1, 177):
            patches += [at(ALT, off['rec46'] + 0x2E * (c - 1) + 9, have, have, 0), at(ALT, off['league'] + 12 * (c - 1) + 1, new), at(ALT, off['league'] + 12 * (c - 1) + 8, new, 0)]
        cases.append(case('24E9', (0,), patches, seed=1))
    for count in (0, 1, 2, 3):
        for human in (0, 9):
            patches = pointers(off) + [at(REC, off['rec'] + 3, count), ds_bytes(0xDCBA, human, human)]
            cases.append(case('25E7', (0x1234,), patches, {'06E8:2593': list(range(20))}))
            cases.append(case('26C3', (), pointers(off) + [club_list(rng), at(REC, off['rec'] + 3, count, 1), ds_bytes(0xDCBA, human, human)]))
    for slot, club in ((1, 1), (32, 176)):
        cases.append(case('0C23', (slot, club, PARENT), pointers(off) + [at(ALT, off['country'], *range(1, 177))]))
    for flag in (0, 1, 0x100):
        for club in (5, 6, 7):
            cases.append(case('32E3', (), pointers(off) + [ds_bytes(0xD7D6, *([club] * 176)), ds_bytes(0xDCBA, 5, 6)], {'1B55:0E7A': [flag] * 176}))
    return cases


# ---------------------------------------------------------------- the named calls: (name, routine, args, spec), each a rule seen on its own

def named(label, *a, **k):
    name, args, spec = case(*a, **k)
    return label, name, args, spec


def _named():
    off = offsets()
    finalists = [at(REC, off['rec'] + 9, 61, 62, 71, 72, 81, 82, 31, 32, 41, 42)]          # state +9 ... +0x12
    levels = [at(CLUB, off['club'] + 0x3E * c - 7, c % 7) for c in range(1, 177)]
    ordered = [ds_bytes(0xD7D6, *range(1, 177))]
    countries = [at(ALT, off['country'], *[1 + (c - 1) % 20 for c in range(1, 177)])]
    blank = [at(ALT, off['rec46'], *([0] * (0x2E * 176)))]
    return [
        named('0C23: a club enters a cup', '0C23', (3, 7, PARENT), pointers(off) + [at(ALT, off['country'] + 6, 4), (SPACES['ss'] + PARENT - 6, b'\x02\x00'), (SPACES['ss'] + PARENT - 0x139 + 4, b'\x01')]),
        named('0E75: the first season keeps the qualification', '0E75', (), pointers(off) + ordered + countries + [at(REC, off['rec'] + 1, 1)]),
        named('0E75: a later season runs 74AF, then seeds the three cups', '0E75', (), pointers(off) + ordered + countries + [at(REC, off['rec'] + 1, 2)]),
        named('0E75: a club already entered is not a seed', '0E75', (), pointers(off) + ordered + countries + [at(REC, off['rec'] + 1, 2)], {'06E8:0DCC': [[0, [[SPACES['ss'] + BP - 0xB9 + 6, [1]], [SPACES['ss'] + BP - 0xB9 + 18, [1]]]]]}),
        named('2207: the winner of each pair lands second', '2207', (0,), pointers(off) + finalists + levels, {'1B55:1735': [0, 1, 0, 1, 1, 0, 0, 1], '1B55:1ADA': [1, 0]}),
        named('246E: the first three clubs of the five divisions', '246E', (0,), pointers(off) + ordered + blank),
        named('24E9: the best points and goals of each club', '24E9', (0,), pointers(off) + ordered + blank + [at(ALT, off['league'], *([0] * (12 * 176))), at(ALT, off['league'] + 1, 80), at(ALT, off['league'] + 8, 0x2C, 1),
              at(ALT, off['rec46'] + 0x2E + 9, 90, 0, 2)]),
        named('25E7: one human manager, club 130', '25E7', (0x4321,), pointers(off) + [at(REC, off['rec'] + 3, 1), ds_bytes(0xDCBA, 130), at(CLUB, off['club'] + 0x3E * 130 - 8, 2, 1)], {'06E8:2593': [6, 2, 0, 4, 0]}),
        named('25E7: no manager', '25E7', (0x4321,), pointers(off) + [at(REC, off['rec'] + 3, 0)]),
        named('26C3: the record moves on, the year is written, the four steps run', '26C3', (), pointers(off) + ordered + [at(REC, off['rec'] + 1, 2), at(REC, off['rec'] + 3, 0, 1), word(0xDCDA, 1995)]),
        named('26C3: the second squad is that of the active manager', '26C3', (), pointers(off) + ordered + [at(REC, off['rec'] + 3, 2, 2), ds_bytes(0xDCBA, 130, 9)]),
        named('2B01: the reorder in four steps', '2B01', (), pointers(off) + ordered),
        named('32E3: a human club ages its second squad too', '32E3', (), pointers(off) + ordered + [ds_bytes(0xDCBA, 130, 9)], {'1B55:0E7A': [1 if c in (9, 130) else 0 for c in range(1, 177)]}),
        named('32E3: computer clubs only', '32E3', (), pointers(off) + ordered + [ds_bytes(0xDCBA, 130, 0)]),
    ]


NAMED = _named()


def all_cases():
    return [n[1:4] for n in NAMED] + boundary_cases() + random_cases()


# ---------------------------------------------------------------- the record

def digest(name, args, spec):
    got = machine(name, args, spec)
    memory = build_memory(args, spec)
    changed = []
    for space in ORACLE.COMPARED:
        before = memory[SPACES[space]:SPACES[space] + 0x10000]
        changed += [[space, i, v] for i, (b, v) in enumerate(zip(before, got['final'][space])) if b != v]
    body = json.dumps({'calls': got['calls'], 'changed': changed, 'window': got['window'].hex()}, sort_keys=True)
    return {'routine': name, 'args': list(args), 'calls': len(got['calls']), 'changed': len(changed), 'balanced': got['balanced'], 'sha256': hashlib.sha256(body.encode()).hexdigest()}


def coverage(cases=None):
    """The instructions of each routine that the named, boundary and random cases execute: {routine: (executed, listed, the addresses never executed)}."""
    machine_ = ORACLE.Machine()
    for name, args, spec in cases if cases is not None else all_cases():
        machine_.run(name, args, build_memory(args, spec), spec['script'], spec['ax'])
    out = {}
    for name in NAMES:
        seg = '06E8'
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
        RECORD.write_text(json.dumps({'task': 'T532', 'cases': record_cases()}, indent=1) + '\n')
        print('written', RECORD)
        return 0
    problems = listing_problems()
    cases = all_cases()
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
