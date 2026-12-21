"""T462 (F457): `0AB9:E479`, `00D6`, `09BD`, `D29E` and `EAB6`: the listing, the rule against the routines' machine code, the record."""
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
spec = importlib.util.spec_from_file_location("t462_check", ROOT / "runs/T462/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)
RECORD = json.loads(check.RECORD.read_text())


def small_cases():
    rng = random.Random(77)
    return [check.random_case(rng) for _ in range(120)] + [named[1:] for named in check.NAMED] + check.boundary_cases()


SMALL = small_cases()
_machine = check.machine
_cache = {}


def cached_machine(*case):
    """The machine code's answer, kept (it does not depend on the model): each mutant is compared with the same runs."""
    key = repr(case)
    if key not in _cache:
        _cache[key] = _machine(*case)
    return _cache[key]


check.machine = cached_machine


def mutated_model(old, new):
    """The model module with one piece of its source replaced (the source must hold the piece once)."""
    src = (check.HERE / 'model.py').read_text()
    assert src.count(old) == 1, old
    mod = type(sys)('mutant')
    exec(compile(src.replace(old, new), 'mutant', 'exec'), mod.__dict__)
    return mod


# ---------------------------------------------------------------- the listing and the table

def test_the_listing_holds_every_pinned_routine_and_cited_line():
    assert check.listing_problems() == []


def test_pins_are_the_generated_ones():
    assert subprocess.run([sys.executable, '-B', str(check.HERE / 'gen_pins.py'), '--check']).returncode == 0


def test_the_frames_of_the_model_and_the_harness_agree():
    assert check.MODEL.FRAMES == check.ORACLE.FRAMES
    assert {name: entry[1] for name, entry in check.ORACLE.ENTRIES.items()} == {'E479': 2, '00D6': 2, '09BD': 3, 'D29E': 1, 'EAB6': 1}
    assert {at: seg for at, seg in check.ORACLE.POINTERS.items()} == {0xD7CA: check.MODEL.SEG_ROWS, 0xDD58: check.MODEL.SEG_SCREEN, 0xD7C2: check.MODEL.SEG_CLUBS,
                                                                      0xD7BA: check.MODEL.SEG_PLAYERS, 0xD7B2: check.MODEL.SEG_NAMES, 0xDD5C: check.MODEL.SEG_BUFFER}


@pytest.mark.parametrize('key', sorted(check.PINS))
def test_a_changed_routine_is_found(key):
    name = check.PINS[key][0]
    lines = check.read_listing(name).splitlines()
    head = next(i for i, l in enumerate(lines) if l.startswith(f'; ---- routine {key[0]}:{key[1]}'))
    body = next(i for i in range(head + 1, len(lines)) if lines[i][:4].isalnum() and lines[i][4:6] == '  ')
    lines[body] = lines[body][:6] + ('00' if lines[body][6:8] != '00' else '01') + lines[body][8:]
    problems = check.listing_problems(read=lambda n: '\n'.join(lines) if n == name else check.read_listing(n))
    assert problems == [f'{key[0]}:{key[1]} in {name} changed']


def test_a_missing_routine_is_found():
    assert check.listing_problems(pins={('0AB9', '9999'): ('seg_0AB9_17.asm', '0', 1)}, cited=[]) == ['0AB9:9999 is not in seg_0AB9_17.asm']


@pytest.mark.parametrize('site', check.CITED, ids=lambda s: f'{s[0]}:{s[1]}:{s[2][:12]}')
def test_a_changed_line_is_found(site):
    name, address, text = site
    assert check.listing_problems(pins={}, cited=[(name, address, text + ' ')]) != []


# ---------------------------------------------------------------- the rule against the machine code

def test_the_rule_equals_the_machine_code():
    assert check.comparison_problems() == []


def test_the_named_calls_hold():
    assert check.named_problems() == []


MUTANTS = [     # (a piece of the model's source, its replacement): each is a wrong reading, and each must be found
    ('row[at + 1] != 0 and', 'row[at + 1] == 0 and'),
    ('row[at + 2] & 0xF != 0', 'row[at + 2] & 0x1F != 0'),
    ('row[at + 2] >> 4 <= 1', 'row[at + 2] >> 4 < 1'),
    ('0xAE * b + 3 * a', '0xAE * a + 3 * b'),
    ('kept = bytes([min(text[0], 5)]) + text[1:1 + min(text[0], 5)]', 'kept = bytes([min(text[0], 4)]) + text[1:1 + min(text[0], 4)]'),
    ('if kept[0] == 2:', 'if kept[0] == 3:'),
    ("m.stub('0AB9:0060', kept[1], 0x1D, bp)", "m.stub('0AB9:0060', kept[2], 0x1D, bp)"),
    ("m.stub('0AB9:0060', kept[kept[0]], 0x23, bp)", "m.stub('0AB9:0060', kept[1], 0x23, bp)"),
    ('if index == 0xFF:', 'if index == 0xFE:'),
    ('m.ds_pstr((0x382 + 0x15 * ((index ^ 0x80) - 0x80)) & 0xFFFF)', 'm.ds_pstr((0x382 + 0x15 * index) & 0xFFFF)'),
    ('if m.gb(text + 1) == 1:', 'if m.gb(text + 1) == 2:'),
    ('for last, offset in ((1, 1), (2, 3)):', 'for last, offset in ((1, 3), (2, 1)):'),
    ('            m.concat(one, m.ss_pstr(text))\n            m.copy_max(text, m.ss_pstr(one), 0x23)', '            m.concat(one, m.ss_pstr(text))\n            m.copy_max(text, m.ss_pstr(one), 0x22)'),
    ('m.sb(text, m.gb(text) - 1)', 'm.sb(text, m.gb(text) - 2)'),
    ('m.sb(text, 0x20)\n    colour', 'm.sb(text, 0x21)\n    colour'),
    ('colour = m.b(0xD0C8 + ((m.b(entry + 5) ^ 0x80) - 0x80))', 'colour = m.b(0xD0C8 + m.b(entry + 5))'),
    ("m.stub('232A:041B', colour, SS, text, b & 0xFF, c & 0xFF, DS, 0xDD58,", "m.stub('232A:041B', colour, SS, text, c & 0xFF, b & 0xFF, DS, 0xDD58,"),
    ('    if b <= 4:', '    if b < 4:'),
    ("int(m.stub('1B55:0E7A', m.w(0xD6E4 + 2 * i)) & 0xFF == 0)", "int(m.stub('1B55:0E7A', m.w(0xD6E4 + 2 * i)) & 0xFF != 0)"),
    ('for j in range(1, 0xC):', 'for j in range(1, 0xB):'),
    ('            if player == 0:', '            if player != 0:'),
    ("elif m.stub('1B55:4F89', player) & 0xFF == 0:", "elif m.stub('1B55:4F89', player) & 0xFF != 0:"),
    ('(player << 3 & 0xFFFF) + 6)', '(player << 3 & 0xFFFF) + 5)'),
    ('if m.b(0xD18) == 0 and', 'if m.b(0xD18) != 0 and'),
    ("m.stub('1B55:4F89', player) & 0xFF != 0:\n                m.sb(flag + i, 0)", "m.stub('1B55:4F89', player) & 0xFF == 0:\n                m.sb(flag + i, 0)"),
    ('int(m.gb(bp - 2) != 0)) == 0:', 'int(m.gb(bp - 2) > 1)) == 0:'),
    ('int(m.gb(counters) > 1)) != 0:', 'int(m.gb(counters) >= 1)) != 0:'),
    ('int(m.gb(counters) == 0)) == 0))', 'int(m.gb(counters) == 1)) == 0))'),
    ('while m.gb(flag + i) != 0 and j <= 0xD:', 'while m.gb(flag + i) != 0 and j <= 0xC:'),
    ('int(m.gb(counters + j) > 3)) == 0))', 'int(m.gb(counters + j) > 4)) == 0))'),
    ('m.sb(bp - 1, int(m.gb(flag) != 0 and m.gb(flag + 1) != 0))', 'm.sb(bp - 1, int(m.gb(flag) != 0 or m.gb(flag + 1) != 0))'),
    ('m.sb(fp - 4, m.gb(bp - 0x16))', 'm.sb(fp - 4, m.gb(fp - 4))'),
    ("(i * 0x50 & 0xFFFF) // available)", "(i * 0x50 & 0xFFFF) // (available + 1))"),
    ('    if m.b(x + 0xA26A) == 0:', '    if m.b(x + 0xA26A) != 0:'),
    ("m.setb(0xD086, (m.stub('232A:076D', 4) - 1) & 0xFF)", "m.setb(0xD086, (m.stub('232A:076D', 4) - 2) & 0xFF)"),
    ('for i in range(0x51, 0xB1):', 'for i in range(0x51, 0xB0):'),
    ('            if m.gb(bp - 7) != 0:', '            if m.gb(bp - 7) == 0:'),
    ('    m.setb(0xD084, 0)\n    for at in', '    m.setb(0xD084, 1)\n    for at in'),
    ('            draw(1)', '            draw(0)'),
    ("if m.stub('24BC:0C58') & 0xFF != 0:", "if m.stub('24BC:0C58') != 0:"),
    ('0xAE * club + 3 * x + 0xFF4F + 1) == 0:', '0xAE * club + 3 * x + 0xFF4F + 2) == 0:'),
    ('room = min(text[0], 255 - old)', 'room = min(text[0], 254 - old)'),
    ('        keep = min(text[0], most)', '        keep = min(text[0], most + 1)'),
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


class MutantTimeout(BaseException):
    pass


def _timeout(signum, frame):
    raise MutantTimeout('mutant timed out')


@pytest.mark.parametrize('old,new', MUTANTS, ids=[str(i) for i in range(len(MUTANTS))])
def test_a_wrong_rule_is_found(old, new):
    signal.signal(signal.SIGALRM, _timeout)
    old_limit = resource.getrlimit(resource.RLIMIT_AS)
    resource.setrlimit(resource.RLIMIT_AS, (_mutant_cap(old_limit), old_limit[1]))      # a looping mutant fails with MemoryError, not an OOM kill
    signal.alarm(120)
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
    record['cases'][0]['calls'].append([0])
    assert check.record_problems(record) != []
    assert check.record_problems({**RECORD, 'cases': RECORD['cases'][:-1]}) == ['the record and the cases differ in number']


def test_the_check_script_refuses_to_overwrite():
    out = subprocess.run([sys.executable, '-B', str(check.HERE / 'check.py'), '--record'], capture_output=True, text=True)
    assert out.returncode == 1 and 'never overwritten' in out.stdout
