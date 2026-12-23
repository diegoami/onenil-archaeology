"""T492 (F487): `1B55:5516` (the player generator), `1B55:6F7F` (the line the human club's screen shows about its place), `1B55:7432` and `1B55:7478` (the setters of a club's quality byte) read as machine code: the listing, the
rule against the routines' machine code, the instructions executed, the record."""
import importlib.util
import json
import random
import resource
import signal
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t492_check", ROOT / "runs/T492/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)
lspec = importlib.util.spec_from_file_location("t492_listing", ROOT / "runtime" / "emul" / "listing.py")
listing = importlib.util.module_from_spec(lspec)
lspec.loader.exec_module(listing)
RECORD = json.loads(check.RECORD.read_text())


class MutantTimeout(BaseException):         # not an Exception: the checker's own `except Exception` must not swallow it
    pass


def _timeout(signum, frame):
    raise MutantTimeout('a mutant ran too long')


def small_cases():
    rng = random.Random(77)
    boundary = check.boundary_cases()
    return [check.random_case(rng, name) for name in check.NAMES for _ in range(25)] + [n[1:4] for n in check.NAMED] + boundary[::3] + [c for c in boundary if c[0] == '6F7F' and c[1] == (2, 0)]


SMALL = small_cases()


def mutated_model(old, new):
    """The model module with one piece of its source replaced (the source must hold the piece once)."""
    src = (check.HERE / 'model.py').read_text()
    assert src.count(old) == 1, old
    mod = type(sys)('mutant')
    mod.__file__ = str(check.HERE / 'model.py')
    exec(compile(src.replace(old, new), 'mutant', 'exec'), mod.__dict__)
    return mod


# ---------------------------------------------------------------- the listing and the tables

def test_the_listing_holds_every_pinned_routine_and_cited_instruction():
    assert check.listing_problems() == []


@pytest.mark.parametrize('key', sorted(check.PINS))
def test_a_changed_routine_is_found(key):
    name = check.PINS[key][0]
    lines = check.read_listing(name).splitlines()
    head = next(i for i, l in enumerate(lines) if l.startswith(f'; ---- routine {key[0]}:{key[1]}'))
    body = next(i for i in range(head + 1, len(lines)) if lines[i][:4].isalnum() and lines[i][4:6] == '  ')
    lines[body] = lines[body][:6] + ('00' if lines[body][6:8] != '00' else '01') + lines[body][8:]
    problems = check.listing_problems(read=lambda n: '\n'.join(lines) if n == name else check.read_listing(n))
    assert f'{key[0]}:{key[1]} in {name} changed' in problems


def test_a_missing_routine_is_found():
    assert check.listing_problems(pins={('1B55', '9999'): ('seg_1B55_11.asm', '0', 1)}, cited=[]) == ['1B55:9999 is not in seg_1B55_11.asm']


@pytest.mark.parametrize('site', check.CITED[::19] + check.CITED[-1:], ids=lambda s: f'{s[1]}')
def test_a_changed_instruction_is_found(site):
    name, address, text = site
    assert check.listing_problems(pins={}, cited=[(name, address, text + ' ')]) != []


def test_the_four_routines_are_pinned_whole():
    counts = {name: sum(1 for _, a, _ in check.CITED if check.ORACLE.ENTRIES[name][1] <= int(a, 16) <= check.ORACLE.ENTRIES[name][5]) for name in check.NAMES}
    assert counts == {'5516': 104, '6F7F': 104, '7432': 23, '7478': 19} and len(check.CITED) == 250
    assert {k: v[2] for k, v in check.PINS.items()} == {('1B55', '5516'): 114, ('1B55', '6F7F'): 110, ('1B55', '7432'): 26, ('1B55', '7478'): 21}      # (the lines of the routine's listing: the instructions and its data lines)


def test_a_stub_that_pops_what_the_return_does_not_is_found():
    callees = [c for c in check.CALLEES if c[2] == '076D']
    assert callees[0][4] == 'retf 2' and check.listing_problems(pins={}, cited=[], callees=callees) == []
    assert check.listing_problems(pins={}, cited=[], callees=[(*callees[0][:4], 'retf 4')]) != []
    assert check.listing_problems(pins={}, cited=[], callees=[(*callees[0][:4], 'ret 2')]) != []
    near = [c for c in check.CALLEES if c[2] == '6EDF']
    assert near[0][4] == 'ret 6' and check.listing_problems(pins={}, cited=[], callees=near) == []
    assert check.listing_problems(pins={}, cited=[], callees=[(*near[0][:4], 'retf 6')]) != []
    none = [c for c in check.CALLEES if c[2] == '0D3F']          # no word: a bare `retf`
    assert none[0][4] == 'retf' and check.listing_problems(pins={}, cited=[], callees=none) == []
    assert check.listing_problems(pins={}, cited=[], callees=[(*none[0][:4], 'retf 2')]) != []


def test_every_stub_of_the_oracle_has_its_return_pinned_and_the_model_pops_the_same():
    stubs = {(int(c[1], 16), int(c[2], 16)) for c in check.CALLEES}
    assert stubs == set(check.ORACLE.STUBS) and len(stubs) == 6
    assert {name: v[2] for name, v in ((v[0], v) for v in check.ORACLE.STUBS.values())} == check.MODEL.POPS
    assert [sorted(e[4]) for e in check.ORACLE.ENTRIES.values()] == [['232A:076D', '24BC:0D3F'], ['1B55:12B1', '1B55:6EDF', '26C9:0B53', '26C9:0BD2'], [], []]


def test_the_routines_and_the_stubs_are_routines_of_the_listings_with_the_returns_the_oracle_gives():
    routines = listing.routines()
    for name, entry in check.ORACLE.ENTRIES.items():
        info = routines[(entry[0], entry[1])]
        assert info['returns'] == {'far' if entry[2] else 'near'} and info['frame'] is True, name
    for (seg, off), stub in check.ORACLE.STUBS.items():
        assert routines[(seg, off)]['returns'] == {'far' if stub[3] else 'near'}, stub[0]


def test_no_stub_overwrites_an_instruction_of_the_routines_it_runs():
    """A stub writes `ret n` at its entry (three bytes at most): that must not be a byte of the four routines."""
    image = check.ORACLE.image()
    cited = {check.ORACLE.ENTRIES[n][0] * 16 + int(a, 16) + k for _, a, _ in check.CITED for n in check.NAMES for k in range(8)
             if check.ORACLE.ENTRIES[n][1] <= int(a, 16) <= check.ORACLE.ENTRIES[n][5] and check.ORACLE.ENTRIES[n][0] * 16 + int(a, 16) in image}
    for (seg, off), v in check.ORACLE.STUBS.items():
        assert not any(seg * 16 + off + i in cited for i in range(3)), v[0]


# ---------------------------------------------------------------- the rule against the machine code

def test_the_rule_equals_the_machine_code():
    assert check.comparison_problems() == []


def test_the_named_calls_hold():
    assert check.named_problems() == []


def test_the_named_claims_set_the_state_they_name():
    """Each named call writes whole data-segment addresses (the lesson of T280) and the stack bytes it names."""
    for claim, routine, args, spec in check.NAMED:
        for key in spec['ds']:
            assert 0 <= key < 0x10000, claim
        for key in spec['ss']:
            assert 0 <= key < 0x10000, claim
    state = check.build_state('7478', (1, 2, 3), check.call('7478', (1, 2, 3), ds={0xDE88: 9}, ss={0x8006: 7})[2])
    assert state['ds'][0xDE88] == 9 and state['ss'][0x8006] == 7 and state['dx'] == 0xDEAD
    assert state['ss'][0xFFEA:0xFFF0] == (3).to_bytes(2, 'little') + (2).to_bytes(2, 'little') + (1).to_bytes(2, 'little')          # the last word pushed is the lowest
    state = check.build_state('5516', (5,), check.call('5516', (5,), offsets={'seed': 0x1234}, seed={0x1235: 7})[2])
    assert state['ds'][0xDE84:0xDE88] == (0x1234).to_bytes(2, 'little') + (0xA000).to_bytes(2, 'little') and state['regions']['seed'][0x1235] == 7
    state = check.build_state('6F7F', (1, 2), check.call('6F7F', (1, 2), offsets={'hist': 0x10, 'club62': 0x20})[2])
    assert state['ds'][0xDCBC:0xDCC0] == (0x10).to_bytes(2, 'little') + (0x7000).to_bytes(2, 'little') and state['ds'][0xD7C2:0xD7C6] == (0x20).to_bytes(2, 'little') + (0x6000).to_bytes(2, 'little')
    assert state['ss'][0xFFEC:0xFFF0] == b''.join(w.to_bytes(2, 'little') for w in (2, 1))
    state = check.build_state('7432', (1, 2), check.call('7432', (1, 2), blank=True, ds={0xD7E7: 4})[2])
    assert state['ds'][0xD7E7] == 4 and state['ds'][0x1000] == 0 and state['ds'][0xD7C2:0xD7C4] == (0x80).to_bytes(2, 'little')          # a blank data segment: zero but the pointers and the cells set


def test_the_cases_are_the_same_every_time():
    a = check.boundary_cases()
    b = check.boundary_cases()
    assert repr(a) == repr(b) and len(a) > 1000
    assert repr(check.random_cases()) == repr(check.random_cases())


def case(prefix):
    return check.machine(*next(n for n in check.NAMED if n[0].startswith(prefix))[1:4])


def test_every_routine_returns_balanced():
    """The routines pop what their `ret n` pops: `5516` 2 bytes, `6F7F` a far return and 4, `7432` 4, `7478` 6."""
    for name in check.NAMES:
        got = check.machine(*next(n for n in check.NAMED if n[1] == name and 'for ever' not in n[0] and 'nor when' not in n[0])[1:4])
        assert got['balanced'] is True, name
    assert [check.ORACLE.ENTRIES[n][3] for n in check.NAMES] == [1, 2, 2, 3]
    assert ('seg_1B55_08.asm', '562F', 'ret 2') in check.CITED and ('seg_1B55_11.asm', '708D', 'retf 4') in check.CITED
    assert ('seg_1B55_11.asm', '7475', 'ret 4') in check.CITED and ('seg_1B55_11.asm', '74AC', 'ret 6') in check.CITED


def test_the_named_answers_of_each_routine():
    got = case('5516: the age 0x13')
    assert got['calls'] == [] and got['value'] == [0x14, 0xDEAD] and [v for _, v in got['diff']['seed']] == [7, 0] and len(got['diff']['rows15']) == 4
    got = case('5516: the age 0x14')
    assert got['calls'] == [('24BC:0D3F',), ('232A:076D', 0x20), ('232A:076D', 1), ('232A:076D', 2)] and got['value'] == [0x13, 0x22]
    got = case('5516: the position 0 (the goalkeepers')
    assert got['value'] == [0x85, 0] and got['calls'][-2:] == [('232A:076D', 0x38), ('232A:076D', 0x70)]
    got = case('5516: the position 0, w = 0xFFFF')
    assert got['value'] == [0, 1] and got['calls'][-2:] == [('232A:076D', 0x7FFF), ('232A:076D', 0xFFFF)]
    got = case('5516: the position 14 (the table byte')
    assert got['value'] == ['#DE'] and got['balanced'] is None and got['calls'] == [('24BC:0D3F',), ('232A:076D', 0x20), ('24BC:0D3F',), ('232A:076D', 0x20)]
    got = case('5516: the quotient 0x8001')
    assert got['calls'][-2:] == [('232A:076D', 0xC001), ('232A:076D', 0x8001)] and 'rows15' in got['diff'] and len(got['diff']['rows15']) == 4
    got = case('6F7F: a nonzero kind')
    assert got['calls'] == [('26C9:0B53', 0x2864, 0x1318), ('26C9:0BD2', 0x1B55, 0x6F65), ('1B55:12B1', 7, 0x5A), ('26C9:0BD2', 0x9000, 0xFDE2), ('1B55:6EDF', 0x9000, 0xFEE2, 0xFFE6)]
    assert got['value'] == [0x1234, 0xDEAD] and got['diff'] == {'ss': got['diff']['ss']} and len(got['diff']['ss']) == 4
    got = case('6F7F: the two bytes')
    assert got['calls'][2] == ('1B55:12B1', 0x9907, 0x995A)
    got = case('6F7F: kind 0, the history byte equal')
    assert got['calls'] == [('26C9:0B53', 0x2864, 0x1318), ('26C9:0BD2', 0x1B55, 0x6F65), ('26C9:0BD2', 0x2864, 0xDCE6), ('1B55:6EDF', 0x9000, 0xFEE2, 0xFFE6)]
    got = case('6F7F: the history level over')
    assert got['calls'] == [('1B55:6EDF', 0x1B55, 0x6F6A, 0xFFE6)]
    got = case('7432: the first club from the list position 18')
    assert got['value'] == [0xF8, 0xDE08] and got['calls'] == [] and [v for _, v in got['diff']['club62']] == [8]
    got = case('7432: no club is over 0x7F')
    assert got['value'] is None and got['calls'] == []
    got = case('7432: the position is a 16-bit word that wraps')
    assert got['value'] == [0x1B2, 0xDE05] and got['diff']['ss'][0] == (0xFFE6, 5)
    got = case('7478: the club is the byte at')
    assert got['value'] == [0x207, 0xDEAD] and [v for _, v in got['diff']['club62']] == [7]


def test_the_two_loops_that_no_club_ends_are_not_returns():
    """`7432` goes round the 65,536 positions of its list for ever when no club's byte is over the value: the machine code does not return in 800,000 instructions (a round is 720,000), and the model says so."""
    for prefix in ('7432: no club is over 0x7F', '7432: ... nor when every byte'):
        claim, name, args, spec = next(n for n in check.NAMED if n[0].startswith(prefix))
        assert spec['steps'] == 800000 and check.machine(name, args, spec)['value'] is None and check.compare(name, args, spec) is None
    claim, name, args, spec = next(n for n in check.NAMED if n[0].startswith('7432: the position 17 is the last'))
    assert check.machine(name, args, spec)['value'] == [0x1B2, 0xDE05]          # the same round with a hit at its last position returns


def test_the_cases_execute_every_instruction():
    """The named, random and boundary calls together execute every instruction of the four routines (none is dead code)."""
    assert check.comparison_problems() == []          # (the runs are cached: this runs them all once)
    assert check.coverage_problems() == [] and check.DEAD == {}
    cov = {name: check.coverage(name) for name in check.NAMES}
    assert {n: (v['instructions'], v['executed']) for n, v in cov.items()} == {'5516': (104, 104), '6F7F': (104, 104), '7432': (23, 23), '7478': (19, 19)}


def test_a_missing_instruction_or_an_extra_one_is_found():
    cov = {name: dict(check.coverage(name)) for name in check.NAMES}
    cov['7478'] = {**cov['7478'], 'missing': ['74A7']}
    assert check.coverage_problems(cov) != []
    cov = {name: dict(check.coverage(name)) for name in check.NAMES}
    cov['6F7F'] = {**cov['6F7F'], 'missing': ['9000']}
    assert check.coverage_problems(cov) != []
    cov = {name: dict(check.coverage(name)) for name in check.NAMES}
    cov['5516'] = {**cov['5516'], 'instructions': 103}
    assert check.coverage_problems(cov) != []


MUTANTS = [     # (a piece of the model's source, its replacement): each is a wrong reading, and each must be found
    # the frame, the stack and the pointers
    ('START = 0xFFF0', 'START = 0xFFF2'),
    ('DS_SEG = 0x2864 ', 'DS_SEG = 0x2865 '),
    ('SS_SEG = 0x9000 ', 'SS_SEG = 0x9001 '),
    ('CS_SEG = 0x1B55 ', 'CS_SEG = 0x1B56 '),
    ('ROWS8_AT = 0xD7BA ', 'ROWS8_AT = 0xD7BE '),
    ('ROWS15_AT = 0xD7BE ', 'ROWS15_AT = 0xD7BA '),
    ('CLUB62_AT = 0xD7C2 ', 'CLUB62_AT = 0xD7C6 '),
    ('REC_AT = 0xD7D2 ', 'REC_AT = 0xD7CA '),
    ('HIST_AT = 0xDCBC ', 'HIST_AT = 0xDCB8 '),
    ('SEED_AT = 0xDE84 ', 'SEED_AT = 0xDE80 '),
    ("SEGMENTS = {0x4000: 'rows15', 0x5000: 'rows8',", "SEGMENTS = {0x4000: 'rows8', 0x5000: 'rows15',"),
    ("0x6000: 'club62', 0x7000: 'hist',", "0x6000: 'hist', 0x7000: 'club62',"),
    ("0x8000: 'rec', 0xA000: 'seed'}", "0x8000: 'seed', 0xA000: 'rec'}"),
    ("    far = name == '6F7F'", "    far = name in ('6F7F', '5516')"),
    ("    far = name == '6F7F'", "    far = False"),
    ('bp = START - 2 * len(args) - (4 if far else 2) - 2', 'bp = START - 2 * len(args) - (2 if far else 2) - 2'),
    ('        ss[(at + 1) & 0xFFFF] = value >> 8 & 0xFF', '        ss[(at + 1) & 0xFFFF] = value >> 7 & 0xFF'),
    ('        return ss[at & 0xFFFF] | ss[(at + 1) & 0xFFFF] << 8', '        return ss[at & 0xFFFF]'),
    ('        return stack_word(bp + (6 if far else 4) + 2 * k)', '        return stack_word(bp + (4 if far else 4) + 2 * k)'),
    ('        return stack_word(bp + (6 if far else 4) + 2 * k)', '        return stack_word(bp + (6 if far else 4) + 4 * k)'),
    ('        return (v & 0xFF) - ((v & 0x80) << 1)', '        return v & 0xFF'),
    ('        return v - ((v & 0x8000) << 1)', '        return v'),
    ('        return regions[SEGMENTS[word(at + 2)]], word(at)', '        return regions[SEGMENTS[word(at + 2)]], word(at) & 0x7FFF'),
    ('        stack.extend(w & 0xFFFF for w in words)', '        stack.extend(w & 0xFF for w in words)'),
    ("        return queue[callee].pop(0) & 0xFFFF", "        return queue[callee].pop() & 0xFFFF"),
    ("        return queue[callee].pop(0) & 0xFFFF", "        return queue[callee].pop(0) & 0xFF"),
    ("        calls.append((callee, *stack[len(stack) - n:]))\n        del stack[len(stack) - n:]", "        calls.append((callee, *reversed(stack[len(stack) - n:])))\n        del stack[len(stack) - n:]"),
    ("        calls.append((callee, *stack[len(stack) - n:]))\n        del stack[len(stack) - n:]", "        calls.append((callee, *stack[len(stack) - n:]))\n        del stack[len(stack) - n + 1:]"),
    ("'232A:076D': 1,", "'232A:076D': 2,"),
    ("'26C9:0B53': 2,", "'26C9:0B53': 1,"),
    ("'26C9:0BD2': 2,", "'26C9:0BD2': 1,"),
    ("'1B55:12B1': 2,", "'1B55:12B1': 3,"),
    ("'1B55:6EDF': 3,", "'1B55:6EDF': 2,"),
    ("'24BC:0D3F': 0,", "'24BC:0D3F': 1,"),
    # 5516
    ("        off8 = (base8 + (player << 3)) & 0xFFFF", "        off8 = (base8 + (player << 2)) & 0xFFFF"),
    ("        off8 = (base8 + (player << 3)) & 0xFFFF", "        off8 = (base8 + ((player & 0xFFF) << 3)) & 0xFFFF"),
    ("        off15 = (base15 + 15 * player) & 0xFFFF", "        off15 = (base15 + 16 * player) & 0xFFFF"),
    ("        off15 = (base15 + 15 * player) & 0xFFFF", "        off15 = (base15 + 15 * (player & 0xFFF)) & 0xFFFF"),
    ("        put(bp - 8, off8)\n        put(bp - 6, word(ROWS8_AT + 2))", "        put(bp - 8, off8 + 1)\n        put(bp - 6, word(ROWS8_AT + 2))"),
    ("        put(bp - 6, word(ROWS8_AT + 2))\n        put(bp - 0xC, off15)", "        put(bp - 6, word(ROWS8_AT))\n        put(bp - 0xC, off15)"),
    ("        put(bp - 0xC, off15)\n        put(bp - 0xA, word(ROWS15_AT + 2))", "        put(bp - 0xC, off8)\n        put(bp - 0xA, word(ROWS15_AT + 2))"),
    ("        put(bp - 0xA, word(ROWS15_AT + 2))\n        seed", "        put(bp - 0xA, word(ROWS15_AT))\n        seed"),
    ("        seed[base_seed] = player & 0xFF", "        seed[base_seed] = player & 0x7F"),
    ("        seed[base_seed + 1] = player >> 8 ", "        seed[base_seed + 1] = player >> 7 "),
    ("        seed[base_seed + 1] = player >> 8 ", "        seed[base_seed + 1] = player & 0xFF "),
    ("            rows15[(off15 + at) & 0xFFFF] = value & 0xFF", "            rows15[(off15 + at) & 0x7FFF] = value & 0xFF"),
    ("            rows15[(off15 + at + 1) & 0xFFFF] = value >> 8", "            rows15[(off15 + at + 1) & 0xFFFF] = value >> 7"),
    ("        set_row(2, 0)          #", "        set_row(3, 0)          #"),
    ("        set_row(2, 0)          #", "        set_row(1, 0)          #"),
    ("        age = rows8[(off8 + 1) & 0xFFFF]", "        age = rows8[(off8 + 2) & 0xFFFF]"),
    ("        put(bp - 0xE, age)", "        put(bp - 0xD, age)"),
    ("        ax = 0x14\n        total = 0", "        ax = 0x15\n        total = 0"),
    ("        for i in range(0x14, age + 1):", "        for i in range(0x14, age):"),
    ("        for i in range(0x14, age + 1):", "        for i in range(0x15, age + 1):"),
    ("        for i in range(0x14, age + 1):", "        for i in range(0x14, age + 2):"),
    ("            put(bp - 2, i)\n            if call(COIN) & 0xFF:", "            put(bp - 4, i)\n            if call(COIN) & 0xFF:"),
    ("            if call(COIN) & 0xFF:", "            if call(COIN):"),
    ("            if call(COIN) & 0xFF:", "            if call(COIN) & 1:"),
    ("                push(0x20)", "                push(0x21)"),
    ("                total = total + call(RANDOM) & 0xFFFF", "                total = total + call(RANDOM) & 0xFF"),
    ("                total = total + call(RANDOM) & 0xFFFF", "                total = call(RANDOM)"),
    ("        set_row(0, total)\n        if total == 0:", "        set_row(1, total)\n        if total == 0:"),
    ("        if total == 0:\n            return done([ax, st['dx']])", "        if total & 0xFF == 0:\n            return done([ax, st['dx']])"),
    ("        if total == 0:\n            return done([ax, st['dx']])", "        if total == 0:\n            return done([ax, 0])"),
    ("        position = rows8[(off8 + 7) & 0xFFFF]", "        position = rows8[(off8 + 6) & 0xFFFF]"),
    ("        if position == 0:\n            push(total >> 1)", "        if position & 0x3F == 0:\n            push(total >> 1)"),
    ("            push(total >> 1)", "            push(total >> 2)"),
    ("            push(total)          #", "            push(total >> 1)          #"),
    ("            value = total + signed16(other) - signed16(low) & 0xFFFFFFFF", "            value = total + signed16(low) - signed16(other) & 0xFFFFFFFF"),
    ("            value = total + signed16(other) - signed16(low) & 0xFFFFFFFF", "            value = total + other - low & 0xFFFFFFFF"),
    ("            value = total + signed16(other) - signed16(low) & 0xFFFFFFFF", "            value = total + signed16(other) - signed16(low) & 0xFFFF"),
    ("            set_row(2, value & 0xFFFF)", "            set_row(2, value & 0xFF)"),
    ("            return done([value & 0xFFFF, value >> 16])", "            return done([value & 0xFFFF, 0])"),
    ("            return done([value & 0xFFFF, value >> 16])", "            return done([value & 0xFFFF, value >> 16 & 1])"),
    ("        divisor = ds[(position + 0x12CF) & 0xFFFF]", "        divisor = ds[(position + 0x12CE) & 0xFFFF]"),
    ("        divisor = ds[(position + 0x12CF) & 0xFFFF]", "        divisor = ds[(position + 0x12CF) & 0xFFF]"),
    ("        if divisor == 0:\n            return done(['#DE'])", "        if divisor <= 1:\n            return done(['#DE'])"),
    ("        quotient = total // divisor", "        quotient = (total + 1) // divisor"),
    ("        quotient = total // divisor", "        quotient = total // divisor & 0xFF"),
    ("        push(int(signed16(quotient) / 2))", "        push(quotient // 2)"),
    ("        push(int(signed16(quotient) / 2))", "        push(signed16(quotient) // 2)"),
    ("        push(low, quotient)", "        push(quotient, low)"),
    ("        result = other + quotient - low & 0xFFFF", "        result = low + quotient - other & 0xFFFF"),
    ("        result = other + quotient - low & 0xFFFF", "        result = other + quotient - low & 0xFFF"),
    ("        put(bp - 4, result)\n        if 0 < result", "        put(bp - 2, result)\n        if 0 < result"),
    ("        if 0 < result < 0x8000:", "        if 0 < result <= 0x8000:"),
    ("        if 0 < result < 0x8000:", "        if 0 < result:"),
    ("            set_row(2, result)\n        return done([result, low])", "            set_row(2, result)\n        return done([result, other])"),
    ("        return generate(arg(0))", "        return generate(arg(0) & 0xFF)"),
    # 6F7F
    ("        club = ds[(manager + 0xDCB9) & 0xFFFF]", "        club = ds[(manager + 0xDCBA) & 0xFFFF]"),
    ("        club = ds[(manager + 0xDCB9) & 0xFFFF]", "        club = ds[(manager + 0xDCB9) & 0xFFF]"),
    ("        record = (base_clubs + 0x3E * club - 0x3E) & 0xFFFF", "        record = (base_clubs + 0x3E * club - 0x3D) & 0xFFFF"),
    ("        record = (base_clubs + 0x3E * club - 0x3E) & 0xFFFF", "        record = (base_clubs + 0x3E * (club & 0x7F) - 0x3E) & 0xFFFF"),
    ("        put(bp - 4, record)\n        put(bp - 2, word(CLUB62_AT + 2))", "        put(bp - 4, record + 1)\n        put(bp - 2, word(CLUB62_AT + 2))"),
    ("        put(bp - 2, word(CLUB62_AT + 2))\n        text", "        put(bp - 2, word(CLUB62_AT))\n        text"),
    ("        text, title = bp - 0x104, bp - 0x204", "        text, title = bp - 0x204, bp - 0x104"),
    ("        if kind & 0xFF:", "        if kind:"),
    ("        if kind & 0xFF:", "        if kind & 0x7F:"),
    ("        if kind & 0xFF:\n            push(SS_SEG, text, DS_SEG, 0x1318)", "        if kind & 0xFF:\n            push(SS_SEG, title, DS_SEG, 0x1318)"),
    ("        if kind & 0xFF:\n            push(SS_SEG, text, DS_SEG, 0x1318)", "        if kind & 0xFF:\n            push(SS_SEG, text, DS_SEG, 0x1319)"),
    ("            call(COPY)\n            push(CS_SEG, 0x6F65)\n            high", "            call(COPY)\n            push(CS_SEG, 0x6F66)\n            high"),
    ("            high = call(CAT) & 0xFF00", "            high = call(CAT) & 0xFF"),
    ("            high = call(CAT) & 0xFF00", "            high = call(COPY) & 0xFF00"),
    ("            push(SS_SEG, title, high | kind & 0xFF, high | rec[base_rec])", "            push(SS_SEG, title, kind & 0xFF, high | rec[base_rec])"),
    ("            push(SS_SEG, title, high | kind & 0xFF, high | rec[base_rec])", "            push(SS_SEG, title, high | kind, high | rec[base_rec])"),
    ("            push(SS_SEG, title, high | kind & 0xFF, high | rec[base_rec])", "            push(SS_SEG, title, high | rec[base_rec], high | kind & 0xFF)"),
    ("            push(SS_SEG, title, high | kind & 0xFF, high | rec[base_rec])", "            push(SS_SEG, title, high | kind & 0xFF, rec[base_rec])"),
    ("            push(SS_SEG, title, high | kind & 0xFF, high | rec[base_rec])", "            push(SS_SEG, text, high | kind & 0xFF, high | rec[base_rec])"),
    ("            rec, base_rec = region(REC_AT)", "            rec, base_rec = region(HIST_AT)"),
    ("            call(TITLE)\n            call(CAT)\n            push(bp)", "            call(TITLE)\n            call(COPY)\n            push(bp)"),
    ("            call(CAT)\n            push(bp)\n            return done([call(LINE), st['dx']])", "            call(CAT)\n            push(0)\n            return done([call(LINE), st['dx']])"),
    ("            return done([call(LINE), st['dx']])", "            return done([call(LINE) & 0xFF, st['dx']])"),
    ("            return done([call(LINE), st['dx']])", "            return done([call(LINE), 0])"),
    ("        level = hist[(base_hist + 9 * manager + 0x20) & 0xFFFF]", "        level = hist[(base_hist + 8 * manager + 0x20) & 0xFFFF]"),
    ("        level = hist[(base_hist + 9 * manager + 0x20) & 0xFFFF]", "        level = hist[(base_hist + 9 * manager + 0x21) & 0xFFFF]"),
    ("        level = hist[(base_hist + 9 * manager + 0x20) & 0xFFFF]", "        level = hist[(base_hist + 9 * (manager & 0xFF) + 0x20) & 0xFFFF]"),
    ("        ax = 9 * manager & 0xFF00 | level", "        ax = level"),
    ("        ax = 9 * manager & 0xFF00 | level", "        ax = 9 * manager & 0xFFFF | level"),
    ("        ax = 9 * manager & 0xFF00 | level", "        ax = 9 * manager & 0xFF00 | own"),
    ("        own, up = clubs[(record + 0x37) & 0xFFFF], clubs[(record + 0x36) & 0xFFFF]", "        up, own = clubs[(record + 0x37) & 0xFFFF], clubs[(record + 0x36) & 0xFFFF]"),
    ("        own, up = clubs[(record + 0x37) & 0xFFFF], clubs[(record + 0x36) & 0xFFFF]", "        own, up = clubs[(record + 0x38) & 0xFFFF], clubs[(record + 0x36) & 0xFFFF]"),
    ("        own, up = clubs[(record + 0x37) & 0xFFFF], clubs[(record + 0x36) & 0xFFFF]", "        own, up = clubs[(record + 0x37) & 0xFFFF], clubs[(record + 0x35) & 0xFFFF]"),
    ("        if level == own and up == 1:", "        if level == own or up == 1:"),
    ("        if level == own and up == 1:", "        if level == own and up == 2:"),
    ("        if level == own and up == 1:", "        if level == own and up != 1:"),
    ("        if level == own and up == 1:", "        if level & 0x7F == own & 0x7F and up == 1:"),
    ("        if level == own and up == 1:\n            push(SS_SEG, text, DS_SEG, 0x1318)", "        if level == own and up == 1:\n            push(SS_SEG, text, DS_SEG, 0x1317)"),
    ("            if own == 0:\n                push(CS_SEG, 0x6F65)", "            if own == 1:\n                push(CS_SEG, 0x6F65)"),
    ("            if own == 0:\n                push(CS_SEG, 0x6F65)", "            if own & 0x7F == 0:\n                push(CS_SEG, 0x6F65)"),
    ("                push(CS_SEG, 0x6F65)\n                call(CAT)\n            push(DS_SEG", "                push(CS_SEG, 0x6F64)\n                call(CAT)\n            push(DS_SEG"),
    ("            push(DS_SEG, (signed(own) << 4) + 0xDCE6)", "            push(DS_SEG, (own << 4) + 0xDCE6)"),
    ("            push(DS_SEG, (signed(own) << 4) + 0xDCE6)", "            push(DS_SEG, (signed(own) << 3) + 0xDCE6)"),
    ("            push(DS_SEG, (signed(own) << 4) + 0xDCE6)", "            push(DS_SEG, (signed(own) << 4) + 0xDCE7)"),
    ("            push(bp)\n            ax = call(LINE)", "            push(bp + 1)\n            ax = call(LINE)"),
    ("        elif signed(level) > signed(own):", "        elif level > own:"),
    ("        elif signed(level) > signed(own):", "        elif signed(level) >= signed(own):"),
    ("        elif signed(level) > signed(own):", "        elif signed(own) > signed(level):"),
    ("            push(CS_SEG, 0x6F6A, bp)", "            push(CS_SEG, 0x6F6B, bp)"),
    ("            push(CS_SEG, 0x6F6A, bp)", "            push(DS_SEG, 0x6F6A, bp)"),
    ("            push(CS_SEG, 0x6F6A, bp)", "            push(CS_SEG, 0x6F6A, bp - 2)"),
    ("            ax = call(LINE)\n        return done([ax, st['dx']])", "            ax = call(LINE) & 0xFF\n        return done([ax, st['dx']])"),
    ("            ax = call(LINE)\n        return done([ax, st['dx']])", "            call(LINE)\n        return done([ax, st['dx']])"),
    ("        return screen(arg(1), arg(0))", "        return screen(arg(0), arg(1))"),
    ("        return screen(arg(1), arg(0))", "        return screen(arg(1) & 0xFF, arg(0))"),
    # 7432
    ("        index = 0x12\n", "        index = 0x13\n"),
    ("            put(bp - 2, index)\n            club", "            put(bp - 4, index)\n            club"),
    ("            club = ds[(index + 0xD7D5) & 0xFFFF]", "            club = ds[(index + 0xD7D6) & 0xFFFF]"),
    ("            club = ds[(index + 0xD7D5) & 0xFFFF]", "            club = ds[(index + 0xD7D5) & 0xFFF]"),
    ("            at = (base_clubs + 0x3E * club - 6) & 0xFFFF\n            if", "            at = (base_clubs + 0x3E * club - 5) & 0xFFFF\n            if"),
    ("            at = (base_clubs + 0x3E * club - 6) & 0xFFFF\n            if", "            at = (base_clubs + 0x3D * club - 6) & 0xFFFF\n            if"),
    ("            if signed(clubs[at]) > signed(value):", "            if clubs[at] > value:"),
    ("            if signed(clubs[at]) > signed(value):", "            if signed(clubs[at]) >= signed(value):"),
    ("            if signed(clubs[at]) > signed(value):", "            if signed(clubs[at]) < signed(value):"),
    ("                clubs[at] = value & 0xFF\n                return", "                clubs[at] = value & 0x7F\n                return"),
    ("                return done([0x3E * club, st['dx'] & 0xFF00 | value & 0xFF])", "                return done([0x3E * club, st['dx'] & 0xFF00 | value])"),
    ("                return done([0x3E * club, st['dx'] & 0xFF00 | value & 0xFF])", "                return done([0x3E * club, st['dx'] | value & 0xFF])"),
    ("                return done([0x3E * club, st['dx'] & 0xFF00 | value & 0xFF])", "                return done([0x3E * club + 1, st['dx'] & 0xFF00 | value & 0xFF])"),
    ("            index = index + 1 & 0xFFFF", "            index = index + 2 & 0xFFFF"),
    ("            index = index + 1 & 0xFFFF", "            index = index + 1 & 0xFFF"),
    ("            if index == 0x12:\n", "            if index == 0x13:\n"),
    ("        return raise_first(arg(1))", "        return raise_first(arg(0))"),
    ("        return raise_first(arg(1))", "        return raise_first(arg(1) & 0x7F)"),
    # 7478
    ("        club = hist[(base_hist + 2 * signed(position) - 6) & 0xFFFF]", "        club = hist[(base_hist + 2 * position - 6) & 0xFFFF]"),
    ("        club = hist[(base_hist + 2 * signed(position) - 6) & 0xFFFF]", "        club = hist[(base_hist + 3 * signed(position) - 6) & 0xFFFF]"),
    ("        club = hist[(base_hist + 2 * signed(position) - 6) & 0xFFFF]", "        club = hist[(base_hist + 2 * signed(position) - 5) & 0xFFFF]"),
    ("        club = hist[(base_hist + 2 * signed(position) - 6) & 0xFFFF]", "        club = hist[(base_hist + 2 * signed(position) - 6) & 0x7FFF]"),
    ("        at = (base_clubs + 0x3E * club - 6) & 0xFFFF\n        lowest", "        at = (base_clubs + 0x3E * club - 7) & 0xFFFF\n        lowest"),
    ("        at = (base_clubs + 0x3E * club - 6) & 0xFFFF\n        lowest", "        at = (base_clubs + 0x3E * (club & 0x7F) - 6) & 0xFFFF\n        lowest"),
    ("        lowest = min(signed(clubs[at]), signed(value)) & 0xFF", "        lowest = max(signed(clubs[at]), signed(value)) & 0xFF"),
    ("        lowest = min(signed(clubs[at]), signed(value)) & 0xFF", "        lowest = min(clubs[at], value) & 0xFF"),
    ("        lowest = min(signed(clubs[at]), signed(value)) & 0xFF", "        lowest = min(signed(clubs[at]), value) & 0xFF"),
    ("        lowest = min(signed(clubs[at]), signed(value)) & 0xFF", "        lowest = min(signed(clubs[at]), signed(value)) & 0x7F"),
    ("        return done([0x3E * club >> 8 << 8 | lowest, st['dx']])", "        return done([0x3E * club | lowest, st['dx']])"),
    ("        return done([0x3E * club >> 8 << 8 | lowest, st['dx']])", "        return done([0x3E * club >> 8 << 8 | value & 0xFF, st['dx']])"),
    ("        return done([0x3E * club >> 8 << 8 | lowest, st['dx']])", "        return done([0x3E * club >> 7 << 8 | lowest, st['dx']])"),
    ("        return done([0x3E * club >> 8 << 8 | lowest, st['dx']])", "        return done([0x3E * club >> 8 << 8 | lowest, 0])"),
    ("        return lower(arg(2), arg(1))", "        return lower(arg(1), arg(2))"),
    ("        return lower(arg(2), arg(1))", "        return lower(arg(2), arg(1) & 0x7F)"),
]


def _mutant_cap(old_limit):
    """The address-space cap for one mutant: 6 GiB above what the process already maps (the tests before it in a CI chunk
    can leave it large), never above the limits already set."""
    size = 0
    with open('/proc/self/status') as status:
        for line in status:
            if line.startswith('VmSize:'):
                size = int(line.split()[1]) * 1024
    cap = size + (6 << 30)
    for limit in old_limit:
        if limit != resource.RLIM_INFINITY:
            cap = min(cap, limit)
    return cap


@pytest.mark.parametrize('old,new', MUTANTS, ids=[str(i) for i in range(len(MUTANTS))])
def test_a_wrong_rule_is_found(old, new):
    signal.signal(signal.SIGALRM, _timeout)
    old_limit = resource.getrlimit(resource.RLIMIT_AS)
    resource.setrlimit(resource.RLIMIT_AS, (_mutant_cap(old_limit), old_limit[1]))      # a looping mutant fails with MemoryError, not an OOM kill
    signal.alarm(20)                        # a wrong reading may loop for ever (and grow the list of calls): that too is a rule found wrong, found by the alarm well before the memory cap
    try:
        found = check.comparison_problems(model=mutated_model(old, new), cases=SMALL) != []
    except (MutantTimeout, MemoryError):    # a runaway mutant: the rule is found wrong (the real rule stays far below the cap)
        found = True
    finally:
        signal.alarm(0)
        resource.setrlimit(resource.RLIMIT_AS, old_limit)
    assert found


# ---------------------------------------------------------------- the record

def test_the_record_holds():
    assert check.record_problems() == []


def test_a_changed_record_is_found():
    record = json.loads(json.dumps(RECORD))
    record['cases'][0]['balanced'] = not record['cases'][0]['balanced']
    assert check.record_problems(record) != []
    assert check.record_problems({**RECORD, 'cases': RECORD['cases'][:-1]}) == ['the record and the cases differ in number']


def test_the_check_script_passes_and_refuses_to_overwrite():
    out = subprocess.run([sys.executable, '-B', str(check.HERE / 'check.py'), '--record'], capture_output=True, text=True)
    assert out.returncode == 1 and 'never overwritten' in out.stdout
