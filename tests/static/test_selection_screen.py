"""T377 (F372): the match engine's human selection screen `0AB9:7EF0`: the listing, the tables, the rule against the
routines' machine code, the record."""
import importlib.util
import json
import random
import resource
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t377_check", ROOT / "runs/T377/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)
RECORD = json.loads(check.RECORD.read_text())


def small_cases():
    cases = []
    for seed, count in check.FUZZ:
        rng = random.Random(seed)
        cases += [check.random_case(rng) for _ in range(count)]
    return cases + [named[1:] for named in check.NAMED] + check.boundary_cases()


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
    assert problems == [f'{key[0]}:{key[1]} in {name} changed']


def test_a_missing_routine_is_found():
    assert check.listing_problems(pins={('0AB9', '9999'): ('seg_0AB9_03.asm', '0', 1)}, cited=[]) == ['0AB9:9999 is not in seg_0AB9_03.asm']


@pytest.mark.parametrize('site', check.CITED, ids=lambda s: f'{s[0]}:{s[1]}')
def test_a_changed_instruction_is_found(site):
    name, address, text = site
    assert check.listing_problems(pins={}, cited=[(name, address, text + ' ')]) != []


# ---------------------------------------------------------------- the rule against the machine code

def test_the_rule_equals_the_machine_code():
    assert check.comparison_problems() == []


def test_the_named_calls_hold():
    assert check.named_problems() == []


MUTANTS = [     # (a piece of the model's source, its replacement): each is a wrong reading, and each must be found
    ('DS_SEG, SPARE_SEG = 0x2864, 0x4D00', 'DS_SEG, SPARE_SEG = 0x2865, 0x4D00'),
    ('DS_SEG, SPARE_SEG = 0x2864, 0x4D00', 'DS_SEG, SPARE_SEG = 0x2864, 0x4D01'),
    ('ROW_BYTES, ROW_CLUB = 0x3E, 0xD6E4', 'ROW_BYTES, ROW_CLUB = 0x3F, 0xD6E4'),
    ('ROW_BYTES, ROW_CLUB = 0x3E, 0xD6E4', 'ROW_BYTES, ROW_CLUB = 0x3E, 0xD6E6'),
    ('PLAYERS, FIELD = 0xCCEF, 0xE', 'PLAYERS, FIELD = 0xCCEF, 0xF'),
    ('PLAYERS, FIELD = 0xCCEF, 0xE', 'PLAYERS, FIELD = 0xCCF0, 0xE'),
    ('KEY, FLAG, SHIFT, DELTAS = 0xDE88, 0x9A2A, 0xD56, 0xA338', 'KEY, FLAG, SHIFT, DELTAS = 0xDE89, 0x9A2A, 0xD56, 0xA338'),
    ('KEY, FLAG, SHIFT, DELTAS = 0xDE88, 0x9A2A, 0xD56, 0xA338', 'KEY, FLAG, SHIFT, DELTAS = 0xDE88, 0x9A2B, 0xD56, 0xA338'),
    ('KEY, FLAG, SHIFT, DELTAS = 0xDE88, 0x9A2A, 0xD56, 0xA338', 'KEY, FLAG, SHIFT, DELTAS = 0xDE88, 0x9A2A, 0xD57, 0xA338'),
    ('KEY, FLAG, SHIFT, DELTAS = 0xDE88, 0x9A2A, 0xD56, 0xA338', 'KEY, FLAG, SHIFT, DELTAS = 0xDE88, 0x9A2A, 0xD56, 0xA339'),
    ('SLOTS, COPY = 11, 0xFA0\n', 'SLOTS, COPY = 10, 0xFA0\n'),
    ('SLOTS, COPY = 11, 0xFA0\n', 'SLOTS, COPY = 11, 0xFA1\n'),
    ('    maps[1][:COPY] = maps[0][:COPY]\n', '    maps[0][:COPY] = maps[1][:COPY]\n'),
    ('    saved = ds[FLAG]\n    ds[FLAG] = 1\n', '    saved = ds[FLAG]\n'),
    ('    ds[FLAG] = saved\n', '    pass\n'),
    ('    selection, goal = 1, SLOTS\n', '    selection, goal = 0, SLOTS\n'),
    ("        if ask('4F89', row(place)) & 0xFF:\n            goal -= 1", "        if ask('4F89', row(place)) & 0xFF:\n            goal -= 2"),
    ("        if ask('4F89', row(place)) & 0xFF:\n            goal -= 1", "        if ask('4F89', row(place)):\n            goal -= 1"),
    ("    ask('052F', 0xDD5C, DS_SEG, 0x1C6E, DS_SEG)", "    ask('052F', 0xDD5C, DS_SEG, 0x1C6F, DS_SEG)"),
    ("    around = ask('0EA2', club) & 0xFFFF", "    around = ask('0EA2', club + 1) & 0xFFFF"),
    ('(club * 16 - 16) & 0xFFFF, SPARE_SEG, around)', '(club * 16) & 0xFFFF, SPARE_SEG, around)'),
    ('0xDD5C, DS_SEG, 1, 0x19,', '0xDD5C, DS_SEG, 1, 0x18,'),
    ("        ask('052F', 0xDD5C, DS_SEG, 0x1B5C, DS_SEG)", "        ask('052F', 0xDD5C, DS_SEG, 0x1B5D, DS_SEG)"),
    ("        ask('95B3', row(selection))", "        ask('95B3', row(selection + 1))"),
    ("            if position(char(place)) == 0:\n                ask('1FF1', 0x3C, place + 1, row(place))", "            if position(char(place)) != 0:\n                ask('1FF1', 0x3C, place + 1, row(place))"),
    ("                ask('1FF1', 0x3C, place + 1, row(place))", "                ask('1FF1', 0x3C, place + 2, row(place))"),
    ("                ask('1FF1', 0x3C, place + 1, row(place))", "                ask('1FF1', 0x3B, place + 1, row(place))"),
    ("        ask('0203', 0xE, 0x3B, selection + 1)", "        ask('0203', 0xE, 0x3B, selection)"),
    ("        for place in range(1, frame[base] + 1):\n            ask('1FF1', 0x3C, place + 0xD,", "        for place in range(1, frame[base]):\n            ask('1FF1', 0x3C, place + 0xD,"),
    ("            ask('1FF1', 0x3C, place + 0xD,", "            ask('1FF1', 0x3C, place + 0xE,"),
    ('PLAYERS + frame[base + place] * 0x19 + FIELD', 'PLAYERS + frame[base + place] * 0x18 + FIELD'),
    ('        maps[3][:COPY] = maps[2][:COPY]\n', '        maps[2][:COPY] = maps[3][:COPY]\n'),
    ("        ask('099B')\n        answer", '        answer'),
    ("        answer = ask('0EC4', SLOTS, selection)", "        answer = ask('0EC4', SLOTS, selection + 1)"),
    ('        ds[KEY] = answer & 0xFF\n        selection = (answer >> 8) & 0xFF', '        ds[KEY] = (answer >> 8) & 0xFF\n        selection = answer & 0xFF'),
    ("            if not (position(char(selection)) > 0 or ask('4F89', row(selection)) & 0xFF):", "            if not (position(char(selection)) > 0 and ask('4F89', row(selection)) & 0xFF):"),
    ("            if not (position(char(selection)) > 0 or ask('4F89', row(selection)) & 0xFF):", "            if not (ask('4F89', row(selection)) & 0xFF or position(char(selection)) > 0):"),
    ('            step = ds[DELTAS + (1 if ds[KEY] == 6 else 0)]', '            step = ds[DELTAS + (0 if ds[KEY] == 6 else 1)]'),
    ('            step = ds[DELTAS + (1 if ds[KEY] == 6 else 0)]', '            step = ds[DELTAS]'),
    ('            step = ds[DELTAS + (1 if ds[KEY] == 6 else 0)]', '            step = ds[DELTAS + (1 if ds[KEY] == 5 else 0)]'),
    ('            selection = wrap(selection, 1, SLOTS, step - 256 if step > 127 else step)', '            selection = wrap(selection, 1, SLOTS, step)'),
    ('            selection = wrap(selection, 1, SLOTS, step - 256 if step > 127 else step)', '            selection = wrap(selection, 0, SLOTS, step - 256 if step > 127 else step)'),
    ('            selection = wrap(selection, 1, SLOTS, step - 256 if step > 127 else step)', '            selection = wrap(selection, 1, SLOTS + 1, step - 256 if step > 127 else step)'),
    ('        if ds[KEY] == 2:\n            letters', '        if ds[KEY] == 3:\n            letters'),
    ('            letters = bytes(frame[base + 1:base + 1 + frame[base]]) + bytes([char(selection)])', '            letters = bytes(frame[base + 1:base + 1 + frame[base]]) + bytes([selection])'),
    ('            frame[base] = min(len(letters), SLOTS)', '            frame[base] = len(letters)'),
    ("            ask('0783', 6)", "            ask('0783', 7)"),
    ('        elif ds[KEY] == 0xD:', '        elif ds[KEY] == 0xC:'),
    ('            ds[FLAG] = 1 if ds[FLAG] == 0 else 0', '            ds[FLAG] = 0'),
    ('            ds[FLAG] = 1 if ds[FLAG] == 0 else 0', '            ds[FLAG] = 1 if ds[FLAG] == 1 else 0'),
    ('        elif ds[KEY] == 1:\n            if frame[base] > 0:', '        elif ds[KEY] == 2:\n            if frame[base] > 0:'),
    ('            if frame[base] > 0:\n                frame[base] -= 1', '            if frame[base] > 0:\n                frame[base] -= 2'),
    ('            if frame[base] > 0:\n                frame[base] -= 1', '            frame[base] = (frame[base] - 1) & 0xFF'),
    ('        if frame[base] == goal:\n            break', '        if frame[base] >= goal:\n            break'),
    ('        if frame[base] == goal:\n            break', '        if frame[base] != goal:\n            break'),
    ("    while ask('0C58') & 0xFF:\n        ask('099B')", "    while ask('0C58'):\n        ask('099B')"),
    ("    while ask('0C58') & 0xFF:\n        ask('099B')", "    while ask('0C58') & 0xFF:\n        pass"),
    ('    ds[KEY] = 0\n    return', '    return'),
    ('    base = LOW + 12 * side - 0x1A ', '    base = LOW + 11 * side - 0x1A '),
    ('    first = (club * ROW_BYTES - ROW_BYTES) & 0xFFFF', '    first = (club * ROW_BYTES) & 0xFFFF'),
    ('        return u16(rows, first + 2 * index - 2)', '        return u16(rows, first + 2 * index)'),
    ('        return (ds[SHIFT + side] + selection) & 0xFF', '        return (ds[SHIFT] + selection) & 0xFF'),
    ('        return frame[base + 1:base + 1 + frame[base]].find(letter) + 1', '        return frame[base + 1:base + 1 + frame[base]].find(letter)'),
    ('        value = value + delta if value + delta <= high else value + delta - high + low - 1', '        value = value + delta if value + delta < high else value + delta - high + low - 1'),
    ('        value = value + delta if value + delta <= high else value + delta - high + low - 1', '        value = value + delta if value + delta <= high else value + delta - high + low'),
    ('        value = value + delta if value + delta >= low else value + delta + high - low + 1', '        value = value + delta if value + delta > low else value + delta + high - low + 1'),
    ('        value = value + delta if value + delta >= low else value + delta + high - low + 1', '        value = value + delta if value + delta >= low else value + delta + high - low'),
    ('    if delta > 0:', '    if delta >= 0:'),
]


def _mutant_cap(old_limit):
    """The address-space cap for one mutant: 6 GiB above what the process already maps (the tests before it in a CI chunk can leave it large), never above the limits already set."""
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
    old_limit = resource.getrlimit(resource.RLIMIT_AS)
    resource.setrlimit(resource.RLIMIT_AS, (_mutant_cap(old_limit), old_limit[1]))      # a wrong reading may never end the loop: the model grows without bound and fails with MemoryError
    try:
        found = check.comparison_problems(model=mutated_model(old, new), cases=SMALL) != []
    except MemoryError:                     # a runaway mutant: the rule is found wrong (the real rule stays far below the cap)
        found = True
    finally:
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
