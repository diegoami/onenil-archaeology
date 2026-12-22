#!/usr/bin/env python3
"""T624: the bid screen `01EF:0B1F` and the library's signed division `26C9:0A67`, both run whole as machine code (F619): the listing they are run from, the rules the finding states
(`model.py`) and the routines' machine code, the instructions executed, the divisors of the division's callers, and the record.

    python3 runs/T624/check.py --check       the listing (digests, every instruction of the two routines, the cited lines, the stubs' returns), the named calls, the seeded random calls,
                                             the instructions executed (all of both), the callers' divisors and the record
    python3 runs/T624/check.py --record      write branches-r0001.json (append-only: refuses to overwrite)

Nothing of the executable is read: the bytes come from the committed listings (static/1-0-exe/code, data/), as rule 14 allows (the loader is T256's). The asking price and the default
bid the screen starts from are the rule of F393 (`runs/T398/model.py`, checked there)."""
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
CODE = ROOT / 'static/1-0-exe/code'
RECORD = HERE / 'branches-r0001.json'          # the newest record (a changed record is a new -r000N file: rule 13)


def _load(name, path):
    spec = importlib.util.spec_from_file_location(f't624_{name}', path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle', HERE / 'oracle.py')
MODEL = _load('model', HERE / 'model.py')
PRICE = _load('price', ROOT / 'runs/T398/model.py')          # F393's asking price and default bid
PRICE_ORACLE = _load('price_oracle', ROOT / 'runs/T398/oracle.py')
PINS_MODULE = _load('pins', HERE / 'pins.py')
PINS, CITED, CALLEES = PINS_MODULE.PINS, PINS_MODULE.CITED, PINS_MODULE.CALLEES
DS_SEG = ORACLE.DS_SEG
ROWS8, ROWS15, CLUBS, REC = ORACLE.TABLE_SEGS
W = 0x9828


# ---------------------------------------------------------------- the listing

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


def plain(line):
    return re.sub(r'^[0-9A-F]{4}  (?:[0-9A-F]{2} )+\s*', '', line).strip()


def listing_problems(pins=None, cited=None, callees=None, read=read_listing):
    """A routine whose lines changed, a cited instruction whose text changed, a stubbed callee whose return is not what the stub pops."""
    problems = []
    for (seg, address), (name, sha, count) in (PINS if pins is None else pins).items():
        body = routine_lines(read(name), address)
        if body is None:
            problems.append(f'{seg}:{address} is not in {name}')
        elif len(body) != count or hashlib.sha256('\n'.join(body).encode()).hexdigest() != sha:
            problems.append(f'{seg}:{address} in {name} changed')
    for name, address, text in (CITED if cited is None else cited):
        found = [plain(line) for line in read(name).splitlines() if line.startswith(address + '  ')]
        if found != [text]:
            problems.append(f'{name} {address}: {found} is not {text!r}')
    for name, seg, address, at, text in (CALLEES if callees is None else callees):
        body = routine_lines(read(name), address)
        found = [plain(line) for line in (body or []) if line.startswith(at + '  ')]
        if found != [text]:
            problems.append(f'{seg}:{address} in {name}: the return {at} is {found}, not {text!r}')
        stub = ORACLE.STUBS.get(address)
        m = re.match(r'(retf?)(?: (0x[0-9a-f]+|\d+))?$', text)
        if stub is None or m is None or 2 * stub[3] != int(m.group(2) or '0', 0) or stub[2] != (m.group(1) == 'retf'):
            problems.append(f'{seg}:{address}: the stub {stub} does not pop what {text!r} pops')
    return problems


# ---------------------------------------------------------------- the bid screen's cases

IMAGE_DS = []


def initial_ds():
    if not IMAGE_DS:
        IMAGE_DS.append(ORACLE.T256.data_bytes(0, ORACLE.DS_SIZE))
    return bytearray(IMAGE_DS[0])


def bid_case(seed=1, keys=(), chairman=(), answers=(), w=None, cpu=None):
    """A call of the screen: a random state made from `seed` (every word `W` set to `w` when given, so the default bid is `w` * 1000), and the scripts."""
    return {'seed': seed, 'keys': list(keys), 'chairman': list(chairman), 'answers': [list(a) for a in answers], 'w': w, 'cpu': cpu}


def state(case):
    """(ds, tables, stack, player, draws): the bytes of the case."""
    rng = random.Random(case['seed'])
    ds = initial_ds()
    for at in range(0x1274, 0x1284):
        ds[at] = rng.choice([0, 1, 2, 5, 0xFF, 0xFB, rng.randrange(256)])
    for at in (0x1284, 0x1285):
        ds[at] = rng.choice([28, 31, rng.randrange(16, 40)])
    for k in range(257):
        value = case['w'] if case['w'] is not None else rng.choice([rng.randrange(1, 2000), rng.randrange(65536)])
        ds[W + 2 * k:W + 2 * k + 2] = value.to_bytes(2, 'little')
    for at in range(0xDD58, 0xDD60):
        ds[at] = rng.randrange(256)
    for at in (0x9A2A, 0xDD64, 0xDD65, 0xDE88, 0xDE89):
        ds[at] = rng.randrange(256)
    for off, seg in ((0xD7BA, ROWS8), (0xD7BE, ROWS15), (0xD7C2, CLUBS), (0xD7D2, REC)):
        ds[off:off + 4] = (0).to_bytes(2, 'little') + seg.to_bytes(2, 'little')
    cpu = rng.choice([0, 1, 2, 3])
    ds[0xA52A] = cpu if case['cpu'] is None else case['cpu']
    player, m = rng.randrange(500), rng.choice([1, 2])
    ds[0xDCB9 + m] = rng.randrange(1, 9)
    tables = {seg: bytearray(rng.randbytes(ORACLE.TABLE_SIZE)) for seg in ORACLE.TABLE_SEGS}
    tables[REC][4] = m
    for club in range(1, 9):
        row = 62 * club - 0x3E
        tables[CLUBS][row:row + 2] = rng.randrange(900).to_bytes(2, 'little')
        if rng.random() < 0.3:
            tables[CLUBS][row + 0x36] = 0
    row = 8 * player
    tables[ROWS8][row] = rng.randrange(1, 9)
    tables[ROWS8][row + 1] = rng.randrange(16, 40)
    tables[ROWS8][row + 2] = rng.randrange(14, 40)
    tables[ROWS8][row + 4] = rng.choice([rng.randrange(256), rng.randrange(90, 200)])
    tables[ROWS8][row + 7] = rng.choice([0, 1, 4])
    tables[ROWS15][15 * player + 0xD] = rng.choice([0, 1])
    draws = [rng.randrange(1, 7), rng.randrange(1, 7)]
    stack = bytes(rng.randbytes(0x10000))
    return bytes(ds), {seg: bytes(t) for seg, t in tables.items()}, stack, player, draws


def price_of(ds, tables, player, draws):
    """F393's price, default bid and the calls made before the screen first draws."""
    windows = {lo: ds[lo:lo + size] for lo, size in PRICE_ORACLE.REGIONS.items()}
    m = PRICE.Machine(windows, tables, {'076D': draws}, {})
    price, bid = m.r0B1F(player)
    first = next(i for i, c in enumerate(m.calls) if c[0] == '052F' and c[2] == 0x1862)
    return price, bid, [tuple(c) for c in m.calls[:first]]


MACHINE = []
CACHE = {}


def machine(case):
    key = json.dumps(case, sort_keys=True)
    if key not in CACHE:
        if not MACHINE:
            MACHINE.append(ORACLE.Machine())
        ds, tables, stack, player, draws = state(case)
        CACHE[key] = MACHINE[0].screen(ds, tables, stack, player, case['keys'], case['chairman'], case['answers'], draws)
    return CACHE[key]


def expected(case, model):
    """What the rule says the screen calls and writes."""
    ds, tables, _stack, player, draws = state(case)
    price, bid, before = price_of(ds, tables, player, draws)
    pointers = tuple(int.from_bytes(ds[a:a + 2], 'little') for a in (0xDD58, 0xDD5A, 0xDD5C, 0xDD5E))
    out = model.screen(player, tables[REC][4], price, bid, pointers, case['keys'], case['chairman'], case['answers'])
    new = bytearray(ds)
    new[0x9A2A] = out['view']
    new[0xDD64:0xDD66] = (0x70).to_bytes(2, 'little')
    new[0xDE88:0xDE8A] = out['last'].to_bytes(2, 'little')
    calls = before + [tuple(c) for c in out['calls']]
    return {'calls': calls, 'ds': bytes(new), 'tables': tables, 'price': price, 'bid': out['bid'], 'end': out['end']}


def compare_screen(case, model=MODEL):
    want = machine(case)
    if 'error' in want:
        return f'{case}: the routine fails with {want["error"]}'
    try:
        got = expected(case, model)
    except Exception as e:            # a model that fails is a problem found
        return f'{case}: the rule fails with {e!r}'
    calls = [tuple(c) for c in want['calls']]
    if calls != got['calls']:
        i = next((k for k, (a, b) in enumerate(zip(calls, got['calls'])) if a != b), min(len(calls), len(got['calls'])))
        return f'{case}: the calls differ from {i}: {calls[i:i + 2]} against {got["calls"][i:i + 2]}'
    if want['ds'] != got['ds']:
        at = [hex(i) for i in range(len(got['ds'])) if want['ds'][i] != got['ds'][i]][:6]
        return f'{case}: the data segment differs at {at}'
    if want['tables'] != got['tables']:
        return f'{case}: a table changed'
    if not want['balanced'] or want['bp'] != ORACLE.BP0 or want['dsreg'] != DS_SEG:
        return f'{case}: the stack, BP or DS is not restored'
    return None


ESC, CR, INS, UP, DOWN, LEFT, RIGHT, HOME, END, PGUP, PGDN = 1, 2, 0xD, 5, 6, 7, 8, 9, 0xA, 0xB, 0xC


def named_bids():
    """(claim, case) for the bid screen."""
    out = [(f'the key {k:#x} moves the default bid once', bid_case(seed=10 + k, keys=[k], w=400)) for k in (UP, DOWN, LEFT, RIGHT, HOME, END, PGUP, PGDN)]
    out += [
        ('keys next to the step keys and the toggle change nothing', bid_case(seed=30, keys=[0, 3, 4, 0xE, 0xF, 0x59, 0xC9, 0xFF], w=400)),
        ('only the low byte of the key counts', bid_case(seed=31, keys=[0x105, 0x20A, 0x3D0D, 0x501], w=400)),
        ('the bid stops at 0', bid_case(seed=32, keys=[END, END, UP, DOWN, DOWN], w=1)),
        ('the bid reaches exactly 0 and stays', bid_case(seed=33, keys=[DOWN, DOWN], w=1)),
        ('the bid stops at 99,999,999', bid_case(seed=34, keys=[HOME] * 345 + [PGUP, UP, DOWN, UP, UP, END, HOME, HOME], w=65535)),
        ('the script out, the screen ends on Escape', bid_case(seed=35, keys=[UP], w=400)),
        ('Insert toggles the player view and redraws the panel', bid_case(seed=36, keys=[INS, ESC])),
        ('Insert twice puts the view back', bid_case(seed=37, keys=[INS, INS, INS, INS])),
        ('the chairman refuses the bid: the screen stays', bid_case(seed=38, keys=[CR, UP, ESC], chairman=[1], w=400)),
        ('the club refuses the bid: the screen stays', bid_case(seed=39, keys=[CR, UP, CR], chairman=[0, 0], answers=[(0, 0), (0, 0)], w=400)),
        ('a bought player ends the screen', bid_case(seed=40, keys=[HOME, CR, UP], chairman=[0], answers=[(1, 1)], w=400)),
        ('the club accepts and the contract fails: the screen ends at its next turn', bid_case(seed=41, keys=[CR, UP, UP], chairman=[0], answers=[(0, 1)], w=400)),
    ]
    return out


KEYS = [ESC, CR, INS, UP, DOWN, LEFT, RIGHT, HOME, END, PGUP, PGDN, 0, 4, 0xE, 0x59, 0xCF]


def random_bids(count=250, seed=624):
    rng = random.Random(seed)
    out = []
    for i in range(count):
        keys = [rng.choice(KEYS) | (rng.choice([0, 0, 0x100, 0x200])) for _ in range(rng.randrange(1, 12))]
        confirms = sum(1 for k in keys if k & 0xFF == CR)
        out.append(bid_case(seed=1000 + i, keys=keys, chairman=[rng.choice([0, 0, 1]) for _ in range(confirms)],
                            answers=[(rng.choice([0, 0, 1, 0xFF]), rng.choice([0, 0, 1])) for _ in range(confirms)], w=rng.choice([None, None, 1, 5, 120, 65535])))
    return out


# ---------------------------------------------------------------- the club's answer (the flag the screen reads)

ANSWERS = [(400000, 399999), (400000, 400000), (400000, 400001), (400000, 0), (0, 0), (65536, 65535), (65535, 65536), (533333, 99999999), (99999999, 533333)]      # (price, bid)
ANSWERER = []
ANSWERED = {}


def answered(case):
    """`07CC` on (price, bid) with a computer seller and a contract screen that answers 0."""
    if case not in ANSWERED:
        if not ANSWERER:
            ANSWERER.append(ORACLE.Machine(ORACLE.ANSWER_STUBS))
        ds, tables, _stack, player, _draws = state(bid_case(seed=7))
        tables = {seg: bytearray(t) for seg, t in tables.items()}
        m = tables[REC][4]
        ds = bytearray(ds)
        ds[0x11F + m] = 3 - m
        ds[0xDCB9 + 3 - m] = tables[ROWS8][8 * player] % 8 + 1          # the seller is not the other human manager's club
        ANSWERED[case] = ANSWERER[0].answer(bytes(ds), tables, player, *case)
    return ANSWERED[case]


def compare_answer(case, model=MODEL):
    want = answered(case)
    if 'error' in want:
        return f'{case}: the routine fails with {want["error"]}'
    try:
        got = model.answer(*case)
    except Exception as e:
        return f'{case}: the rule fails with {e!r}'
    if got != (want['al'], want['flag']) or not want['balanced'] or want['calls'] != (['C0A3'] if want['flag'] else ['052F']):
        return f'{case}: the routine gives {want}, the rule {got}'
    return None


# ---------------------------------------------------------------- the division's cases

EDGES = [0, 1, 2, 3, 7, 0xFF, 0x7FFF, 0x8000, 0xFFFF, 0x10000, 0x10001, 0x12345, 99999999, 0x7FFF0000, 0x7FFFFFFF, 0x80000000, 0x80000001, 0x8000FFFF, 0xFFFE0000,
         0xFFFEFFFF, 0xFFFF0000, 0xFFFF0001, 0xFFFF8000, 0xFFFFFFF9, 0xFFFFFFFE, 0xFFFFFFFF]


def division_cases(count=1500, seed=625):
    rng = random.Random(seed)

    def word():
        return rng.choice([rng.choice(EDGES), rng.randrange(1 << 32), rng.randrange(256), -rng.randrange(1, 100000) & 0xFFFFFFFF])
    return [(a, b, cpu) for a in EDGES for b in EDGES for cpu in (1, 2)] + [(word(), word(), rng.choice([0, 1, 2, 3])) for _ in range(count)]


DIVIDED = {}


def divided(case):
    if case not in DIVIDED:
        if not MACHINE:
            MACHINE.append(ORACLE.Machine())
        DIVIDED[case] = MACHINE[0].divide(*case)
    return DIVIDED[case]


def error_text(case):
    """The runtime's last words: the address is the return address of the call for a divisor of 0, the `idiv` for the overflow, less the program's first segment (0 here) and 0x10."""
    return f'Runtime error 200 at 26B9:{ORACLE.TRAMPOLINE + 5 if not case[1] else 0x0A84:04X}.\r\n'


def compare_division(case, model=MODEL):
    want = divided(case)
    if 'error' in want:
        return f'{case}: the routine fails with {want["error"]}'
    try:
        got = model.divide(*case)
    except Exception as e:
        return f'{case}: the rule fails with {e!r}'
    if 'exit' in want:
        if got != ('error', want['exit']) or want['text'] != error_text(case):
            return f'{case}: the routine exits {want["exit"]} {want["text"]!r}, the rule {got}'
    elif got != ('ok', want['quotient'], want['remainder']) or not want['balanced'] or want['bp'] != ORACLE.BP0 or want['dsreg'] != DS_SEG:
        return f'{case}: the routine gives {want}, the rule {got}'
    return None


def comparison_problems(model=MODEL, cases=None):
    """The rules (`model`) against the machine code on the named and random calls; at most five problems."""
    bids, divisions, answers = ([c for _, c in named_bids()] + random_bids(), division_cases(), ANSWERS) if cases is None else cases
    problems = []
    for compare, group in ((compare_screen, bids), (compare_division, divisions), (compare_answer, answers)):
        for case in group:
            p = compare(case, model)
            if p:
                problems.append(p)
                if len(problems) >= 5:
                    return problems
    return problems


# ---------------------------------------------------------------- what the cases execute

def instructions(name):
    seg, lo, hi = ORACLE.SPANS[name]
    return sorted({int(address, 16) for part, address, _ in CITED if part.startswith(f'seg_{seg:04X}') and lo <= int(address, 16) <= hi})


def coverage():
    done = MACHINE[0].covered if MACHINE else {name: set() for name in ORACLE.SPANS}
    return {name: {'instructions': len(instructions(name)), 'missing': [f'{a:04X}' for a in instructions(name) if a not in done[name]]} for name in ORACLE.SPANS}


COUNTS = {'0B1F': 169, '0A67': 78}          # the reading census's counts (F571)


def coverage_problems(cov=None):
    cov = coverage() if cov is None else cov
    problems = []
    for name, c in cov.items():
        if c['missing']:
            problems.append(f'{name}: the cases do not execute {c["missing"]}')
        if c['instructions'] != COUNTS[name]:
            problems.append(f'{name}: {c["instructions"]} instructions, not {COUNTS[name]}')
    return problems


# ---------------------------------------------------------------- the division's callers

VARIABLE = {('seg_0AB9_04.asm', '28E8'), ('seg_0AB9_18.asm', 'BF6B'), ('seg_1998_01.asm', '011E'), ('seg_1B55_08.asm', '566D')}      # the sites whose divisor is not a constant


def divisor_sites(read=read_listing):
    """{(file, address): the constant divisor or None} of every `call far 26C9:0A67` of the listings."""
    sites = {}
    for path in sorted(CODE.glob('seg_*.asm')):
        lines = [line for line in read(path.name).splitlines() if re.match(r'^[0-9A-F]{4}  ', line)]
        for i, line in enumerate(lines):
            if plain(line) == 'call far 26C9:0A67':
                cx, bx = plain(lines[i - 2]), plain(lines[i - 1])
                m = re.match(r'mov cx, (0x[0-9a-f]+|\d+)$', cx)
                sites[(path.name, line[:4])] = int(m.group(1), 0) if m and bx == 'xor bx, bx' else None
    return sites


def caller_problems(sites=None, table=None):
    """Every divisor is a positive constant or one of the four sites whose divisor the finding argues about; the random table `DS:A338` (the first of them) holds -1 and 1."""
    sites = divisor_sites() if sites is None else sites
    table = ORACLE.T256.data_bytes(0xA338, 0xA33A) if table is None else table
    problems = []
    if len(sites) != 24:
        problems.append(f'{len(sites)} call sites, not 24')
    if {k for k, v in sites.items() if v is None} != VARIABLE:
        problems.append(f'the variable divisors are at {sorted(k for k, v in sites.items() if v is None)}')
    if any(v is not None and v <= 0 for v in sites.values()):
        problems.append('a constant divisor is not positive')
    if table != b'\xff\x01':
        problems.append(f'DS:A338 holds {table.hex()}')
    return problems


# ---------------------------------------------------------------- the record

def build_record():
    bids = []
    for claim, case in named_bids():
        out = machine(case)
        shown = [c[1] << 16 | c[2] for c in out['calls'] if c[0] == '101E']
        bids.append({'claim': claim, 'case': case, 'bids shown': shown if len(shown) <= 12 else shown[:2] + shown[-10:], 'turns': len(shown),
                     'other calls': [list(c) for c in out['calls'] if c[0] in ('3875', '07CC', '95B3')][:8], 'view': out['ds'][0x9A2A],
                     'calls digest': hashlib.sha256(json.dumps(out['calls']).encode()).hexdigest()[:16]})
    divisions = []
    for a, b in ((100, 7), (-100, 7), (100, -7), (-100, -7), (-100, -100000), (99999999, -65536), (-2 ** 31, -1), (5, 0), (-2 ** 31, 0)):
        for cpu in (0, 3):
            divisions.append({'dividend': a, 'divisor': b, 'cpu': cpu, **divided((a & 0xFFFFFFFF, b & 0xFFFFFFFF, cpu))})
    sites = [[name, address, value] for (name, address), value in sorted(divisor_sites().items())]
    answers = [{'price': price, 'bid': bid, **answered((price, bid))} for price, bid in ANSWERS]
    return {'task': 'T624', 'club answer': answers, 'what': '01EF:07CC: AL and the flag it sets, the contract screen answering 0; 01EF:0B1F run whole: the bid shown at each turn, the calls to the chairman, the club and the panel, DS:9A2A; 26C9:0A67: quotient and remainder, or the runtime error; its call sites and constant divisors',
            'bid screen': bids, 'division': divisions, 'call sites': sites}


def write_record(record):
    rows = ',\n'.join(f' {json.dumps(k)}: [\n' + ',\n'.join('  ' + json.dumps(c, separators=(',', ':')) for c in record[k]) + '\n ]' for k in ('bid screen', 'club answer', 'division', 'call sites'))
    return '{\n "task": %s,\n "what": %s,\n%s\n}\n' % (json.dumps(record['task']), json.dumps(record['what']), rows)


def record_problems(record=None):
    record = json.loads(RECORD.read_text()) if record is None else record
    want = json.loads(json.dumps(build_record()))
    problems = []
    for key in ('bid screen', 'club answer', 'division', 'call sites'):
        if len(record.get(key, [])) != len(want[key]):
            problems.append(f'the record and the runs differ in the number of {key}')
        problems += [f'the record holds {old}, the runs give {new}' for old, new in zip(record.get(key, []), want[key]) if old != new]
    return problems


def check():
    problems = listing_problems() + comparison_problems() + coverage_problems() + caller_problems() + record_problems()
    for p in problems[:20]:
        print('FAIL', p[:700])
    if problems:
        return 1
    bids, divisions = len(named_bids()) + len(random_bids()), len(division_cases())
    cov = coverage()
    print(f'T624 ok: {len(PINS)} routines pinned, {len(CITED)} cited instructions, {len(CALLEES)} stub returns, {len(named_bids())} named and {len(random_bids())} random bid screens '
          f'({bids}), {divisions} divisions, {len(divisor_sites())} call sites; instructions executed: ' + ', '.join(f'{n} {c["instructions"] - len(c["missing"])}/{c["instructions"]}' for n, c in cov.items()))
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
        RECORD.write_text(write_record(build_record()))
        print('wrote', RECORD.name)
        return 0
    return check()


if __name__ == '__main__':
    sys.exit(main())
