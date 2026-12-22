"""T400 (F395): the match event steps `0AB9:6849` and `0AB9:6CCE`: the listing, the rule against the routines' machine code, the record."""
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
spec = importlib.util.spec_from_file_location("t400_check", ROOT / "runs/T400/check.py")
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
    assert check.build_state(check.call('6CCE', (1,), ds={0xDCE0: 9})[2])['ds'][0xDCE0] == 9


MUTANTS = [     # (a piece of the model's source, its replacement): each is a wrong reading, and each must be found
    ('PLAYERS = 0x20', 'PLAYERS = 0x21'),
    ('CLUBS = 0x40', 'CLUBS = 0x41'),
    ('CLUBS_SEG = 0x5400', 'CLUBS_SEG = 0x5401'),
    ('CLUB_SIZE = 0x3E', 'CLUB_SIZE = 0x3D'),
    ('PLAYER_GROUP = 0', 'PLAYER_GROUP = 1'),
    ('PLAYER_KIND = 6', 'PLAYER_KIND = 5'),
    ('EVENT_PLAYER = 0xE', 'EVENT_PLAYER = 0xD'),
    ('EVENT_SIDE = 7', 'EVENT_SIDE = 6'),
    ('STRIKES = 0xD0B4', 'STRIKES = 0xD0B5'),
    ('TALLY = 0xD0DB', 'TALLY = 0xD0DC'),
    ('LIMIT = 5', 'LIMIT = 4'),
    ('LIMIT = 5', 'LIMIT = 6'),
    ('FLAG = 0xD6E2', 'FLAG = 0xD6E3'),
    ('SIDE_FLAGS = 0xD6E0', 'SIDE_FLAGS = 0xD6E1'),
    ('EVENT_RECORDS = 0xCCEF', 'EVENT_RECORDS = 0xCCF0'),
    ('EVENT_SIZE = 0x19', 'EVENT_SIZE = 0x18'),
    ('CURRENT_EVENT = 0xD0A0', 'CURRENT_EVENT = 0xD0A1'),
    ('EVENT_PLAYER_AT = 0xCCFD', 'EVENT_PLAYER_AT = 0xCCFE'),
    ('TALLY_B = 0xD0D8', 'TALLY_B = 0xD0D9'),
    ('CURRENT = 0xCF46', 'CURRENT = 0xCF47'),
    ('FIRST_HALF = 0xC', 'FIRST_HALF = 0xB'),
    ('FIRST_HALF = 0xC', 'FIRST_HALF = 0xD'),
    ("        if not helper('1CA1', *pointer) & 0xFF:", "        if helper('1CA1', *pointer) & 0xFF:"),
    ("        if not helper('1CA1', *pointer) & 0xFF:", "        if not helper('1CA1', *pointer):"),
    ("            if helper('6489', helper('1CBB', *pointer)) & 0xFF:", "            if not helper('6489', helper('1CBB', *pointer)) & 0xFF:"),
    ("            if helper('6489', helper('1CBB', *pointer)) & 0xFF:", "            if helper('6489', 0) & 0xFF:"),
    ("                helper('1E28', 0x34, *pointer)", "                helper('1E28', 0x35, *pointer)"),
    ("                helper('1394', field_word(EVENT_PLAYER))", "                helper('1394', field(EVENT_PLAYER))"),
    ("                helper('6305', field(EVENT_SIDE))", "                helper('6305', field_word(EVENT_SIDE))"),
    ("                helper('67D0', 0xFFFE, 1, *pointer)", "                helper('67D0', 0xFFFF, 1, *pointer)"),
    ("                helper('67D0', 0xFFFE, 1, *pointer)", "                helper('67D0', 0xFFFE, 0, *pointer)"),
    ('                if word(STRIKES) < LIMIT:', '                if word(STRIKES) <= LIMIT:'),
    ('                if word(STRIKES) < LIMIT:', '                if byte(STRIKES) < LIMIT:'),
    ("                side = signed(helper('1CBB', *pointer) & 0xFF)", "                side = helper('1CBB', *pointer) & 0xFF"),
    ("                side = signed(helper('1CBB', *pointer) & 0xFF)", "                side = signed(helper('1CBB', *pointer) & 0x7F)"),
    ('                ds[(TALLY + 10 * side) & 0xFFFF] = (byte(TALLY + 10 * side) + 1) & 0xFF', '                ds[(TALLY + 10 * side) & 0xFFFF] = (byte(TALLY + 10 * side) + 2) & 0xFF'),
    ('                number = field_word(EVENT_PLAYER)', '                number = field(EVENT_PLAYER)'),
    ("                if not helper('0E7A', club) & 0xFF:", "                if helper('0E7A', club) & 0xFF:"),
    ("                if not helper('0E7A', club) & 0xFF:", "                if not helper('0E7A', club):"),
    ("helper('A94B', CLUBS_SEG, (CLUBS + CLUB_SIZE * club - CLUB_SIZE) & 0xFFFF, field(EVENT_SIDE), helper('1CBB', *pointer), 1)", "helper('A94B', CLUBS_SEG, (CLUBS + CLUB_SIZE * club - CLUB_SIZE) & 0xFFFF, field(EVENT_SIDE), helper('1CBB', *pointer), 0)"),
    ("helper('A94B', CLUBS_SEG, (CLUBS + CLUB_SIZE * club - CLUB_SIZE) & 0xFFFF, field(EVENT_SIDE), helper('1CBB', *pointer), 1)", "helper('A94B', CLUBS_SEG, (CLUBS + CLUB_SIZE * club) & 0xFFFF, field(EVENT_SIDE), helper('1CBB', *pointer), 1)"),
    ("helper('A94B', CLUBS_SEG, (CLUBS + CLUB_SIZE * club - CLUB_SIZE) & 0xFFFF, field(EVENT_SIDE), helper('1CBB', *pointer), 1)", "helper('A94B', CLUBS_SEG, (CLUBS + CLUB_SIZE * club - CLUB_SIZE) & 0xFFFF, field(EVENT_SIDE), 0, 1)"),
    ("                elif not player(number, PLAYER_KIND) or byte(SIDE_FLAGS + signed(helper('1CBB', *pointer) & 0xFF)):", "                elif player(number, PLAYER_KIND) or byte(SIDE_FLAGS + signed(helper('1CBB', *pointer) & 0xFF)):"),
    ("                elif not player(number, PLAYER_KIND) or byte(SIDE_FLAGS + signed(helper('1CBB', *pointer) & 0xFF)):", "                elif not player(number, PLAYER_KIND) and byte(SIDE_FLAGS + signed(helper('1CBB', *pointer) & 0xFF)):"),
    ("byte(SIDE_FLAGS + signed(helper('1CBB', *pointer) & 0xFF))", "byte(SIDE_FLAGS + (helper('1CBB', *pointer) & 0xFF))"),
    ('        ds[CURRENT_EVENT] = number & 0xFF', '        ds[CURRENT_EVENT] = number & 0x7F'),
    ("        if helper('20F5', word(event), 0x2864, event) & 0xFF and helper('0D3F') & 0xFF:", "        if helper('20F5', word(event), 0x2864, event) & 0xFF or helper('0D3F') & 0xFF:"),
    ("        if helper('20F5', word(event), 0x2864, event) & 0xFF and helper('0D3F') & 0xFF:", "        if helper('20F5', word(event), 0x2864, event) & 0xFF and not helper('0D3F') & 0xFF:"),
    ("        helper('1DB7', 0x37)", "        helper('1DB7', 0x35)"),
    ("        helper('1DE2', 0x35)", "        helper('1DE2', 0x37)"),
    ("        helper('6935', 1)", "        helper('6935', 0)"),
    ('        at = TALLY_B + 10 * int(byte(CURRENT_EVENT) < FIRST_HALF)', '        at = TALLY_B + 10 * int(byte(CURRENT_EVENT) >= FIRST_HALF)'),
    ('        ds[at] = (ds[at] + 1) & 0xFF', '        ds[at] = (ds[at] + 1) & 0x7F'),
    ("        done = helper('20F5', word(CURRENT), 0x2864, event) & 0xFF", "        done = helper('20F5', byte(CURRENT), 0x2864, event) & 0xFF"),
    ("        done = helper('20F5', word(CURRENT), 0x2864, event) & 0xFF", "        done = helper('20F5', word(CURRENT), 0x2864, event)"),
    ("        helper('69B8')\n", "        helper('69B8')\n        helper('69B8')\n"),
    ('            number = word(EVENT_PLAYER_AT + EVENT_SIZE * byte(CURRENT_EVENT))', '            number = byte(EVENT_PLAYER_AT + EVENT_SIZE * byte(CURRENT_EVENT))'),
    ("            if not helper('0E7A', player(number, PLAYER_GROUP)) & 0xFF:", "            if helper('0E7A', player(number, PLAYER_GROUP)) & 0xFF:"),
    ("                helper('53C6', number)", "                helper('53C6', number + 1)"),
    ("            helper('5A56')", "            helper('5B21')"),
    ("            helper('5B21')\n    else:", "            helper('5A56')\n    else:"),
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
