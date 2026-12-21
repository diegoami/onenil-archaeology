"""T488 (F483): `0AB9:8D6F` (the player details panel), `1998:15FA`, `1B55:20B1` and `1B55:223F` read as machine code: the listing, the rule against the routines' machine code, the instructions executed, the record."""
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
spec = importlib.util.spec_from_file_location("t488_check", ROOT / "runs/T488/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)
RECORD = json.loads(check.RECORD.read_text())


class MutantTimeout(BaseException):         # not an Exception: the checker's own `except Exception` must not swallow it
    pass


def _timeout(signum, frame):
    raise MutantTimeout('a mutant ran too long')


def small_cases():
    rng = random.Random(77)
    boundary = check.boundary_cases()
    return [check.random_case(rng, name) for name in check.NAMES for _ in range(25)] + [n[1:4] for n in check.NAMED] + boundary[::3] + [c for c in boundary if c[0] == '20B1' and c[1][2] in range(0xFFD6, 0xFFDE)]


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
    assert check.listing_problems(pins={('0AB9', '9999'): ('seg_0006_01.asm', '0', 1)}, cited=[]) == ['0AB9:9999 is not in seg_0006_01.asm']


@pytest.mark.parametrize('site', check.CITED[::37] + check.CITED[-1:], ids=lambda s: f'{s[1]}')
def test_a_changed_instruction_is_found(site):
    name, address, text = site
    assert check.listing_problems(pins={}, cited=[(name, address, text + ' ')]) != []


def test_the_four_routines_are_pinned_whole():
    counts = {name: sum(1 for _, a, _ in check.CITED if check.ORACLE.ENTRIES[name][1] <= int(a, 16) <= check.ORACLE.ENTRIES[name][5]) for name in check.NAMES}
    assert counts == {'8D6F': 846, '15FA': 61, '20B1': 31, '223F': 57} and len(check.CITED) == 995


def test_a_stub_that_pops_what_the_return_does_not_is_found():
    callees = [c for c in check.CALLEES if c[2] == '052F']
    assert callees[0][4] == 'retf 8' and check.listing_problems(pins={}, cited=[], callees=callees) == []
    assert check.listing_problems(pins={}, cited=[], callees=[(*callees[0][:4], 'retf 4')]) != []
    assert check.listing_problems(pins={}, cited=[], callees=[(*callees[0][:4], 'ret 8')]) != []
    near = [c for c in check.CALLEES if c[2] == '13F9']
    assert near[0][4] == 'ret 2' and check.listing_problems(pins={}, cited=[], callees=near) == []
    assert check.listing_problems(pins={}, cited=[], callees=[(*near[0][:4], 'retf 2')]) != []
    big = [c for c in check.CALLEES if c[2] == '041B']          # seven words: a hex count
    assert big[0][4] == 'retf 0xe' and check.listing_problems(pins={}, cited=[], callees=big) == []
    assert check.listing_problems(pins={}, cited=[], callees=[(*big[0][:4], 'retf 0xc')]) != []


def test_every_stub_of_the_oracle_has_its_return_pinned_and_the_model_pops_the_same():
    stubs = {(int(c[1], 16), int(c[2], 16)) for c in check.CALLEES}
    assert stubs == set(check.ORACLE.STUBS) and len(stubs) == 27
    assert {name: v[2] for name, v in ((v[0], v) for v in check.ORACLE.STUBS.values())} == check.MODEL.POPS
    assert len(check.ORACLE.PANEL_STUBS) == 26 and '1998:13F9' not in check.ORACLE.PANEL_STUBS


def test_no_stub_overwrites_an_instruction_of_the_routines_it_runs():
    """A stub writes `ret n` at its entry (three bytes at most): that must not be a byte of the four routines (the near stubs `8B0B` and `13F9` are entries of other routines of the same listings)."""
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
    state = check.build_state('20B1', (1, 2, 0x8000), check.call('20B1', (1, 2, 0x8000), ds={0xDE88: 9}, ss={0x8006: 7})[2])
    assert state['ds'][0xDE88] == 9 and state['ss'][0x8006] == 7 and state['dx'] == 0xDEAD
    assert state['ss'][0xFFEA:0xFFF0] == (0x8000).to_bytes(2, 'little') + (2).to_bytes(2, 'little') + (1).to_bytes(2, 'little')          # the last word pushed is the lowest
    state = check.build_state('15FA', (), check.call('15FA', (), offsets={'rec': 0x1234}, rec={0x1235: 7})[2])
    assert state['ds'][0xD7D2:0xD7D6] == (0x1234).to_bytes(2, 'little') + (0x8000).to_bytes(2, 'little') and state['regions']['rec'][0x1235] == 7
    state = check.build_state('223F', (1, 2, 3, 4, 5), check.call('223F', (1, 2, 3, 4, 5), offsets={'t12': 0x10, 'club62': 0x20})[2])
    assert state['ds'][0xD7C6:0xD7CA] == (0x10).to_bytes(2, 'little') + (0xE000).to_bytes(2, 'little') and state['ds'][0xD7C2:0xD7C6] == (0x20).to_bytes(2, 'little') + (0x6000).to_bytes(2, 'little')
    assert state['ss'][0xFFE6:0xFFF0] == b''.join(w.to_bytes(2, 'little') for w in (5, 4, 3, 2, 1))


def test_the_cases_are_the_same_every_time():
    a = check.boundary_cases()
    b = check.boundary_cases()
    assert repr(a) == repr(b) and len(a) > 1000
    assert repr(check.random_cases()) == repr(check.random_cases())


def case(prefix):
    return check.machine(*next(n for n in check.NAMED if n[0].startswith(prefix))[1:4])


def test_every_routine_returns_balanced():
    """The routines pop what their `ret n` pops: `8D6F` 2 bytes, `15FA` a far return, `20B1` 6, `223F` 10."""
    for name in check.NAMES:
        got = check.machine(*next(n for n in check.NAMED if n[1] == name)[1:4])
        assert got['balanced'] is True, name
    assert [check.ORACLE.ENTRIES[n][3] for n in check.NAMES] == [1, 0, 3, 5]
    assert ('seg_1B55_04.asm', '22FE', 'ret 0xa') in check.CITED and ('seg_1B55_04.asm', '210C', 'ret 6') in check.CITED
    assert ('seg_0AB9_14.asm', '95B0', 'ret 2') in check.CITED and ('seg_1998_03.asm', '16B0', 'retf') in check.CITED


def test_the_named_answers_of_each_routine():
    got = case('8D6F: the id 0 stops')
    assert got['calls'] == [('232A:052F', 0x2864, 0x6734, 0x2864, 0xDD5C)] and got['value'] == [0x1101] and got['diff'] == {}
    got = case('8D6F: a player of 26')
    assert len(got['calls']) == 70 and got['calls'][0] == ('232A:052F', 0x2864, 0x6734, 0x2864, 0xDD5C) and got['calls'][-1] == ('1B55:4D0C', 0xFFC9, 0x17, 0x29)
    assert list(got['diff']) == ['ds', 'ss'] and got['diff']['ds'] == [(0xDD64, 0xE)] and len(got['diff']['ss']) == 12
    got = case('15FA: no club without a fixture')
    assert got['calls'] == [] and got['value'] == [0x77A0, 15] and got['diff'] == {'ss': [(0xFFE6, 0xB0), (0xFFE7, 0)]}
    got = case('15FA: the clubs whose calendar byte')
    assert got['calls'] == [('1998:13F9', 1), ('1998:13F9', 2), ('1998:13F9', 3)] and len(got['diff']['rows15']) == 2
    got = case('15FA: every club visited, every slot a player')
    assert len(got['calls']) == 3520 and got['calls'][0] == ('1998:13F9', 1) and got['calls'][-1] == ('1998:13F9', 20)
    got = case('20B1: the club is the word')
    assert got['value'] == [8, 3] and got['calls'] == [] and [v for _, v in got['diff']['rec']] == [5, 9] and [a for a, _ in got['diff']['rec']] == [0x23A, 0x24E]
    got = case('20B1: the level 0x80')
    assert got['value'] == [0xFE00, 3]
    got = case('223F: a home win of club 5')
    assert got['value'] == [84, 1] and got['calls'] == [] and len(got['diff']['form']) == 8 and len(got['diff']['t12']) == 3 and len(got['diff']['club62']) == 1


def test_the_four_unreachable_instructions_are_unreachable():
    """`8E4F mov al, 0 / 8E51 or al, al / 8E53 je 0x8e61` always jumps: the four instructions between (8E55 ... 8E5E) cannot be executed, whatever the state."""
    listing = {a: t for f, a, t in check.CITED if f == 'seg_0AB9_14.asm'}
    assert [listing[a] for a in ('8E4F', '8E51', '8E53')] == ['mov al, 0', 'or al, al', 'je 0x8e61']
    assert [a for a in listing if '8E55' <= a < '8E61'] == check.DEAD['8D6F'] + [] and listing['8E61'] == 'lea di, [bp - 0x10c]'
    assert not any(listing[a].startswith(('jmp', 'je', 'jne', 'jl', 'jge', 'jbe', 'jb', 'call')) and listing[a].endswith('0x8e55') for a in listing)
    assert not any(t in ('jmp 0x8e55', 'je 0x8e55', 'jne 0x8e55') for t in listing.values())      # nothing jumps into them


def test_the_cases_execute_every_reachable_instruction():
    """The named, random and boundary calls together execute every instruction of the four routines but the four dead ones."""
    assert check.comparison_problems() == []          # (the runs are cached: this runs them all once)
    assert check.coverage_problems() == []
    cov = {name: check.coverage(name) for name in check.NAMES}
    assert {n: (v['instructions'], v['executed']) for n, v in cov.items()} == {'8D6F': (846, 842), '15FA': (61, 61), '20B1': (31, 31), '223F': (57, 57)}


def test_a_missing_instruction_or_an_extra_one_is_found():
    cov = {name: dict(check.coverage(name)) for name in check.NAMES}
    cov['15FA'] = {**cov['15FA'], 'missing': ['1605']}
    assert check.coverage_problems(cov) != []
    cov = {name: dict(check.coverage(name)) for name in check.NAMES}
    cov['8D6F'] = {**cov['8D6F'], 'missing': check.DEAD['8D6F'] + ['9000']}
    assert check.coverage_problems(cov) != []
    cov = {name: dict(check.coverage(name)) for name in check.NAMES}
    cov['8D6F'] = {**cov['8D6F'], 'missing': check.DEAD['8D6F'][:3]}
    assert check.coverage_problems(cov) != []
    cov = {name: dict(check.coverage(name)) for name in check.NAMES}
    cov['223F'] = {**cov['223F'], 'instructions': 56}
    assert check.coverage_problems(cov) != []


MUTANTS = [     # (a piece of the model's source, its replacement): each is a wrong reading, and each must be found
    # the frame, the stack and the pointers
    ('START = 0xFFF0', 'START = 0xFFF2'),
    ('DS_SEG = 0x2864 ', 'DS_SEG = 0x2865 '),
    ('SS_SEG = 0x9000 ', 'SS_SEG = 0x9001 '),
    ('CS_SEG = 0x0AB9 ', 'CS_SEG = 0x0ABA '),
    ('ROWS8_AT = 0xD7BA ', 'ROWS8_AT = 0xD7BE '),
    ('ROWS15_AT = 0xD7BE ', 'ROWS15_AT = 0xD7BA '),
    ('CLUB62_AT = 0xD7C2 ', 'CLUB62_AT = 0xD7C6 '),
    ('INIT_AT = 0xD7AA ', 'INIT_AT = 0xD7AE '),
    ('COUNTRY_AT = 0xD7AE ', 'COUNTRY_AT = 0xD7AA '),
    ('REC_AT = 0xD7D2 ', 'REC_AT = 0xD7CA '),
    ('FIX_AT = 0xD7CA ', 'FIX_AT = 0xD7D2 '),
    ('FORM_AT = 0xDCC0 ', 'FORM_AT = 0xDCC4 '),
    ('T12_AT = 0xD7C6 ', 'T12_AT = 0xD7C2 '),
    ('BUF = 0xDD5C ', 'BUF = 0xDD58 '),
    ("SEGMENTS = {0x4000: 'rows15', 0x5000: 'rows8',", "SEGMENTS = {0x4000: 'rows8', 0x5000: 'rows15',"),
    ("0xA000: 'init', 0xB000: 'country',", "0xA000: 'country', 0xB000: 'init',"),
    ("0xC000: 'fix', 0xD000: 'form', 0xE000: 't12'}", "0xC000: 'form', 0xD000: 'fix', 0xE000: 't12'}"),
    ("    far = name == '15FA'", "    far = name in ('15FA', '8D6F')"),
    ("    far = name == '15FA'", "    far = False"),
    ('bp = START - 2 * len(args) - (4 if far else 2) - 2', 'bp = START - 2 * len(args) - (2 if far else 2) - 2'),
    ('        ss[(at + 1) & 0xFFFF] = value >> 8 & 0xFF', '        ss[(at + 1) & 0xFFFF] = value >> 7 & 0xFF'),
    ('        return ss[at & 0xFFFF] | ss[(at + 1) & 0xFFFF] << 8', '        return ss[at & 0xFFFF]'),
    ('        return stack_word(bp + 4 + 2 * (k + (1 if far else 0)))', '        return stack_word(bp + 4 + 2 * k)'),
    ('        return (v & 0xFF) - ((v & 0x80) << 1)', '        return v & 0xFF'),
    ('        return regions[SEGMENTS[word(at + 2)]], word(at)', '        return regions[SEGMENTS[word(at + 2)]], word(at) & 0x7FFF'),
    ('        stack.extend(w & 0xFFFF for w in words)', '        stack.extend(w & 0xFF for w in words)'),
    ("        answer = queue[callee].pop(0)\n", "        answer = queue[callee].pop()\n"),
    ("            return answer[0] & 0xFFFF, answer[1]['dx'] & 0xFFFF", "            return answer[0] & 0xFFFF, answer[1]['dx'] & 0xFF"),
    ("            return answer[0] & 0xFFFF, answer[1]['dx'] & 0xFFFF", "            return answer[0] & 0xFF, answer[1]['dx'] & 0xFFFF"),
    ("        return answer & 0xFFFF, None", "        return answer & 0xFF, None"),
    ("        calls.append((callee, *stack[len(stack) - count:]))\n        del stack[len(stack) - count:]", "        calls.append((callee, *reversed(stack[len(stack) - count:])))\n        del stack[len(stack) - count:]"),
    ("        calls.append((callee, *stack[len(stack) - count:]))\n        del stack[len(stack) - count:]", "        calls.append((callee, *stack[len(stack) - count:]))\n        del stack[len(stack) - count + 1:]"),
    ("'232A:041B': 7, '1B55:44DC'", "'232A:041B': 6, '1B55:44DC'"),
    ("'26C9:0C6F': 1,", "'26C9:0C6F': 2,"),
    ("'232A:0283': 6,", "'232A:0283': 5,"),
    ("'24BC:0259': 2,", "'24BC:0259': 1,"),
    ("'1B55:5C6E': 3,", "'1B55:5C6E': 2,"),
    ("'1998:0B9E': 5,", "'1998:0B9E': 4,"),
    ("'1998:13F9': 1,", "'1998:13F9': 2,"),
    # 8D6F: the frame and the rows
    ("        buffer1, buffer2 = bp - 0x10C, bp - 0x20C", "        buffer1, buffer2 = bp - 0x20C, bp - 0x10C"),
    ("        buf_seg, buf_off = word(BUF + 2), word(BUF)", "        buf_seg, buf_off = word(BUF), word(BUF + 2)"),
    ("            return int((value + 1) / 2) & 0xFFFF", "            return (value + 1) // 2 & 0xFFFF"),
    ("            return int((value + 1) / 2) & 0xFFFF", "            return int(value / 2) & 0xFFFF"),
    ("            return 0xFFFF if value & 0x80 else 0", "            return 0"),
    ("            push(DS_SEG, (table(base, index) << 4) + 0x8A0C)", "            push(DS_SEG, (table(base, index) << 3) + 0x8A0C)"),
    ("            push(DS_SEG, (table(base, index) << 4) + 0x8A0C)", "            push(DS_SEG, (table(base, index) << 4) + 0x8A0D)"),
    ("            push(number_, p15(0xB))", "            push(p15(0xB), number_)"),
    ("            if answer & 0xFF:\n                push(CS_SEG, 0x8D6D)", "            if answer:\n                push(CS_SEG, 0x8D6D)"),
    ("                text(PRINT, col, 0x35)", "                text(PRINT, 0x35, col)"),
    ("        if a == 0:\n            return done([ax & 0xFF00 | 1])", "        if a & 0xFF == 0:\n            return done([ax & 0xFF00 | 1])"),
    ("            return done([ax & 0xFF00 | 1])", "            return done([1])"),
    ("            return done([ax & 0xFF00 | 1])", "            return done([ax | 1])"),
    ("        off8 = (base8 + (a << 3)) & 0xFFFF", "        off8 = (base8 + ((a & 0xFFF) << 3)) & 0xFFFF"),
    ("        off15 = (base15 + 15 * a) & 0xFFFF", "        off15 = (base15 + 15 * (a & 0xFFF)) & 0xFFFF"),
    ("        put(bp - 8, off8)\n        put(bp - 6, word(ROWS8_AT + 2))", "        put(bp - 8, off8 + 1)\n        put(bp - 6, word(ROWS8_AT + 2))"),
    ("        put(bp - 6, word(ROWS8_AT + 2))\n        put(bp - 0xC, off15)", "        put(bp - 6, word(ROWS8_AT))\n        put(bp - 0xC, off15)"),
    ("        put(bp - 0xC, off15)\n        put(bp - 0xA, word(ROWS15_AT + 2))", "        put(bp - 0xC, off8)\n        put(bp - 0xA, word(ROWS15_AT + 2))"),
    ("        put(bp - 0xA, word(ROWS15_AT + 2))\n\n        def p8", "        put(bp - 0xA, word(ROWS15_AT))\n\n        def p8"),
    ("            return rows8[(off8 + k) & 0xFFFF]", "            return rows8[(off8 + k) & 0x7FFF]"),
    ("            return rows15[(off15 + k) & 0xFFFF]", "            return rows15[(off15 + k) & 0x7FFF]"),
    ("            return p15(k) | p15(k + 1) << 8", "            return p15(k)"),
    ("            return p15(k) | p15(k + 1) << 8", "            return p15(k) << 8 | p15(k + 1)"),
    # the header
    ("        push(a, p8(6))\n        colour = call('1B55:724A')[0]\n        push(colour, SS_SEG, buffer1,", "        push(a, p8(7))\n        colour = call('1B55:724A')[0]\n        push(colour, SS_SEG, buffer1,"),
    ("        push(colour, SS_SEG, buffer1, a & 0xFF00 | initials[(base_init + a) & 0xFFFF])", "        push(colour, SS_SEG, buffer1, initials[(base_init + a) & 0xFFFF])"),
    ("        push(colour, SS_SEG, buffer1, a & 0xFF00 | initials[(base_init + a) & 0xFFFF])", "        push(colour, SS_SEG, buffer1, a & 0xFF00 | initials[(base_init + a + 1) & 0xFFFF])"),
    ("        push(colour, SS_SEG, buffer1, a & 0xFF00 | initials[(base_init + a) & 0xFFFF])", "        push(colour, SS_SEG, buffer1, a & 0xFF00 | countries[(base_country + a) & 0xFFFF])"),
    ("        push(2, 3, DS_SEG, BUF)\n        call(COLOUR_PRINT)\n        push(SS_SEG, buffer1, a)", "        push(2, 4, DS_SEG, BUF)\n        call(COLOUR_PRINT)\n        push(SS_SEG, buffer1, a)"),
    ("        text(PRINT, 2, 5)", "        text(PRINT_END, 2, 5)"),
    ("        push(DS_SEG, 0x13 * p8(6) + 0x8724)\n        text(PRINT, 3, 8)", "        push(DS_SEG, 0x13 * p8(7) + 0x8724)\n        text(PRINT, 3, 8)"),
    ("        push(DS_SEG, 0x13 * p8(6) + 0x8724)\n        text(PRINT, 3, 8)", "        push(DS_SEG, 0x12 * p8(6) + 0x8724)\n        text(PRINT, 3, 8)"),
    ("        push(DS_SEG, (countries[(base_country + a) & 0xFFFF] << 4) + 0x9A2C)", "        push(DS_SEG, (countries[(base_country + a) & 0xFFFF] << 3) + 0x9A2C)"),
    ("        push(DS_SEG, (countries[(base_country + a) & 0xFFFF] << 4) + 0x9A2C)", "        push(DS_SEG, (countries[(base_country + a) & 0x7FFF] << 4) + 0x9A2C)"),
    ("        number(0, p8(1), PRINT, 2, 0x17)", "        number(0, p8(2), PRINT, 2, 0x17)"),
    ("        number(0, p8(1), PRINT, 2, 0x17)", "        number(0, p8(1), PRINT_END, 2, 0x17)"),
    ("        lo, hi = call('1B55:483C')\n        number(hi, lo, PRINT, 4, 0x2F)", "        hi, lo = call('1B55:483C')\n        number(hi, lo, PRINT, 4, 0x2F)"),
    ("        lo, hi = call('1B55:483C')\n        number(hi, lo, PRINT, 4, 0x2F)", "        lo, hi = call('1B55:483C')\n        number(0, lo, PRINT, 4, 0x2F)"),
    ("        push(SS_SEG, buffer1, p15(9))", "        push(SS_SEG, buffer1, p15(8))"),
    ("        number(0, height // 12, PRINT, 4, 0x22)", "        number(0, height % 12, PRINT, 4, 0x22)"),
    ("        number(0, height % 12, PRINT_END, 4, 0x25)", "        number(0, height // 12, PRINT_END, 4, 0x25)"),
    ("        number(0, height // 12, PRINT, 4, 0x22)", "        number(0, height // 10, PRINT, 4, 0x22)"),
    ("        number(0, height % 12, PRINT_END, 4, 0x25)", "        number(0, height % 12, PRINT, 4, 0x25)"),
    ("        if p8(1) >= p8(2) + 5:", "        if p8(1) > p8(2) + 5:"),
    ("        if p8(1) >= p8(2) + 5:", "        if p8(1) >= p8(2) + 6:"),
    ("        if p8(1) >= p8(2) + 5:", "        if p8(1) >= p8(2) + 4:"),
    ("        if p8(1) >= p8(2) + 5:", "        if (p8(1) + 0x80) & 0xFF >= (p8(2) + 5 + 0x80) & 0xFF:"),
    ("            push(CS_SEG, 0x8D54)\n            text(PRINT, 0xB, 0x20)", "            push(CS_SEG, 0x8D54)\n            text(PRINT, 0xB, 0x21)"),
    # the four words and the bars
    ("        push(high(p15(6)), signed(p15(6)) & 0xFFFF, 0, 0x20)", "        push(0, p15(6), 0, 0x20)"),
    ("        push(high(p15(6)), signed(p15(6)) & 0xFFFF, 0, 0x20)", "        push(high(p15(6)), p15(6), 0, 0x20)"),
    ("        push(high(p15(6)), signed(p15(6)) & 0xFFFF, 0, 0x20)", "        push(high(p15(6)), signed(p15(6)) & 0xFFFF, 0, 0x21)"),
    ("        label(0x935B, index, 6, 0xE)", "        label(0x935B, index & 0xFF, 6, 0xE)"),
    ("        label(0x93A0, 0 if p15(8) == 0 else signed(p15(7)), 7, 0xE)", "        label(0x93A0, 0 if p15(8) == 0 else p15(7), 7, 0xE)"),
    ("        label(0x93A0, 0 if p15(8) == 0 else signed(p15(7)), 7, 0xE)", "        label(0x93A0, signed(p15(7)), 7, 0xE)"),
    ("        label(0x93A0, 0 if p15(8) == 0 else signed(p15(7)), 7, 0xE)", "        label(0x93A0, 0 if p15(8) == 0 else signed(p15(8)), 7, 0xE)"),
    ("        label(0x93C2, signed(p15(8)), 8, 0xE)", "        label(0x93C2, p15(8), 8, 0xE)"),
    ("        label(0x937C, call('1B55:4E0C')[0] & 0xFF, 9, 0xE)", "        label(0x937C, call('1B55:4E0C')[0], 9, 0xE)"),
    ("        if signed(p15(6)) < 0x20:\n            drawn(0x33A, 0x70, half(signed(p15(6))))", "        if p15(6) < 0x20:\n            drawn(0x33A, 0x70, half(signed(p15(6))))"),
    ("        if signed(p15(6)) < 0x20:\n            drawn(0x33A, 0x70, half(signed(p15(6))))", "        if signed(p15(6)) <= 0x20:\n            drawn(0x33A, 0x70, half(signed(p15(6))))"),
    ("            drawn(0x33A, 0x70, half(signed(p15(6))))", "            drawn(0x33A, 0x70, half(p15(6)))"),
    ("            drawn(0x33A, 0x70, half(signed(p15(6))))", "            drawn(0x33B, 0x70, half(signed(p15(6))))"),
    ("            push(buf_seg, buf_off + 0x3DA, 0x40, high(p15(0xE)), signed(p15(0xE)) & 0xFFFF, 0, 0x10)", "            push(buf_seg, buf_off + 0x3DA, 0x40, 0, p15(0xE), 0, 0x10)"),
    ("            push(buf_seg, buf_off + 0x3DA, 0x40, high(p15(0xE)), signed(p15(0xE)) & 0xFFFF, 0, 0x10)", "            push(buf_seg, buf_off + 0x3DA, 0x40, high(p15(0xE)), signed(p15(0xE)) & 0xFFFF, 0, 0x11)"),
    ("            push(buf_seg, buf_off + 0x3DA, 0x40, high(p15(0xE)), signed(p15(0xE)) & 0xFFFF, 0, 0x10)", "            push(buf_seg, buf_off + 0x3DA, 0x41, high(p15(0xE)), signed(p15(0xE)) & 0xFFFF, 0, 0x10)"),
    ("            drawn(0x3DA, 0x70, half(signed(p15(7))))", "            drawn(0x3DA, 0x70, half(p15(7)))"),
    ("        if p15(8) == 0:\n            push(buf_seg, buf_off + 0x3DA", "        if p15(7) == 0:\n            push(buf_seg, buf_off + 0x3DA"),
    ("        drawn(0x47A, 0x70, half(signed(p15(8))))", "        drawn(0x47A, 0x70, half(p15(8)))"),
    ("        drawn(0x47A, 0x70, half(signed(p15(8))))", "        drawn(0x47A, 0x70, half(signed(p15(7))))"),
    ("        push(buf_seg, buf_off + 0x51A, 0x70, a)\n        length = call('1B55:4E0C')[0] & 0xFF", "        push(buf_seg, buf_off + 0x51A, 0x70, a)\n        length = call('1B55:4E0C')[0]"),
    # the contract and the table rows
    ("        push(DS_SEG, p15(0xD) * 0xB + 0xBBC)", "        push(DS_SEG, p15(0xD) * 0xA + 0xBBC)"),
    ("        push(DS_SEG, p15(0xD) * 0xB + 0xBBC)", "        push(DS_SEG, p15(0xC) * 0xB + 0xBBC)"),
    ("        number(0, p15(0xC), PRINT, 0xC, 0x13)", "        number(0, p15(0xD), PRINT, 0xC, 0x13)"),
    ("        number(0, p15(4), PRINT_END, 0x14, 0x13)", "        number(0, p15(5), PRINT_END, 0x14, 0x13)"),
    ("        number(0, word15(0), PRINT_END, 0x15, 0x13)", "        number(0, p15(0), PRINT_END, 0x15, 0x13)"),
    ("        number(0, word15(0), PRINT_END, 0x15, 0x13)", "        number(0, word15(0), PRINT_END, 0x15, 0x14)"),
    ("        if p8(7) == 0:\n            for row", "        if p8(6) == 0:\n            for row"),
    ("            for row, lo in ((0x14, p15(5)), (0x15, word15(2))):", "            for row, lo in ((0x14, p15(4)), (0x15, word15(2))):"),
    ("            for row, lo in ((0x14, p15(5)), (0x15, word15(2))):", "            for row, lo in ((0x14, p15(5)), (0x15, word15(0))):"),
    ("                push(SS_SEG, buffer2, CS_SEG, 0x8D69)", "                push(SS_SEG, buffer1, CS_SEG, 0x8D69)"),
    ("                push(SS_SEG, buffer2, CS_SEG, 0x8D69)", "                push(SS_SEG, buffer2, CS_SEG, 0x8D6B)"),
    ("                push(SS_SEG, buffer1, 0, lo)\n                call(NUMBER)\n                call(APPEND)", "                push(SS_SEG, buffer1, 0, lo)\n                call(NUMBER)\n                call(COPY)"),
    ("                push(CS_SEG, 0x8D6B)\n                call(APPEND)", "                push(CS_SEG, 0x8D69)\n                call(APPEND)"),
    ("                text(PRINT_END, row, 0x1B)", "                text(PRINT, row, 0x1B)"),
    ("            number(0, p15(5), PRINT_END, 0x14, 0x1B)", "            number(0, p15(4), PRINT_END, 0x14, 0x1B)"),
    ("            number(0, word15(2), PRINT_END, 0x15, 0x1B)", "            number(0, word15(0), PRINT_END, 0x15, 0x1B)"),
    ("            number(0, word15(2), PRINT_END, 0x15, 0x1B)", "            number(0, p15(2), PRINT_END, 0x15, 0x1B)"),
    ("        push(p8(7), p15(5), p15(4), 0x14, 0x22)", "        push(p8(7), p15(4), p15(5), 0x14, 0x22)"),
    ("        push(p8(7), p15(5), p15(4), 0x14, 0x22)", "        push(p8(6), p15(5), p15(4), 0x14, 0x22)"),
    ("        push(p8(7), word15(2), word15(0), 0x15, 0x22)", "        push(p8(7), word15(0), word15(2), 0x15, 0x22)"),
    ("        push(a, 0x17, 0xA)", "        push(a, 0x17, 0xB)"),
    # the foot, the leadership, the club, the value
    ("        foot = signed(call('1B55:4E81')[0])", "        foot = call('1B55:4E81')[0] & 0xFF"),
    ("        foot = signed(call('1B55:4E81')[0])", "        foot = signed(call('1B55:4E81')[0] >> 8)"),
    ("        push(DS_SEG, 6 * foot + 0xBB0)", "        push(DS_SEG, 4 * foot + 0xBB0)"),
    ("        text(PRINT_END, 6, 0x2A)", "        text(PRINT, 6, 0x2A)"),
    ("        label(0x93E4, call('1B55:4EBF')[0], 7, 0x2A)", "        label(0x93E4, call('1B55:4EBF')[0] & 0xFF, 7, 0x2A)"),
    ("        push((leadership * 10 & 0xFFFF) >> 3)", "        push(leadership * 10 >> 3)"),
    ("        push((leadership * 10 & 0xFFFF) >> 3)", "        push((leadership * 10 & 0xFFFF) >> 2)"),
    ("        push((leadership * 10 & 0xFFFF) >> 3)", "        push((leadership * 8 & 0xFFFF) >> 3)"),
    ("        push(a)\n        call('0AB9:8B0B')", "        push(a & 0xFF)\n        call('0AB9:8B0B')"),
    ("        push(p8(0), 2, 0x20)", "        push(p8(0), 2, 0x21)"),
    ("        if p8(1) > 0x11:", "        if p8(1) >= 0x11:"),
    ("        if p8(1) > 0x11:", "        if p8(1) > 0x12:"),
    ("            push(a, p8(7))\n            colour = call('1B55:724A')[0]\n            push(colour, DS_SEG, 0x13 * p8(7) + 0x8724, 3, 0x23, DS_SEG, BUF)", "            push(a, p8(6))\n            colour = call('1B55:724A')[0]\n            push(colour, DS_SEG, 0x13 * p8(7) + 0x8724, 3, 0x23, DS_SEG, BUF)"),
    ("            push(colour, DS_SEG, 0x13 * p8(7) + 0x8724, 3, 0x23, DS_SEG, BUF)", "            push(colour, DS_SEG, 0x13 * p8(6) + 0x8724, 3, 0x23, DS_SEG, BUF)"),
    ("            push(colour, DS_SEG, 0x13 * p8(7) + 0x8724, 3, 0x23, DS_SEG, BUF)", "            push(colour, DS_SEG, 0x13 * p8(7) + 0x8724, 3, 0x22, DS_SEG, BUF)"),
    ("            push(a, p8(6))\n            colour = call('1B55:724A')[0]\n            push(colour, SS_SEG, buffer1, a)", "            push(a, p8(7))\n            colour = call('1B55:724A')[0]\n            push(colour, SS_SEG, buffer1, a)"),
    ("            lo, hi = call('1B55:485D')\n            push(hi, lo)", "            lo, hi = call('1B55:485D')\n            push(lo, hi)"),
    ("            push(0xC, 0x26, DS_SEG, BUF)", "            push(0xC, 0x25, DS_SEG, BUF)"),
    # the ticks and the tail
    ("        ds[0xDD64] = 0xE\n", "        ds[0xDD64] = 0xF\n"),
    ("        ds[0xDD65] = 0\n", "        ds[0xDD65] = 1\n"),
    ("        bit(4, 0xE)", "        bit(4, 0xF)"),
    ("        bit(8, 0xF)", "        bit(2, 0xF)"),
    ("        bit(2, 0x10)\n        if p15(8) == 0:", "        bit(3, 0x10)\n        if p15(8) == 0:"),
    ("        if p15(8) == 0:\n            push(CS_SEG, 0x8D6D)\n            text(PRINT, 0x11, 0x35)", "        if p15(8) != 0:\n            push(CS_SEG, 0x8D6D)\n            text(PRINT, 0x11, 0x35)"),
    ("            text(PRINT, 0x11, 0x35)", "            text(PRINT, 0x12, 0x35)"),
    ("        bit(3, 0x13)", "        bit(3, 0x12)"),
    ("        bit(5, 0x14)", "        bit(6, 0x14)"),
    ("        bit(6, 0x15)", "        bit(5, 0x15)"),
    ("        push(1, p15(0xB))\n        ax = call(BITS)[0]\n        if not ax & 0xFF:", "        push(1, p15(0xB))\n        ax = call(BITS)[0]\n        if ax & 0xFF:"),
    ("        if not ax & 0xFF:\n            push(DS_SEG, 0x3EB0, DS_SEG, BUF)", "        if not ax:\n            push(DS_SEG, 0x3EB0, DS_SEG, BUF)"),
    ("            push(DS_SEG, 0x3EB0, DS_SEG, BUF)", "            push(DS_SEG, 0x3EB1, DS_SEG, BUF)"),
    ("        if ds[0xD18] == 0:\n            return done([ax])", "        if ds[0xD18] != 0:\n            return done([ax])"),
    ("        shown = int(p8(0) == word(0xD6E6))\n        ax = word(shown * 10 + 0xCF5E)", "        shown = int(p8(0) == ds[0xD6E6])\n        ax = word(shown * 10 + 0xCF5E)"),
    ("        shown = int(p8(0) == word(0xD6E6))\n        ax = word(shown * 10 + 0xCF5E)", "        shown = int(p8(0) != word(0xD6E6))\n        ax = word(shown * 10 + 0xCF5E)"),
    ("        ax = word(shown * 10 + 0xCF5E)", "        ax = word(shown * 8 + 0xCF5E)"),
    ("        ax = word(shown * 10 + 0xCF5E)", "        ax = ds[shown * 10 + 0xCF5E]"),
    ("        if ax == a:\n            push(DS_SEG, 0x1D38, DS_SEG, BUF)", "        if ax & 0xFF == a & 0xFF:\n            push(DS_SEG, 0x1D38, DS_SEG, BUF)"),
    ("            push(DS_SEG, 0x1D38, DS_SEG, BUF)", "            push(DS_SEG, 0x1D39, DS_SEG, BUF)"),
    ("        if ds[0xD075] != 0:\n            return done([ax])", "        if ds[0xD075] == 0:\n            return done([ax])"),
    ("        push(a, word(CLUB62_AT + 2), word(CLUB62_AT) + 0x3E * p8(0) - 0x3E)", "        push(a, word(CLUB62_AT + 2), word(CLUB62_AT) + 0x3E * p8(0) - 0x3D)"),
    ("        push(a, word(CLUB62_AT + 2), word(CLUB62_AT) + 0x3E * p8(0) - 0x3E)", "        push(a, word(CLUB62_AT + 2), word(CLUB62_AT) + 0x3E * p8(1) - 0x3E)"),
    ("        put(bp - 4, count)\n        if count >= 0xC:", "        put(bp - 2, count)\n        if count >= 0xC:"),
    ("        if count >= 0xC:\n            push(3, p15(0xB))", "        if count > 0xC:\n            push(3, p15(0xB))"),
    ("        if count >= 0xC:\n            push(3, p15(0xB))", "        if count >= 0xB:\n            push(3, p15(0xB))"),
    ("            push(3, p15(0xB))\n            ax = call(BITS)[0]\n            if not ax & 0xFF:\n                return done([ax])", "            push(3, p15(0xB))\n            ax = call(BITS)[0]\n            if ax & 0xFF:\n                return done([ax])"),
    ("            push(3, p15(0xB))\n            ax = call(BITS)[0]", "            push(2, p15(0xB))\n            ax = call(BITS)[0]"),
    ("        push(DS_SEG, 0x6358, DS_SEG, BUF)", "        push(DS_SEG, 0x6359, DS_SEG, BUF)"),
    ("        value = word(shown * 0x28 + 2 * count + 0xD146) - 0x37 & 0xFFFF", "        value = word(shown * 0x28 + 2 * count + 0xD146) - 0x38 & 0xFFFF"),
    ("        value = word(shown * 0x28 + 2 * count + 0xD146) - 0x37 & 0xFFFF", "        value = word(shown * 0x28 + count + 0xD146) - 0x37 & 0xFFFF"),
    ("        value = word(shown * 0x28 + 2 * count + 0xD146) - 0x37 & 0xFFFF", "        value = word(shown * 0x27 + 2 * count + 0xD146) - 0x37 & 0xFFFF"),
    ("        value = word(shown * 0x28 + 2 * count + 0xD146) - 0x37 & 0xFFFF", "        value = word(shown * 0x28 + 2 * (count & 0xFF) + 0xD146) - 0x37 & 0xFFFF"),
    ("        if (value + 0x8000 & 0xFFFF) - 0x8000 > 0x1388:", "        if value > 0x1388:"),
    ("        if (value + 0x8000 & 0xFFFF) - 0x8000 > 0x1388:", "        if (value + 0x8000 & 0xFFFF) - 0x8000 >= 0x1388:"),
    ("            value = value - 0x2710 & 0xFFFF", "            value = value - 0x2711 & 0xFFFF"),
    ("            value = value - 0x2710 & 0xFFFF", "            value = value - 0x2710 & 0xFFF"),
    ("        put(bp - 2, value)\n        push(value, 0x17, 0x29)", "        put(bp - 2, value & 0xFF)\n        push(value, 0x17, 0x29)"),
    ("        push(value, 0x17, 0x29)\n        return done([call('1B55:4D0C')[0]])", "        push(value, 0x17, 0x2A)\n        return done([call('1B55:4D0C')[0]])"),
    ("        return done([call('1B55:4D0C')[0]])", "        return done([call('1B55:4D0C')[0] & 0xFF])"),
    # 15FA
    ("        week = 3 * rec[base_rec]", "        week = 2 * rec[base_rec]"),
    ("        week = 3 * rec[base_rec]", "        week = 3 * rec[(base_rec + 1) & 0xFFFF]"),
    ("        for club in range(1, 0xB1):\n            put(bp - 4, club)", "        for club in range(1, 0xB0):\n            put(bp - 4, club)"),
    ("        for club in range(1, 0xB1):\n            put(bp - 4, club)", "        for club in range(0, 0xB1):\n            put(bp - 4, club)"),
    ("            put(bp - 4, club)\n            ax = club * 0xAE & 0xFFFF", "            put(bp - 2, club)\n            ax = club * 0xAE & 0xFFFF"),
    ("            ax = club * 0xAE & 0xFFFF", "            ax = club * 0xAD & 0xFFFF"),
    ("            ax = club * 0xAE & 0xFFFF", "            ax = club * 0xAE & 0xFF"),
    ("            if calendar[(base_calendar + ax + week - 0xB0) & 0xFFFF] == 0:", "            if calendar[(base_calendar + ax + week - 0xAF) & 0xFFFF] == 0:"),
    ("            if calendar[(base_calendar + ax + week - 0xB0) & 0xFFFF] == 0:", "            if calendar[(base_calendar + ax + week - 0xB0) & 0xFFFF] != 0:"),
    ("            if calendar[(base_calendar + ax + week - 0xB0) & 0xFFFF] == 0:", "            if calendar[(base_calendar + ax + week - 0xB0) & 0x7FFF] == 0:"),
    ("                squad = (base_clubs + 0x3E * club - 0x3E) & 0xFFFF", "                squad = (base_clubs + 0x3E * club - 0x3D) & 0xFFFF"),
    ("                squad = (base_clubs + 0x3E * club - 0x3E) & 0xFFFF\n                put(bp - 8, squad)", "                squad = (base_clubs + 0x3E * club - 0x3E) & 0xFFFF\n                put(bp - 6, squad)"),
    ("                put(bp - 6, word(CLUB62_AT + 2))\n                for slot", "                put(bp - 6, word(CLUB62_AT))\n                for slot"),
    ("                for slot in range(1, 0x15):\n                    put(bp - 2, slot)", "                for slot in range(1, 0x14):\n                    put(bp - 2, slot)"),
    ("                for slot in range(1, 0x15):\n                    put(bp - 2, slot)", "                for slot in range(1, 0x16):\n                    put(bp - 2, slot)"),
    ("                for slot in range(1, 0x15):\n                    put(bp - 2, slot)", "                for slot in range(0, 0x15):\n                    put(bp - 2, slot)"),
    ("                    put(bp - 2, slot)\n                    ax = 2 * slot", "                    put(bp - 2, slot - 1)\n                    ax = 2 * slot"),
    ("                    player = clubs[(squad + ax - 2) & 0xFFFF] | clubs[(squad + ax - 1) & 0xFFFF] << 8", "                    player = clubs[(squad + ax - 2) & 0xFFFF]"),
    ("                    player = clubs[(squad + ax - 2) & 0xFFFF] | clubs[(squad + ax - 1) & 0xFFFF] << 8", "                    player = clubs[(squad + ax - 1) & 0xFFFF] | clubs[(squad + ax) & 0xFFFF] << 8"),
    ("                    if player == 0:\n                        continue", "                    if player & 0xFF == 0:\n                        continue"),
    ("                    ax = player * 15 & 0xFFFF\n                    row", "                    ax = player * 16 & 0xFFFF\n                    row"),
    ("                    ax = player * 15 & 0xFFFF\n                    row", "                    ax = player * 15 & 0xFFF\n                    row"),
    ("                    row = (base15 + ax) & 0xFFFF\n                    put(bp - 0xC, row)", "                    row = (base15 + ax) & 0xFFFF\n                    put(bp - 0xC, row + 1)"),
    ("                    put(bp - 0xA, word(ROWS15_AT + 2))\n                    if rows15", "                    put(bp - 0xA, word(ROWS15_AT))\n                    if rows15"),
    ("                    if rows15[(row + 8) & 0xFFFF] != 0:\n                        continue", "                    if rows15[(row + 7) & 0xFFFF] != 0:\n                        continue"),
    ("                    if rows15[(row + 8) & 0xFFFF] != 0:\n                        continue", "                    if rows15[(row + 8) & 0xFFFF] == 0:\n                        continue"),
    ("                    push(player)\n                    ax = call('1998:13F9')[0]", "                    push(player & 0xFF)\n                    ax = call('1998:13F9')[0]"),
    ("                    if not ax & 0xFF:\n                        continue\n                    rows15", "                    if not ax:\n                        continue\n                    rows15"),
    ("                    rows15[(row + 8) & 0xFFFF] = rows15[(row + 7) & 0xFFFF]\n", "                    rows15[(row + 8) & 0xFFFF] = rows15[(row + 6) & 0xFFFF]\n"),
    ("                    rows15[(row + 8) & 0xFFFF] = rows15[(row + 7) & 0xFFFF]\n", "                    rows15[(row + 7) & 0xFFFF] = rows15[(row + 8) & 0xFFFF]\n"),
    ("                    ax = ax & 0xFF00 | rows15[(row + 8) & 0xFFFF]", "                    ax = ax"),
    ("                    ax = ax & 0xFF00 | rows15[(row + 8) & 0xFFFF]", "                    ax = rows15[(row + 8) & 0xFFFF]"),
    ("        return done([ax, week & 0xFFFF])", "        return done([ax, week & 0xFF])"),
    ("        return done([ax, week & 0xFFFF])", "        return done([ax, 0])"),
    # 20B1
    ("        club = stack_word(frame + 6)", "        club = stack_word(frame + 4)"),
    ("        record = (base_clubs + 0x3E * club - 0x3E) & 0xFFFF\n        put(bp - 4, record)", "        record = (base_clubs + 0x3E * club - 0x3D) & 0xFFFF\n        put(bp - 4, record)"),
    ("        record = (base_clubs + 0x3E * club - 0x3E) & 0xFFFF\n        put(bp - 4, record)", "        record = (base_clubs + 0x3E * (club & 0xFF) - 0x3E) & 0xFFFF\n        put(bp - 4, record)"),
    ("        put(bp - 4, record)\n        put(bp - 2, word(CLUB62_AT + 2))", "        put(bp - 4, record + 1)\n        put(bp - 2, word(CLUB62_AT + 2))"),
    ("        put(bp - 2, word(CLUB62_AT + 2))\n        level", "        put(bp - 2, word(CLUB62_AT))\n        level"),
    ("        level = signed(clubs[(record + 0x37) & 0xFFFF]) << 2 & 0xFFFF", "        level = signed(clubs[(record + 0x36) & 0xFFFF]) << 2 & 0xFFFF"),
    ("        level = signed(clubs[(record + 0x37) & 0xFFFF]) << 2 & 0xFFFF", "        level = clubs[(record + 0x37) & 0xFFFF] << 2 & 0xFFFF"),
    ("        level = signed(clubs[(record + 0x37) & 0xFFFF]) << 2 & 0xFFFF", "        level = signed(clubs[(record + 0x37) & 0xFFFF]) << 1 & 0xFFFF"),
    ("        level = signed(clubs[(record + 0x37) & 0xFFFF]) << 2 & 0xFFFF", "        level = signed(clubs[(record + 0x37) & 0xFFFF]) << 2 & 0xFFF"),
    ("        rec[(base_rec + level + index + 0x2F) & 0xFFFF] = ss[(frame + 6) & 0xFFFF]", "        rec[(base_rec + level + index + 0x30) & 0xFFFF] = ss[(frame + 6) & 0xFFFF]"),
    ("        rec[(base_rec + level + index + 0x2F) & 0xFFFF] = ss[(frame + 6) & 0xFFFF]", "        rec[(base_rec + level + index + 0x2F) & 0xFFFF] = club & 0xFF"),
    ("        rec[(base_rec + level + index + 0x2F) & 0xFFFF] = ss[(frame + 6) & 0xFFFF]", "        rec[(base_rec + level + (index & 0xFF) + 0x2F) & 0xFFFF] = ss[(frame + 6) & 0xFFFF]"),
    ("        rec[(base_rec + level + index + 0x43) & 0xFFFF] = count & 0xFF", "        rec[(base_rec + level + index + 0x42) & 0xFFFF] = count & 0xFF"),
    ("        rec[(base_rec + level + index + 0x43) & 0xFFFF] = count & 0xFF", "        rec[(base_rec + level + index + 0x43) & 0xFFFF] = club & 0xFF"),
    ("        rec[(base_rec + level + index + 0x43) & 0xFFFF] = count & 0xFF", "        rec[(base_rec + level + index + 0x43) & 0xFFFF] = count & 0x7F"),
    ("        return done([level, index])", "        return done([level, index & 0xFF])"),
    ("        return done([level, index])", "        return done([level >> 2, index])"),
    # 223F
    ("        counter(winner, -0x21, True)\n", "        counter(winner, -0x21, False)\n"),
    ("        counter(winner, -0x1B, True)\n", "        counter(winner, -0x1B, False)\n"),
    ("        counter(winner, -0x1D, False)\n", "        counter(winner, -0x1D, True)\n"),
    ("        counter(winner, -0x1F, False)\n", "        counter(winner, -0x1F, True)\n"),
    ("        counter(loser, -0x1F, True)\n", "        counter(loser, -0x21, True)\n"),
    ("        counter(loser, -0x1D, True)\n", "        counter(loser, -0x1B, True)\n"),
    ("        counter(loser, -0x21, False)\n", "        counter(loser, -0x21, True)\n"),
    ("        counter(loser, -0x1B, False)\n", "        counter(loser, -0x1B, True)\n"),
    ("        counter(loser, -0x21, False)\n        counter(loser, -0x1B, False)\n", "        counter(loser, -0x1B, False)\n        counter(loser, -0x21, False)\n"),
    ("        counter(winner, -0x21, True)\n        counter(winner, -0x1B, True)\n        counter(winner, -0x1D, False)\n        counter(winner, -0x1F, False)\n        counter(loser, -0x1F, True)\n        counter(loser, -0x1D, True)\n", "        counter(loser, -0x1F, True)\n        counter(loser, -0x1D, True)\n        counter(winner, -0x21, True)\n        counter(winner, -0x1B, True)\n        counter(winner, -0x1D, False)\n        counter(winner, -0x1F, False)\n"),
    ("            cell = (base_form + 0x2E * club + at) & 0xFFFF", "            cell = (base_form + 0x2E * (club & 0xFF) + at) & 0xFFFF"),
    ("            cell = (base_form + 0x2E * club + at) & 0xFFFF", "            cell = (base_form + 0x2D * club + at) & 0xFFFF"),
    ("            form[cell] = (form[cell] + 1 & 0xFF) if step else 0", "            form[cell] = (form[cell] + 1) if step else 0"),
    ("            form[cell] = (form[cell] + 1 & 0xFF) if step else 0", "            form[cell] = (form[cell] + 1 & 0x7F) if step else 0"),
    ("        cell = (base12 + 12 * winner + venue - 0xB) & 0xFFFF\n        table12[cell] = table12[cell] + 1 & 0xFF", "        cell = (base12 + 12 * winner + venue - 0xA) & 0xFFFF\n        table12[cell] = table12[cell] + 1 & 0xFF"),
    ("        cell = (base12 + 12 * winner + venue - 0xB) & 0xFFFF\n        table12[cell] = table12[cell] + 1 & 0xFF", "        cell = (base12 + 12 * winner + loser_venue - 0xB) & 0xFFFF\n        table12[cell] = table12[cell] + 1 & 0xFF"),
    ("        cell = (base12 + 12 * winner + venue - 0xB) & 0xFFFF\n        table12[cell] = table12[cell] + 1 & 0xFF", "        cell = (base12 + 12 * winner + (venue & 0xFF) - 0xB) & 0xFFFF\n        table12[cell] = table12[cell] + 1 & 0xFF"),
    ("        cell = (base12 + 12 * winner + venue - 0xB) & 0xFFFF\n        table12[cell] = table12[cell] + 1 & 0xFF", "        cell = (base12 + 12 * winner + venue - 0xB) & 0xFFFF\n        table12[cell] = table12[cell] + 1 & 0x7F"),
    ("        cell = (base12 + 12 * winner - 0xB) & 0xFFFF\n        table12[cell] = table12[cell] + ds[0xDCE0] & 0xFF", "        cell = (base12 + 12 * winner - 0xC) & 0xFFFF\n        table12[cell] = table12[cell] + ds[0xDCE0] & 0xFF"),
    ("        table12[cell] = table12[cell] + ds[0xDCE0] & 0xFF", "        table12[cell] = table12[cell] + ds[0xDCE1] & 0xFF"),
    ("        table12[cell] = table12[cell] + ds[0xDCE0] & 0xFF", "        table12[cell] = table12[cell] + ds[0xDCE0]"),
    ("        cell = (base_clubs + 0x3E * winner - 9) & 0xFFFF\n        clubs[cell] = clubs[cell] + 2 & 0xFF", "        cell = (base_clubs + 0x3E * loser - 9) & 0xFFFF\n        clubs[cell] = clubs[cell] + 2 & 0xFF"),
    ("        cell = (base_clubs + 0x3E * winner - 9) & 0xFFFF\n        clubs[cell] = clubs[cell] + 2 & 0xFF", "        cell = (base_clubs + 0x3E * winner - 8) & 0xFFFF\n        clubs[cell] = clubs[cell] + 2 & 0xFF"),
    ("        clubs[cell] = clubs[cell] + 2 & 0xFF", "        clubs[cell] = clubs[cell] + 1 & 0xFF"),
    ("        clubs[cell] = clubs[cell] + 2 & 0xFF", "        clubs[cell] = clubs[cell] + 2"),
    ("        cell = (base12 + 12 * loser + loser_venue - 7) & 0xFFFF", "        cell = (base12 + 12 * loser + venue - 7) & 0xFFFF"),
    ("        cell = (base12 + 12 * loser + loser_venue - 7) & 0xFFFF", "        cell = (base12 + 12 * loser + loser_venue - 6) & 0xFFFF"),
    ("        cell = (base12 + 12 * loser + loser_venue - 7) & 0xFFFF", "        cell = (base12 + 12 * winner + loser_venue - 7) & 0xFFFF"),
    ("        return done([12 * loser & 0xFFFF, loser_venue])", "        return done([12 * winner & 0xFFFF, loser_venue])"),
    ("        return done([12 * loser & 0xFFFF, loser_venue])", "        return done([12 * loser & 0xFFFF, venue])"),
    ("        return done([12 * loser & 0xFFFF, loser_venue])", "        return done([12 * loser & 0xFF, loser_venue])"),
    ("        return match(arg(4), arg(3), arg(2), arg(1))", "        return match(arg(3), arg(4), arg(2), arg(1))"),
    ("        return match(arg(4), arg(3), arg(2), arg(1))", "        return match(arg(4), arg(3), arg(1), arg(2))"),
    ("        return setter(arg(0), arg(1), arg(2))", "        return setter(arg(0), arg(2), arg(1))"),
    ("        return setter(arg(0), arg(1), arg(2))", "        return setter(arg(2), arg(1), arg(0))"),
    ("        return panel(arg(0))", "        return panel(arg(0) & 0xFF)"),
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
