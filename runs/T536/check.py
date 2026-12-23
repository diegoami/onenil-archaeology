#!/usr/bin/env python3
"""T536: five finance and transfer routines read as machine code: `06E8:2DC6` (a player leaves a squad), `06E8:3378` (the teammate marked for sale), `06E8:3576` (a computer club's purchase arrives),
`01EF:01B2` (the week's list and the computer clubs' contracts) and `1B55:7B63` (too good for the club): the listing they are run from, the rules the finding states (`model.py`) and the routines' machine
code (the callees stubbed with scripted answers; the local helpers and the runtime run for real and are recorded).

    python3 runs/T536/check.py --check       the listing (digests of the routines, every instruction of them, the returns of the callees), the rule against the machine code on the named calls, on seeded random
                                             states and on the boundary calls (the calls and their arguments, every compared segment and frame window, AL of 7B63, the stack balance), the instructions the cases
                                             execute and the record
    python3 runs/T536/check.py --record      write finance-r0001.json (append-only: refuses to overwrite)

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
    spec = importlib.util.spec_from_file_location(f't536_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
PINS_MODULE = _load('pins')
PINS, CITED, CALLEES = PINS_MODULE.PINS, PINS_MODULE.CITED, PINS_MODULE.CALLEES
RECORD = HERE / 'finance-r0001.json'          # the newest record (a changed record is a new -r000N file: rule 13)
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
    """The listing's problems: a routine whose lines changed, an instruction whose text changed, a callee whose return is not what the stub pops."""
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


def read_word(memory, at):
    return memory[at] | memory[at + 1] << 8


def pointer(memory, at):
    return read_word(memory, SPACES['ds'] + at + 2), read_word(memory, SPACES['ds'] + at)


def linear(ptr, k):
    seg, off = ptr
    return seg * 16 + ((off + k) & 0xFFFF)


def watched(name, args, memory):
    """The linear addresses recorded at each callee: the tables the routine has changed so far."""
    ds = SPACES['ds']
    if name == '2DC6':
        club = pointer(memory, 0xD7C2)
        return list(range(ds + 0xD076, ds + 0xD084)) + [linear(club, 0x3E * args[1] - 0x3E + k) for k in range(0x34)]
    if name == '3576':
        pid, frame = args
        p8, p15 = pointer(memory, 0xD7BA), pointer(memory, 0xD7BE)
        return [SPACES['ss'] + frame - 8, SPACES['ss'] + frame - 7] + [linear(p8, 8 * pid + k) for k in range(8)] + [linear(p15, 0xF * pid + k) for k in range(4)]
    if name == '01B2':
        game = pointer(memory, 0xD7D2)
        return [ds + 0xD686, ds + 0xD687] + [ds + 0xD1DA + k for k in range(4)] + [linear(game, 4)]
    return []


class World:
    """The memory and the callees as the rule sees them."""

    def __init__(self, name, args, spec, memory, watch):
        self.mem = memory
        self.SS, self.DS = SS_SEG, DS
        kind, nargs = ORACLE.ENTRIES[name][2:4]
        self.bp = START - 2 * nargs - (6 if kind == 'far' else 4)
        self.script = {k: list(v) for k, v in spec['script'].items()}
        self.watch = watch
        self.calls = []

    def far(self, at):
        return self.ds_word(at + 2), self.ds_word(at)

    def byte(self, ptr, k):
        return self.mem[linear(ptr, k)]

    def set_byte(self, ptr, k, value):
        self.mem[linear(ptr, k)] = value & 0xFF

    def word(self, ptr, k):
        return self.byte(ptr, k) | self.byte(ptr, k + 1) << 8

    def set_word(self, ptr, k, value):
        self.set_byte(ptr, k, value)
        self.set_byte(ptr, k + 1, value >> 8)

    def ds(self, at):
        return self.byte((DS, 0), at)

    def set_ds(self, at, value):
        self.set_byte((DS, 0), at, value)

    def ds_word(self, at):
        return self.word((DS, 0), at)

    def set_ds_word(self, at, value):
        self.set_word((DS, 0), at, value)

    def local_byte(self, at):
        return self.byte((SS_SEG, 0), at)

    def set_local_byte(self, at, value):
        self.set_byte((SS_SEG, 0), at, value)

    def local(self, at):
        return self.word((SS_SEG, 0), at)

    def set_local_word(self, at, value):
        self.set_word((SS_SEG, 0), at, value)

    def call(self, name, *words):
        words = [w & 0xFFFF for w in words]
        self.calls.append([name, words, [self.mem[a] for a in self.watch]])
        if name == '24BC:0222':          # the runtime's fill
            seg, off, count, value = words
            for k in range(count):
                self.set_byte((seg, off), k, value)
        if name == '24BC:01C2':          # the runtime's move: the source as it was before the move
            from_seg, from_off, to_seg, to_off, count = words
            data = [self.byte((from_seg, from_off), k) for k in range(count)]
            for k, value in enumerate(data):
                self.set_byte((to_seg, to_off), k, value)
        if name == '24BC:0203':          # the runtime's swap of `count` bytes
            a_seg, a_off, b_seg, b_off, count = words
            for k in range(count):
                a, b = self.byte((a_seg, a_off), k), self.byte((b_seg, b_off), k)
                self.set_byte((a_seg, a_off), k, b)
                self.set_byte((b_seg, b_off), k, a)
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
    memory = build_memory(args, spec)
    return MACHINE.run(name, args, memory, spec['script'], spec['ax'], watched(name, args, memory))


def compare(name, args, spec, model=None):
    """A problem string, or None, for one case: the machine code against the rule."""
    got = machine(name, args, spec)
    if 'error' in got:
        return f'{name}{args}: the routine: {got["error"]}'
    if not got['balanced'] or got['ds_reg'] != DS or got['bp'] != ORACLE.INIT['bp']:
        return f'{name}{args}: the routine leaves the stack, DS or BP changed'
    memory = build_memory(args, spec)
    world = World(name, args, spec, memory, watched(name, args, memory))
    try:
        answer = (model or MODEL).RULES[name](world, list(args))
    except Exception as e:          # a wrong rule may raise: that is a difference
        return f'{name}{args}: the rule raises {type(e).__name__}: {e}'
    if name == '7B63' and answer != got['al']:
        return f'{name}{args}: the routine answers {got["al"]}, the rule {answer}'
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
    for case_ in cases:
        p = compare(*case_, model=model)
        if p:
            problems.append(p)
            if len(problems) >= 5:
                break
    return problems


# ---------------------------------------------------------------- the generators

P8, CLUB, P15, GAME = (SEGMENTS[k] for k in ('p8', 'club', 'p15', 'game'))
PARENT = ORACLE.PARENT
AT = {'p8': (0xD7BA, P8, 0x100), 'club': (0xD7C2, CLUB, 0x300), 'p15': (0xD7BE, P15, 0x200), 'game': (0xD7D2, GAME, 0x100)}


def far(at, segment, offset):
    return (SPACES['ds'] + at, (offset & 0xFFFF).to_bytes(2, 'little') + segment.to_bytes(2, 'little'))


def ds_bytes(at, *values):
    return (SPACES['ds'] + at, bytes(v & 0xFF for v in values))


def ds_word(at, value):
    return (SPACES['ds'] + at, (value & 0xFFFF).to_bytes(2, 'little'))


def lin(segment, offset):
    return segment * 16 + (offset & 0xFFFF)


def mem(segment, offset, *values):
    """A patch: bytes at `segment:offset` (the offset wraps)."""
    return (lin(segment, offset), bytes(v & 0xFF for v in values))


def offsets(**moved):
    return {k: moved.get(k, v[2]) for k, v in AT.items()}


def pointers(off):
    return [far(AT[k][0], AT[k][1], off[k]) for k in AT]


def case(name, args=(), patch=(), script=None, ax=0xBEEF, seed=0):
    return name, tuple(args), {'patch': [list(p) for p in patch], 'script': script or {}, 'ax': ax, 'seed': seed}


def club_record(off, club, words=(), size=0, level=0, rank=0):
    """The 62-byte record of a club: the 20 squad words, the size (+0x32), the rank (+0x33), the level (+0x37)."""
    data = bytearray(62)
    for k, w in enumerate(words[:20]):
        data[2 * k:2 * k + 2] = w.to_bytes(2, 'little')
    data[0x32], data[0x33], data[0x37] = size & 0xFF, rank & 0xFF, level & 0xFF
    return mem(CLUB, off['club'] + 0x3E * (club - 1), *data)


def player(off, pid, club=0, b4=0, b5=0, b6=0, b7=0):
    return mem(P8, off['p8'] + 8 * pid, club, 1, 2, 3, b4, b5, b6, b7)


def terms(off, pid, mark=0, contract=0, b8=0):
    data = [0] * 15
    data[0:4] = [1, 2, 3, 4]
    data[8], data[0xC], data[0xD] = b8 & 0xFF, contract & 0xFF, mark & 0xFF
    return mem(P15, off['p15'] + 15 * pid, *data)


def squad_2DC6(off, club, size, pids, level=0, positions=None, styles=None, extra=()):
    """Patches: the club's record (the ids in the first slots) and the players' records (byte 6: the style, byte 7: the position)."""
    patches = pointers(off) + [club_record(off, club, pids, size, level)]
    for k, p in enumerate(pids):
        if p:
            patches.append(player(off, p, club, b6=(styles or {}).get(p, 1), b7=(positions or {}).get(p, (k % 8))))
    return patches + list(extra)


def random_2DC6(rng, seed):
    off = offsets(club=rng.choice([0x300, 0x300, 0xF600, 0x0]), p8=rng.choice([0x100, 0x100, 0xF000]))
    club = rng.choice([1, 2, 5, 130, 176, rng.randrange(1, 177)])
    size = rng.choice([0, 1, 11, 12, 13, 14, 15, 16, 20, 21, 26, rng.randrange(0, 23)])
    n = rng.choice([size, size, 20, rng.randrange(0, 21)])
    pool = rng.sample(range(1, 60), 25)
    words = [pool[k] if k < n else rng.choice([0, 0, pool[k]]) for k in range(20)]
    words = [w if rng.random() < 0.85 else 0 for w in words]
    nonzero = [w for w in words if w]
    pid = rng.choice(nonzero) if nonzero and rng.random() < 0.9 else rng.choice([pool[20], 59, pool[21]])
    positions = {w: rng.choice([0, 0, 1, 2, rng.randrange(8), rng.randrange(14), 200]) for w in pool}
    styles = {w: rng.choice([0, 0, 1, 3, 9, 255]) for w in pool}
    level = rng.choice([0, 1, 2, 3, 6, 7, 0x7F, 0x80, 0xFF, rng.randrange(256)])
    extra = [player(off, pid, club, b6=rng.choice([0, 0, 1, 7]), b7=rng.randrange(8))]
    for at in (level, level - 0x100):
        if rng.random() < 0.3:
            extra.append(ds_bytes(0x370 + at, rng.randrange(4)))
    patches = squad_2DC6(off, club, size, words, level, positions, styles, extra)
    picks = [rng.choice([0, 0, 1, 11, 12, 13, 14, 15, 16, 20, 21, rng.randrange(21), 0x8000, 0x100])]
    if rng.random() < 0.3:          # the picker moves what the routine reads afterwards
        base = off['club'] + 0x3E * (club - 1)
        effect = rng.choice([[[lin(CLUB, base + 0x32), [rng.choice([0, 12, 13, 20, 26])]]], [[lin(CLUB, base + 2 * rng.randrange(20)), [rng.choice(pool), 0]]],
                             [[SPACES['ds'] + 0xD7BA, [rng.choice([0, 0x80]), 1]]], [[lin(P8, off['p8'] + 8 * pid + 6), [rng.randrange(256)]]]])
        picks = [[picks[0], effect]]
    return case('2DC6', (pid, club), patches, {'0AB9:9882': picks}, ax=rng.randrange(65536), seed=seed)


def squad_3378(off, pid, club, size, words, positions, extra=()):
    patches = pointers(off) + [club_record(off, club, words, size), player(off, pid, club, b7=positions.get(pid, 0))]
    for w in words:
        if w and w != pid:
            patches.append(player(off, w, club, b7=positions.get(w, 0)))
    return patches + list(extra)


def random_3378(rng, seed):
    off = offsets(club=rng.choice([0x300, 0xF600]), p8=rng.choice([0x100, 0xF000]), p15=rng.choice([0x200, 0xF400]))
    club = rng.choice([1, 130, 176, 0, rng.randrange(1, 177)])
    size = rng.choice([0, 1, 2, 3, 19, 20, rng.randrange(0, 22)])
    pool = rng.sample(range(1, 60), 21)
    pid = pool[0]
    words = [rng.choice([0, pid, pool[k + 1], pool[k + 1], pool[k + 1]]) for k in range(20)]
    pos = rng.choice([0, 1, 5])
    positions = {w: rng.choice([pos, pos, 0, 1, 5, 200]) for w in pool}
    positions[pid] = pos
    return case('3378', (pid,), squad_3378(off, pid, club, size, words, positions), ax=rng.randrange(65536), seed=seed)


def arrival(off, pid, seller, buyer, size, words, pos=1, frame=PARENT, extra=()):
    patches = pointers(off) + [club_record(off, buyer, words, size), player(off, pid, seller, b7=pos), terms(off, pid, 2, 5),
                               (SPACES['ss'] + frame - 6, buyer.to_bytes(2, 'little')), (SPACES['ss'] + frame - 8, b'\xee\xee')]
    for w in words:
        if w and w != pid:
            patches.append(player(off, w, buyer, b7=pos))
    return patches + list(extra)


def random_3576(rng, seed):
    off = offsets(club=rng.choice([0x300, 0xF600]), p8=rng.choice([0x100, 0xF000]), p15=rng.choice([0x200, 0xF400]))
    buyer = rng.choice([1, 2, 130, 176, rng.randrange(1, 177)])
    seller = rng.choice([0, 3, 200, 255])
    size = rng.choice([0, 1, 14, 19, 20, rng.randrange(0, 22), 255])
    pool = rng.sample(range(1, 60), 22)
    pid = pool[21]
    words = [rng.choice([0, pool[k]]) for k in range(20)]
    pos = rng.choice([0, 0, 1, 5])
    patches = arrival(off, pid, seller, buyer, size, words, pos)
    for w in words:
        if w:
            patches.append(player(off, w, buyer, b7=rng.choice([pos, pos, 0, 1])))
    script = {'24BC:0D3F': [rng.choice([0, 1, 1, 0x100, 0x101, 0xFF, 2])]}
    home = off['club'] + 0x3E * (buyer - 1)
    if rng.random() < 0.3:          # the news line or the new contract moves what the routine reads afterwards
        effect = rng.choice([[[SPACES['ss'] + PARENT - 6, [rng.randrange(1, 177), 0]]], [[lin(CLUB, home + 0x32), [rng.choice([0, 1, 20])]]], [[lin(P8, off['p8'] + 8 * pid + 7), [rng.randrange(3)]]],
                             [[SPACES['ds'] + 0xD7C2, [0x80, 3]]]])
        script['06E8:346F'] = [[0, effect]]
    if rng.random() < 0.3:
        effect = rng.choice([[[lin(P8, off['p8'] + 8 * pid + 7), [rng.randrange(3)]]], [[lin(P8, off['p8'] + 8 * pid), [rng.randrange(1, 177)]]], [[SPACES['ds'] + 0xD7BA, [0, 2]]]])
        script['1B55:6557'] = [[0, effect]]
    return case('3576', (pid, PARENT), patches, script, ax=rng.randrange(65536), seed=seed)


def random_7B63(rng, seed):
    off = offsets(club=rng.choice([0x300, 0xF600]), p8=rng.choice([0x100, 0xF000]))
    club = rng.choice([1, 2, 130, 176, 0, 177, rng.randrange(1, 177)])
    pid = rng.choice([0, 1, 100, 2000, rng.randrange(1, 4000)])
    rank = rng.choice([0, 1, 0xB1, 0xB0, 0xFF, 0x60, rng.randrange(256)])
    b4 = rng.choice([0, 0x5F, 0x60, 0x61, 0xFF, (0x60 + 0xB1 - rank) & 0xFF, (0x60 + 0xB1 - rank + 1) & 0xFF, (0x60 + 0xB1 - rank - 1) & 0xFF, rng.randrange(256)])
    patches = pointers(off) + [mem(CLUB, off['club'] + 0x3E * (club - 1) + 0x33, rank), mem(P8, off['p8'] + 8 * pid + 4, b4)]
    return case('7B63', (pid, club), patches, ax=rng.randrange(65536), seed=seed)


def week_state(off, humans=(0, 0), count=0, offered=(), clubs=None, squads=None, week=0, size=None):
    """A week's state: the club list, the club records (all others empty), the game record and the human managers."""
    patches = pointers(off) + [ds_bytes(0xD7D6, *(clubs or list(range(1, 177))))]
    patches.append(mem(CLUB, off['club'], *bytes(176 * 62)))
    patches.append(club_record(off, 0, (), 0))
    patches += [mem(GAME, off['game'], week, 0, 0, count, 0), ds_bytes(0xDCBA, *humans)]
    for m, word in enumerate(offered, 1):
        patches.append(ds_word(0xD142 + 2 * m, word))
    for club, words in (squads or {}).items():
        patches.append(club_record(off, club, words, len([w for w in words if w]) if size is None else size))
    return patches


def random_01B2(rng, seed):
    off = offsets(club=rng.choice([0x300, 0xF600, 0x0]), p8=rng.choice([0x100, 0xF000]), p15=rng.choice([0x200, 0xF400]), game=rng.choice([0x100, 0xFFF0]))
    count = rng.choice([0, 1, 2, 2, 3])
    humans = [rng.choice([0, 5, 130, 176, rng.randrange(1, 177)]) for _ in range(2)]
    third = rng.choice([0, 7, 100, 176])          # DS:DCBC, read as manager 3's club
    offered = [rng.choice([0, 0, 900, rng.randrange(1, 4000)]) for _ in range(3)]
    listed = list(range(1, 177))
    if rng.random() < 0.3:
        listed = [rng.choice([0, 1, 176, 2, 5, 130, rng.randrange(1, 177)]) for _ in range(176)]
    else:
        rng.shuffle(listed)
    pool = list(range(1, 80))
    squads = {}
    for club in rng.sample(sorted(set(listed)), min(len(set(listed)), rng.choice([1, 3, 8]))):
        squads[club] = [rng.choice([0, rng.choice(pool), rng.choice(pool)]) for _ in range(20)]
    for club in humans:
        if rng.random() < 0.7:
            squads[club] = [rng.choice(pool) for _ in range(20)]
    week = rng.randrange(256)
    size = rng.choice([None, None, 0, 17, 255])
    patches = week_state(off, humans, count, offered, listed, squads, week, size) + [ds_bytes(0xDCBC, third), ds_word(0xD686, rng.choice([0, 399, 77]))]
    for club in squads:
        patches.append(mem(CLUB, off['club'] + 0x3E * (club - 1) + 0x33, rng.choice([0, 0x60, 0x90, 0xB1, 0xFF, rng.randrange(256)])))
    for pid in pool:
        patches.append(player(off, pid, 1, b4=rng.choice([0x5F, 0x60, 0x70, 0xA0, 0xFF, 0, rng.randrange(256)]), b5=rng.randrange(256)))
        patches.append(terms(off, pid, rng.choice([2, 2, 0, 1, 3]), rng.choice([0, 1, 1, 1, 2, 3, 255]), rng.choice([0, 1, 2, 0x7F, 0x80, 0xFF])))
    draws = [rng.choice([0, 0, 1, 0x100, 0x101, 0xFF]) for _ in range(40)]
    if rng.random() < 0.3:          # the draw moves what the routine reads afterwards
        k = rng.randrange(5)
        club = rng.choice(sorted(squads))
        effect = [[lin(CLUB, off['club'] + 0x3E * (club - 1) + 2 * rng.randrange(20)), [rng.choice(pool), 0]], [SPACES['ds'] + 0xD7D5 + rng.randrange(1, 177), [rng.randrange(1, 177)]]]
        draws[k] = [draws[k], effect[:rng.choice([1, 2])]]
    script = {'24BC:0D1C': draws}
    if count and rng.random() < 0.3:          # the squad pass moves the game record's pointer or a manager's club
        effect = rng.choice([[[SPACES['ds'] + 0xD7D2, [0, 9]]], [[SPACES['ds'] + 0xDCBA, [rng.randrange(1, 177), rng.randrange(1, 177)]]], [[lin(GAME, off['game'] + 3), [rng.choice([0, 1, 3])]]]])
        script['01EF:0000'] = [[0, effect]]
    return case('01B2', (), patches, script, ax=rng.randrange(65536), seed=seed)


def boundary_cases():
    """The cases on the edges of every comparison."""
    off = offsets()
    out = []
    # 2DC6: the size either side of 14, the goalkeeper's quota either side of the count, the level read as signed, the slots either side of 11
    eleven = list(range(1, 21))
    for size in (13, 14):
        out.append(case('2DC6', (15, 3), squad_2DC6(off, 3, size, eleven, positions={15: 3}, styles={15: 1})))
    for keepers in (1, 2, 3):
        positions = {p: (0 if p <= keepers else 1) for p in eleven}
        for slot_pid in (1, 15):
            out.append(case('2DC6', (slot_pid, 3), squad_2DC6(off, 3, 20, eleven, 0, positions, {slot_pid: 0})))
    for level, table in ((0x7F, 3), (0x80, 3), (0xFF, 3), (0x80, 0)):
        at = level - 0x100 if level > 0x7F else level
        out.append(case('2DC6', (2, 3), squad_2DC6(off, 3, 20, eleven, level, {p: 1 for p in eleven}, {2: 0}, [ds_bytes(0x370 + at, table)])))
    for size in (11, 12, 13, 20):
        for slot_pid in (1, 11, 12, 13):
            for pick in (0, 11, 12, 13, size):
                out.append(case('2DC6', (slot_pid, 3), squad_2DC6(off, 3, size, eleven, positions={p: (p % 14) for p in eleven}, styles={slot_pid: 5}), {'0AB9:9882': [pick]}))
    out.append(case('2DC6', (99, 3), squad_2DC6(off, 3, 20, eleven, extra=[player(off, 99, 3, b6=1, b7=1)]), {'0AB9:9882': [0]}))
    for size in (26, 27, 14):          # the size word falls on the size byte itself
        out.append(case('2DC6', (20, 3), squad_2DC6(off, 3, size, eleven, styles={20: 2})))
    twentyone = squad_2DC6(off, 3, 20, eleven, extra=[player(off, 77, 3, b6=1)]) + [mem(CLUB, off['club'] + 2 * 62 + 40, 77, 0)]
    out.append(case('2DC6', (77, 3), twentyone, {'0AB9:9882': [13]}))
    for empty in ([1, 2, 3], list(range(12, 21))):
        words = [0 if k + 1 in empty else p for k, p in enumerate(eleven)]
        out.append(case('2DC6', (5, 3), squad_2DC6(off, 3, 20, words, styles={5: 2}), {'0AB9:9882': [0]}))
    extra = [player(off, 77, 3, b6=1, b7=0), mem(CLUB, off['club'] + 2 * 62 + 40, 77, 0)]          # a keeper beyond the twentieth slot is not counted
    out.append(case('2DC6', (15, 3), squad_2DC6(off, 3, 20, eleven, 0, {p: (0 if p == 1 else 1) for p in eleven}, {15: 0}, extra)))
    high = eleven[:14] + [0x100]          # the last id's low byte is 0: the picker names nobody, the last filled slot is taken (by the whole word)
    out.append(case('2DC6', (5, 3), squad_2DC6(off, 3, 15, high, styles={5: 2}), {'0AB9:9882': [0]}))
    # 3378: the size 0 and 1, the first and the last slot, self and empty slots, another position
    for size in (0, 1, 2, 3):
        for words in ([7, 8, 9], [8, 7, 9], [0, 8, 9], [9, 0, 7], [7, 0, 0]):
            out.append(case('3378', (7,), squad_3378(off, 7, 4, size, words, {7: 2, 8: 2, 9: 3})))
            out.append(case('3378', (7,), squad_3378(off, 7, 4, size, words, {7: 3, 8: 2, 9: 3})))
    # 3576: the keeper, the coin, the answer's low byte
    for pos, coin in ((0, 0), (1, 0), (1, 1), (1, 0x100), (1, 0x101), (1, 2), (0, 1)):
        out.append(case('3576', (50, PARENT), arrival(off, 50, 3, 9, 2, [51, 52], pos), {'24BC:0D3F': [coin]}))
    out.append(case('3576', (50, PARENT), arrival(off, 50, 3, 9, 255, [51, 52], 0)))
    # 7B63: exactly on the edge
    for rank in (0, 0x60, 0xB1, 0xFF):
        for delta in (-1, 0, 1):
            out.append(case('7B63', (20, 9), pointers(off) + [mem(CLUB, off['club'] + 0x3E * 8 + 0x33, rank), mem(P8, off['p8'] + 8 * 20 + 4, (0x60 + 0xB1 - rank + delta) & 0xFF)]))
    # 01B2: the mark, the signed byte 8, the parity, the contract at 0, 1 and 2, the draw, 7B63, the list's limit, the human managers
    pids = list(range(1, 21))
    for mark, b8, week, b5 in ((2, 0, 0, 0), (2, 1, 0, 0), (2, 0x7F, 0, 0), (2, 0x80, 0, 0), (2, 5, 1, 0), (2, 5, 0, 1), (2, 5, 1, 1), (2, 5, 2, 2), (2, 5, 3, 3), (1, 5, 0, 0), (3, 5, 0, 0)):
        out.append(case('01B2', (), week_state(off, clubs=[3] + [0] * 175, squads={3: [1]}, week=week) + [player(off, 1, 3, b5=b5), terms(off, 1, mark, 0, b8)]))
    for contract, draw, b4 in ((0, 0, 0), (1, 1, 0), (1, 0, 0xFF), (1, 0, 0), (2, 0, 0), (1, 0x100, 0), (1, 0x101, 0)):
        out.append(case('01B2', (), week_state(off, clubs=[3] + [0] * 175, squads={3: [1, 2]}) + [player(off, 1, 3, b4=b4), terms(off, 1, 0, contract), player(off, 2, 3), terms(off, 2, 0, 1)],
                        {'24BC:0D1C': [draw, draw]}))
    for humans, count, offered in (((0, 0), 2, (5, 6)), ((3, 0), 1, (5,)), ((3, 4), 2, (0, 6)), ((3, 4), 0, ()), ((3, 4), 3, (5, 0, 9)), ((5, 5), 1, (5,))):
        out.append(case('01B2', (), week_state(off, humans, count, offered, squads={3: [1], 4: [2], 5: [3], 7: [4]}) + [ds_bytes(0xDCBC, 7), terms(off, 1, 0, 1), terms(off, 2, 0, 1),
                                                                                                                terms(off, 3, 0, 1), terms(off, 4, 0, 1)]))
    full = [2] * 176
    marked = [terms(off, p, 2, 0, 1) for p in pids] + [player(off, p, 2, b5=0) for p in pids]
    out.append(case('01B2', (), week_state(off, clubs=full, squads={2: pids}) + marked))
    # the list and the last place of the club list, and a player in the twentieth slot
    out.append(case('01B2', (), week_state(off, clubs=list(range(1, 176)) + [9], squads={9: [0] * 19 + [1]}) + [player(off, 1, 9, b5=0), terms(off, 1, 2, 2, 1)]))
    return out


def random_cases():
    out = []
    for seed, name, count, make in ((11, '2DC6', 420, random_2DC6), (12, '3378', 160, random_3378), (13, '3576', 160, random_3576), (14, '7B63', 160, random_7B63), (15, '01B2', 90, random_01B2)):
        rng = random.Random(seed)
        out += [make(rng, i % 3) for i in range(count)]
    return out


def named_cases():
    off = offsets()
    eleven = list(range(1, 21))
    out = []

    def add(label, c):
        out.append((label,) + c)

    add('2DC6: a squad of 13 is refilled in the leaver\'s slot', case('2DC6', (5, 3), squad_2DC6(off, 3, 13, eleven[:13], styles={5: 6})))
    add('2DC6: a starter leaves a squad of 16 and the picker names slot 14', case('2DC6', (4, 3), squad_2DC6(off, 3, 16, eleven[:16], styles={4: 6}, positions={p: p % 8 for p in eleven}), {'0AB9:9882': [14]}))
    add('2DC6: a reserve leaves and the gap closes', case('2DC6', (13, 3), squad_2DC6(off, 3, 16, eleven[:16], styles={13: 1})))
    add('2DC6: a goalkeeper above the quota is not replaced', case('2DC6', (2, 3), squad_2DC6(off, 3, 16, eleven[:16], 2, {1: 0, 3: 0}, {2: 0}), {'0AB9:9882': [12]}))
    add('2DC6: a goalkeeper under the quota is replaced', case('2DC6', (2, 3), squad_2DC6(off, 3, 16, eleven[:16], 0, {p: 1 for p in eleven}, {2: 0})))
    add('3378: the last same-position teammate is marked', case('3378', (7,), squad_3378(off, 7, 4, 4, [8, 9, 7, 10], {7: 2, 8: 2, 9: 2, 10: 3})))
    add('3576: a goalkeeper joins and a teammate is marked without a coin', case('3576', (50, PARENT), arrival(off, 50, 3, 9, 2, [51, 52], 0)))
    add('3576: an outfield player joins and the coin says no', case('3576', (50, PARENT), arrival(off, 50, 3, 9, 2, [51, 52], 4), {'24BC:0D3F': [0]}))
    add('3576: an outfield player joins and the coin says yes', case('3576', (50, PARENT), arrival(off, 50, 3, 9, 2, [51, 52], 4), {'24BC:0D3F': [1]}))
    add('7B63: exactly at the club\'s level', case('7B63', (20, 9), pointers(off) + [mem(CLUB, off['club'] + 0x3E * 8 + 0x33, 0x60), mem(P8, off['p8'] + 8 * 20 + 4, 0xB1)]))
    add('7B63: one above', case('7B63', (20, 9), pointers(off) + [mem(CLUB, off['club'] + 0x3E * 8 + 0x33, 0x60), mem(P8, off['p8'] + 8 * 20 + 4, 0xB2)]))
    contracts = [player(off, p, 3, b4=(0xFF if p == 3 else 0), b5=1) for p in (1, 2, 3, 4)] + [terms(off, 1, 2, 3, 4), terms(off, 2, 0, 1), terms(off, 3, 0, 1), terms(off, 4, 0, 5)]
    add('01B2: a listed player, a renewal, a mark, a countdown', case('01B2', (), week_state(off, clubs=[3] + [0] * 175, squads={3: [1, 2, 3, 4]}, week=1) + contracts + [mem(CLUB, off['club'] + 0x3E * 2 + 0x33, 0x40)], {'24BC:0D1C': [0, 0]}))
    add('01B2: the draw marks without asking 7B63', case('01B2', (), week_state(off, clubs=[3] + [0] * 175, squads={3: [2]}) + [terms(off, 2, 0, 1), player(off, 2, 3)], {'24BC:0D1C': [1]}))
    add('01B2: a human manager\'s offered player, his squad and no computer contracts', case('01B2', (), week_state(off, (3, 0), 1, (44,), squads={3: [1]}) + [terms(off, 1, 0, 1), player(off, 1, 3)]))
    return out


NAMED = named_cases()


def all_cases():
    return [c[1:] for c in NAMED] + boundary_cases() + random_cases()


def coverage(cases):
    """(executed, listed, missed) per routine and helper."""
    for c in cases:
        machine(*c)
    out = {}
    for name, (seg, first, last) in ORACLE.RANGES.items():
        body = None
        for (s, a), (path, _, _) in PINS.items():
            if a == f'{first:04X}' and s == f'{seg:04X}':
                body = routine_lines(read_listing(path), a)
        listed = {int(line[:4], 16) for line in body if re.match(r'^[0-9A-F]{4}  (?:[0-9A-F]{2} )+', line)}
        done = MACHINE.covered[name] & listed
        out[name] = (len(done), len(listed), sorted(listed - done))
    return out


def record_cases():
    """What the record keeps of each named call: the number of callee calls and of changed bytes and a digest of both."""
    out = {}
    for label, name, args, spec in NAMED:
        got = machine(name, args, spec)
        before = build_memory(args, spec)
        changed = [(space, i, got['final'][space][i]) for space in ORACLE.COMPARED for i in range(0x10000) if got['final'][space][i] != before[SPACES[space] + i]]
        blob = json.dumps([got['calls'], changed, got['al'] if name == '7B63' else None, got['window'].hex()], separators=(',', ':'))
        out[label] = {'routine': name, 'calls': len(got['calls']), 'changed_bytes': len(changed), 'sha256': hashlib.sha256(blob.encode()).hexdigest()}
    return out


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
        RECORD.write_text(json.dumps({'task': 'T536', 'cases': record_cases()}, indent=1) + '\n')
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
