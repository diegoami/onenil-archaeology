"""T496 (F491): `1B55:5A60` (the squad screen that follows `5975`), `1B55:5B3C` (the scan for a free player row) and `1B55:5E79` (the generator of a new player for a club) read as machine code: the listing, the rule against
the routines' machine code, the instructions executed, the record."""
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
spec = importlib.util.spec_from_file_location("t496_check", ROOT / "runs/T496/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)
lspec = importlib.util.spec_from_file_location("t496_listing", ROOT / "runtime" / "emul" / "listing.py")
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
    return [check.random_case(rng, name) for name in check.NAMES for _ in range(30)] + [n[1:4] for n in check.NAMED] + boundary[::3] + [c for c in boundary if c[0] == '5E79' and c[1] == (1, 7)]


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
    assert check.listing_problems(pins={('1B55', '9999'): ('seg_1B55_09.asm', '0', 1)}, cited=[]) == ['1B55:9999 is not in seg_1B55_09.asm']


@pytest.mark.parametrize('site', check.CITED[::19] + check.CITED[-1:], ids=lambda s: f'{s[1]}')
def test_a_changed_instruction_is_found(site):
    name, address, text = site
    assert check.listing_problems(pins={}, cited=[(name, address, text + ' ')]) != []


def test_the_three_routines_are_pinned_whole():
    counts = {name: sum(1 for _, a, _ in check.CITED if check.ORACLE.ENTRIES[name][1] <= int(a, 16) <= check.ORACLE.ENTRIES[name][5]) for name in check.NAMES}
    assert counts == {'5A60': 89, '5B3C': 21, '5E79': 273} and len(check.CITED) == 383
    assert {k: v[2] for k, v in check.PINS.items()} == {('1B55', '5A60'): 100, ('1B55', '5B3C'): 25, ('1B55', '5E79'): 290}      # (the lines of the routine's listing: the instructions and its data lines)


def test_a_stub_that_pops_what_the_return_does_not_is_found():
    callees = [c for c in check.CALLEES if c[2] == '076D']
    assert callees[0][4] == 'retf 2' and check.listing_problems(pins={}, cited=[], callees=callees) == []
    assert check.listing_problems(pins={}, cited=[], callees=[(*callees[0][:4], 'retf 4')]) != []
    assert check.listing_problems(pins={}, cited=[], callees=[(*callees[0][:4], 'ret 2')]) != []
    near = [c for c in check.CALLEES if c[2] == '59C1']
    assert near[0][4] == 'ret 2' and check.listing_problems(pins={}, cited=[], callees=near) == []
    assert check.listing_problems(pins={}, cited=[], callees=[(*near[0][:4], 'retf 2')]) != []
    none = [c for c in check.CALLEES if c[2] == '099B']          # no word: a bare `retf`
    assert none[0][4] == 'retf' and check.listing_problems(pins={}, cited=[], callees=none) == []
    assert check.listing_problems(pins={}, cited=[], callees=[(*none[0][:4], 'retf 2')]) != []
    bare = [c for c in check.CALLEES if c[2] == '5B3C']          # a bare near `ret`
    assert bare[0][4] == 'ret' and check.listing_problems(pins={}, cited=[], callees=bare) == []
    assert check.listing_problems(pins={}, cited=[], callees=[(*bare[0][:4], 'ret 2')]) != []
    assert check.listing_problems(pins={}, cited=[], callees=[(*bare[0][:4], 'retf')]) != []


def test_every_stub_of_the_oracle_has_its_return_pinned_and_the_model_pops_the_same():
    stubs = {(int(c[1], 16), int(c[2], 16)) for c in check.CALLEES}
    assert stubs == set(check.ORACLE.STUBS) and len(stubs) == 24
    assert {name: v[2] for name, v in ((v[0], v) for v in check.ORACLE.STUBS.values())} == check.MODEL.POPS
    assert [sorted(e[4]) for e in check.ORACLE.ENTRIES.values()] == [
        ['1B55:59C1', '232A:0098', '232A:0203', '232A:041B', '232A:052F', '232A:099B', '232A:0EC4', '26C9:0A12'], ['232A:076D'],
        ['1B55:1B8E', '1B55:4E81', '1B55:5284', '1B55:535B', '1B55:53FB', '1B55:5A60', '1B55:5B3C', '1B55:5C2F', '1B55:5CA9', '1B55:5CFB', '1B55:5E5C', '232A:076D', '24BC:0222', '24BC:0D1C', '26C9:0BFE', '26C9:0C6F']]
    assert check.ORACLE.EFFECTS == check.MODEL.EFFECTS == {'232A:0EC4': (0xDE88, 0x12E0)}


def test_the_routines_and_the_stubs_are_routines_of_the_listings_with_the_returns_the_oracle_gives():
    routines = listing.routines()
    for name, entry in check.ORACLE.ENTRIES.items():
        info = routines[(entry[0], entry[1])]
        assert info['returns'] == {'far' if entry[2] else 'near'} and info['frame'] is True, name
    for (seg, off), stub in check.ORACLE.STUBS.items():
        assert routines[(seg, off)]['returns'] == {'far' if stub[3] else 'near'}, stub[0]


def test_no_stub_overwrites_an_instruction_of_the_routines_it_runs():
    """A stub writes `ret n` at its entry (three bytes at most): that must not be a byte of the routine it is a stub of."""
    image = check.ORACLE.image()
    for name in check.NAMES:
        entry = check.ORACLE.ENTRIES[name]
        cited = {entry[0] * 16 + int(a, 16) + k for _, a, _ in check.CITED for k in range(8) if entry[1] <= int(a, 16) <= entry[5] and entry[0] * 16 + int(a, 16) in image}
        for (seg, off), v in check.ORACLE.STUBS.items():
            if v[0] in entry[4]:
                assert not any(seg * 16 + off + i in cited for i in range(3)), (name, v[0])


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
    state = check.build_state('5A60', (1,), check.call('5A60', (1,), ds={0xDE88: 9}, ss={0x8006: 7}, ax=0x1234)[2])
    assert state['ds'][0xDE88] == 9 and state['ss'][0x8006] == 7 and state['dx'] == 0xDEAD and state['ax'] == 0x1234 and state['regions'] == {}
    assert state['ss'][0xFFEE:0xFFF0] == (1).to_bytes(2, 'little')
    state = check.build_state('5B3C', (), check.call('5B3C', (), offsets={'rows8': 0x1234}, rows8={0x1235: 7})[2])
    assert state['ds'][0xD7BA:0xD7BE] == (0x1234).to_bytes(2, 'little') + (0x5000).to_bytes(2, 'little') and state['regions']['rows8'][0x1235] == 7 and len(state['regions']) == 1
    state = check.build_state('5E79', (1, 2), check.call('5E79', (1, 2), offsets={'c8': 0x10, 'club62': 0x20}, blank=True, ds={0xD684: 4})[2])
    assert state['ds'][0xDCC8:0xDCCC] == (0x10).to_bytes(2, 'little') + (0xC000).to_bytes(2, 'little') and state['ds'][0xD7C2:0xD7C6] == (0x20).to_bytes(2, 'little') + (0x6000).to_bytes(2, 'little')
    assert state['ds'][0xD684] == 4 and state['ds'][0x1000] == 0 and sorted(state['regions']) == sorted(['rows8', 'rows15', 'club62', 'rec', 'b6', 'ae', 'aa', 'c8'])
    assert state['ss'][0xFFEC:0xFFF0] == b''.join(w.to_bytes(2, 'little') for w in (2, 1))          # the last word pushed is the lowest


def test_the_cases_are_the_same_every_time():
    a = check.boundary_cases()
    b = check.boundary_cases()
    assert repr(a) == repr(b) and len(a) > 500
    assert repr(check.random_cases()) == repr(check.random_cases())


def case(prefix):
    return check.machine(*next(n for n in check.NAMED if n[0].startswith(prefix))[1:4])


def test_every_routine_returns_balanced():
    """The routines pop what their `ret n` pops: `5A60` a far return and 2, `5B3C` a plain `ret`, `5E79` a far return and 4."""
    for name in check.NAMES:
        got = check.machine(*next(n for n in check.NAMED if n[1] == name and 'never' not in n[0] and 'ends' not in n[0])[1:4])
        assert got['balanced'] is True, name
    assert [check.ORACLE.ENTRIES[n][3] for n in check.NAMES] == [1, 0, 2]
    assert ('seg_1B55_09.asm', '5B39', 'retf 2') in check.CITED and ('seg_1B55_09.asm', '5B7D', 'ret') in check.CITED and ('seg_1B55_09.asm', '616D', 'retf 4') in check.CITED


def test_the_named_answers_of_each_routine():
    got = case('5A60: the flag 0')
    assert got['value'] == [0x12FF, 0xDEAD] and got['calls'][0] == ('232A:0098', 0xBE00, 0x1B55, 0x5A31) and len(got['calls']) == 21
    assert got['calls'][1:3] == [('232A:052F', 0x2864, 0x145E, 0x2864, 0xDD5C), ('232A:052F', 0x2864, 0x136A, 0x2864, 0xDD5C)] and got['calls'][-3][0] == '26C9:0A12' and got['calls'][-2] == ('232A:099B',)
    assert got['calls'][-1] == ('232A:0EC4', 0x2864, 0x12E0, 0xE) and [v for _, v in got['diff']['ds']] == [5, 1]
    got = case('5A60: the helper\'s answer 0x0001')
    assert got['calls'][:2] == [('1B55:59C1', 0xFFE8), ('232A:0098', 1, 0x1B55, 0x5A31)]
    got = case('5A60: `0098` answers a low byte')
    assert got['value'] == [0x56FF, 0xDEAD] and len(got['calls']) == 2 and got['diff'] == {'ss': got['diff']['ss']}
    got = case('5A60: the key byte 2 gives')
    assert got['value'] == [4, 0xDEAD]
    got = case('5A60: ... the choice 0:')
    assert got['value'] == [0xFFFF, 0xDEAD]
    got = case('5A60: the AX the lines')
    assert [c[1] >> 8 for c in got['calls'] if c[0] == '232A:041B'] == list(range(14))          # (the first line's high byte is 0, the others' the previous answer's)
    got = case('5A60: the key byte 0 redraws')
    assert [c[2] for c in got['calls'] if c[0] == '232A:052F'] == [0x145E, 0x136A, 0x136A] and [c[1] for c in got['calls'] if c[0] == '232A:0203'] == [7, 0xD]
    got = case('5B3C: the draw `076D(0x190)` answered 0')
    assert got['value'] == [0xDC0, 0xDEAD] and got['calls'] == [('232A:076D', 0x190)] and [v for _, v in got['diff']['ss']] == [0xC0, 0xD, 0xC0, 0xD]
    got = case('5B3C: the position 0xF50 not free')
    assert got['value'] == [0xDC1, 0xDEAD]
    got = case('5B3C: the draw 0xF23F')
    assert got['value'] == [0, 0xDEAD]
    got = case('5B3C: the row of the position is 8 * position')
    assert got['value'] == [0x2000, 0xDEAD]
    got = case('5E79: the answer 0 of the menu')
    assert [c[0] for c in got['calls']] == ['1B55:5CFB', '1B55:5A60', '1B55:5B3C', '232A:076D', '26C9:0C6F', '26C9:0BFE', '232A:076D', '1B55:1B8E', '1B55:5E5C', '24BC:0222', '24BC:0222', '1B55:5CA9', '1B55:5CA9', '232A:076D',
                                            '232A:076D', '1B55:535B', '24BC:0D1C', '232A:076D', '232A:076D', '1B55:5284', '232A:076D', '1B55:5C2F', '1B55:53FB']
    assert got['value'] == [0xDC5, 1] and got['calls'][5][3:] == (0x2864, 0xD9A) and got['calls'][11][1] == 0x8000 and set(got['diff']) == {'ds', 'rows8', 'rows15', 'club62', 'rec', 'ae', 'aa', 'ss'}
    assert len(got['diff']['rows15']) == 2 and [v for _, v in got['diff']['rows15']] == [0x14, 3] and [v for _, v in got['diff']['club62']] == [0x21]
    got = case('5E79: a nonzero low byte of the menu')
    assert got['value'] == [1, 0xDEAD] and got['calls'] == [('1B55:5CFB', 1)] and got['diff'] == {'ds': [(0xD684, 0), (0xD685, 0)]}
    got = case('5E79: the screen\'s answer with the low byte 0xFF')
    assert got['value'] == [0x12FF, 0xDEAD] and [c[0] for c in got['calls']] == ['1B55:5CFB', '1B55:5A60'] and got['diff']['ss'][-1][1] == 0xFF
    got = case('5E79: the kind 0 (the screen')
    assert 'rows8' in got['diff'] and [v for _, v in got['diff']['rows8']][:2] == [5, 0x11] and ('232A:076D', 3) not in got['calls']
    got = case('5E79: ... the answer 0x0100 is 0: taken')
    assert ('1B55:4E81', 0xDC5) in got['calls']
    got = case('5E79: the rating (r + 0x4F)')
    assert got['value'] == [0xDC5, 0] and [v for _, v in got['diff']['rows8']][2] == 0
    got = case('5E79: ... the sum 0xFFB0 + 0')
    assert got['value'] == [0xDC5, 0xFFFF]
    got = case('5E79: ... -3 / 2')
    assert got['value'] == [0xDC5, 0xFFFF] and [v for _, v in got['diff']['rows8']][2] == 0xFF
    got = case('5E79: ... a negative quotient')
    assert got['value'] == [0xDC5, 0] and [v for _, v in got['diff']['rows8']][2] == 0xFF
    got = case('5E79: ... the club\'s byte -0xB 0xFF')
    assert [c for c in got['calls'] if c[0] == '232A:076D'][5] == ('232A:076D', 0xFFB2)
    got = case('5E79: ... the byte 0: the second draw')
    assert [c for c in got['calls'] if c[0] == '232A:076D'][5] == ('232A:076D', 0xB1)
    got = case('5E79: ... the counter 0xFF wraps')
    assert [v for _, v in got['diff']['club62']] == [0]
    got = case('5E79: the byte `DS:D684` is cleared')
    assert got['value'] == [0x777, 1] and [v for _, v in got['diff']['ds'][:2]] == [0x77, 7]


def test_the_loops_that_the_answers_do_not_end_are_not_returns():
    """A screen whose key byte never becomes 1 or 2, a scan with no free row and a draw loop that takes nothing do not return in the instructions they may take, and the model says so."""
    never = [n for n in check.NAMED if check.machine(*n[1:4])['value'] is None]
    assert [n[0][:4] for n in never] == ['5A60', '5A60', '5B3C', '5B3C', '5B3C', '5E79', '5E79', '5E79'] and all('never' in n[0] for n in never)
    for claim, name, args, spec in never:
        assert check.machine(name, args, spec)['value'] is None and check.compare(name, args, spec) is None, claim
    claim, name, args, spec = next(n for n in check.NAMED if n[0].startswith('5E79: a position of 1 to 3 and the answers ending'))
    assert check.machine(name, args, spec)['value'] == [0xDC5, 1]          # the same loop returns when the table takes the draw


def test_the_cases_execute_every_instruction():
    """The named, random and boundary calls together execute every instruction of the three routines (none is dead code)."""
    assert check.comparison_problems() == []          # (the runs are cached: this runs them all once)
    assert check.coverage_problems() == [] and check.DEAD == {}
    cov = {name: check.coverage(name) for name in check.NAMES}
    assert {n: (v['instructions'], v['executed']) for n, v in cov.items()} == {'5A60': (89, 89), '5B3C': (21, 21), '5E79': (273, 273)}


def test_a_missing_instruction_or_an_extra_one_is_found():
    cov = {name: dict(check.coverage(name)) for name in check.NAMES}
    cov['5B3C'] = {**cov['5B3C'], 'missing': ['5B6C']}
    assert check.coverage_problems(cov) != []
    cov = {name: dict(check.coverage(name)) for name in check.NAMES}
    cov['5E79'] = {**cov['5E79'], 'missing': ['9000']}
    assert check.coverage_problems(cov) != []
    cov = {name: dict(check.coverage(name)) for name in check.NAMES}
    cov['5A60'] = {**cov['5A60'], 'instructions': 88}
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
    ('B6_AT = 0xD7B6 ', 'B6_AT = 0xD7B2 '),
    ('AE_AT = 0xD7AE ', 'AE_AT = 0xD7AA '),
    ('AA_AT = 0xD7AA ', 'AA_AT = 0xD7AE '),
    ('C8_AT = 0xDCC8 ', 'C8_AT = 0xDCC4 '),
    ('KEY = 0xDE88 ', 'KEY = 0xDE89 '),
    ('CHOICE = 0x12E0 ', 'CHOICE = 0x12E1 '),
    ("SEGMENTS = {0x4000: 'rows15', 0x5000: 'rows8',", "SEGMENTS = {0x4000: 'rows8', 0x5000: 'rows15',"),
    ("0x6000: 'club62', 0x7000: 'b6', 0x8000: 'rec',", "0x6000: 'b6', 0x7000: 'club62', 0x8000: 'rec',"),
    ("0xA000: 'ae', 0xB000: 'aa', 0xC000: 'c8'}", "0xA000: 'aa', 0xB000: 'ae', 0xC000: 'c8'}"),
    ("0xA000: 'ae', 0xB000: 'aa', 0xC000: 'c8'}", "0xA000: 'ae', 0xB000: 'c8', 0xC000: 'aa'}"),
    ("0x8000: 'rec', 0xA000: 'ae',", "0x8000: 'ae', 0xA000: 'rec',"),
    ("    far = name != '5B3C'", "    far = name == '5A60'"),
    ("    far = name != '5B3C'", "    far = True"),
    ('bp = START - 2 * len(args) - (4 if far else 2) - 2', 'bp = START - 2 * len(args) - (2 if far else 2) - 2'),
    ('bp = START - 2 * len(args) - (4 if far else 2) - 2', 'bp = START - 2 * len(args) - (4 if far else 4) - 2'),
    ('        ss[(at + 1) & 0xFFFF] = value >> 8 & 0xFF', '        ss[(at + 1) & 0xFFFF] = value >> 7 & 0xFF'),
    ('        ss[at & 0xFFFF] = value & 0xFF\n        ss[(at + 1)', '        ss[at & 0xFFFF] = value & 0x7F\n        ss[(at + 1)'),
    ('        table[(at + 1) & 0xFFFF] = value >> 8 & 0xFF', '        table[(at + 1) & 0xFFFF] = value >> 7 & 0xFF'),
    ('        table[at & 0xFFFF] = value & 0xFF\n', '        table[at & 0x7FFF] = value & 0xFF\n'),
    ('        return ss[at & 0xFFFF] | ss[(at + 1) & 0xFFFF] << 8', '        return ss[at & 0xFFFF]'),
    ('        return stack_word(bp + 6 + 2 * k)', '        return stack_word(bp + 4 + 2 * k)'),
    ('        return stack_word(bp + 6 + 2 * k)', '        return stack_word(bp + 6 + 4 * k)'),
    ('        return (v & 0xFF) - ((v & 0x80) << 1)', '        return v & 0xFF'),
    ('        return v - ((v & 0x8000) << 1)', '        return v'),
    ('        return regions[SEGMENTS[word(at + 2)]], word(at)', '        return regions[SEGMENTS[word(at + 2)]], word(at) & 0x7FFF'),
    ('        stack.extend(w & 0xFFFF for w in words)', '        stack.extend(w & 0xFF for w in words)'),
    ("        answer = queue[callee].pop(0) if queue.get(callee) else 0", "        answer = queue[callee].pop() if queue.get(callee) else 0"),
    ("        answer = queue[callee].pop(0) if queue.get(callee) else 0", "        answer = queue[callee][0] if queue.get(callee) else 0"),
    ("        return answer & 0xFFFF\n", "        return answer & 0xFF\n"),
    ("            answer = answer[0]\n", "            answer = answer[1]\n"),
    ("            for at, value in zip(EFFECTS[callee], answer[1:]):\n                ds[at] = value & 0xFF", "            for at, value in zip(EFFECTS[callee], answer[1:]):\n                ds[at] = value & 0x7F"),
    ("EFFECTS = {'232A:0EC4': (KEY, CHOICE)}", "EFFECTS = {'232A:0EC4': (CHOICE, KEY)}"),
    ("        calls.append((callee, *stack[len(stack) - n:]))\n        del stack[len(stack) - n:]", "        calls.append((callee, *reversed(stack[len(stack) - n:])))\n        del stack[len(stack) - n:]"),
    ("        calls.append((callee, *stack[len(stack) - n:]))\n        del stack[len(stack) - n:]", "        calls.append((callee, *stack[len(stack) - n:]))\n        del stack[len(stack) - n + 1:]"),
    ("'232A:076D': 1,", "'232A:076D': 2,"),
    ("'232A:0098': 3,", "'232A:0098': 2,"),
    ("'232A:052F': 4,", "'232A:052F': 2,"),
    ("'232A:041B': 7,", "'232A:041B': 6,"),
    ("'232A:0203': 3,", "'232A:0203': 2,"),
    ("'26C9:0A12': 5,", "'26C9:0A12': 4,"),
    ("'232A:0EC4': 3,", "'232A:0EC4': 2,"),
    ("'26C9:0C6F': 1,", "'26C9:0C6F': 3,"),
    ("'26C9:0BFE': 4,", "'26C9:0BFE': 2,"),
    ("'24BC:0222': 4,", "'24BC:0222': 3,"),
    ("'24BC:0D1C': 1,", "'24BC:0D1C': 0,"),
    ("'1B55:59C1': 1,", "'1B55:59C1': 0,"),
    ("'1B55:5CFB': 1,", "'1B55:5CFB': 2,"),
    ("'1B55:4E81': 1,", "'1B55:4E81': 0,"),
    ("'1B55:1B8E': 1,", "'1B55:1B8E': 2,"),
    ("'1B55:5CA9': 2,", "'1B55:5CA9': 1,"),
    ("'1B55:535B': 1,", "'1B55:535B': 0,"),
    ("'1B55:5C2F': 1,", "'1B55:5C2F': 0,"),
    ("'1B55:53FB': 1,", "'1B55:53FB': 2,"),
    # 5A60
    ("        put8(bp - 1, 0xFF)\n        ax = st['ax']", "        put8(bp - 1, 0x7F)\n        ax = st['ax']"),
    ("        put8(bp - 1, 0xFF)\n        ax = st['ax']", "        put8(bp - 2, 0xFF)\n        ax = st['ax']"),
    ("        ax = st['ax']\n        asked = 0", "        ax = 0\n        asked = 0"),
    ("        if flag & 0xFF:\n            push(bp)", "        if flag:\n            push(bp)"),
    ("        if flag & 0xFF:\n            push(bp)", "        if flag & 0x7F:\n            push(bp)"),
    ("            push(bp)\n            ax = call(ASK)", "            push(bp - 2)\n            ax = call(ASK)"),
    ("            asked = 1 if ax & 0xFF else 0", "            asked = 1 if ax else 0"),
    ("            asked = 1 if ax & 0xFF else 0", "            asked = ax & 0xFF"),
    ("        ax = ax & 0xFF00 | asked\n", "        ax = asked\n"),
    ("        ax = ax & 0xFF00 | asked\n", "        ax = ax | asked\n"),
    ("        push(ax, CS_SEG, 0x5A31)", "        push(ax, CS_SEG, 0x5A32)"),
    ("        push(ax, CS_SEG, 0x5A31)", "        push(ax, DS_SEG, 0x5A31)"),
    ("        if ax & 0xFF == 0:\n            push(DS_SEG, 0x145E, DS_SEG, 0xDD5C)", "        if ax == 0:\n            push(DS_SEG, 0x145E, DS_SEG, 0xDD5C)"),
    ("        if ax & 0xFF == 0:\n            push(DS_SEG, 0x145E, DS_SEG, 0xDD5C)", "        if ax & 0xFF != 0:\n            push(DS_SEG, 0x145E, DS_SEG, 0xDD5C)"),
    ("            push(DS_SEG, 0x145E, DS_SEG, 0xDD5C)", "            push(DS_SEG, 0x145F, DS_SEG, 0xDD5C)"),
    ("            push(DS_SEG, 0x145E, DS_SEG, 0xDD5C)", "            push(DS_SEG, 0x145E, DS_SEG, 0xDD58)"),
    ("                push(DS_SEG, 0x136A, DS_SEG, 0xDD5C)", "                push(DS_SEG, 0x136B, DS_SEG, 0xDD5C)"),
    ("                high = 0\n", "                high = 0x100\n"),
    ("                for line in range(0xE):", "                for line in range(0xD):"),
    ("                for line in range(0xE):", "                for line in range(0xF):"),
    ("                    push(high | ds[line + 0x8708], DS_SEG, line * 0x13 + 0x8724, line + 5, 0x3C, DS_SEG, 0xDD5C)", "                    push(high | ds[line + 0x8709], DS_SEG, line * 0x13 + 0x8724, line + 5, 0x3C, DS_SEG, 0xDD5C)"),
    ("                    push(high | ds[line + 0x8708], DS_SEG, line * 0x13 + 0x8724, line + 5, 0x3C, DS_SEG, 0xDD5C)", "                    push(high | ds[line + 0x8708], DS_SEG, line * 0x12 + 0x8724, line + 5, 0x3C, DS_SEG, 0xDD5C)"),
    ("                    push(high | ds[line + 0x8708], DS_SEG, line * 0x13 + 0x8724, line + 5, 0x3C, DS_SEG, 0xDD5C)", "                    push(high | ds[line + 0x8708], DS_SEG, line * 0x13 + 0x8725, line + 5, 0x3C, DS_SEG, 0xDD5C)"),
    ("                    push(high | ds[line + 0x8708], DS_SEG, line * 0x13 + 0x8724, line + 5, 0x3C, DS_SEG, 0xDD5C)", "                    push(high | ds[line + 0x8708], DS_SEG, line * 0x13 + 0x8724, line + 4, 0x3C, DS_SEG, 0xDD5C)"),
    ("                    push(high | ds[line + 0x8708], DS_SEG, line * 0x13 + 0x8724, line + 5, 0x3C, DS_SEG, 0xDD5C)", "                    push(high | ds[line + 0x8708], DS_SEG, line * 0x13 + 0x8724, line + 5, 0x3D, DS_SEG, 0xDD5C)"),
    ("                    push(high | ds[line + 0x8708], DS_SEG, line * 0x13 + 0x8724, line + 5, 0x3C, DS_SEG, 0xDD5C)", "                    push(high | ds[line + 0x8708], DS_SEG, line * 0x13 + 0x8724, line + 5, 0x3C, DS_SEG, 0xDD5E)"),
    ("                    high = call(LINE) & 0xFF00", "                    high = call(LINE) & 0xFF"),
    ("                    high = call(LINE) & 0xFF00", "                    high = call(LINE)"),
    ("                put(bp - 4, 0xD)", "                put(bp - 4, 0xE)"),
    ("                put(bp - 4, 0xD)", "                put(bp - 3, 0xD)"),
    ("                push(ds[CHOICE] + 4, 0x3B, 0x14)", "                push(ds[CHOICE] + 5, 0x3B, 0x14)"),
    ("                push(ds[CHOICE] + 4, 0x3B, 0x14)", "                push(ds[CHOICE] + 4, 0x3C, 0x14)"),
    ("                push(ds[CHOICE] + 4, 0x3B, 0x14)", "                push(ds[CHOICE] + 4, 0x3B, 0x15)"),
    ("                push(word(0xDD5E), word(0xDD5C), word(0xDD5A), word(0xDD58), 0xFA0)", "                push(word(0xDD5C), word(0xDD5E), word(0xDD5A), word(0xDD58), 0xFA0)"),
    ("                push(word(0xDD5E), word(0xDD5C), word(0xDD5A), word(0xDD58), 0xFA0)", "                push(word(0xDD5E), word(0xDD5C), word(0xDD58), word(0xDD5A), 0xFA0)"),
    ("                push(word(0xDD5E), word(0xDD5C), word(0xDD5A), word(0xDD58), 0xFA0)", "                push(word(0xDD5E), word(0xDD5C), word(0xDD5A), word(0xDD58), 0xFA1)"),
    ("                push(DS_SEG, CHOICE, 0xE)", "                push(DS_SEG, CHOICE, 0xD)"),
    ("                push(DS_SEG, CHOICE, 0xE)", "                push(DS_SEG, KEY, 0xE)"),
    ("                ax = call(KEYS)\n                if ds[KEY] == 1:", "                call(KEYS)\n                if ds[KEY] == 1:"),
    ("                if ds[KEY] == 1:", "                if ds[KEY] != 1:"),
    ("                if ds[KEY] == 1:", "                if ds[KEY] & 1:"),
    ("                if ds[KEY] == 2:", "                if ds[KEY] >= 2:"),
    ("                if ds[KEY] == 2:", "                if ds[KEY] == 3:"),
    ("                    ax = ds[CHOICE] - 1 & 0xFFFF\n", "                    ax = ds[CHOICE] - 1 & 0xFF\n"),
    ("                    ax = ds[CHOICE] - 1 & 0xFFFF\n", "                    ax = ds[CHOICE] & 0xFFFF\n"),
    ("                    ax = ds[CHOICE] - 1 & 0xFFFF\n                    put8(bp - 1, ax)", "                    ax = ds[CHOICE] - 1 & 0xFFFF\n                    put8(bp - 1, ds[CHOICE])"),
    ("                if not queue.get(KEYS):\n                    return never()", "                if not queue.get(KEYS) and ds[KEY]:\n                    return never()"),
    ("        return done([ax >> 8 << 8 | ss[bp - 1 & 0xFFFF], st['dx']])", "        return done([ax >> 8 << 8 | ss[bp - 1 & 0xFFFF], 0])"),
    # 5B3C
    ("        rows8, base8 = region(ROWS8_AT)\n        push(0x190)", "        rows8, base8 = region(ROWS15_AT)\n        push(0x190)"),
    ("        push(0x190)\n        position", "        push(0x191)\n        position"),
    ("        position = call(RANDOM) + 0xDC0 & 0xFFFF", "        position = call(RANDOM) + 0xDC1 & 0xFFFF"),
    ("        position = call(RANDOM) + 0xDC0 & 0xFFFF", "        position = call(RANDOM) + 0xDC0 & 0xFFF"),
    ("        while rows8[base8 + (position << 3) & 0xFFFF]:", "        while rows8[base8 + (position << 2) & 0xFFFF]:"),
    ("        while rows8[base8 + (position << 3) & 0xFFFF]:", "        while rows8[base8 + (position << 3) & 0x7FFF]:"),
    ("        while rows8[base8 + (position << 3) & 0xFFFF]:", "        while rows8[base8 + (position << 3) & 0xFFFF] & 0x7F:"),
    ("        while rows8[base8 + (position << 3) & 0xFFFF]:", "        while rows8[base8 + (position << 3) + 1 & 0xFFFF]:"),
    ("            position = position + 1 & 0xFFFF\n", "            position = position + 2 & 0xFFFF\n"),
    ("            position = position + 1 & 0xFFFF\n", "            position = position + 1 & 0xFFF\n"),
    ("            if position > 0xF50:\n                position = 0xDC1", "            if position > 0xF51:\n                position = 0xDC1"),
    ("            if position > 0xF50:\n                position = 0xDC1", "            if position >= 0xF50:\n                position = 0xDC1"),
    ("            if position > 0xF50:\n                position = 0xDC1", "            if position > 0xF50:\n                position = 0xDC0"),
    ("            if position > 0xF50:\n                position = 0xDC1", "            if position > 0xF50:\n                position = 0xDC2"),
    ("            if position in seen:\n                return never()", "            if position in seen and len(seen) > 400:\n                return never()"),
    ("            seen.add(position)\n", "            seen.add(position & 0xFF)\n"),
    ("        put(bp - 4, position)\n        put(bp - 2, position)", "        put(bp - 4, position)\n        put(bp - 3, position)"),
    ("        put(bp - 4, position)\n        put(bp - 2, position)", "        put(bp - 4, position)\n        put(bp - 2, position & 0xFF)"),
    ("        return done([position, st['dx']])", "        return done([position, 0])"),
    # 5E79
    ("        setw(ds, 0xD684, 0)\n        push(manager)", "        setw(ds, 0xD686, 0)\n        push(manager)"),
    ("        setw(ds, 0xD684, 0)\n        push(manager)", "        ds[0xD684] = 0\n        push(manager)"),
    ("        push(manager)\n        ax = call(MENU)", "        push(club)\n        ax = call(MENU)"),
    ("        if ax & 0xFF:\n            return done([ax, st['dx']])", "        if ax:\n            return done([ax, st['dx']])"),
    ("        if ax & 0xFF:\n            return done([ax, st['dx']])", "        if ax & 0xFF:\n            return done([ax & 0xFF, st['dx']])"),
    ("        if ax & 0xFF:\n            return done([ax, st['dx']])", "        if ax & 0xFF:\n            return done([ax, 0])"),
    ("        push(1)\n        ax = call(SCREEN)", "        push(2)\n        ax = call(SCREEN)"),
    ("        kind = ax & 0xFF\n        if kind == 0xFF:", "        kind = ax & 0x7F\n        if kind == 0xFF:"),
    ("        if kind == 0xFF:\n            put8(bp - 7, kind)\n            return done([ax, st['dx']])", "        if kind == 0xFF:\n            put8(bp - 6, kind)\n            return done([ax, st['dx']])"),
    ("        if kind == 0xFF:\n            put8(bp - 7, kind)\n            return done([ax, st['dx']])", "        if kind == 0xFF:\n            put8(bp - 7, kind)\n            return done([ax & 0xFF, st['dx']])"),
    ("        slot = call(SLOT)\n        put(bp - 2, slot)", "        slot = call(SLOT)\n        put(bp - 4, slot)"),
    ("        slot = call(SLOT)\n        put(bp - 2, slot)", "        slot = call(SLOT) & 0xFF\n        put(bp - 2, slot)"),
    ("        put8(bp - 9, first)", "        put8(bp - 8, first)"),
    ("        if kind:\n            push(5)", "        if kind != 0 and kind != 1:\n            push(5)"),
    ("            push(5)\n            top", "            push(6)\n            top"),
    ("            top = call(RANDOM) + 9 & 0xFFFF", "            top = call(RANDOM) + 8 & 0xFFFF"),
    ("            top = call(RANDOM) + 9 & 0xFFFF", "            top = call(RANDOM) + 9 & 0xFF"),
    ("            limit = top & 0xFF\n", "            limit = top & 0x7F\n"),
    ("            put8(bp - 8, limit)", "            put8(bp - 7, limit)"),
    ("            push(SS_SEG, bp - 0x10C, top & 0xFF00 | kind)", "            push(SS_SEG, bp - 0x10D, top & 0xFF00 | kind)"),
    ("            push(SS_SEG, bp - 0x10C, top & 0xFF00 | kind)", "            push(SS_SEG, bp - 0x10C, top | kind)"),
    ("            push(SS_SEG, bp - 0x10C, top & 0xFF00 | kind)", "            push(SS_SEG, bp - 0x10C, kind)"),
    ("            push(SS_SEG, bp - 0x10C, top & 0xFF00 | kind)", "            push(DS_SEG, bp - 0x10C, top & 0xFF00 | kind)"),
    ("            push(DS_SEG, 0xD9A)\n            found", "            push(DS_SEG, 0xD9B)\n            found"),
    ("            put(bp - 6, found)", "            put(bp - 6, found & 0xFF)"),
    ("            put(bp - 6, found)", "            put(bp - 5, found)"),
    ("            put8(bp - 0xA, 1)", "            put8(bp - 0xA, 0)"),
    ("            put8(bp - 0xA, 1)", "            put8(bp - 0xB, 1)"),
    ("                push(0xD)\n                draw = call(RANDOM)", "                push(0xE)\n                draw = call(RANDOM)"),
    ("                if ds[(signed(kind) * 14 + draw + 0xDA6) & 0xFFFF] >= signed(limit):", "                if ds[(kind * 14 + draw + 0xDA6) & 0xFFFF] >= signed(limit):"),
    ("                if ds[(signed(kind) * 14 + draw + 0xDA6) & 0xFFFF] >= signed(limit):", "                if ds[(signed(kind) * 13 + draw + 0xDA6) & 0xFFFF] >= signed(limit):"),
    ("                if ds[(signed(kind) * 14 + draw + 0xDA6) & 0xFFFF] >= signed(limit):", "                if ds[(signed(kind) * 14 + draw + 0xDA7) & 0xFFFF] >= signed(limit):"),
    ("                if ds[(signed(kind) * 14 + draw + 0xDA6) & 0xFFFF] >= signed(limit):", "                if ds[(signed(kind) * 14 + draw + 0xDA6) & 0xFFFF] > signed(limit):"),
    ("                if ds[(signed(kind) * 14 + draw + 0xDA6) & 0xFFFF] >= signed(limit):", "                if ds[(signed(kind) * 14 + draw + 0xDA6) & 0xFFFF] >= limit:"),
    ("                if ds[(signed(kind) * 14 + draw + 0xDA6) & 0xFFFF] >= signed(limit):", "                if ds[(signed(kind) * 14 + (draw & 0xFF) + 0xDA6) & 0xFFFF] >= signed(limit):"),
    ("                        push(slot)\n                        ok = (1 if found > 3 else 0) == call(CHECK) & 0xFF", "                        push(slot + 1)\n                        ok = (1 if found > 3 else 0) == call(CHECK) & 0xFF"),
    ("                        ok = (1 if found > 3 else 0) == call(CHECK) & 0xFF", "                        ok = (1 if found > 2 else 0) == call(CHECK) & 0xFF"),
    ("                        ok = (1 if found > 3 else 0) == call(CHECK) & 0xFF", "                        ok = (1 if found > 4 else 0) == call(CHECK) & 0xFF"),
    ("                        ok = (1 if found > 3 else 0) == call(CHECK) & 0xFF", "                        ok = (1 if found > 3 else 0) == call(CHECK)"),
    ("                        ok = (1 if found > 3 else 0) == call(CHECK) & 0xFF", "                        ok = (1 if found > 3 else 0) != call(CHECK) & 0xFF"),
    ("                    if found:\n", "                    if found & 0xFF:\n"),
    ("                    if ok:\n                        kind = draw & 0xFF", "                    if ok:\n                        kind = draw & 0x7F"),
    ("                    if ok:\n                        kind = draw & 0xFF", "                    if ok:\n                        kind = draw"),
    ("                if left() == idle:\n                    return never()", "                if left() == idle - 1:\n                    return never()"),
    ("                idle = left()\n", "                idle = len(queue.get(RANDOM, []))\n"),
    ("        return len(queue.get(RANDOM, [])) + len(queue.get(CHECK, []))", "        return len(queue.get(RANDOM, []))"),
    ("        club_of = ds[manager + 0xDCB9 & 0xFFFF]", "        club_of = ds[manager + 0xDCBA & 0xFFFF]"),
    ("        club_of = ds[manager + 0xDCB9 & 0xFFFF]", "        club_of = ds[manager + 0xDCB9 & 0xFFF]"),
    ("        club_of = ds[manager + 0xDCB9 & 0xFFFF]", "        club_of = ds[club + 0xDCB9 & 0xFFFF]"),
    ("        push(club_of)\n        ax = call(OWNER)", "        push(club)\n        ax = call(OWNER)"),
    ("        if ax & 0xFF == 0:\n            b6, b6_base = region(B6_AT)", "        if ax == 0:\n            b6, b6_base = region(B6_AT)"),
    ("        if ax & 0xFF == 0:\n            b6, b6_base = region(B6_AT)", "        if ax & 0xFF:\n            b6, b6_base = region(B6_AT)"),
    ("            ae[ae_base + slot & 0xFFFF] = b6[b6_base + club_of - 1 & 0xFFFF]", "            ae[ae_base + slot & 0xFFFF] = b6[b6_base + club_of & 0xFFFF]"),
    ("            ae[ae_base + slot & 0xFFFF] = b6[b6_base + club_of - 1 & 0xFFFF]", "            ae[ae_base + slot & 0xFFFF] = b6[b6_base + club_of - 1 & 0xFFF]"),
    ("            ae[ae_base + slot & 0xFFFF] = b6[b6_base + club_of - 1 & 0xFFFF]", "            ae[ae_base + slot & 0xFFFF] = b6[b6_base + club - 1 & 0xFFFF]"),
    ("            ae[ae_base + slot & 0xFFFF] = b6[b6_base + club_of - 1 & 0xFFFF]", "            ae[ae_base + slot - 1 & 0xFFFF] = b6[b6_base + club_of - 1 & 0xFFFF]"),
    ("        aa[aa_base + slot & 0xFFFF] = call(CLASS) & 0xFF", "        aa[aa_base + slot & 0xFFFF] = call(CLASS) & 0x7F"),
    ("        aa[aa_base + slot & 0xFFFF] = call(CLASS) & 0xFF", "        aa[aa_base + slot & 0xFFFF] = call(CLASS) >> 8 & 0xFF"),
    ("        aa[aa_base + slot & 0xFFFF] = call(CLASS) & 0xFF", "        aa[aa_base + slot + 1 & 0xFFFF] = call(CLASS) & 0xFF"),
    ("        row8 = base8 + (slot << 3) & 0xFFFF", "        row8 = base8 + (slot << 2) & 0xFFFF"),
    ("        row8 = base8 + (slot << 3) & 0xFFFF", "        row8 = base8 + (slot << 3) & 0xFFF"),
    ("        push(word(ROWS8_AT + 2), row8, 8, 0)", "        push(word(ROWS8_AT), row8, 8, 0)"),
    ("        push(word(ROWS8_AT + 2), row8, 8, 0)", "        push(word(ROWS8_AT + 2), row8, 9, 0)"),
    ("        push(word(ROWS8_AT + 2), row8, 8, 0)", "        push(word(ROWS8_AT + 2), row8, 8, 1)"),
    ("        row15 = base15 + 15 * slot & 0xFFFF", "        row15 = base15 + 16 * slot & 0xFFFF"),
    ("        row15 = base15 + 15 * slot & 0xFFFF", "        row15 = base15 + 15 * (slot & 0xFFF) & 0xFFFF"),
    ("        push(word(ROWS15_AT + 2), row15, 0xF, 0)", "        push(word(ROWS15_AT + 2), row15, 0xE, 0)"),
    ("        push(word(ROWS15_AT + 2), row15, 0xF, 0)", "        push(word(ROWS15_AT + 2), row8, 0xF, 0)"),
    ("        record = base62 + 0x3E * club - 0x3E & 0xFFFF", "        record = base62 + 0x3E * club - 0x3D & 0xFFFF"),
    ("        record = base62 + 0x3E * club - 0x3E & 0xFFFF", "        record = base62 + 0x3E * (club & 0xFF) - 0x3E & 0xFFFF"),
    ("        where = base_rec + 0x28 * manager + 0x30 & 0xFFFF", "        where = base_rec + 0x28 * manager + 0x2E & 0xFFFF"),
    ("        where = base_rec + 0x28 * manager + 0x30 & 0xFFFF", "        where = base_rec + 0x28 * (manager & 0xFF) + 0x30 & 0xFFFF"),
    ("        where = base_rec + 0x28 * manager + 0x30 & 0xFFFF", "        where = base_rec + 0x27 * manager + 0x30 & 0xFFFF"),
    ("        push(word(REC_AT + 2), where)\n        if call(NEAR):", "        push(word(REC_AT), where)\n        if call(NEAR):"),
    ("        push(word(REC_AT + 2), where)\n        if call(NEAR):", "        push(word(REC_AT + 2), where + 2)\n        if call(NEAR):"),
    ("        if call(NEAR):\n            push(slot, word(REC_AT + 2), where)", "        if call(NEAR) & 0xFF:\n            push(slot, word(REC_AT + 2), where)"),
    ("            push(slot, word(REC_AT + 2), where)\n            index = call(NEAR)", "            push(slot, word(REC_AT + 2), where + 2)\n            index = call(NEAR)"),
    ("            push(slot, word(REC_AT + 2), where)\n            index = call(NEAR)", "            push(slot + 1, word(REC_AT + 2), where)\n            index = call(NEAR)"),
    ("            setw(recs, base_rec + 0x28 * manager + (index << 1) + 0x2E, stack.pop())", "            setw(recs, base_rec + 0x28 * manager + (index << 1) + 0x30, stack.pop())"),
    ("            setw(recs, base_rec + 0x28 * manager + (index << 1) + 0x2E, stack.pop())", "            setw(recs, base_rec + 0x28 * manager + index + 0x2E, stack.pop())"),
    ("            setw(recs, base_rec + 0x28 * manager + (index << 1) + 0x2E, stack.pop())", "            setw(recs, base_rec + 0x28 * manager + (index << 1) + 0x2E, slot + 1)"),
    ("            setw(recs, base_rec + 0x28 * manager + (index << 1) + 0x2E, stack.pop())", "            setw(recs, base_rec + 0x28 * club + (index << 1) + 0x2E, stack.pop())"),
    ("            push(slot, word(CLUB62_AT + 2), record)\n            index = call(NEAR)", "            push(slot, word(CLUB62_AT + 2), record + 2)\n            index = call(NEAR)"),
    ("            push(slot, word(CLUB62_AT + 2), record)\n            index = call(NEAR)", "            push(slot, word(CLUB62_AT), record)\n            index = call(NEAR)"),
    ("            setw(clubs, record + (index << 1) - 2, stack.pop())", "            setw(clubs, record + (index << 1), stack.pop())"),
    ("            setw(clubs, record + (index << 1) - 2, stack.pop())", "            setw(clubs, record + (index << 1) - 2, slot - 1)"),
    ("            setw(clubs, record + (index << 1) - 2, stack.pop())", "            setw(clubs, record + (index << 1) - 4, stack.pop())"),
    ("        put(bp - 0x10, row8)\n        put(bp - 0xE, word(ROWS8_AT + 2))", "        put(bp - 0x10, row8 + 1)\n        put(bp - 0xE, word(ROWS8_AT + 2))"),
    ("        put(bp - 0x10, row8)\n        put(bp - 0xE, word(ROWS8_AT + 2))", "        put(bp - 0x10, row8)\n        put(bp - 0xE, word(ROWS8_AT))"),
    ("        put(bp - 0x10, row8)\n        put(bp - 0xE, word(ROWS8_AT + 2))", "        put(bp - 0x10, row8)\n        put(bp - 0xF, word(ROWS8_AT + 2))"),
    ("        rows8[row8] = club & 0xFF", "        rows8[row8] = club & 0x7F"),
    ("        rows8[row8] = club & 0xFF", "        rows8[row8] = club >> 8 & 0xFF"),
    ("        rows8[at8(7)] = kind", "        rows8[at8(7)] = first"),
    ("        rows8[at8(7)] = kind", "        rows8[at8(6)] = kind"),
    ("        rows8[at8(6)] = first", "        rows8[at8(6)] = kind"),
    ("        rows8[at8(6)] = first", "        rows8[at8(5)] = first"),
    ("        push(0x10)\n        rows8[at8(5)] = call(RANDOM) & 0xFF", "        push(0x11)\n        rows8[at8(5)] = call(RANDOM) & 0xFF"),
    ("        rows8[at8(5)] = call(RANDOM) & 0xFF", "        rows8[at8(5)] = call(RANDOM) & 0x7F"),
    ("        rows8[at8(5)] = call(RANDOM) & 0xFF", "        rows8[at8(5)] = call(RANDOM) >> 8 & 0xFF"),
    ("        if kind == 0:\n            rows8[at8(1)] = 0x11", "        if kind == 0xFF:\n            rows8[at8(1)] = 0x11"),
    ("        if kind == 0:\n            rows8[at8(1)] = 0x11", "        if first == 0:\n            rows8[at8(1)] = 0x11"),
    ("            rows8[at8(1)] = 0x11", "            rows8[at8(1)] = 0x10"),
    ("            push(3)\n            rows8[at8(1)] = call(RANDOM) + 0xE & 0xFF", "            push(4)\n            rows8[at8(1)] = call(RANDOM) + 0xE & 0xFF"),
    ("            rows8[at8(1)] = call(RANDOM) + 0xE & 0xFF", "            rows8[at8(1)] = call(RANDOM) + 0xF & 0xFF"),
    ("            rows8[at8(1)] = call(RANDOM) + 0xE & 0xFF", "            rows8[at8(1)] = call(RANDOM) + 0xE & 0x7F"),
    ("        push(slot)\n        call(RATE)", "        push(club)\n        call(RATE)"),
    ("        tier = clubs[base62 + 0x3E * (club & 0xFF) - 7 & 0xFFFF]", "        tier = clubs[base62 + 0x3E * (club & 0xFF) - 6 & 0xFFFF]"),
    ("        tier = clubs[base62 + 0x3E * (club & 0xFF) - 7 & 0xFFFF]", "        tier = clubs[base62 + 0x3E * club - 7 & 0xFFFF]"),
    ("        push(ds[signed(tier) + 0x130A & 0xFFFF])", "        push(ds[tier + 0x130A & 0xFFFF])"),
    ("        push(ds[signed(tier) + 0x130A & 0xFFFF])", "        push(ds[signed(tier) + 0x130B & 0xFFFF])"),
    ("        if call(RANK) & 0xFF:\n            push(0xB0)", "        if call(RANK):\n            push(0xB0)"),
    ("        if call(RANK) & 0xFF:\n            push(0xB0)", "        if call(RANK) & 0x7F:\n            push(0xB0)"),
    ("            push(0xB0)\n            rating = call(RANDOM)", "            push(0xB1)\n            rating = call(RANDOM)"),
    ("            at = base62 + 0x3E * club & 0xFFFF\n", "            at = base62 + 0x3E * (club & 0xFF) & 0xFFFF\n"),
    ("            entry = clubs[at - 0x10 & 0xFFFF] | clubs[at - 0xF & 0xFFFF] << 8", "            entry = clubs[at - 0x10 & 0xFFFF]"),
    ("            entry = clubs[at - 0x10 & 0xFFFF] | clubs[at - 0xF & 0xFFFF] << 8", "            entry = clubs[at - 0xF & 0xFFFF] | clubs[at - 0x10 & 0xFFFF] << 8"),
    ("            entry = clubs[at - 0x10 & 0xFFFF] | clubs[at - 0xF & 0xFFFF] << 8", "            entry = clubs[at - 0x11 & 0xFFFF] | clubs[at - 0xF & 0xFFFF] << 8"),
    ("            push(c8[c8_base + (entry << 2) + 2 & 0xFFFF])", "            push(c8[c8_base + (entry << 1) + 2 & 0xFFFF])"),
    ("            push(c8[c8_base + (entry << 2) + 2 & 0xFFFF])", "            push(c8[c8_base + (entry << 2) + 3 & 0xFFFF])"),
    ("            push(c8[c8_base + (entry << 2) + 2 & 0xFFFF])", "            push(c8[c8_base + (entry << 2) + 2 & 0xFFF])"),
    ("            push(call(RANDOM))\n", "            push(call(RANDOM) & 0xFF)\n"),
    ("            push(0xB1 - clubs[at - 0xB & 0xFFFF])", "            push(0xB0 - clubs[at - 0xB & 0xFFFF])"),
    ("            push(0xB1 - clubs[at - 0xB & 0xFFFF])", "            push(0xB1 - clubs[at - 0xC & 0xFFFF])"),
    ("            rating = call(RANDOM) + stack.pop() & 0xFFFF", "            rating = call(RANDOM) - stack.pop() & 0xFFFF"),
    ("            rating = call(RANDOM) + stack.pop() & 0xFFFF", "            rating = call(RANDOM) + stack.pop() & 0xFF"),
    ("        half = signed16(rating + 0x4F & 0xFFFF)", "        half = signed16(rating + 0x50 & 0xFFFF)"),
    ("        half = signed16(rating + 0x4F & 0xFFFF)", "        half = rating + 0x4F & 0xFFFF"),
    ("        quotient = int(half / 2)", "        quotient = half // 2"),
    ("        quotient = int(half / 2)", "        quotient = half >> 1"),
    ("        put(bp - 0xC, quotient)\n", "        put(bp - 0xC, quotient & 0xFF)\n"),
    ("        put(bp - 0xC, quotient)\n", "        put(bp - 0xA, quotient)\n"),
    ("        rows8[at8(3)] = quotient & 0xFF", "        rows8[at8(3)] = quotient & 0x7F"),
    ("        rows8[at8(3)] = quotient & 0xFF", "        rows8[at8(2)] = quotient & 0xFF"),
    ("        push(slot)\n        call(FIT)", "        push(slot + 1)\n        call(FIT)"),
    ("        push(rows8[at8(4)] >> 1)", "        push(rows8[at8(4)])"),
    ("        push(rows8[at8(4)] >> 1)", "        push(rows8[at8(3)] >> 1)"),
    ("        rows8[at8(4)] = rows8[at8(4)] - call(RANDOM) & 0xFF", "        rows8[at8(4)] = rows8[at8(4)] + call(RANDOM) & 0xFF"),
    ("        rows8[at8(4)] = rows8[at8(4)] - call(RANDOM) & 0xFF", "        rows8[at8(4)] = rows8[at8(4)] - call(RANDOM) & 0x7F"),
    ("        rows8[at8(4)] = rows8[at8(4)] - call(RANDOM) & 0xFF", "        rows8[at8(4)] = rows8[at8(4)] - (call(RANDOM) & 0x7F) & 0xFF"),
    ("        push(slot)\n        call(FORM)", "        push(0)\n        call(FORM)"),
    ("        rows15[row15 + 9 & 0xFFFF] = 0x14", "        rows15[row15 + 9 & 0xFFFF] = 0x15"),
    ("        rows15[row15 + 9 & 0xFFFF] = 0x14", "        rows15[row15 + 8 & 0xFFFF] = 0x14"),
    ("        rows15[row15 + 0xD & 0xFFFF] = 3", "        rows15[row15 + 0xD & 0xFFFF] = 2"),
    ("        rows15[row15 + 0xD & 0xFFFF] = 3", "        rows15[row15 + 0xC & 0xFFFF] = 3"),
    ("        push(slot)\n        call(LIST)", "        push(slot - 1)\n        call(LIST)"),
    ("        used = base62 + 0x3E * club - 0xC & 0xFFFF", "        used = base62 + 0x3E * club - 0xB & 0xFFFF"),
    ("        used = base62 + 0x3E * club - 0xC & 0xFFFF", "        used = base62 + 0x3E * (club & 0xFF) - 0xC & 0xFFFF"),
    ("        clubs[used] = clubs[used] + 1 & 0xFF", "        clubs[used] = clubs[used] + 1 & 0x7F"),
    ("        clubs[used] = clubs[used] + 1 & 0xFF", "        clubs[used] = clubs[used] + 2 & 0xFF"),
    ("        setw(ds, 0xD684, slot)\n        put8(bp - 7, kind)", "        setw(ds, 0xD684, slot & 0xFF)\n        put8(bp - 7, kind)"),
    ("        put8(bp - 7, kind)\n        return done([slot, half - 2 * quotient & 0xFFFF])", "        put8(bp - 7, first)\n        return done([slot, half - 2 * quotient & 0xFFFF])"),
    ("        return done([slot, half - 2 * quotient & 0xFFFF])", "        return done([slot, half - 2 * quotient & 0xFF])"),
    ("        return done([slot, half - 2 * quotient & 0xFFFF])", "        return done([slot, half & 1])"),
    ("        return done([slot, half - 2 * quotient & 0xFFFF])", "        return done([slot, st['dx']])"),
    ("        return screen(arg(0))", "        return screen(arg(0) & 0x7F)"),
    ("        return generate(arg(1), arg(0))", "        return generate(arg(0), arg(1))"),
    ("        return generate(arg(1), arg(0))", "        return generate(arg(1) & 0xFF, arg(0))"),
    ("        return generate(arg(1), arg(0))", "        return generate(arg(1), arg(0) & 0xFF)"),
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
