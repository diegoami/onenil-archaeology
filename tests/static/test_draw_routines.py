"""T456 (F451): `06E8:2BA1`, `1B55:535B`, `5C2F`, `5E5C` and `6170` read as machine code: the listing, the rule against the routines' machine code, the record."""
import importlib.util
import json
import random
import signal
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t456_check", ROOT / "runs/T456/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)
RECORD = json.loads(check.RECORD.read_text())


class MutantTimeout(BaseException):         # not an Exception: the checker's own `except Exception` must not swallow it
    pass


def _timeout(signum, frame):
    raise MutantTimeout('a mutant ran too long')


def small_cases():
    rng = random.Random(77)
    return [check.random_case(rng, name) for name in check.NAMES for _ in range(40)] + [n[1:4] for n in check.NAMED] + check.boundary_cases()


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


@pytest.mark.parametrize('site', check.CITED[::7] + check.CITED[-1:], ids=lambda s: f'{s[1]}')
def test_a_changed_instruction_is_found(site):
    name, address, text = site
    assert check.listing_problems(pins={}, cited=[(name, address, text + ' ')]) != []


# ---------------------------------------------------------------- the rule against the machine code

def test_the_rule_equals_the_machine_code():
    assert check.comparison_problems() == []


def test_the_named_calls_hold():
    assert check.named_problems() == []


def test_the_named_claims_set_the_state_they_name():
    """Each named call writes whole data-segment addresses (the lesson of T280)."""
    for claim, routine, args, spec in check.NAMED:
        for key in spec['ds']:
            assert 0 <= key < 0x10000, claim
    assert check.build_state('5E5C', check.call('5E5C', (), ds={0xDCE0: 9})[2])['ds'][0xDCE0] == 9


MUTANTS = [     # (a piece of the model's source, its replacement): each is a wrong reading, and each must be found
    ('P8_AT = 0xD7BA', 'P8_AT = 0xD7BE'),
    ('P15_AT = 0xD7BE', 'P15_AT = 0xD7BA'),
    ('CLUB_AT = 0xD7C2', 'CLUB_AT = 0xD7C6'),
    ('PLIST_AT = 0xD7AA', 'PLIST_AT = 0xD7AE'),
    ('CNTY_AT = 0xD7B6', 'CNTY_AT = 0xD7AE'),
    ('NAT_AT = 0xD7AE', 'NAT_AT = 0xD7B6'),
    ("SEGMENTS = {0x4000: 'p8', 0x5000: 'p15', 0x6000: 'club', 0x7000: 'plist', 0x8000: 'geo'}", "SEGMENTS = {0x4000: 'p15', 0x5000: 'p8', 0x6000: 'club', 0x7000: 'plist', 0x8000: 'geo'}"),
    ('CAPACITY = 0xA262', 'CAPACITY = 0xA263'),
    ('FORMATION = 0xD885', 'FORMATION = 0xD884'),
    ('ROWS = 0x9404', 'ROWS = 0x9405'),
    ('CLASSES = 0x12E2', 'CLASSES = 0x12E3'),
    ('RATING_BASE = 0x12CE', 'RATING_BASE = 0x12CF'),
    ('AGE_BASE = 0x1312', 'AGE_BASE = 0x1313'),
    ('DS_SEG = 0x2864', 'DS_SEG = 0x2865'),
    ('SS_SEG = 0x9000', 'SS_SEG = 0x9001'),
    ('START = 0xFFF0', 'START = 0xFFF2'),
    ('        return queue[stub].pop(0)\n', '        return queue[stub].pop(0) & 0xFF\n'),
    ('        return regions[SEGMENTS[word(at + 2)]], word(at)', '        return regions[SEGMENTS[word(at + 2)]], word(at) & 0x7FFF'),
    ('        mine = offset + 8 * args[0]', '        mine = offset + 4 * args[0]'),
    ('        mine = offset + 8 * args[0]', '        mine = offset + 8 * (args[0] & 0xFF)'),
    ("            c = ask('076D', 0xB0)", "            c = ask('076D', 0xAF)"),
    ("            c = ask('076D', 0xB0)", "            c = ask('076D', 0xB0) & 0xFF"),
    ('            if player(0) == c:', '            if player(0) == c & 0xFF:'),
    ('            if player(0) == c:', '            if player(1) == c:'),
    ('            if player(0) == c:', '            if player(0) != c:'),
    ("            if ask('0E7A', c) & 0xFF:", "            if ask('0E7A', c):"),
    ("            if ask('0E7A', c) & 0xFF:", "            if ask('0E7A', c & 0xFF) & 0xFF:"),
    ("            if ask('0E7A', c) & 0xFF:", "            if not ask('0E7A', c) & 0xFF:"),
    ('            rec = base + 0x3E * c - 0x3E', '            rec = base + 0x3E * c - 0x3F'),
    ('            rec = base + 0x3E * c - 0x3E', '            rec = base + 0x3E * (c & 0xFF) - 0x3E'),
    ('            rec = base + 0x3E * c - 0x3E', '            rec = base + 0x3D * c - 0x3E'),
    ('            level = clubs[(rec + 0x37) & 0xFFFF]', '            level = clubs[(rec + 0x36) & 0xFFFF]'),
    ('(CAPACITY + level - 0x100 * (level > 0x7F)) & 0xFFFF] < clubs[(rec + 0x32) & 0xFFFF]', '(CAPACITY + level) & 0xFFFF] < clubs[(rec + 0x32) & 0xFFFF]'),
    ('(CAPACITY + level - 0x100 * (level > 0x7F)) & 0xFFFF] < clubs[(rec + 0x32) & 0xFFFF]', '(CAPACITY + level - 0x100 * (level > 0x80)) & 0xFFFF] < clubs[(rec + 0x32) & 0xFFFF]'),
    ('(CAPACITY + level - 0x100 * (level > 0x7F)) & 0xFFFF] < clubs[(rec + 0x32) & 0xFFFF]', '(CAPACITY + level - 0x100 * (level > 0x7E)) & 0xFFFF] < clubs[(rec + 0x32) & 0xFFFF]'),
    ('(CAPACITY + level - 0x100 * (level > 0x7F)) & 0xFFFF] < clubs[(rec + 0x32) & 0xFFFF]', '(CAPACITY + level - 0x100 * (level > 0x7F)) & 0xFFFF] <= clubs[(rec + 0x32) & 0xFFFF]'),
    ('(CAPACITY + level - 0x100 * (level > 0x7F)) & 0xFFFF] < clubs[(rec + 0x32) & 0xFFFF]', '(CAPACITY + level - 0x100 * (level > 0x7F)) & 0xFFFF] > clubs[(rec + 0x32) & 0xFFFF]'),
    ('(CAPACITY + level - 0x100 * (level > 0x7F)) & 0xFFFF] < clubs[(rec + 0x32) & 0xFFFF]', '(CAPACITY + level - 0x100 * (level > 0x7F)) & 0xFFFF] < clubs[(rec + 0x33) & 0xFFFF]'),
    ('(CAPACITY + level - 0x100 * (level > 0x7F)) & 0xFFFF] < clubs[(rec + 0x32) & 0xFFFF]', '(CAPACITY + level - 0x100 * (level > 0x7F)) & 0xFFFF] < clubs[(rec + 0x31) & 0xFFFF]'),
    ('            if abs(0xB1 - clubs[(rec + 0x33) & 0xFFFF] - player(4) + 0x50) >= 12:', '            if abs(0xB1 - clubs[(rec + 0x33) & 0xFFFF] - player(4) + 0x50) >= 13:'),
    ('            if abs(0xB1 - clubs[(rec + 0x33) & 0xFFFF] - player(4) + 0x50) >= 12:', '            if abs(0xB1 - clubs[(rec + 0x33) & 0xFFFF] - player(4) + 0x50) > 12:'),
    ('            if abs(0xB1 - clubs[(rec + 0x33) & 0xFFFF] - player(4) + 0x50) >= 12:', '            if abs(0xB1 - clubs[(rec + 0x33) & 0xFFFF] - player(4) + 0x50) >= 11:'),
    ('            if abs(0xB1 - clubs[(rec + 0x33) & 0xFFFF] - player(4) + 0x50) >= 12:', '            if 0xB1 - clubs[(rec + 0x33) & 0xFFFF] - player(4) + 0x50 >= 12:'),
    ('            if abs(0xB1 - clubs[(rec + 0x33) & 0xFFFF] - player(4) + 0x50) >= 12:', '            if abs(0xB1 - clubs[(rec + 0x33) & 0xFFFF] - player(4) + 0x50) < 12:'),
    ('            if abs(0xB1 - clubs[(rec + 0x33) & 0xFFFF] - player(4) + 0x50) >= 12:', '            if abs(0xB0 - clubs[(rec + 0x33) & 0xFFFF] - player(4) + 0x50) >= 12:'),
    ('            if abs(0xB1 - clubs[(rec + 0x33) & 0xFFFF] - player(4) + 0x50) >= 12:', '            if abs(0xB2 - clubs[(rec + 0x33) & 0xFFFF] - player(4) + 0x50) >= 12:'),
    ('            if abs(0xB1 - clubs[(rec + 0x33) & 0xFFFF] - player(4) + 0x50) >= 12:', '            if abs(0xB1 - clubs[(rec + 0x33) & 0xFFFF] - player(4) + 0x51) >= 12:'),
    ('            if abs(0xB1 - clubs[(rec + 0x33) & 0xFFFF] - player(4) + 0x50) >= 12:', '            if abs(0xB1 - clubs[(rec + 0x33) & 0xFFFF] - player(4) + 0x4F) >= 12:'),
    ('            if abs(0xB1 - clubs[(rec + 0x33) & 0xFFFF] - player(4) + 0x50) >= 12:', '            if abs(0xB1 - clubs[(rec + 0x33) & 0xFFFF] - player(3) + 0x50) >= 12:'),
    ('            if abs(0xB1 - clubs[(rec + 0x33) & 0xFFFF] - player(4) + 0x50) >= 12:', '            if abs(0xB1 - clubs[(rec + 0x34) & 0xFFFF] - player(4) + 0x50) >= 12:'),
    ('            row = ROWS + 14 * ds[(FORMATION + c) & 0xFFFF]', '            row = ROWS + 13 * ds[(FORMATION + c) & 0xFFFF]'),
    ('            row = ROWS + 14 * ds[(FORMATION + c) & 0xFFFF]', '            row = ROWS + 14 * ds[(FORMATION + c + 1) & 0xFFFF]'),
    ('            row = ROWS + 14 * ds[(FORMATION + c) & 0xFFFF]', '            row = ROWS + 14 * ds[(FORMATION + (c & 0xFF)) & 0xFFFF]'),
    ('            stale = c & 0xFF00\n', '            stale = 0\n'),
    ('            stale = c & 0xFF00\n', '            stale = c & 0x7F00\n'),
    ('            country = geo[(home + c - 1) & 0xFFFF]', '            country = geo[(home + c) & 0xFFFF]'),
    ('            country = geo[(home + c - 1) & 0xFFFF]', '            country = geo[(home + (c & 0xFF) - 1) & 0xFFFF]'),
    ('            if geo[(home + player(0) - 1) & 0xFFFF] != country and nationality', '            if geo[(home + player(0)) & 0xFFFF] != country and nationality'),
    ('            if geo[(home + player(0) - 1) & 0xFFFF] != country and nationality', '            if geo[(home + player(0) - 1) & 0xFFFF] != country or nationality'),
    ('            if geo[(home + player(0) - 1) & 0xFFFF] != country and nationality', '            if geo[(home + player(1) - 1) & 0xFFFF] != country and nationality'),
    ('[(born + args[0]) & 0xFFFF] != country:', '[(born + (args[0] & 0xFF)) & 0xFFFF] != country:'),
    ('[(born + args[0]) & 0xFFFF] != country:', '[(born + args[0] + 1) & 0xFFFF] != country:'),
    ('[(born + args[0]) & 0xFFFF] != country:', '[(born + args[0]) & 0xFFFF] == country:'),
    ("                answer = ask('0D1C', 10)", "                answer = ask('0D1C', 9)"),
    ('                if not answer & 0xFF:', '                if not answer:'),
    ('                if not answer & 0xFF:', '                if answer & 0xFF:'),
    ('                stale = answer & 0xFF00', '                stale = 0'),
    ('                stale = answer & 0xFF00', '                stale = c & 0xFF00'),
    ('            buffer = START - 6 - 0x110', '            buffer = START - 4 - 0x110'),
    ("            call('0C6F', SS_SEG, buffer, stale | player(7))", "            call('0C6F', SS_SEG, buffer, stale | player(6))"),
    ("            call('0C6F', SS_SEG, buffer, stale | player(7))", "            call('0C6F', SS_SEG, buffer, player(7))"),
    ("            call('0C6F', SS_SEG, buffer, stale | player(7))", "            call('0C6F', buffer, SS_SEG, stale | player(7))"),
    ("            if not ask('2B23', c, player(7)) & 0xFF:", "            if not ask('2B23', c, player(7)):"),
    ("            if not ask('2B23', c, player(7)) & 0xFF:", "            if not ask('2B23', player(7), c) & 0xFF:"),
    ("            if not ask('2B23', c, player(7)) & 0xFF:", "            if not ask('2B23', c & 0xFF, player(7)) & 0xFF:"),
    ("            if not ask('2B23', c, player(7)) & 0xFF:", "            if not ask('2B23', c, player(7) | stale) & 0xFF:"),
    ('            return c\n', '            return c & 0xFF\n'),
    ("        draw = ask('076D', count)", "        draw = ask('076D', count + 1)"),
    ('        value = draw & 0xFF00 | ds[(CLASSES + draw) & 0xFFFF]', '        value = ds[(CLASSES + draw) & 0xFFFF]'),
    ('        value = draw & 0xFF00 | ds[(CLASSES + draw) & 0xFFFF]', '        value = draw & 0xFF00 | ds[(CLASSES + draw) & 0xFFFF] & 0x7F'),
    ('        value = draw & 0xFF00 | ds[(CLASSES + draw) & 0xFFFF]', '        value = draw & 0xFF00 | ds[(CLASSES + draw & 0xFF) & 0xFFFF]'),
    ('        value = draw & 0xFF00 | ds[(CLASSES + draw) & 0xFFFF]', '        value = draw & 0xFF00 | ds[(CLASSES + draw - 1) & 0xFFFF]'),
    ('        value = draw & 0xFF00 | ds[(CLASSES + draw) & 0xFFFF]', '        value = draw & 0x7F00 | ds[(CLASSES + draw) & 0xFFFF]'),
    ('        at = offset + 15 * args[0]', '        at = offset + 16 * args[0]'),
    ('        at = offset + 15 * args[0]', '        at = offset + 15 * (args[0] & 0xFF)'),
    ("        extra[(at + 6) & 0xFFFF] = ask('076D', 0x20) & 0xFF", "        extra[(at + 6) & 0xFFFF] = ask('076D', 0x1F) & 0xFF"),
    ("        extra[(at + 6) & 0xFFFF] = ask('076D', 0x20) & 0xFF", "        extra[(at + 6) & 0xFFFF] = ask('076D', 0x20) & 0x7F"),
    ("        extra[(at + 6) & 0xFFFF] = ask('076D', 0x20) & 0xFF", "        extra[(at + 5) & 0xFFFF] = ask('076D', 0x20) & 0xFF"),
    ("        extra[(at + 7) & 0xFFFF] = (ask('076D', 0x10) + 8) & 0xFF", "        extra[(at + 7) & 0xFFFF] = (ask('076D', 0x10) + 9) & 0xFF"),
    ("        extra[(at + 7) & 0xFFFF] = (ask('076D', 0x10) + 8) & 0xFF", "        extra[(at + 7) & 0xFFFF] = (ask('076D', 0x11) + 8) & 0xFF"),
    ("        extra[(at + 7) & 0xFFFF] = (ask('076D', 0x10) + 8) & 0xFF", "        extra[(at + 7) & 0xFFFF] = ask('076D', 0x10) & 0xFF"),
    ("        extra[(at + 7) & 0xFFFF] = (ask('076D', 0x10) + 8) & 0xFF", "        extra[(at + 7) & 0xFFFF] = (ask('076D', 0x10) + 8) & 0x7F"),
    ('        extra[(at + 8) & 0xFFFF] = extra[(at + 7) & 0xFFFF]', '        extra[(at + 9) & 0xFFFF] = extra[(at + 7) & 0xFFFF]'),
    ('        extra[(at + 8) & 0xFFFF] = extra[(at + 7) & 0xFFFF]', '        extra[(at + 8) & 0xFFFF] = extra[(at + 6) & 0xFFFF]'),
    ('        at = offset + 8 * args[0]\n        raised', '        at = offset + 8 * (args[0] & 0xFF)\n        raised'),
    ("        raised = ask('076D', 3)", "        raised = ask('076D', 2)"),
    ("        lowered = ask('076D', 3)", "        lowered = ask('076D', 4)"),
    ('        base = ds[RATING_BASE + (players[(at + 7) & 0xFFFF] == 0)]', '        base = ds[RATING_BASE + (players[(at + 7) & 0xFFFF] == 1)]'),
    ('        base = ds[RATING_BASE + (players[(at + 7) & 0xFFFF] == 0)]', '        base = ds[RATING_BASE + (players[(at + 6) & 0xFFFF] == 0)]'),
    ('        base = ds[RATING_BASE + (players[(at + 7) & 0xFFFF] == 0)]', '        base = ds[RATING_BASE]'),
    ('        base = ds[RATING_BASE + (players[(at + 7) & 0xFFFF] == 0)]', '        base = ds[RATING_BASE + (players[(at + 7) & 0xFFFF] > 0)]'),
    ('        players[(at + 2) & 0xFFFF] = (base + lowered - raised) & 0xFF', '        players[(at + 2) & 0xFFFF] = (base + raised - lowered) & 0xFF'),
    ('        players[(at + 2) & 0xFFFF] = (base + lowered - raised) & 0xFF', '        players[(at + 2) & 0xFFFF] = (base + lowered - raised) & 0x7F'),
    ('        players[(at + 2) & 0xFFFF] = (base + lowered - raised) & 0xFF', '        players[(at + 3) & 0xFFFF] = (base + lowered - raised) & 0xFF'),
    ('        players[(at + 2) & 0xFFFF] = max(players[(at + 2) & 0xFFFF], players[(at + 1) & 0xFFFF] - 6)', '        players[(at + 2) & 0xFFFF] = max(players[(at + 2) & 0xFFFF], players[(at + 1) & 0xFFFF] - 5)'),
    ('        players[(at + 2) & 0xFFFF] = max(players[(at + 2) & 0xFFFF], players[(at + 1) & 0xFFFF] - 6)', '        players[(at + 2) & 0xFFFF] = max(players[(at + 2) & 0xFFFF], players[(at + 1) & 0xFFFF] - 7)'),
    ('        players[(at + 2) & 0xFFFF] = max(players[(at + 2) & 0xFFFF], players[(at + 1) & 0xFFFF] - 6)', '        players[(at + 2) & 0xFFFF] = min(players[(at + 2) & 0xFFFF], players[(at + 1) & 0xFFFF] - 6)'),
    ('        players[(at + 2) & 0xFFFF] = max(players[(at + 2) & 0xFFFF], players[(at + 1) & 0xFFFF] - 6)', '        players[(at + 2) & 0xFFFF] = max(players[(at + 2) & 0xFFFF], players[(at + 3) & 0xFFFF] - 6)'),
    ('        players[(at + 2) & 0xFFFF] = max(players[(at + 2) & 0xFFFF], players[(at + 1) & 0xFFFF] - 6)', '        players[(at + 2) & 0xFFFF] = max(players[(at + 3) & 0xFFFF], players[(at + 1) & 0xFFFF] - 6)'),
    ("        identity = ask('5B7E', club)", "        identity = ask('5B7E', slot)"),
    ("        classes[(offset + identity) & 0xFFFF] = ask('5E5C') & 0xFF", "        classes[(offset + identity) & 0xFFFF] = ask('5E5C')"),
    ("        classes[(offset + identity) & 0xFFFF] = ask('5E5C') & 0xFF", "        classes[(offset + identity) & 0xFFFF] = ask('5E5C') & 0x7F"),
    ("        classes[(offset + identity) & 0xFFFF] = ask('5E5C') & 0xFF", "        classes[(offset + identity + 1) & 0xFFFF] = ask('5E5C') & 0xFF"),
    ("        classes[(offset + identity) & 0xFFFF] = ask('5E5C') & 0xFF", "        classes[(offset + (identity & 0xFF)) & 0xFFFF] = ask('5E5C') & 0xFF"),
    ('        mine = offset + 8 * identity', '        mine = offset + 8 * (identity & 0xFFF)'),
    ('        mine = offset + 8 * identity', '        mine = offset + 7 * identity'),
    ("        call('0222', word(P8_AT + 2), mine & 0xFFFF, 8, 0)", "        call('0222', word(P8_AT + 2), mine & 0xFFFF, 0, 8)"),
    ("        call('0222', word(P8_AT + 2), mine & 0xFFFF, 8, 0)", "        call('0222', word(P8_AT + 2), mine, 8, 0)"),
    ("        call('0222', word(P8_AT + 2), mine & 0xFFFF, 8, 0)", "        call('0222', mine & 0xFFFF, word(P8_AT + 2), 8, 0)"),
    ("        call('0222', word(P8_AT + 2), mine & 0xFFFF, 8, 0)", "        call('0222', word(P8_AT + 2), mine & 0xFFFF, 7, 0)"),
    ("        call('0222', word(P15_AT + 2), (word(P15_AT) + 15 * identity) & 0xFFFF, 0xF, 0)", "        call('0222', word(P15_AT + 2), (word(P15_AT) + 15 * identity), 0xF, 0)"),
    ("        call('0222', word(P15_AT + 2), (word(P15_AT) + 15 * identity) & 0xFFFF, 0xF, 0)", "        call('0222', word(P15_AT + 2), (word(P15_AT) + 16 * identity) & 0xFFFF, 0xF, 0)"),
    ("        call('0222', word(P15_AT + 2), (word(P15_AT) + 15 * identity) & 0xFFFF, 0xF, 0)", "        call('0222', word(P15_AT + 2), (word(P15_AT) + 15 * identity) & 0xFFFF, 0xE, 0)"),
    ("        call('0222', word(P15_AT + 2), (word(P15_AT) + 15 * identity) & 0xFFFF, 0xF, 0)", "        call('0222', word(P8_AT + 2), (word(P15_AT) + 15 * identity) & 0xFFFF, 0xF, 0)"),
    ("        call('0222', word(P15_AT + 2), (word(P15_AT) + 15 * identity) & 0xFFFF, 0xF, 0)", "        call('0222', word(P15_AT + 2), (word(P15_AT) + 15 * identity) & 0xFFFF, 0xF, 1)"),
    ('        at = base + 0x3E * club - 0x3E + 2 * slot - 2', '        at = base + 0x3E * club - 0x3E + 2 * slot'),
    ('        at = base + 0x3E * club - 0x3E + 2 * slot - 2', '        at = base + 0x3E * club - 0x3E + slot - 2'),
    ('        at = base + 0x3E * club - 0x3E + 2 * slot - 2', '        at = base + 0x3E * club - 0x3E + 2 * (slot & 0xFF) - 2'),
    ('        at = base + 0x3E * club - 0x3E + 2 * slot - 2', '        at = base + 0x3E * (club & 0xFF) - 0x3E + 2 * slot - 2'),
    ('        at = base + 0x3E * club - 0x3E + 2 * slot - 2', '        at = base + 0x3E * club - 0x3F + 2 * slot - 2'),
    ('        clubs[at & 0xFFFF] = identity & 0xFF\n', '        clubs[at & 0xFFFF] = identity & 0x7F\n'),
    ('        clubs[(at + 1) & 0xFFFF] = identity >> 8 & 0xFF', '        clubs[(at + 1) & 0xFFFF] = identity >> 7 & 0xFF'),
    ('        clubs[(at + 1) & 0xFFFF] = identity >> 8 & 0xFF', '        clubs[(at + 2) & 0xFFFF] = identity >> 8 & 0xFF'),
    ('        clubs[(at + 1) & 0xFFFF] = identity >> 8 & 0xFF', '        clubs[(at + 1) & 0xFFFF] = identity >> 8 & 0x7F'),
    ('        players[mine & 0xFFFF] = club & 0xFF', '        players[mine & 0xFFFF] = club & 0x7F'),
    ('        players[mine & 0xFFFF] = club & 0xFF', '        players[mine & 0xFFFF] = slot & 0xFF'),
    ('        players[(mine + 7) & 0xFFFF] = position & 0xFF', '        players[(mine + 7) & 0xFFFF] = position & 0x7F'),
    ('        players[(mine + 6) & 0xFFFF] = position & 0xFF', '        players[(mine + 6) & 0xFFFF] = position & 0x7F'),
    ('        players[(mine + 6) & 0xFFFF] = position & 0xFF', '        players[(mine + 5) & 0xFFFF] = position & 0xFF'),
    ("        players[(mine + 5) & 0xFFFF] = ask('076D', 0x10) & 0xFF", "        players[(mine + 5) & 0xFFFF] = ask('076D', 0xF) & 0xFF"),
    ("        players[(mine + 5) & 0xFFFF] = ask('076D', 0x10) & 0xFF", "        players[(mine + 5) & 0xFFFF] = ask('076D', 0x10) & 0x7F"),
    ("        older = ask('076D', 3)\n        younger = ask('076D', 2)", "        younger = ask('076D', 3)\n        older = ask('076D', 2)"),
    ("        older = ask('076D', 3)", "        older = ask('076D', 4)"),
    ("        younger = ask('076D', 2)", "        younger = ask('076D', 3)"),
    ('(ds[AGE_BASE + (position & 0xFF == 0)] + younger - older) & 0xFF', '(ds[AGE_BASE + (position & 0xFF == 0)] + older - younger) & 0xFF'),
    ('(ds[AGE_BASE + (position & 0xFF == 0)] + younger - older) & 0xFF', '(ds[AGE_BASE + (position == 0)] + younger - older) & 0xFF'),
    ('(ds[AGE_BASE + (position & 0xFF == 0)] + younger - older) & 0xFF', '(ds[AGE_BASE + (position & 0xFF == 1)] + younger - older) & 0xFF'),
    ('(ds[AGE_BASE + (position & 0xFF == 0)] + younger - older) & 0xFF', '(ds[AGE_BASE + (position & 0xF == 0)] + younger - older) & 0xFF'),
    ('(ds[AGE_BASE + (position & 0xFF == 0)] + younger - older) & 0xFF', '(ds[AGE_BASE + (position & 0xFF == 0)] + younger - older) & 0x7F'),
    ('(ds[AGE_BASE + (position & 0xFF == 0)] + younger - older) & 0xFF', '(ds[AGE_BASE] + younger - older) & 0xFF'),
    ("        call('535B', identity)\n", "        call('535B', club)\n"),
    ("        call('535B', identity)\n        players", '        players'),
    ('(0xB0 - clubs[(base + 0x3E * club - 0xB) & 0xFFFF] + 0x50) & 0xFF', '(0xB0 - clubs[(base + 0x3E * club - 0xA) & 0xFFFF] + 0x50) & 0xFF'),
    ('(0xB0 - clubs[(base + 0x3E * club - 0xB) & 0xFFFF] + 0x50) & 0xFF', '(0xB1 - clubs[(base + 0x3E * club - 0xB) & 0xFFFF] + 0x50) & 0xFF'),
    ('(0xB0 - clubs[(base + 0x3E * club - 0xB) & 0xFFFF] + 0x50) & 0xFF', '(0xB0 - clubs[(base + 0x3E * club - 0xB) & 0xFFFF] + 0x51) & 0xFF'),
    ('(0xB0 - clubs[(base + 0x3E * club - 0xB) & 0xFFFF] + 0x50) & 0xFF', '(0xB0 - clubs[(base + 0x3E * club - 0xB) & 0xFFFF] + 0x50) & 0x7F'),
    ('(0xB0 - clubs[(base + 0x3E * club - 0xB) & 0xFFFF] + 0x50) & 0xFF', '(0xB0 - clubs[(base + 0x3E * club - 0xC) & 0xFFFF] + 0x50) & 0xFF'),
    ('(0xB0 - clubs[(base + 0x3E * club - 0xB) & 0xFFFF] + 0x50) & 0xFF', '(0xB0 - clubs[(base + 0x3E * (club & 0xFF) - 0xB) & 0xFFFF] + 0x50) & 0xFF'),
    ("        call('5284', identity)\n        call('5C2F', identity)", "        call('5C2F', identity)\n        call('5284', identity)"),
    ("        call('5C2F', identity)\n        call('6557', identity)", "        call('6557', identity)\n        call('5C2F', identity)"),
    ("        call('6557', identity)\n        call('53FB', identity)", "        call('53FB', identity)\n        call('6557', identity)"),
    ("        call('5284', identity)\n", "        call('5284', identity & 0xFF)\n"),
    ("        call('53FB', identity)", "        call('53FB', club)"),
    ("        call('6557', identity)\n", "        call('6557', slot)\n"),
    ("        call('5C2F', identity)\n", "        call('5C2F', identity + 1)\n"),
    ("    return value, calls, {'ds'", "    return 0, calls, {'ds'"),
]


@pytest.mark.parametrize('old,new', MUTANTS, ids=[str(i) for i in range(len(MUTANTS))])
def test_a_wrong_rule_is_found(old, new):
    signal.signal(signal.SIGALRM, _timeout)
    signal.alarm(40)                        # a wrong reading may loop for ever: that too is a rule found wrong
    try:
        found = check.comparison_problems(model=mutated_model(old, new), cases=SMALL) != []
    except MutantTimeout:
        found = True
    finally:
        signal.alarm(0)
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
